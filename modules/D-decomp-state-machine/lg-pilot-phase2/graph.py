"""阶段 2: 1-loop 02 信息调研 local-first 带环图（真实工作负载版）。

plan → search → verify → gate
  gate: 仍有本地可查缺口(pending) 且 reworks<2 → 回 plan (reworks+1)
        有 external 缺口 → interrupt()（停下等人）
        全清零 → END

与探针(lg-pilot/)的区别: search 做真 grep/read 本地检索(rg, 无网络),
verify 核真实笔记覆盖, gate 真判。plan 用 8787 LLM 生成缺口/检索词,
其余节点确定性逻辑。8787 单飞: 每节点至多 1 次 LLM 调用, 全程串行。
"""
import json
import os
import subprocess
import time
import urllib.request

from typing import List, TypedDict

from langgraph.graph import END, StateGraph
from langgraph.types import interrupt


class State(TypedDict, total=False):
    goal: str
    gaps: List[dict]     # 缺口清单: {id, text, terms, status(pending/filled/external), kind(local/external)}
    notes: List[str]     # 已写笔记路径列表
    reworks: int
    trace: List[str]     # 审计轨迹

HERE = os.path.dirname(os.path.abspath(__file__))
NOTES_DIR = os.path.join(HERE, "research-notes")
SEARCH_ROOTS = [
    "/Users/a1-6/Desktop/workspace/pfb",
    "/Users/a1-6/Desktop/workspace/knowledgebase",
    "/Users/a1-6/Desktop/workspace/projects/AI-计算科学",
]
MAX_REWORKS = 2
PLAN_CALL_CAP = 6   # 全局保险丝: plan 出现次数超此值强制 END, 防死循环


def goal_slug() -> str:
    return os.environ.get("GOAL_SLUG", "budget-control-local")


def notes_path() -> str:
    return os.path.join(NOTES_DIR, goal_slug() + ".md")


def _lists(state, key: str) -> list:
    v = state.get(key)
    return list(v) if isinstance(v, list) else []


# ---------- LLM (8787, 单飞, 仅 plan 节点使用) ----------

def llm(prompt: str, tag: str, max_tokens: int = 2000) -> str:
    """8787 qwen3.8-27b-mtp 是 thinking 模型: 答案常在 reasoning 字段, content 可能为 None
    (推理耗尽 max_tokens 时)。content 优先; 为 None 时从 reasoning 尾部提取
    形如 'id<TAB>...' 的行(模型自己的输出, 非编造)。"""
    body = json.dumps({
        "model": "qwen3.8-27b-mtp",
        "messages": [
            {"role": "system", "content": "你是研究规划助手。严格按要求的格式输出，不要解释。"},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0,
    }).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:8787/v1/chat/completions",
        data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        msg = json.loads(r.read())["choices"][0]["message"]
    content = msg.get("content")
    if content:
        return content.strip()
    reasoning = msg.get("reasoning") or ""
    tab_lines = [ln.strip() for ln in reasoning.splitlines() if "\t" in ln]
    if tab_lines:
        return "\n".join(tab_lines[-5:])
    return reasoning.strip()[-200:]


def parse_gap_lines(text: str) -> list:
    """解析 'id<TAB>缺口描述<TAB>检索词' 行; 过滤表头行(id=缺口描述); 解析失败返回 []。"""
    out = []
    for ln in text.splitlines():
        parts = ln.strip().split("\t")
        if len(parts) >= 3 and parts[0].strip():
            gid, txt, terms = parts[0].strip(), parts[1].strip(), parts[2].strip()
            if gid == "id" or txt in ("", "缺口描述"):
                continue   # 表头行
            if txt:
                out.append((gid, txt, terms or txt))
    return out


# ---------- 节点 ----------

def _inject_gap():
    """场景注入: INJECT_GAP='id|text|terms|kind' → 首轮 plan 追加该缺口(可控构造验收场景)。kind∈{local,external}, 缺省 local。"""
    inj = os.environ.get("INJECT_GAP", "")
    if "|" not in inj:
        return None
    parts = inj.split("|")
    if len(parts) not in (3, 4) or not all(parts):
        return None
    kind = parts[3] if len(parts) == 4 else "local"
    return {"id": parts[0], "text": parts[1], "terms": parts[2], "status": "pending",
            "kind": kind if kind in ("local", "external") else "local"}


EXT_MARKERS = ("文献", "arxiv", "论文", "外部", "已发表", "published", "综述", "survey")


def _kind(text: str) -> str:
    """缺口分类: 文本含外查标记 → external(本地查不到就该外查), 否则 local(留缺口可二轮重试)。"""
    low = text.lower()
    return "external" if any(m in low for m in EXT_MARKERS) else "local"


def _recon() -> str:
    """plan 侦察: 用基础词真检索本地, 把命中文件+摘录喂给 LLM, 让缺口/检索词基于真实文件
    (而非凭空编词)。基础词: 预算/budget/拐点(goal 主题词)。"""
    lines = []
    for w in ("预算", "budget", "拐点"):
        files = _rg(w)
        if not files:
            continue
        lines.append(f"[基础词 {w}] 命中 {len(files)} 文件:")
        for fp in files[:3]:
            ex = _excerpt(fp, w, 160)
            lines.append(f"  {fp}" + (f" :: {ex}" if ex else ""))
    return "\n".join(lines)[:2500] or "(基础词无命中)"


def _drop_dead(parsed: list) -> list:
    """确定性核验: 逐词真检索, 零命中的词丢弃(防 LLM 改写/幻觉词)。parsed=[(id,text,terms)]"""
    kept = []
    for gid, txt, tm in parsed:
        if _rg(tm):
            kept.append((gid, txt, tm))
    return kept


def plan(s: dict) -> dict:
    trace = _lists(s, "trace")
    gaps = _lists(s, "gaps")
    if not gaps:
        fixed = os.environ.get("FIXED_TERMS", "")
        if fixed:
            # 确定性首轮(场景 B): 跳过 LLM, 用固定词表(本地可查), 保证首轮全 filled
            items = [(f"g{i+1}", f"固定检索词 {t}", t) for i, t in enumerate(fixed.split(","))]
            new = [{"id": i, "text": t, "terms": tm, "status": "pending", "kind": _kind(t)}
                   for i, t, tm in items]
            trace.append(f"plan:fixed n={len(new)}")
        else:
            recon = _recon()
            prompt = (
                f"目标: {s.get('goal', '')}\n"
                f"以下是本地真实检索侦察结果(文件路径+摘录):\n{recon}\n"
                "请基于以上真实文件内容生成 3 条信息缺口，用于下一轮本地检索(grep)。"
                "每条一行，格式: id<TAB>缺口描述<TAB>检索词\n"
                "硬性要求: 检索词必须是侦察结果摘录里真实出现过的字符串(原样复制, 勿改写);"
                " 缺口应是本地 repo 可能已记录的预算控制研究结论/实验结果/设计文档;"
                " 缺口描述中禁止出现 文献/论文/arxiv/外部/综述 等字样(这些属外查, 本地不查)。"
            )
            raw = llm(prompt, "plan-init")
            parsed = parse_gap_lines(raw)
            kept_ids = {p[0] for p in parsed}
            parsed = _drop_dead(parsed)
            if not parsed:
                parsed = [("g1", s.get("goal", "goal"), "预算")]
            new = [{"id": i, "text": t, "terms": tm, "status": "pending", "kind": _kind(t)}
                   for i, t, tm in parsed[:3]]
            trace.append(f"plan:init n={len(new)} dropped={sorted(kept_ids - {p[0] for p in parsed})} llm={raw[:40]!r}")
        inj = _inject_gap()
        if inj:
            new.append(inj)
            trace.append(f"plan:injected {inj['id']}")
        return {"gaps": new, "trace": trace, "reworks": s.get("reworks", 0)}
    pend = [g for g in gaps if g.get("status") == "pending"]
    if not pend:
        trace.append("plan:no-pending")
        return {"trace": trace}
    ids = ",".join(g["id"] for g in pend)
    prompt = (
        f"以下缺口上一轮本地检索无结果: "
        + "; ".join(f"{g['id']}={g['text']}" for g in pend)
        + "\n只输出结果，每缺口一行: id<TAB>新检索词(把原检索词拆短或换同义中文词, 1行内说完)。"
    )
    raw = llm(prompt, "plan-rework")
    term_map = {}
    for ln in raw.splitlines():
        parts = ln.strip().split("\t")
        if len(parts) >= 2:
            term_map[parts[0].strip()] = parts[1].strip()
    override = os.environ.get("REWORK_TERM", "")
    # 确定性核验: LLM 给的词零命中则保留原词(下一轮仍 pending, gate 止损兜底);
    # REWORK_TERM 为场景构造开关(场景 C: 注入缺口的二轮词用固定宽松词, 保证环转可复现)
    for g in gaps:
        if g.get("status") != "pending":
            continue
        if override:
            g["terms"] = override
        elif g["id"] in term_map and term_map[g["id"]] and _rg(term_map[g["id"]]):
            g["terms"] = term_map[g["id"]]
    trace.append(f"plan:rework n_pending={len(pend)} llm={raw[:40]!r}")
    return {"gaps": gaps, "trace": trace}


def _rg(terms: str) -> list:
    """本地检索: rg 固定串, 限三目录, 无网络。Python 端排除本目录(防 research-notes
    自污染: 本目录笔记/代码含检索词, 会被命中造成假来源)。返回匹配文件路径列表(≤5)。"""
    try:
        r = subprocess.run(["rg", "-l", "-F", terms] + SEARCH_ROOTS,
                           capture_output=True, text=True, timeout=90)
        return [x for x in r.stdout.splitlines()
                if x.strip() and "lg-pilot-phase2" not in x][:5]
    except Exception:
        return []


def _excerpt(path: str, terms: str, max_chars: int = 240) -> str:
    try:
        r = subprocess.run(["rg", "-n", "-m", "2", "-F", terms, path],
                           capture_output=True, text=True, timeout=30)
        lines = [x for x in r.stdout.splitlines() if x.strip()][:4]
        txt = " ".join(lines)
        return txt[:max_chars]
    except Exception:
        return ""


def search(s: dict) -> dict:
    trace = _lists(s, "trace")
    gaps = _lists(s, "gaps")
    np = notes_path()
    os.makedirs(NOTES_DIR, exist_ok=True)
    if not os.path.exists(np):
        with open(np, "w") as f:
            f.write(f"# 调研笔记: {s.get('goal', '')}\n# goal_slug: {goal_slug()}\n\n")
    with open(np) as f:
        content = f.read()
    filled = 0
    for g in gaps:
        if g.get("status") != "pending":
            continue
        if f"## [{g['id']}]" in content:
            # 崩溃续跑幂等: 该缺口笔记已写过(上次 kill 在写笔记后/落 checkpoint 前) → 不重写
            g["status"] = "filled"
            filled += 1
            trace.append(f"search:{g['id']}:already-in-notes(skip)")
            continue
        terms = g.get("terms") or g["text"]
        files = _rg(terms)
        if files:
            filled += 1
            with open(np, "a") as f:
                f.write(f"\n## [{g['id']}] {g['text']}\n检索词: {terms}\n")
                for fp in files[:3]:
                    ex = _excerpt(fp, terms)
                    if ex:
                        f.write(f"- 来源: {fp}\n  摘录: {ex}\n")
                    else:
                        f.write(f"- 来源: {fp}\n")
            trace.append(f"search:{g['id']}:filled files={len(files)} first={os.path.basename(files[0])}")
            g["status"] = "filled"
            if os.environ.get("SEARCH_SLEEP", ""):
                # 场景 B 专用: 每个 section 写完后人为放慢(模拟真实检索耗时), 给 driver 的
                # SIGKILL 留出确定窗口, 保证 kill 落在 search 执行期间
                time.sleep(float(os.environ["SEARCH_SLEEP"]))
        else:
            # 本地查不到: external 类(文本含外查标记)→ 标 external 等人工; local 类 → 留 pending 可二轮重试
            if g.get("kind") == "external":
                g["status"] = "external"
                trace.append(f"search:{g['id']}:no-local-match→external")
            else:
                trace.append(f"search:{g['id']}:no-local-match→stay-pending")
    notes = list(dict.fromkeys(_lists(s, "notes") + [np]))   # 去重保序
    return {"gaps": gaps, "goal": s.get("goal", ""), "notes": notes, "trace": trace}


def verify(s: dict) -> dict:
    trace = _lists(s, "trace")
    gaps = _lists(s, "gaps")
    np = notes_path()
    with open(np) as f:
        content = f.read()
    covered, uncovered, ext = [], [], []
    for g in gaps:
        st = g.get("status")
        if st == "external":
            ext.append(g["id"])
            continue
        sec = f"## [{g['id']}]"
        if st == "filled" and sec in content and "来源:" in content.split(sec, 1)[1].split("## [", 1)[0]:
            covered.append(g["id"])
        else:
            uncovered.append(g["id"])
    report = f"covered={covered} uncovered={uncovered} external={ext}"
    trace.append("verify:" + report)
    return {"trace": trace}


def gate(s: dict) -> dict:
    trace = _lists(s, "trace")
    gaps = _lists(s, "gaps")
    ext = [g for g in gaps if g.get("status") == "external"]
    pend = [g for g in gaps if g.get("status") == "pending"]
    reworks = s.get("reworks", 0)
    # 优先级: 本地可查缺口(pending) > external。C 场景: 首轮有 pending 也有 external,
    # 必须先环转把本地缺口清零, 再停在外查缺口上(否则环转永远不发生)。
    if pend and reworks < MAX_REWORKS:
        trace.append(f"gate:FAIL pending={[g['id'] for g in pend]} reworks={reworks}")
        return {"trace": trace, "reworks": reworks + 1}
    if pend:
        trace.append(f"gate:END-CAP pending={[g['id'] for g in pend]} reworks={reworks}(达止损)")
        return {"trace": trace}
    if ext:
        trace.append("gate:INTERRUPT")
        interrupt("需外查缺口(本地无, 等人工/ego-browser 接): " + "; ".join(
            f"{g['id']}={g['text']}" for g in ext))
        return {"trace": trace}
    trace.append("gate:PASS")
    return {"trace": trace}


def route(s: dict) -> str:
    gaps = _lists(s, "gaps")
    if any(g.get("status") == "pending" for g in gaps) and s.get("reworks", 0) < MAX_REWORKS:
        return "plan"
    if sum(1 for t in _lists(s, "trace") if t.startswith("plan:")) >= PLAN_CALL_CAP:
        return "end"
    return "end"


def build():
    g = StateGraph(State)
    g.add_node("plan", plan)
    g.add_node("search", search)
    g.add_node("verify", verify)
    g.add_node("gate", gate)
    g.set_entry_point("plan")
    g.add_edge("plan", "search")
    g.add_edge("search", "verify")
    g.add_edge("verify", "gate")
    g.add_conditional_edges("gate", route, {"plan": "plan", "end": END})
    return g

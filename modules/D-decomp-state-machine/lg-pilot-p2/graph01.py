"""P2 图 01: 目标分解带环图 (decompose → ortho-check → challenge → gate).
LLM 在 decompose + challenge(语义质疑); ortho-check/challenge机械层/gate 确定性。
challenge 双层: 机械层(goal约束词不得升为一级因素) + LLM层(攻击性质疑, 按因素id定位)。
定向 rework: 质疑按因素id定位 → 只重写被质疑因素, 其余因素锁定(lock)原样保留,
ortho-check 机械回归校验锁定因素未被改动(regression), 违例 → rework。
停止机制三层: LLM 动态判 + 零进展护栏(连续2轮delta=0) + 硬上限6。
"""
import json, os, re, time, urllib.request
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langgraph.types import interrupt
import retriever  # 检索引擎: 五级回退 (L0本地/L1结构化/L2社区/L3网页/L4 LLM兜底)

MAX_REWORKS = 6
ZERO_PROGRESS_LIMIT = 2

class S(TypedDict, total=False):
    goal: str
    factors: List[dict]
    gaps: List[dict]
    reworks: int
    last_fill_delta: int
    zero_progress_count: int
    llm_stop: bool
    fail_items: List[str]
    challenges: List[dict]
    locked: List[dict]      # 未被质疑的一级因素, 定向rework时锁定原样保留
    rewrite_ids: List[str]  # 本轮需重写的一级因素id
    expected_ids: List[str] # 定向rework后被质疑id, ortho-check执法target-lost(消费后清)
    evidence: str           # 缺口检索证据 (gap_retrieve 累积填充, 回喂 decompose 的 ev_block)
    retrieved_gaps: List[str]  # 已检索过的 gap id (防死循环去重)
    ext_zero_gaps: List[str]   # external 缺口穷尽检索后仍零命中 (gate 据此 interrupt 外查)
    trace: List[str]

def llm(prompt, tag, max_tokens=2000, model=None):
    m = model or os.environ.get("MODEL") or "qwen3.8-27b-mtp"
    body = json.dumps({"model":m,"messages":[{"role":"system","content":"你是研究规划助手。严格按要求的格式输出，不要解释。"},{"role":"user","content":prompt}],"max_tokens":max_tokens,"temperature":0}).encode()
    req = urllib.request.Request("http://127.0.0.1:8787/v1/chat/completions",data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=300) as r:
        msg = json.loads(r.read())["choices"][0]["message"]
    c = msg.get("content")
    if c: return c.strip()
    rz = msg.get("reasoning") or ""
    tl = [ln.strip() for ln in rz.splitlines() if "\t" in ln]
    return "\n".join(tl[-8:]) if tl else rz.strip()[-300:]

def _is_gap_id(p0):
    p0 = p0.strip().lower()
    if p0.startswith("gap"): return True
    if len(p0) >= 2 and p0[0] == "g" and p0[1:].isdigit(): return True  # g1,g2,...
    return False

def _parse_factors(text):
    factors, gaps, llm_stop, subs = [], [], False, {}
    gap_mode = False
    sub_mode = False
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln: continue
        low = ln.lower()
        if "===" in ln and "gaps" in low:
            gap_mode = True
            sub_mode = False
            continue
        if "===" in ln and "subs" in low:
            sub_mode = True
            gap_mode = False
            continue
        parts = ln.split("\t")
        p0 = parts[0].strip()
        if p0 == "continue" and len(parts) >= 2:
            llm_stop = parts[1].strip().lower() == "no"
            continue
        if gap_mode or _is_gap_id(p0):
            if len(parts) >= 2:
                gt = parts[1].strip()
                if gt and gt != "缺口描述":
                    kind = "local"
                    if any(k in gt for k in ("换基","新框架","理论框架")): kind = "basis"
                    elif any(k in gt for k in ("文献","论文","arxiv","外部")): kind = "external"
                    gaps.append({"id":p0,"text":gt,"kind":kind})
            continue
        if sub_mode:
            if len(parts) >= 4 and p0 and p0 != "一级id":
                subs.setdefault(p0, []).append(
                    {"name": parts[1].strip(), "deliverable": parts[2].strip(), "acceptance": parts[3].strip()})
            continue
        if len(parts) >= 2 and p0 not in ("id",""):
            fid, fn = p0, parts[1].strip()
            subs_row = [s.strip() for s in parts[2].split(",") if s.strip()] if len(parts)>2 else []
            note = parts[3].strip() if len(parts)>3 else ""
            if fn:
                factors.append({"id":fid,"name":fn,"status":"atomic" if note else "pending","sub":subs_row,"note":note})
    # 挂二级 work package 要素 (P0: 二级层质量)
    for f in factors:
        sd = subs.get(f["id"])
        if sd:
            f["sub_detail"] = {s["name"]: {"deliverable": s["deliverable"], "acceptance": s["acceptance"]} for s in sd}
    return factors, gaps, llm_stop

def _validate_factors(factors):
    fail = []
    if not (3 <= len(factors) <= 9): fail.append(f"a:count={len(factors)}")
    seen, dups = {}, set()
    for f in factors:
        n = f["name"].replace(" ","").lower()
        if n in seen: dups.update([f["id"],seen[n]])
        else: seen[n] = f["id"]
    if dups: fail.append(f"b:dups={sorted(dups)}")
    ba = [f["id"] for f in factors if f["status"]=="atomic" and not f["note"]]
    bp = [f["id"] for f in factors if f["status"]=="pending" and not f["sub"]]
    if ba or bp: fail.append(f"c:ba={ba}bp={bp}")
    drop = dups | set(ba) | set(bp)
    valid = [f for f in factors if f["id"] not in drop]
    return valid, sorted(drop), fail

def _write_artifact(goal, factors, gaps):
    os.makedirs("output", exist_ok=True)
    slug = os.environ.get("ARTIFACT_SLUG") or goal[:20].replace(" ","-")
    path = f"output/01-decomposition-{slug}.md"
    ex = open(path).read() if os.path.exists(path) else ""
    secs = []
    for f in factors:
        s = f"## [{f['id']}]"
        if s not in ex:
            sec = f"{s} {f['name']}\n- status: {f['status']}\n- sub: {', '.join(f['sub'])}\n- note: {f['note']}\n"
            sd = f.get("sub_detail")
            if sd:
                sec += "- sub_detail:\n"
                for nm, wp in sd.items():
                    sec += f"  - {nm}: 交付物={wp['deliverable']} | 验收={wp['acceptance']}\n"
            secs.append(sec)
    for g in gaps:
        s = f"## [gap:{g['id']}]"
        if s not in ex: secs.append(f"{s} {g['text']} (kind={g['kind']})\n")
    if secs:
        mode = "w" if not ex else "a"
        hdr = f"# 01 Decomposition: {goal}\n\n" if not ex else ""
        open(path, mode).write(hdr + "\n".join(secs))
    return path

def decompose(state):
    goal, reworks = state.get("goal",""), state.get("reworks",0)
    trace = list(state.get("trace",[]))
    dc = sum(1 for t in trace if t.startswith("decompose:"))
    if dc >= 6:
        trace.append("decompose:FUSE-END"); return {"trace":trace}
    ff = os.environ.get("FIXED_FACTORS","")
    llm_stop = False
    expected_ids = None  # 定向rework时被质疑id, ortho-check 执法 target-lost
    if ff and (reworks > 0 or os.environ.get("FORCE_FIXED")=="1"):
        factors, gaps = [], []
        for e in ff.split(";"):
            p = e.strip().split("\t")
            if len(p)>=2:
                factors.append({"id":p[0].strip(),"name":p[1].strip(),"status":"atomic" if(len(p)>3 and p[3].strip()) else "pending","sub":[s.strip() for s in p[2].split(",") if s.strip()] if len(p)>2 else [],"note":p[3].strip() if len(p)>3 else ""})
        trace.append(f"decompose:fixed reworks={reworks}")
    else:
        ev = state.get("evidence","(无)")
        ev_block = f"\n===EVIDENCE===\n以下是本地资料检索片段。请把其中提到、且与目标相关、但你尚未列入的因素**并入**因子树(作为对应一级因素的二级子因素), 不要只当背景阅读:\n{ev}\n" if ev!="(无)" else ""
        if reworks == 0:
            prompt = f"""对目标做**分层**因素分解:
- 顶层(id)只列 3-7 个正交的一级因素
- 每个一级因素的二级细节全部写进"子因素"列(逗号分隔), 不要把细节平铺成新的顶层 id
- id 格式: 字母+数字(如 H1/C1/P1), 禁止纯数字id
严格行格式(TAB分隔):
id\t一级因素名\t子因素(二级细节, 逗号分隔)\t备注(原子因素填"atomic", 否则空)

===SUBS===
然后对每个二级子因素给出 work package 要素(每个二级一行, TAB分隔, 一级id必须与上表一致):
一级id\t二级子因素\t交付物(完成后产生的可检查产物: 文档/配置/数据集/报告)\t验收标准(客观的done判据)

===GAPS===
然后空缺清单(每行 g序号\t缺口描述):
g1\t缺口描述
{ev_block}
目标: {goal}"""
            raw = llm(prompt,"decompose")
            trace.append(f"decompose:llm reworks={reworks} len={len(raw)}")
            factors, gaps, llm_stop = _parse_factors(raw)
        else:
            pf = [t for t in trace if t.startswith("gate:FAIL")]
            fi = pf[-1] if pf else "?"
            chs = state.get("challenges",[])
            locked = state.get("locked",[])
            targets = state.get("rewrite_ids",[])
            if locked and targets:
                # 定向 rework: 只重写被质疑因素, 锁定因素原样保留
                lock_lines = "\n".join(
                    f"{f['id']}\t{f['name']}\tsubs={','.join(f.get('sub',[]))}"
                    + ("\t验收=" + "; ".join(f"{k}:{v['acceptance']}" for k,v in f.get("sub_detail",{}).items()) if f.get("sub_detail") else "")
                    for f in locked)
                ch_block = "\n质疑者报告的缺陷(逐条修正, 不要回避):\n" + "\n".join(f"- [{c['sev']}] {c['axis']}: {c['text']}" for c in chs) + "\n"
                prompt = f"""因素分解(定向返工轮, 上轮问题:{fi})。
以下一级因素已被质疑, 只需重写它们: {targets}
{ch_block}
以下一级因素已通过审查, **锁定, 禁止修改或输出**:
{lock_lines}
修正要求: 只输出被质疑因素的修正版(可合并/拆分/删除, 但合并后总数+锁定数仍须 3-9 个正交一级因素); 多余细节归入"子因素"列, 不要平铺; 保留原id, 新因素用字母+数字id。
严格行格式(TAB分隔, 只输出被质疑因素的行):
id\t一级因素名\t子因素(二级细节, 逗号分隔)\t备注(原子因素填"atomic", 否则空)

===SUBS===
然后只对被质疑因素的二级子因素给出 work package 要素(每个二级一行, TAB分隔, 一级id必须与上表一致):
一级id\t二级子因素\t交付物(完成后产生的可检查产物)\t验收标准(客观的done判据, 必须从goal约束推导, 禁止无出处数字)

===GAPS===
空缺清单(每行 g序号\t缺口描述):
g1\t缺口描述

最后追加一行:
continue\tyes/no\t理由
{ev_block}
目标: {goal}"""
                raw = llm(prompt,"decompose")
                trace.append(f"decompose:targeted reworks={reworks} targets={targets} len={len(raw)}")
                if os.environ.get("DECOMP_DEBUG"):
                    open(f"_decomp_targeted_{reworks}.txt","w").write(raw)
                new_factors, gaps, llm_stop = _parse_factors(raw)
                # 机械合并: 锁定因素原样保留 + 重写因素替换
                kept = [f for f in locked if f["id"] not in {nf["id"] for nf in new_factors}]
                factors = kept + new_factors
                trace.append(f"decompose:merged kept={[f['id'] for f in kept]} new={[f['id'] for f in new_factors]}")
                # expected_ids: 被质疑id必须在合并结果中出现(ortho-check 执法 target-lost)
                expected_ids = list(targets)
            else:
                ch_block = ""
                if chs:
                    ch_block = "\n质疑者报告的缺陷(逐条修正, 不要回避):\n" + "\n".join(f"- [{c['sev']}] {c['axis']}: {c['text']}" for c in chs) + "\n"
                prompt = f"""因素分解(返工轮, 上轮问题:{fi})。
{ch_block}
修正要求: 顶层(id)只保留 3-7 个正交一级因素, 多余细节归入对应一级因素的"子因素"列, 不要平铺; id 用字母+数字(如 H1/C1), 禁止纯数字id。
严格行格式(TAB分隔):
id\t一级因素名\t子因素(二级细节, 逗号分隔)\t备注(原子因素填"atomic", 否则空)

===SUBS===
然后对每个二级子因素给出 work package 要素(每个二级一行, TAB分隔, 一级id必须与上表一致):
一级id\t二级子因素\t交付物(完成后产生的可检查产物)\t验收标准(客观的done判据)

===GAPS===
空缺清单(每行 g序号\t缺口描述):
g1\t缺口描述

最后追加一行:
continue\tyes/no\t理由
{ev_block}
目标: {goal}"""
                raw = llm(prompt,"decompose")
                trace.append(f"decompose:llm reworks={reworks} len={len(raw)}")
                factors, gaps, llm_stop = _parse_factors(raw)
    # 注入(两条路径共用, 仅首轮)
    if os.environ.get("INJECT_BAD_FACTOR")=="1" and reworks==0 and factors:
        factors.append({"id":"f9","name":factors[0]["name"],"status":"pending","sub":[],"note":""})
        trace.append("decompose:injected-bad")
    if os.environ.get("INJECT_BASIS_GAP")=="1":
        gaps.append({"id":"gb","text":"需要换基：引入贝叶斯压缩框架","kind":"basis"})
        trace.append("decompose:injected-basis-gap")
    if os.environ.get("INJECT_LOCAL_GAP")=="1" and reworks==0:
        # 闭环测试注入: 一个 local 缺口, query 指向 fixtures 已有词 (offline 必命中)
        gaps.append({"id":"gl","text":"Roofline 拐点公式未在因子树覆盖","query":"roofline knee","kind":"local"})
        trace.append("decompose:injected-local-gap")
    if os.environ.get("INJECT_EXT_GAP")=="1" and reworks==0:
        # 端到端验证注入: external 缺口, query 指向 fixtures 没有但真网络(L1+)有的词.
        # external 穷尽模式: L0 不命中 -> L1 arXiv/wiki 命中 -> evidence 含真网络级别.
        gaps.append({"id":"ge","text":"投机解码接受率定义未在因子树覆盖","query":"speculative decoding acceptance rate","kind":"external"})
        trace.append("decompose:injected-ext-gap")
    # 生成节点不校验(校验归 ortho-check); 只记原始数量供 delta
    out = {"factors":factors,"gaps":gaps,"reworks":reworks,"llm_stop":llm_stop,"trace":trace}
    if expected_ids: out["expected_ids"] = expected_ids
    return out

def ortho_check(state):
    factors, gaps = state.get("factors",[]), state.get("gaps",[])
    trace = list(state.get("trace",[]))
    valid, dropped, fail = _validate_factors(factors)
    if dropped: trace.append(f"ortho-check:dropped={dropped}")
    if "gaps" not in state: fail.append("d:no-gaps")
    # P0: 二级层质量 — 仅 LLM 路径; SUBS 段完全缺失才 fail, 部分缺失只记 trace
    llm_path = any(t.startswith("decompose:llm") for t in trace)
    if llm_path and valid:
        with_sub = [f for f in valid if f.get("sub")]
        missing = [f["id"] for f in with_sub if not f.get("sub_detail")]
        if with_sub and len(missing) == len(with_sub):
            fail.append("e:no-subs")
        elif missing:
            trace.append(f"ortho-check:subs-partial missing={missing}")
    # 定向 rework 观察: 被质疑id未出现在结果中(被合并/删除)。
    # 注意: 定向 rework 允许合并/拆分/删除(质疑者可能判定某因素不该是一级因素),
    # 故 id 消失是合法修正, 只记 trace 观察, 不硬 fail。真正的保护由
    # j:collapse(总数不塌缩) + h:locked-regressed(锁定不动) + 质疑者下轮复查 承担。
    expected = state.get("expected_ids")
    consumed = {"expected_ids":None}
    if expected:
        lost = [i for i in expected if i not in {f["id"] for f in factors}]
        if lost:
            trace.append(f"ortho-check:target-absorbed={lost}")
    # 定向 rework 回归校验: 锁定因素必须原样保留(名称/子因素/验收逐字一致)
    locked = state.get("locked",[])
    if locked:
        cur = {f["id"]: f for f in valid}
        regressed = []
        for lf in locked:
            cf = cur.get(lf["id"])
            if cf is None:
                regressed.append(f"{lf['id']}:missing"); continue
            if (cf["name"] != lf["name"] or cf.get("sub") != lf.get("sub")
                    or cf.get("sub_detail") != lf.get("sub_detail")):
                regressed.append(lf["id"])
        if regressed:
            fail.append(f"h:locked-regressed={regressed}")
            trace.append(f"ortho-check:regression={regressed}")
    prev = len(state.get("prev_factors",[]))
    delta = len(valid)-prev if prev>0 else len(valid)
    zpc = (state.get("zero_progress_count",0)+1) if delta<=0 else 0
    # 粒度单调性闸: 仅对**全量重写** rework 生效(locked 为空)。
    # 定向 rework(locked 非空)允许合并/拆分/删除被质疑因素, 因素数下降是合法修正,
    # 只记 trace; 懒惰塌缩的语义保护由质疑者下轮复查承担(机械代码分不清合理合并 vs 懒惰删除)。
    if prev > 0 and len(valid) < prev:
        if state.get("locked"):
            trace.append(f"ortho-check:shrink(targeted-ok) {prev}->{len(valid)}")
        else:
            fail.append(f"j:collapse={prev}->{len(valid)}")
            trace.append(f"ortho-check:collapse {prev}->{len(valid)}")
    trace.append(f"ortho-check:n={len(valid)} gaps={len(gaps)} fail={fail}")
    _write_artifact(state.get("goal",""), valid, gaps)
    _sl = float(os.environ.get("NODE_SLEEP","0"))
    if _sl: time.sleep(_sl)
    return {"factors":valid,"prev_factors":valid,"fail_items":fail,"last_fill_delta":delta,"zero_progress_count":zpc,"trace":trace,**consumed}

_DIM_SUFFIXES = ("管理","控制","优化","保障","设计","策略")
_GENERIC_DIMS = {"性能","成本","价格","功耗"}  # 本就是合法分解维度, 不作约束升格检查

def _constraint_hits(goal, factors):
    """机械层: goal 括号内列出的预算/约束维度词, 若以'维度词+管理/控制'形式成为一级因素名 → 命中。
    例: goal 含'预算维度(整机价格/功耗/噪音)' → '噪音控制'/'功耗管理' 命中,
    '硬件性能'(性能为通用维度)与'成本结构'(结构不在后缀表) 不命中。"""
    dims = set()
    for grp in re.findall(r"[（(]([^）)]*)[）)]", goal):
        for tok in re.split(r"[/、,，]", grp):
            tok = tok.strip()
            if 2 <= len(tok) <= 6 and tok not in _GENERIC_DIMS:
                dims.add(tok)
    hits = []
    for f in factors:
        core = f["name"].strip()
        for d in dims:
            if core == d or (core.startswith(d) and core[len(d):] in _DIM_SUFFIXES):
                hits.append(f"{f['id']}:{core}~{d}")
                break
    return hits

def _parse_challenges(text, valid_ids):
    """质疑按因素id定位: 首列必须是产物中真实存在的一级因素id。
    散文兜底: 首列不合规则, 从整行扫描首个出现的合法因素id。"""
    out = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln: continue
        p = [x.strip() for x in ln.split("\t")]
        if len(p) < 4: continue
        sev = p[2].lower()
        if sev not in ("high","medium"): continue
        fid = p[0]
        if fid not in valid_ids:
            # 散文兜底: 从描述列扫描合法因素id
            cand = re.findall(r"[A-Za-z]{1,2}\d+", p[3] + " " + p[0])
            fid = next((c for c in cand if c in valid_ids), None)
        if fid is None: continue
        out.append({"id":fid,"axis":p[1],"sev":sev,"text":p[3]})
    return out

def _looks_no_defect(raw):
    """识别'无缺陷'真阴性散文: 含否定结论词, 且剔除否定短语后无任何实质缺陷标记。
    用于格式漂移时区分'真阴性(跳过重排)'与'散文漂移(需重排)', 省无效 LLM 调用。"""
    neg = ("无缺陷","没有缺陷","未发现","无明显","无问题","合格","通过审查","无需返工","no defects","no issues")
    if not any(n in raw for n in neg): return False
    stripped = raw
    for n in neg: stripped = stripped.replace(n, "")
    pos = ("失衡","空心","缺失","升格","粒度","覆盖","severity","high","medium","违反","错误","不足","遗漏","不一致","未覆盖","拍脑袋")
    return not any(p in stripped for p in pos)

def _rewrite_targets(chs, factors):
    """被质疑因素 + 依赖闭包(质疑文本引用的其他因素id, 如'R1是C1的子属性'→R1+C1)。"""
    ids = {f["id"] for f in factors}
    targets = set(c["id"] for c in chs if c["id"] in ids)
    for c in chs:
        for m in re.findall(r"[A-Za-z]{1,2}\d+", c["text"]):
            if m in ids: targets.add(m)
    return sorted(targets)

def challenge(state):
    """语义质疑节点: 机械层(约束词升格) + LLM层(攻击性质疑)。
    结构化输出, high 严重度并入 fail_items 触发 rework。gate 保持纯机械。"""
    goal, factors = state.get("goal",""), state.get("factors",[])
    fail = list(state.get("fail_items",[]))
    trace = list(state.get("trace",[]))
    chs = []
    # 机械层
    mech = _constraint_hits(goal, factors)
    if mech:
        fail.append(f"f:constraint-as-factor={mech}")
        trace.append(f"challenge:mech hits={mech}")
    # LLM 层 (FIXED_FACTORS 路径跳过, 与 decompose 的测试注入路径保持一致)
    if not os.environ.get("FIXED_FACTORS",""):
        flines = "\n".join(
            f"{f['id']}\t{f['name']}\tsubs={','.join(f.get('sub',[]))}"
            + ("\t验收=" + "; ".join(f"{k}:{v['acceptance']}" for k,v in f.get("sub_detail",{}).items()) if f.get("sub_detail") else "")
            for f in factors)
        prev = state.get("challenges",[])
        prev_block = ""
        if prev:
            prev_block = "\n上一轮质疑(本轮必须逐条回应: 已修正/仍成立):\n" + "\n".join(f"{c['id']}\t{c['axis']}\t{c['text']}" for c in prev) + "\n"
        raw = llm(f"""你是攻击性审查者。你的KPI是找出分解的缺陷: 找到缺陷=赢, 漏掉=输。不要客气, 不要补充新因素, 只攻击。
目标原文: {goal}
分解产物:
{flines}
{prev_block}
逐条检查以下轴:
1. constraint-as-factor: goal 中给出的约束/预算维度(价格/功耗/噪音/并发数等)被立成一级因素, 而非作为筛选条件
2. granularity: 一级因素粒度失衡(某项其实是另一项的子属性, 如可靠性之于成本/TCO)
3. hollow-acceptance: 验收标准是无出处的拍脑袋数字, 或 goal 的硬约束在验收中消失
4. coverage: 候选/范围未覆盖 goal 暗示的现实参照系
输出格式(严格, 每行 TAB 分隔, 首列必须是被质疑因素的一级id, 如 H1/C1, 禁止用ch序号):
因素id\t轴名\tseverity(high/medium)\t缺陷描述(引用具体因素id和文字, 涉及多个因素时全部列出)
无缺陷的轴不输出""", "challenge", 1500, model=os.environ.get("CHALLENGER_MODEL") or None)
        if os.environ.get("CHALLENGE_DEBUG"):
            open(f"_challenge_raw_{state.get('reworks',0)}.txt","w").write(raw)
        chs = _parse_challenges(raw, {f["id"] for f in factors})
        # 格式自修复: 解析0条但原文>80字 → 先识别真阴性散文跳过, 否则一律追加重排调用
        # (堵假阴性: 纯中文散文无 severity 词时旧逻辑会静默漏掉真缺陷)
        if not chs and len(raw) > 80 and not _looks_no_defect(raw):
            raw2 = llm(f"""把以下审查意见整理成规定格式。不增删缺陷条目, 但每条必须判定severity(影响goal达成=high, 其余=medium)。每行TAB分隔, 首列必须是因素id(如H1/C1), 禁止ch序号:
因素id\t轴名\tseverity(high/medium)\t缺陷描述
{raw[:1200]}""", "challenge-reformat", 1000, model=os.environ.get("CHALLENGER_MODEL") or None)
            if os.environ.get("CHALLENGE_DEBUG"):
                open(f"_challenge_reformat_{state.get('reworks',0)}.txt","w").write(raw2)
            chs = _parse_challenges(raw2, {f["id"] for f in factors})
            trace.append("challenge:reformat")
        highs = [c["id"] for c in chs if c["sev"]=="high"]
        if highs:
            fail.append(f"g:challenge-high={highs}")
        trace.append(f"challenge:llm n={len(chs)} high={highs}")
    # 定向 rework 划分: 被质疑因素(+依赖闭包)重写, 其余锁定
    targets = _rewrite_targets(chs, factors) if (chs or mech) else []
    if mech:  # 机械层命中的因素也要重写
        for h in mech: targets.append(h.split(":")[0])
        targets = sorted(set(targets))
    locked = [f for f in factors if f["id"] not in set(targets)]
    trace.append(f"challenge:rewrite={targets} locked={[f['id'] for f in locked]}")
    _sl = float(os.environ.get("NODE_SLEEP","0"))
    if _sl: time.sleep(_sl)
    return {"fail_items":fail,"challenges":chs,"rewrite_ids":targets,"locked":locked,"trace":trace}

def gap_retrieve(state):
    """缺口驱动检索节点: 对未检索的 local/external 缺口跑多级回退检索,
    累积 evidence 回喂 decompose; external 穷尽零命中记入 ext_zero_gaps (gate 据此 interrupt).
    GAP_RETRIEVE!=1 时防御性直通 (不应被路由到此)."""
    trace = list(state.get("trace",[]))
    if os.environ.get("GAP_RETRIEVE") != "1":
        trace.append("gap_retrieve:disabled"); return {"trace":trace}
    gaps = state.get("gaps",[])
    retrieved = list(state.get("retrieved_gaps",[]))
    todo = [g for g in gaps if g.get("kind") in ("local","external") and g.get("id") not in retrieved]
    if not todo:
        trace.append("gap_retrieve:none-todo"); return {"trace":trace}
    frags_map, ev_parts = {}, []
    for g in todo:
        q = g.get("query") or g.get("text","")
        frags = retriever.retrieve(q, g.get("kind","local"))
        frags_map[g.get("id","?")] = frags
        if frags:
            ev_parts.append(retriever.format_evidence(frags))
    ev = "\n".join(ev_parts)
    prev_ev = state.get("evidence","")
    new_ev = (prev_ev + "\n" + ev).strip() if (prev_ev and ev) else (ev or prev_ev)
    new_retrieved = retrieved + [g.get("id") for g in todo]
    ext_zero = list(state.get("ext_zero_gaps",[]))
    for g in todo:
        if g.get("kind")=="external" and not frags_map.get(g.get("id")):
            ext_zero.append(g.get("id"))
    hit_summary = {g.get("id"): len(frags_map.get(g.get("id"),[])) for g in todo}
    trace.append(f"gap_retrieve:did={[g.get('id') for g in todo]} hits={hit_summary}")
    return {"evidence":new_ev, "retrieved_gaps":new_retrieved, "ext_zero_gaps":ext_zero,
            "reworks":state.get("reworks",0)+1, "trace":trace}

def gate(state):
    trace = list(state.get("trace",[]))
    reworks, fail = state.get("reworks",0), state.get("fail_items",[])
    gaps, llm_stop, zpc = state.get("gaps",[]), state.get("llm_stop",False), state.get("zero_progress_count",0)
    bg = [g for g in gaps if g.get("kind")=="basis"]
    if bg:
        trace.append(f"gate:INTERRUPT basis={[g['id'] for g in bg]}")
        interrupt(f"换基判断(不可逆,等D): {bg[0]['text']}")
        return {"trace":trace}
    # 缺口检索闭环 (GAP_RETRIEVE=1 时激活; 关闭则既有行为逐字节不变)
    if os.environ.get("GAP_RETRIEVE")=="1":
        if reworks >= MAX_REWORKS:
            trace.append("gate:END-CAP"); return {"trace":trace}
        retrieved = state.get("retrieved_gaps",[])
        todo = [g for g in gaps if g.get("kind") in ("local","external") and g.get("id") not in retrieved]
        if todo:
            trace.append(f"gate:RETRIEVE gaps={[g['id'] for g in todo]} reworks={reworks}")
            return {"trace":trace}
        ez = state.get("ext_zero_gaps",[])
        if ez:
            trace.append(f"gate:INTERRUPT external-exhausted={ez}")
            interrupt(f"外查通道(穷尽检索零命中): external={ez}")
            return {"trace":trace}
    if fail:
        if llm_stop: trace.append("gate:END-STOP reason=llm-stop"); return {"trace":trace}
        if zpc >= ZERO_PROGRESS_LIMIT: trace.append("gate:END-STOP reason=zero-progress"); return {"trace":trace}
        if reworks >= MAX_REWORKS: trace.append("gate:END-CAP"); return {"trace":trace}
        trace.append(f"gate:FAIL items={fail} reworks={reworks}")
        return {"reworks":reworks+1,"trace":trace}
    trace.append("gate:PASS")
    return {"trace":trace}

def route_after_gate(state):
    t = state.get("trace",[])
    if t and t[-1].startswith("gate:RETRIEVE"):
        return "gap_retrieve"
    return "decompose" if (t and t[-1].startswith("gate:FAIL")) else END

def build_graph(checkpointer=None):
    g = StateGraph(S)
    g.add_node("decompose", decompose)
    g.add_node("ortho-check", ortho_check)
    g.add_node("challenge", challenge)
    g.add_node("gate", gate)
    g.add_node("gap_retrieve", gap_retrieve)
    g.set_entry_point("decompose")
    g.add_edge("decompose","ortho-check")
    g.add_edge("ortho-check","challenge")
    g.add_edge("challenge","gate")
    g.add_conditional_edges("gate", route_after_gate, {"decompose":"decompose","gap_retrieve":"gap_retrieve",END:END})
    g.add_edge("gap_retrieve","decompose")
    return g.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    build_graph(); print("graph01 OK")

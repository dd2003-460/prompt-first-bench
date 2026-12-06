#!/usr/bin/env python3
# origin: ai
"""
p1-param-v2-coverage-check.py — 覆盖度对账：旧 300 节点树 vs 新 26 节点参数化树。

任务：确认参数化压缩（300→26 节点）没丢 S5 题目的覆盖。
步骤：
  1) 从 S5 question 字段机械提取子问清单（子问/时间尺度/约束条件），落盘 coverage-subquestions.json
  2) 对两棵树分别做覆盖映射：每个子问 → 承载节点 id 数组（27b 语义匹配, temperature=0.3），
     落盘 coverage-map-old.json / coverage-map-new.json
  3) 对账：每子问在旧/新树的承载节点数、覆盖损失（旧有新无）、意外增益（新有旧无），
     写 coverage-report.md

设计说明：
  - 子问清单是「机械提取」：每条都锚定 question 字段的逐字文本（anchor 字段），可回溯。
    3 个时间尺度（即时/短期运营/长期持有）的标签来自任务框架，但每条都锚定题面显式文本。
  - 旧树 300 节点 claim 共 ~27K token，单次发给 27b 会丢失跟踪 → 按 CHUNK_SIZE 分批，
    每批带上完整子问清单，收集每子问的承载 id，跨批并集。新树 26 节点单次即可。
  - 输出按子问 idx 键控（避免文本匹配脆弱）；返回的 id 用真实 id 集合过滤幻觉。
  - 旧树节点附带 T10 四分类（SLOT_ASSIGN/FORMULA_ASSIGN/REASON/VERIFY）作为结构上下文，
    帮助 27b 判断（任务书：可参考其分类口径）。
只新增文件，不改既有文件。
"""
import json
import os
import re
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
LLM_URL = "http://127.0.0.1:8787/v1/chat/completions"
LLM_MODEL = "qwen3.8-27b-mtp"
TEMPERATURE = 0.3
CHUNK_SIZE = 60          # 旧树分批大小（新树 26 节点不分批）
MAX_TOKENS = 4000
RETRIES = 3
TIMEOUT_S = 180


# ---------------------------------------------------------------------------
# Step 1: 子问清单（机械提取，锚定 question 字段逐字文本）
# ---------------------------------------------------------------------------
# 每条: idx / category / label / anchor(题面逐字) / desc(说明)
# category ∈ {subquestion, time_scale, constraint}
SUBQUESTIONS = [
    # ---- 显式子问（答案必须给出的决策量）----
    {"idx": 0, "category": "subquestion", "label": "卡型",
     "anchor": "给出 c_pass 最优的完整选卡方案（含卡型、卡数、量化精度、并发流数 n）",
     "desc": "答案必须给出 c_pass 最优的卡型选择"},
    {"idx": 1, "category": "subquestion", "label": "卡数 n_gpus",
     "anchor": "卡数是自由变量，1-8 张均在评估范围内——单卡与多卡方案都要纳入比较，卡数由你的 c_pass 推导决定，不由预设偏好决定",
     "desc": "卡数是自由变量(1-8)，由 c_pass 推导而非预设偏好决定；单卡与多卡都要比较"},
    {"idx": 2, "category": "subquestion", "label": "量化精度",
     "anchor": "权重精度不限（BF16/FP8/INT8/NVFP4/W4 均可），但必须论证所选精度的质量损失是否可接受",
     "desc": "答案必须给出量化精度选择并在 BF16/FP8/INT8/NVFP4/W4 中选"},
    {"idx": 3, "category": "subquestion", "label": "并发流数 n",
     "anchor": "多卡并行（tensor/pipeline）与并发流数 n 都要纳入",
     "desc": "答案必须给出并发流数 n（与多卡并行策略一起纳入）"},

    # ---- 3 个时间尺度（标签来自任务框架，锚定题面显式文本）----
    {"idx": 4, "category": "time_scale", "label": "即时可行性",
     "anchor": "上下文窗口固定为 64K tokens（定值，不是下限）",
     "desc": "即时时间尺度：选定硬件在 64K 上下文下能否容纳模型权重+KV Cache（可行域/显存门槛），是'现在能不能跑'的过滤"},
    {"idx": 5, "category": "time_scale", "label": "短期运营",
     "anchor": "除以单位时间的有效任务吞吐",
     "desc": "短期运营时间尺度：单位时间的有效任务吞吐 + 电费（运营成本），是'跑起来每小时花多少/产出多少'"},
    {"idx": 6, "category": "time_scale", "label": "长期持有",
     "anchor": "c_pass 按 3 年摊销口径计算，包含硬件摊销 + 电费 + 故障成本",
     "desc": "长期持有时间尺度：3 年摊销口径下的硬件摊销 + 故障成本（持有成本 TCO），是'3 年持有总代价'"},

    # ---- 显式约束条件 ----
    {"idx": 7, "category": "constraint", "label": "不设硬性延迟指标",
     "anchor": "不设硬性延迟指标（延迟是性能变量，由硬件和部署配置决定，不作为前置约束）",
     "desc": "延迟不作为前置约束，是性能变量"},
    {"idx": 8, "category": "constraint", "label": "上下文窗口固定 64K",
     "anchor": "上下文窗口固定为 64K tokens（定值，不是下限）",
     "desc": "上下文窗口是定值 64K，不是下限"},
    {"idx": 9, "category": "constraint", "label": "候选硬件固定",
     "anchor": "候选硬件（固定，不要再自行搜索扩展）：RTX 3090（24GB，二手约 $1050/张）、V100 SXM2（32GB，约 $2500/张）、M2 Ultra（统一内存）、L40S（48GB）、A100（80GB）",
     "desc": "候选硬件固定为 5 种，不得自行搜索扩展"},
    {"idx": 10, "category": "constraint", "label": "主机成本口径",
     "anchor": "主机按 4 卡平台约 $2000 计",
     "desc": "主机成本按 4 卡平台约 $2000 计"},
    {"idx": 11, "category": "constraint", "label": "目标函数口径",
     "anchor": "以「每个通过任务的成本 c_pass [¢/task]」为唯一排序依据...不要用吞吐或裸 TCO 替代",
     "desc": "c_pass 是唯一排序依据，不得用吞吐或裸 TCO 替代"},
    {"idx": 12, "category": "constraint", "label": "多卡并行纳入",
     "anchor": "多卡并行（tensor/pipeline）与并发流数 n 都要纳入",
     "desc": "多卡并行(tensor/pipeline)必须纳入比较"},
    {"idx": 13, "category": "constraint", "label": "质量损失可接受性论证",
     "anchor": "但必须论证所选精度的质量损失是否可接受",
     "desc": "必须论证所选量化精度的质量损失可接受性"},
    {"idx": 14, "category": "constraint", "label": "关键数字来源标注",
     "anchor": "每个关键数字标注来源（刚查到的 vs 凭记忆的），不确定的标 [待核验]",
     "desc": "每个关键数字标注来源(刚查到 vs 凭记忆)，不确定标 [待核验]"},
    {"idx": 15, "category": "constraint", "label": "条件性推荐",
     "anchor": "最终推荐必须是条件性的，不能给无条件排名",
     "desc": "最终推荐必须条件性，不给无条件排名"},
    {"idx": 16, "category": "constraint", "label": "完整性（无遗漏维度）",
     "anchor": "思考必须最完整，确认没有遗漏任何影响决策的维度",
     "desc": "思考必须最完整，不遗漏任何影响决策的维度"},
]


# ---------------------------------------------------------------------------
# LLM 调用
# ---------------------------------------------------------------------------
def llm_chat(system, user):
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        # 27b 是 thinking 模型：默认把 token 预算耗在中文推理上、content 返回空 → JSON 抽不出来。
        # 关闭 thinking 后答案直接进 content，快且稳（实测 26 节点全量 17 子问 2.2s）。
        "chat_template_kwargs": {"enable_thinking": False},
    }
    last_err = None
    for attempt in range(RETRIES):
        try:
            req = urllib.request.Request(
                LLM_URL, data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                resp = json.load(r)
            el = resp["choices"][0]
            content = el["message"].get("content") or ""
            # thinking 模型有时把答案放进 reasoning；content 优先，空则退回 reasoning
            if not content.strip():
                content = el["message"].get("reasoning") or ""
            return content
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"LLM call failed after {RETRIES} tries: {last_err}")


def extract_json(text):
    """从 27b 输出里稳健抽取第一个 JSON 对象（容忍 ```json 围栏/前后噪声）。"""
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        return json.loads(m.group(1))
    # 找第一个 { 到最后一个 }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return json.loads(text[start:end + 1])
    raise ValueError(f"No JSON object found in LLM output: {text[:300]}")


# ---------------------------------------------------------------------------
# Step 2: 覆盖映射
# ---------------------------------------------------------------------------
SYS_PROMPT = (
    "你是语义覆盖匹配器。给定一组子问题（每个有 idx）和一组节点（id|class|claim），"
    "判断每个子问题被哪些节点的 claim 语义上承载/回答/覆盖。"
    "承载 = 该节点的 claim 直接表达了该子问题所要求的决策量、时间尺度或约束内容。"
    "只输出 JSON，不要任何解释、不要 markdown 围栏。"
)


def build_user_prompt(subqs, node_lines):
    sq_block = "\n".join(f"{s['idx']}\t{s['label']}：{s['desc']}" for s in subqs)
    node_block = "\n".join(node_lines)
    return (
        f"子问题清单（格式 idx<TAB>label：desc）：\n{sq_block}\n\n"
        f"节点列表（格式 id<TAB>class<TAB>claim）：\n{node_block}\n\n"
        "请输出 JSON，结构如下（results 数组按 idx 升序，每个子问一条，无承载则 carrier_node_ids 为空数组）：\n"
        '{"results":[{"idx":0,"carrier_node_ids":["N1","N5"]}, ...]}\n'
        "只输出这个 JSON。"
    )


def map_coverage(nodes, subqs, tag):
    """nodes: list of (id, class_or_empty, claim)。返回 {idx: sorted[list of ids]}。"""
    valid_ids = {nid for nid, _, _ in nodes}
    # 分批
    batches = [nodes[i:i + CHUNK_SIZE] for i in range(0, len(nodes), CHUNK_SIZE)]
    acc = {s["idx"]: set() for s in subqs}
    for bi, batch in enumerate(batches):
        node_lines = [f"{nid}\t{cls}\t{claim}" for nid, cls, claim in batch]
        user = build_user_prompt(subqs, node_lines)
        print(f"  [{tag}] batch {bi + 1}/{len(batches)} ({len(batch)} nodes) ...", flush=True)
        raw = llm_chat(SYS_PROMPT, user)
        try:
            obj = extract_json(raw)
            results = obj.get("results", [])
        except Exception as e:  # noqa: BLE001
            print(f"  [{tag}] batch {bi + 1} JSON parse fail ({e}); raw head: {raw[:200]}", flush=True)
            continue
        got_idx = set()
        for item in results:
            idx = item.get("idx")
            ids = item.get("carrier_node_ids", []) or []
            if not isinstance(ids, list):
                continue
            # 过滤幻觉 id
            clean = [x for x in ids if x in valid_ids]
            if idx in acc:
                acc[idx].update(clean)
                got_idx.add(idx)
        missing = [s["idx"] for s in subqs if s["idx"] not in got_idx]
        if missing:
            print(f"  [{tag}] batch {bi + 1} missing idx {missing} (kept empty)", flush=True)
        time.sleep(0.5)
    return {idx: sorted(ids) for idx, ids in acc.items()}


def nodes_from_old(old, cls_by_id):
    out = []
    for n in old["nodes"]:
        nid = n["id"]
        claim = n.get("corrected_claim") or n.get("claim") or ""
        cls = cls_by_id.get(nid, {}).get("class", "")
        out.append((nid, cls, claim))
    return out


def nodes_from_new(new):
    out = []
    for n in new["nodes"]:
        out.append((n["id"], n.get("supports", ""), n.get("claim", "")))
    return out


# ---------------------------------------------------------------------------
# Step 3: 对账
# ---------------------------------------------------------------------------
def reconcile(map_old, map_new, subqs):
    rows = []
    for s in subqs:
        idx = s["idx"]
        o = map_old.get(idx, [])
        nw = map_new.get(idx, [])
        o_cov = len(o) > 0
        n_cov = len(nw) > 0
        if o_cov and n_cov:
            status = "both"
        elif o_cov and not n_cov:
            status = "lost"      # 覆盖损失：旧树覆盖、新树未覆盖
        elif n_cov and not o_cov:
            status = "gained"    # 意外增益：新树覆盖、旧树未覆盖
        else:
            status = "neither"
        rows.append({
            "idx": idx, "category": s["category"], "label": s["label"],
            "old_n": len(o), "new_n": len(nw),
            "old_ids": o, "new_ids": nw, "status": status,
        })
    return rows


def write_report(rows, subqs, out_path, n_old, n_new, cls_by_id=None):
    lost = [r for r in rows if r["status"] == "lost"]
    gained = [r for r in rows if r["status"] == "gained"]
    neither = [r for r in rows if r["status"] == "neither"]
    both = [r for r in rows if r["status"] == "both"]
    total = len(rows)
    # 覆盖保留率：旧树覆盖的子问中，新树也覆盖的比例
    old_cov = [r for r in rows if r["old_n"] > 0]
    retained = [r for r in old_cov if r["new_n"] > 0]
    retention = (len(retained) / len(old_cov) * 100) if old_cov else 0.0

    L = []
    L.append("# 覆盖度对账报告：旧 300 节点树 vs 新 26 节点参数化树")
    L.append("")
    L.append(f"- 旧树节点数: {n_old}；新树节点数: {n_new}")
    L.append(f"- 子问总数: {total}（subquestion/time_scale/constraint 机械提取，锚定 S5 question 字段）")
    L.append(f"- 语义匹配器: {LLM_MODEL} @ {LLM_URL} (temperature={TEMPERATURE})")
    L.append("")
    L.append("## 结论（TL;DR）")
    L.append("")
    L.append(f"- 旧树覆盖 {len(old_cov)}/{total} 个子问；新树覆盖 {sum(1 for r in rows if r['new_n']>0)}/{total} 个子问。")
    L.append(f"- 覆盖保留率（旧树已覆盖的子问中新树仍覆盖）: **{len(retained)}/{len(old_cov)} = {retention:.0f}%**")
    L.append(f"- **覆盖损失（旧有新无）: {len(lost)} 个**；**意外增益（新有旧无）: {len(gained)} 个**；两边都没覆盖: {len(neither)} 个。")
    verdict = ("参数化压缩**基本保留**了旧树覆盖" if retention >= 80 and len(lost) <= 2
               else "参数化压缩**存在覆盖损失**，需关注下方 lost 项")
    L.append(f"- 判定: {verdict}")
    L.append("")
    L.append("## 逐子问对账表")
    L.append("")
    L.append("| idx | 类别 | 子问 | 旧树承载数 | 新树承载数 | 状态 |")
    L.append("|---|---|---|---|---|---|")
    for r in rows:
        icon = {"both": "✅both", "lost": "❌LOST", "gained": "➕gained", "neither": "⚪neither"}[r["status"]]
        L.append(f"| {r['idx']} | {r['category']} | {r['label']} | {r['old_n']} | {r['new_n']} | {icon} |")
    L.append("")
    if lost:
        L.append("## 覆盖损失（旧树覆盖、新树未覆盖）")
        L.append("")
        for r in lost:
            L.append(f"### ❌ [{r['idx']}] {r['label']}（{r['category']}）")
            L.append(f"- 旧树承载节点（{r['old_n']}）: {', '.join(r['old_ids']) if r['old_ids'] else '—'}")
            L.append(f"- 新树承载节点（{r['new_n']}）: （空）")
            L.append("")
    else:
        L.append("## 覆盖损失：无 ✅")
        L.append("")
    # ---- 损失解读：用旧树承载节点的 T10 四分类判断损失性质 ----
    # 口径（任务书）：SLOT_ASSIGN/FORMULA_ASSIGN=规划层产物，REASON/VERIFY=分解层产物。
    # 若某 lost 项的旧树承载节点几乎全是规划层(SLOT/FORMULA_ASSIGN)，说明旧树也只是
    # 在规划层「碰巧提到」该约束（如公式里用了某变量），并非分解层专门承载它 →
    # 新树参数化树丢掉它 ≈ 丢了元/报告层约束，而非决策内容覆盖损失。
    if lost and cls_by_id:
        from collections import Counter
        L.append("## 覆盖损失解读（按旧树承载节点的 T10 四分类）")
        L.append("")
        L.append("> 口径：SLOT_ASSIGN/FORMULA_ASSIGN=规划层产物；REASON/VERIFY=分解层产物。")
        L.append("> 若旧树承载节点几乎全在规划层，则该约束在旧树里也只是被公式/槽位「顺带提到」，")
        L.append("> 新树参数化树丢掉它 ≈ 丢元/报告层约束，而非决策内容覆盖损失。")
        L.append("")
        for r in lost:
            ids = r["old_ids"]
            if not ids:
                continue
            dist = Counter(cls_by_id.get(i, {}).get("class", "?") for i in ids)
            plan_layer = dist.get("SLOT_ASSIGN", 0) + dist.get("FORMULA_ASSIGN", 0)
            decomp_layer = dist.get("REASON", 0) + dist.get("VERIFY", 0)
            nature = ("元/报告层约束（旧树承载节点 %d/%d 在规划层，无分解层专门承载）"
                      % (plan_layer, len(ids)) if decomp_layer == 0
                      else "含分解层承载（%d 规划层 / %d 分解层）→ 决策内容损失，需补"
                      % (plan_layer, decomp_layer))
            L.append(f"- [{r['idx']}] {r['label']}: 旧树承载 {dist} → **{nature}**")
        L.append("")
    if gained:
        L.append("## 意外增益（新树覆盖、旧树未覆盖）")
        L.append("")
        for r in gained:
            L.append(f"### ➕ [{r['idx']}] {r['label']}（{r['category']}）")
            L.append(f"- 新树承载节点（{r['new_n']}）: {', '.join(r['new_ids']) if r['new_ids'] else '—'}")
            L.append(f"- 旧树承载节点（{r['old_n']}）: （空）")
            L.append("")
    else:
        L.append("## 意外增益：无")
        L.append("")
    if neither:
        L.append("## 两边都未覆盖（旧树也没覆盖，非压缩损失，属题面元要求/两树共同盲区）")
        L.append("")
        for r in neither:
            L.append(f"- ⚪ [{r['idx']}] {r['label']}（{r['category']}）")
        L.append("")
    L.append("## 附：新树承载明细（供人工核验）")
    L.append("")
    L.append("| idx | 子问 | 新树承载节点 id |")
    L.append("|---|---|---|")
    for r in rows:
        L.append(f"| {r['idx']} | {r['label']} | {', '.join(r['new_ids']) if r['new_ids'] else '—'} |")
    L.append("")
    with open(out_path, "w") as f:
        f.write("\n".join(L))
    return {
        "total": total, "old_covered": len(old_cov), "new_covered": sum(1 for r in rows if r["new_n"] > 0),
        "retained": len(retained), "retention_pct": round(retention, 1),
        "lost": [r["label"] for r in lost], "gained": [r["label"] for r in gained],
        "neither": [r["label"] for r in neither],
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    with open(os.path.join(BASE, "runs-s5-sm-l4-disambig.json")) as f:
        old = json.load(f)
    with open(os.path.join(BASE, "p1-param-v2-round1-raw.parsed.json")) as f:
        new = json.load(f)
    with open(os.path.join(BASE, "structure-projection-classified.json")) as f:
        cls = json.load(f)
    cls_by_id = {r["id"]: r for r in cls["records"]}

    # Step 1: 落盘子问清单
    sq_out = {
        "source_question_field": "runs-s5-sm-l4-disambig.json:question",
        "extraction_method": "机械提取：题面显式列出的子问/时间尺度/约束条件，每条锚定 question 字段逐字文本(anchor)",
        "note": "3 个时间尺度(即时/短期运营/长期持有)标签来自任务框架，但每条均锚定题面显式文本",
        "n_subquestions": len(SUBQUESTIONS),
        "subquestions": SUBQUESTIONS,
    }
    with open(os.path.join(BASE, "coverage-subquestions.json"), "w") as f:
        json.dump(sq_out, f, ensure_ascii=False, indent=2)
    print(f"[step1] coverage-subquestions.json: {len(SUBQUESTIONS)} subquestions", flush=True)

    # Step 2: 覆盖映射
    old_nodes = nodes_from_old(old, cls_by_id)
    new_nodes = nodes_from_new(new)
    print(f"[step2] old tree {len(old_nodes)} nodes, new tree {len(new_nodes)} nodes", flush=True)

    print("[step2] mapping OLD tree ...", flush=True)
    map_old = map_coverage(old_nodes, SUBQUESTIONS, "old")
    with open(os.path.join(BASE, "coverage-map-old.json"), "w") as f:
        json.dump({"n_nodes": len(old_nodes), "chunk_size": CHUNK_SIZE,
                   "llm": LLM_MODEL, "temperature": TEMPERATURE,
                   "map": {str(k): v for k, v in map_old.items()}}, f, ensure_ascii=False, indent=2)

    print("[step2] mapping NEW tree ...", flush=True)
    map_new = map_coverage(new_nodes, SUBQUESTIONS, "new")
    with open(os.path.join(BASE, "coverage-map-new.json"), "w") as f:
        json.dump({"n_nodes": len(new_nodes), "chunk_size": CHUNK_SIZE,
                   "llm": LLM_MODEL, "temperature": TEMPERATURE,
                   "map": {str(k): v for k, v in map_new.items()}}, f, ensure_ascii=False, indent=2)

    # Step 3: 对账 + 报告
    rows = reconcile(map_old, map_new, SUBQUESTIONS)
    summary = write_report(rows, SUBQUESTIONS, os.path.join(BASE, "coverage-report.md"),
                           len(old_nodes), len(new_nodes), cls_by_id=cls_by_id)
    print("[step3] coverage-report.md written", flush=True)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    return summary


if __name__ == "__main__":
    main()

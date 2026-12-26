"""
def_closure.py — T28 节点定义闭合 + 真叶子判定（2026-12-26, D 四问）。

D 四问（12-26）:
  1. 结构和公式是一样的, 这个不作为 gate 吗 → 公式=操作性定义, 收口硬门禁:
     verified 叶子缺定义(missing_def)不得放行, 触发定义 rework。
  2. 末端节点不能分解本身没问题。
  3. 是否末端的判定很有问题 → 叶子判定原是结构时机(最深层/预算顶/未选中),
     假叶子与真叶子不可区分。本模块给每个叶子打 stop_reason 标签:
     atomic / undefined / wpoint / budget / unresolved。
  4. 检索本身没做到查定义 → 定义 rework 路径: 缺定义节点 → 定向检索定义
     (复用 search_node 真网络) → LLM 合成回填 formula/description + 来源锚点。

单变量: cfg.use_def_closure (默认 False = 现有臂字节级不变)。
机械部分 (has_definition / semantic_check / classify_leaf) 零 LLM, 可离线测。
LLM 部分仅 rework 合成 (每节点 ≤2 次, 复用 T27 幂等上限精神)。
"""
import json

from s5_core import (_gate_h_audit_reason, GATE_H_ASSIGNED_RE,
                     _t26_exempt)

DEF_ANCHOR_WORDS = ("测量", "实测", "查表", "knowledgebase", "来源", "source")

# 定义 rework 上限: 每节点 1 次定向检索 + 1 次 LLM 合成, 超限标 undefined-accepted
DEF_REWORK_MAX = 1

# v3 (2026-12-26, r1-r3 实证): 定义回填用独立计数器 def_rework_count,
# 不复用主循环 rework_count。根因: rework_count 被主循环 8 处递增
# (claim-rework/gs-g-quant/gs-g-sym/gs-g-enum/t26-formula-gate/
# closure-gate/tree-closure, s5_mixins.py), 真实树上几乎所有叶子 rc>=1,
# def-rework 要求 rc<1 → 结构性不可达 (r1 仅 2 个 rc=0 节点触发, r2/r3 为 0)。
# 正交两个用途共享一个计数器 = 静默耦合 (S90/S91 同族第三例)。


def has_definition(node) -> bool:
    """操作性定义存在性 (defgate missing_def 口径, K5 校准 precision/recall=1.0):
    formula 或 description 非空即有定义。纯 claim 文本不算 (claim 是断言不是定义)。"""
    return bool((getattr(node, "formula", "") or "").strip()
                or (getattr(node, "description", "") or "").strip())


def semantic_check(claim: str, assigned_vars: set) -> str:
    """gate(h) 口径语义停止检查 (复用 _gate_h_audit_reason, 零 LLM):
    返回 "" = 通过 (无未赋值符号 ∧ 非纯定性); 非空 = 未过 (unresolved:<syms> 或 qualitative)。
    注意: 这是必要不充分判据 (合法自由变量会误报), 误报率由回执落盘 (A2 附判据)。"""
    return _gate_h_audit_reason(claim or "", assigned_vars)


def assigned_vars_of(nodes) -> set:
    """全树已赋值符号 (变量 = 数字 的声明), 与 gate(h) 审计同源。"""
    assigned = set()
    for n in nodes:
        for m in GATE_H_ASSIGNED_RE.finditer(n.claim or ""):
            assigned.add(m.group(1))
    return assigned


def classify_leaf(node, assigned_vars: set, budget_exhausted: bool,
                  lv_max: int) -> str:
    """叶子停止原因标签 (A2)。五类, 判定顺序即优先级:
      wpoint     — T20c 工作点 (出生即叶子, 设计内)
      undefined  — 缺操作性定义 (A1 目标, 收口硬门禁对象)
      atomic     — 有定义 ∧ 过语义检查 (真叶子)
      budget     — 语义检查未过 ∧ 预算耗尽 ∧ 最深层 (结构时机假叶子, 显式计数)
      unresolved — 语义检查未过但非预算顶时机 (欠分解)
    """
    if getattr(node, "wpoint", False):
        return "wpoint"
    if not has_definition(node):
        return "undefined"
    if not semantic_check(node.claim, assigned_vars):
        return "atomic"
    if budget_exhausted and _lvl(node) >= lv_max:
        return "budget"
    return "unresolved"


def _lvl(node) -> int:
    try:
        return int(str(getattr(node, "level", "L0")).lstrip("L"))
    except ValueError:
        return 0


def collect_targets(nodes) -> list:
    """收口硬门禁对象: verified ∧ 非根 ∧ 非 T26 豁免(纯维度声明) ∧ 缺定义。
    返回 [(node, is_root), ...]。T26 豁免复用 _t26_exempt (维度动词开头/根)。"""
    ids = {n.id for n in nodes}
    out = []
    for n in nodes:
        if n.status != "verified":
            continue
        if getattr(n, "wpoint", False):
            continue  # T20c 工作点: 出生即叶子, 设计内, 不强制补定义
        is_root = not getattr(n, "parent_ids", None)
        if is_root or _t26_exempt(n.claim or "", is_root):
            continue
        if has_definition(n):
            continue
        # 叶子性: 无子节点 (parent_ids 反向查)
        has_child = any(n.id in (getattr(m, "parent_ids", None) or [])
                        for m in nodes if m.id != n.id)
        if has_child:
            continue
        out.append((n, is_root))
    return out


def rework_definition(node, qid: str, budget_exhausted: bool) -> dict:
    """定义 rework (P3 缺口: 检索只做事实核验, 不做查定义):
    ① 定向检索定义/测量方式 (复用 search_node 真网络, 非 LLM 相关性裁决)
    ② LLM 合成回填 formula/description (要求带来源锚点)
    返回事件 dict (落 rework_events, A3 判据: 回填后是否带锚点)。
    v2 修复 (r1/r2 实证 n_search=0): 不再因 budget_exhausted 跳过检索——
    max_nodes 是节点预算, 检索是网络调用不耗节点; run 末尾必然撞预算,
    旧逻辑使 A3(检索消费) 结构性不可测。budget_exhausted 参数保留签名
    (调用方不变), 不再影响检索。"""
    from s5_pipeline import search_node, _extract_json
    from harness_backend import call_llm

    srcs, err = ([], "search_skipped")
    try:
        srcs, err = search_node(
            {"id": node.id, "claim": node.claim,
             "search_query": node.search_query or node.claim}, qid=qid)
    except Exception as e:  # 检索失败不阻塞, 降级纯 LLM 合成
        srcs, err = [], f"search_failed: {e}"
    srcs = srcs if isinstance(srcs, list) else []
    src_lines = "\n".join(
        f"- {s.get('title', '')[:80]} ({s.get('url', '')})" for s in srcs[:6]) or "(无来源)"
    prompt = (
        "下面是研究分解树中的一个节点, 它缺少操作性定义 (没有公式或文字定义)。\n"
        "请基于下方检索来源, 给出它的操作性定义。只输出 JSON:\n"
        '{"formula": "量 = 表达式 (能给定量就给, 不能给就空串)",\n'
        ' "description": "一句话定义: 这个量是什么/怎么测量或查表得到",\n'
        ' "source": "定义来源 (引用上方某条来源的标题, 或 knowledgebase/题面)"}\n'
        f"\n节点: {node.claim}\n检索来源:\n{src_lines}\n"
        "要求: description 必须说明测量/查表/来源方式, 禁止空泛形容词堆砌。")
    out, _ = call_llm(prompt, max_tokens=800, temperature=0, top_p=1.0,
                      enable_thinking=False)
    d = _extract_json(out or "") or {}
    formula = (d.get("formula") or "").strip()
    desc = (d.get("description") or "").strip()
    src_tag = (d.get("source") or "").strip()
    ok = bool(formula or desc)
    if ok:
        node.formula = formula or node.formula
        node.description = desc or node.description
        # v3: 独立计数器, 不污染主循环 rework_count (8 处共享, 见 DEF_REWORK_MAX 注释)
        node.def_rework_count = getattr(node, "def_rework_count", 0) + 1
    anchored = ok and any(a in (desc + src_tag) for a in DEF_ANCHOR_WORDS)
    return {"type": "def_closure_rework", "node_id": node.id, "ok": ok,
            "anchored": anchored, "n_sources": len(srcs),
            "detail": err or f"{len(srcs)} srcs"}


def run_closure(sm, rnd: int = -1) -> dict:
    """收口定义闭合 (run 末尾调, 在 final-verify-drain + tier-gate 之后):
    ① 全叶子打 stop_reason 标签 (A2)
    ② verified 缺定义叶子 → 定向检索 + LLM 合成回填 (A1/A3), 每节点 ≤1 次
    ③ 回填成功的 verified 节点保留 verified (定义已补); 失败的降级 undefined-accepted
       (显式落盘, 不静默放行 — A1 降级条款)
    返回回执 dict (A6 成本账: n_llm_calls / n_search_calls / wall)。
    非 cfg.use_def_closure 时由调用方不调 (本函数自身不读 cfg, 接线处判)。"""
    import time
    t0 = time.time()
    recv = {"enabled": True, "n_llm_calls": 0, "n_search_calls": 0,
            "stop_reason_counts": {}, "targets": [], "reworked_ok": 0,
            "reworked_fail": 0, "anchored_after": 0, "wall_sec": 0.0}
    nodes = sm.nodes
    assigned = assigned_vars_of(nodes)
    budget_exhausted = len(nodes) >= getattr(sm.cfg, "max_nodes", 10 ** 9)
    lv_max = max((_lvl(n) for n in nodes), default=0)

    # ② 定义 rework (先补定义, ① 标签基于补后状态)
    targets = collect_targets(nodes)
    for node, is_root in targets:
        if getattr(node, "def_rework_count", 0) >= DEF_REWORK_MAX:
            # v2 修复 (r1 实证): 跳过路径原来既不 rework 也不标记 →
            # verified+缺定义静默放行, 违反 A1 降级条款"显式落盘"。
            # v3: 判据改用独立计数器 def_rework_count (主循环 rework_count
            # 被 8 处共享, 真实树叶子普遍 rc>=1, 旧判据使定义回填结构性不可达)。
            node.status = "undefined-accepted"
            node.evidence = (node.evidence + " [def-closure: 缺定义, 定义rework预算已用尽, undefined-accepted]").strip()
            recv["targets"].append({"id": node.id, "ok": False,
                                    "anchored": False,
                                    "skipped": "def_rework_budget_used"})
            recv["reworked_fail"] += 1
            continue
        ev = rework_definition(node, sm.qid, budget_exhausted)
        sm.rework_events.append(ev)
        recv["n_llm_calls"] += 1
        # v2: 按实际检索计数 (旧逻辑绑 budget_exhausted, run 末尾恒 True → 恒计 0, 虚报)
        recv["n_search_calls"] += 1
        if ev.get("n_sources", 0) > 0:
            recv["n_search_hits"] = recv.get("n_search_hits", 0) + 1
        recv["targets"].append({"id": node.id, "ok": ev["ok"],
                                "anchored": ev["anchored"]})
        if ev["ok"]:
            recv["reworked_ok"] += 1
            if ev["anchored"]:
                recv["anchored_after"] += 1
        else:
            recv["reworked_fail"] += 1
            node.status = "undefined-accepted"  # 显式降级, 不静默放行
            node.evidence = (node.evidence + " [def-closure: 缺定义, rework 失败, undefined-accepted]").strip()

    # ① 全叶子打标签 (补后状态)
    counts = {}
    for n in nodes:
        has_child = any(n.id in (getattr(m, "parent_ids", None) or [])
                        for m in nodes if m.id != n.id)
        if has_child:
            continue
        sr = classify_leaf(n, assigned, budget_exhausted, lv_max)
        n.stop_reason = sr  # 动态属性, 序列化时由 runner 读
        counts[sr] = counts.get(sr, 0) + 1
    recv["stop_reason_counts"] = counts
    recv["n_leaves"] = sum(counts.values())
    # A1 指标 (v3 口径修正): 只数 collect_targets 同口径的叶子
    # (verified ∧ 非根 ∧ 非 T26 豁免 ∧ 非 wpoint ∧ 缺定义)。
    # 旧口径把 root/T26 纯维度声明也算进去 → r3 误报 2 (实为合法豁免)。
    _tgt_ids = {n.id for n, _ in targets}
    recv["n_verified_leaves_missing_def"] = sum(
        1 for n in nodes if n.id in _tgt_ids
        and n.status == "verified" and not has_definition(n))
    recv["n_exempt_leaves_missing_def"] = sum(
        1 for n in nodes if n.status == "verified" and not has_definition(n)
        and not any(n.id in (getattr(m, "parent_ids", None) or [])
                    for m in nodes if m.id != n.id)
        and n.id not in _tgt_ids)  # 豁免 (root/wpoint/t26dim), 单独计数不计入 A1
    recv["wall_sec"] = round(time.time() - t0, 1)
    print(f"  [SM] def-closure r{rnd}: leaves={recv['n_leaves']} "
          f"stop_reason={counts} rework={recv['reworked_ok']}/{len(targets)} ok "
          f"anchored={recv['anchored_after']} wall={recv['wall_sec']}s", flush=True)
    return recv

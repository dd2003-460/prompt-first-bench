# -*- coding: utf-8 -*-
"""lifecycle — 节点生命周期形式化（TASK-SM-GOLD-FULL-DESIGN #1，D 2026-12-20）。

5 态单向链，全部机械派生（0 LLM）：
    PROPOSED → DEFINED → SEARCHED → BOUND → CLOSED

派生规则（node dict 输入，与 NodeRecord 序列化字段同构）：
  DEFINED : formula 非空 或 description 非空（操作性定义存在）
  SEARCHED: retrieval_sources 非空 或 evidence 非空（检索发生过）
  BOUND   : param_table 非空 或 evidence 含数字（数值绑定发生）
  CLOSED  : status=="verified" 且（有 formula 时）mech_closure 无违例

状态 = 满足全部前置条件的最远态。转移合法性 = 只能前进或原地，
不允许跳级（前置未满足却声称更远的态 = 非法，derive 时自动截断）。

纯函数，无副作用；输入 node dict，输出 (state, flags)。
"""
import re

_STATES = ["PROPOSED", "DEFINED", "SEARCHED", "BOUND", "CLOSED"]
_NUM_RE = re.compile(r"\d+(\.\d+)?")


def _has_number(s: str) -> bool:
    return bool(s) and bool(_NUM_RE.search(s))


def derive_lifecycle(node: dict, closure_violations=None) -> tuple:
    """返回 (state, flags)。flags 列出每个门槛的满足情况（审计用）。

    closure_violations: callable(claim)->list，mech_closure.closure_violations
    或兼容实现；None 时 CLOSED 只要求 verified（formula 闭合检查跳过，flag 标）。
    """
    formula = (node.get("formula") or "").strip()
    desc = (node.get("description") or "").strip()
    ev = (node.get("evidence") or "").strip()
    sources = node.get("retrieval_sources") or []
    params = node.get("param_table") or []
    status = node.get("status") or ""

    f_defined = bool(formula) or bool(desc)
    f_searched = bool(sources) or bool(ev)
    f_bound = bool(params) or _has_number(ev) or _has_number(formula)

    closed_ok = False
    f_closure_checked = False
    if status == "verified":
        if formula and closure_violations is not None:
            f_closure_checked = True
            closed_ok = len(closure_violations(formula)) == 0
        else:
            closed_ok = True  # 无 formula 或未接 closure 检查 → verified 即 CLOSED

    flags = {
        "defined": f_defined,
        "searched": f_searched,
        "bound": f_bound,
        "verified": status == "verified",
        "closure_checked": f_closure_checked,
        "closed": closed_ok and status == "verified",
    }

    # 最远合法态：逐门槛前进，任一门槛不满足即截断
    if not f_defined:
        state = "PROPOSED"
    elif not f_searched:
        state = "DEFINED"
    elif not f_bound:
        state = "SEARCHED"
    elif not (closed_ok and status == "verified"):
        state = "BOUND"
    else:
        state = "CLOSED"
    return state, flags


def is_legal_transition(prev: str, nxt: str) -> bool:
    """单向链：前进任意步合法（派生是批量判的），后退/跳乱序非法。"""
    if prev not in _STATES or nxt not in _STATES:
        return False
    return _STATES.index(nxt) >= _STATES.index(prev)


def tree_summary(nodes: list) -> dict:
    """全树生命周期分布 + 各门槛通过率（审计/验收 A3 用）。"""
    from collections import Counter
    dist = Counter()
    gate_fail = Counter()
    for n in nodes:
        st, fl = derive_lifecycle(n)
        dist[st] += 1
        for g in ("defined", "searched", "bound", "verified"):
            if not fl[g]:
                gate_fail[g] += 1
    total = len(nodes) or 1
    return {
        "n": len(nodes),
        "dist": dict(dist),
        "closed_rate": round(dist["CLOSED"] / total, 4),
        "gate_fail_counts": dict(gate_fail),
    }


if __name__ == "__main__":
    import json, glob, sys
    fs = sorted(glob.glob(sys.argv[1]) if len(sys.argv) > 1
                else glob.glob("checkpoints/*.json"))
    for f in fs:
        d = json.load(open(f))
        nodes = d.get("nodes", [])
        print(f, tree_summary(nodes))

"""mech_closure — 显式等式闭合判据（机械层单源，零 LLM）。

D 2026-12-12 分工判据：机械层 = 存在性 + 形式等价（claim 同时有符号表达式和
数值结果时，eval 表达式 vs 结果 = 廉价真值，不需要 LLM）；LLM 只留给形式等价
覆盖不到的（隐式表达式/语义对齐/方向覆盖）。

本模块是"形式等价"判据的唯一实现：
  - 环内 hook (s5_mixins._maybe_closure_gate) 用它触发定向 rework
  - 事后工具 (verify_numeric_claims.py) 用它做事后核验
两处共用同一判据 ⇒ "门禁放过 ⇒ 事后工具必过"（对齐 T26 的 has_formula 原则）。

判据：claim 里的显式产品链等式 (数字 * 数字 * ... [/ 数字] ≈/= 结果 单位)
机械求值，双口径（裸比 + 单位缩放比）任一落在 [0.5, 2.0] 即闭合，否则 flag。
单位歧义（链内含 /1e9 归一 vs 结果端带 GB 前缀）由双口径消解。
"""
import re

_EQUATION = re.compile(
    r"(?P<chain>(?:[\d,]+(?:\.\d+)?(?:e\d+)?)\s*[*×]\s*"
    r"(?:[\d,]+(?:\.\d+)?(?:e\d+)?\s*[*×]\s*)*"
    r"[\d,]+(?:\.\d+)?(?:e\d+)?)"
    r"(?:\s*/\s*(?P<div>[\d,]+(?:\.\d+)?(?:e\d+)?))?"
    r"\s*[≈=]+\s*(?P<res>[\d,]+(?:\.\d+)?)\s*(?P<unit>[A-Za-z/]+)?"
)

# 结果单位 -> 缩放因子 (claim 左端是裸值/FLOPs/bytes, 右端常带 SI 前缀)
_UNIT_SCALE = {
    "gflops": 1e9, "tflops": 1e12, "pflops": 1e15,
    "gflop": 1e9, "tflop": 1e12, "pflop": 1e15,
    "kb": 1e3, "mb": 1e6, "gb": 1e9, "tb": 1e12,
    "kib": 1.024e3, "mib": 1.0486e6, "gib": 1.074e9, "tib": 1.0995e12,
    "k": 1e3,          # kilo 后缀 (327k 之类), 单独字母 k 不与其它单位冲突
    "ms": 1e-3,
}


def _num(s):
    return float(s.replace(",", ""))


def _result_scale(unit, lhs):
    """结果端单位归一: 带 SI 前缀的乘上缩放."""
    if not unit:
        return 1.0
    u = unit.lower()
    for key, sc in _UNIT_SCALE.items():
        if u.startswith(key):
            return sc
    return 1.0


def check_closures(claim):
    """求值所有显式产品链等式, 返回 [(lhs_val, rhs_val, ratio, ok, snippet)].
    双口径消解单位歧义: 裸比与单位缩放比任一落在 [0.5, 2.0] 即闭合, 否则 flag."""
    out = []
    for m in _EQUATION.finditer(claim):
        chain = m.group("chain")
        factors = [_num(x) for x in re.split(r"[*×]", chain)]
        lhs = 1.0
        for f in factors:
            lhs *= f
        if m.group("div"):
            lhs /= _num(m.group("div"))
        rhs = _num(m.group("res"))
        if rhs == 0:
            continue
        scale = _result_scale(m.group("unit"), lhs)
        ratios = [lhs / rhs]
        if scale != 1.0:
            ratios.append(lhs / (rhs * scale))
        ok = any(0.5 <= r <= 2.0 for r in ratios)
        best = min(ratios, key=lambda r: abs(r - 1.0))
        out.append((lhs, rhs, best, ok, m.group(0)[:60]))
    return out


def closure_violations(claim):
    """check_closures 的失败子集, 附 2 的幂分量先验提示。

    诊断（2026-12-12 r5 观察, 假设非定论）：7 处不一致的比值分解后
    5 个恰好 2^3、2 个 2^3×1.2。聚集在 2 的幂与"求值漏乘因子"假设一致，
    但与"定义式多/少写一个因子"假设同样兼容（方向公式>数值两者皆可）——
    机械层裁定不了哪边错，这里只给 2 的幂分量作为先验提示，
    让 rework 优先排查漏乘而不是泛泛"数值不一致"；裁定留给 LLM。
    返回 [(lhs, rhs, ratio, snippet, hint)], hint 形如 "疑似丢/多因子 2^3 (8倍)"。
    """
    out = []
    for lhs, rhs, best, ok, snippet in check_closures(claim):
        if ok:
            continue
        import math
        r = abs(best)
        a = round(math.log2(r)) if r > 0 else 0
        resid = r / (2 ** a) if a != 0 else r
        if a != 0 and resid < 1.2:
            hint = f"疑似丢/多因子 2^{a} ({2 ** a}倍)"
        else:
            hint = f"比值 {best:.2f} 无整因子结构, 需重算"
        out.append((lhs, rhs, best, snippet, hint))
    return out

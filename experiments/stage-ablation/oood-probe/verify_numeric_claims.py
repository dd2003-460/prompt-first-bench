#!/usr/bin/env python3
"""数值声明机械核验 + 质疑 (D 2026-12-11: "不能有上下文干扰, 最好能用工具验证和质疑").

背景: 节点 status=verified 是 LLM 自报标签, schema 里没有 evidence 字段
(usage-gap-sweep P3: verify=纯LLM自指环, 验证者=生成者, 上下文天然污染).
本工具独立于产生该树的上下文, 对树里数值声明做三件事, 全程零 LLM/零上下文:
  1. 抽取: claim 里的数值+单位, 按物理量归类
  2. 闭合: 有显式等式 (产品链 A*B*C[/D] ≈/= 结果) 的, 机械求值比对 —
     公式和结果对不上 = flag (真算术不一致, 不是猜)
  3. 量级: 物理量 sanity 界, 越界 = flag (如 3430GB 显存 / 0.001TB/s 带宽)

性质: 纯机械 (regex+算术), 无上下文干扰、无同族偏差。这是"工具验证和质疑"
的最小落地 — 它不判对错, 只把"公式≠结果 / 量级离谱 / verified但无证据"
这些可机械复核的疑点显式列出来, 供人或环外源裁决。

用法: python3 verify_numeric_claims.py <run.json> [--sample N]
"""
import json, os, re, sys

# 物理量: (key, 正则, 量级下界, 上界, 归一到基础单位的函数)
# 带宽/吞吐/时延带完整单位先匹配; 显存单位加 (?!\s*/) 负向断言, 避免把 TB/s 当 TB
QUANTITY_SPECS = [
    ("bw_tbps",   r"([\d,]+(?:\.\d+)?)\s*(?:TB|TiB)\s*/\s*s", 0.1, 200,  lambda v, u: v),
    ("bw_gbps",   r"([\d,]+(?:\.\d+)?)\s*(?:GB|GiB)\s*/\s*s", 1, 1e5,    lambda v, u: v),
    ("tok_s",     r"([\d,]+(?:\.\d+)?)\s*(?:tokens?/s|tok/s|t/s)", 1, 1e6, lambda v, u: v),
    ("tflops",    r"([\d,]+(?:\.\d+)?)\s*(?:TFLOPS?|PFLOPS?)", 0.1, 1e5, lambda v, u: v),
    ("mem_tb",    r"([\d,]+(?:\.\d+)?)\s*(?:TB|TiB)(?!\s*/)", 0.05, 1024, lambda v, u: v * 1024),
    ("mem_gb",    r"([\d,]+(?:\.\d+)?)\s*(?:GB|GiB)(?!\s*/)", 0.05, 2048, lambda v, u: v),
    ("ms",        r"([\d,]+(?:\.\d+)?)\s*ms\b", 0.001, 1e6, lambda v, u: v),
    ("streams",   r"([\d,]+(?:\.\d+)?)\s*streams?\b", 1, 1e6, lambda v, u: v),
]

# 显式等式: 产品链 (数字 * 数字 * ... [/ 数字]) 后跟 ≈/=/≈ 结果 单位
# 支持 e-notation (27e9, 1e9) 和 × 符号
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
    """结果端单位归一: 带 SI 前缀的乘上缩放; bytes 量级左端配 GB/TB 结果时除 1e9/1e12."""
    if not unit:
        return 1.0
    u = unit.lower()
    for key, sc in _UNIT_SCALE.items():
        if u.startswith(key):
            return sc
    return 1.0


def extract_numbers(claim):
    found = []
    for key, pat, lo, hi, norm in QUANTITY_SPECS:
        for m in re.finditer(pat, claim, re.IGNORECASE):
            val = _num(m.group(1))
            found.append({"key": key, "value": val, "base": norm(val, ""),
                          "lo": lo, "hi": hi, "span": m.span()})
    return found


def check_closures(claim):
    """求值所有显式产品链等式, 返回 [(lhs_val, rhs_val, ratio, snippet)].
    单位歧义 (链内含 /1e9 归一 vs 结果端带 GB 前缀) 用双口径消解:
    裸比 与 单位缩放比 任一落在 [0.5,2.0] 即视为一致, 否则 flag."""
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


def main():
    if len(sys.argv) < 2:
        print("用法: verify_numeric_claims.py <run.json> [--sample N]")
        return 1
    fp = sys.argv[1]
    sample = int(sys.argv[sys.argv.index("--sample") + 1]) if "--sample" in sys.argv else None
    d = json.load(open(fp))
    nodes = d.get("nodes", [])
    if sample:
        nodes = nodes[:sample]

    n_verified = sum(1 for n in nodes if n.get("status") == "verified")
    mag_flags, closure_flags, unverifiable, per_node = [], [], [], []

    for n in nodes:
        claim = str(n.get("claim", ""))
        nums = extract_numbers(claim)
        closures = check_closures(claim)
        if not nums and not closures:
            continue
        flags = []
        for x in nums:
            if not (x["lo"] <= x["base"] <= x["hi"]):
                flags.append(f"magnitude:{x['key']}={x['base']:.4g}(界[{x['lo']},{x['hi']}])")
        for lhs, rhs, ratio, ok, snip in closures:
            if not ok:
                flags.append(f"closure:算得{lhs:.4g}≠写{rhs:.4g}(比{ratio:.2f})|{snip}")
        if flags:
            mag_flags.extend((n["id"], f) for f in flags if f.startswith("magnitude"))
            closure_flags.extend((n["id"], f) for f in flags if f.startswith("closure"))
        if nums and not closures:
            unverifiable.append(n["id"])
        per_node.append({"id": n["id"], "status": n["status"],
                         "nums": len(nums), "eq": len(closures), "flags": flags})

    print(f"== 数值声明机械核验: {os.path.basename(fp)} (n_nodes={len(nodes)}, verified={n_verified}) ==")
    print(f"  含数值声明节点: {len(per_node)} | 含显式等式: {sum(1 for p in per_node if p['eq'])}")
    print(f"  量级 flags: {len(mag_flags)} | 闭合不一致 flags: {len(closure_flags)}")
    if closure_flags:
        print("  --- 闭合不一致 (公式算值≠claim写值, 真算术疑点) ---")
        for nid, f in closure_flags[:15]:
            print(f"    {nid}: {f}")
    if mag_flags:
        print("  --- 量级越界 (top10) ---")
        for nid, f in mag_flags[:10]:
            print(f"    {nid}: {f}")
    print(f"  质疑: {n_verified} 节点标 verified, {len(unverifiable)} 含数值但无显式等式可机械复核 "
          f"— 这些 'verified' 无独立工具证据, 属自报标签 (verify=自指环)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

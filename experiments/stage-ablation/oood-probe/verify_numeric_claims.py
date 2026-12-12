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

# 闭合判据单源 (2026-12-12): s1/mech_closure.py — 环内 hook (_maybe_closure_gate)
# 与事后核验共用同一判据, 保证"门禁放过 ⇒ 事后工具必过"。
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "s1"))
from mech_closure import check_closures  # noqa: E402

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

# 显式等式闭合判据已抽到 s1/mech_closure.py (单源, 顶部 import)


def _num(s):
    return float(s.replace(",", ""))


def extract_numbers(claim):
    found = []
    for key, pat, lo, hi, norm in QUANTITY_SPECS:
        for m in re.finditer(pat, claim, re.IGNORECASE):
            val = _num(m.group(1))
            found.append({"key": key, "value": val, "base": norm(val, ""),
                          "lo": lo, "hi": hi, "span": m.span()})
    return found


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

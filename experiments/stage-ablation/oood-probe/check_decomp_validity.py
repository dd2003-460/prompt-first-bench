#!/usr/bin/env python3
"""有效分解判据 (D 2026-12-11 指令: cc/dsh 必须跑出有效的分解结果).

I1-I5/S1-S3 验的是"工具链跑通"(基础设施可靠); 本脚本验"跑出来的分解本身有效"
(第二层, 正交). r5 及后续 run 验收 = I1-I5 全过 ∧ V1-V6 全过.

判据 (机械可判, 用 r4 正例标定 — r4=160节点/verified 0.69/L1正交≤0.08):
  V1 节点规模: n_nodes ≥ 50            (低于=分解没展开, 无效; r4=160)
  V2 层级覆盖: L1..L4 各 ≥1           (缺层=分解断链; r4 全有)
  V3 L1 顶层扇出: 3 ≤ n_L1 ≤ 7        (红线0 扇出标准; r4=4)
  V4 核验覆盖: verified 占比 ≥ 0.5    (低于一半未核验=多数 claim 未验证, 无效; r4=0.69)
  V5 claim 非空: 100% 节点 claim ≥15 char (空/碎片=塌缩; r4: 0 个超短)
  V6 L1 正交性: pairwise 2-gram Jaccard < 0.5 (塌缩/同义膨胀; r4 max=0.08)

性质声明: 这是"有效性下限门槛"(floor) — 判"这棵树是不是垃圾/空/塌缩的",
不是"质量上限". 质量上限(对不对/覆盖 gold 多少)由 score_per_node_judge.py 管, 两者正交.
阈值用 r4 单正例标定(n=1), 是"明显无效"的下界, 非从分布推的统计量.

用法: python3 check_decomp_validity.py <run.json>
退出码: 0=V1-V6 全过, 1=有失败.
"""
import json, os, sys, itertools
from collections import Counter

MIN_NODES = 50
MIN_CLAIM_LEN = 15
L1_MIN, L1_MAX = 3, 7
MIN_VERIFIED_FRAC = 0.5
MAX_L1_OVERLAP = 0.5


def ngram_jaccard(a, b, k=2):
    ga = set(a[i:i+k] for i in range(len(a)-k+1))
    gb = set(b[i:i+k] for i in range(len(b)-k+1))
    if not ga or not gb:
        return 0.0
    return len(ga & gb) / min(len(ga), len(gb))


def check(fp):
    d = json.load(open(fp))
    nodes = d.get("nodes", [])
    n = len(nodes)
    results = {}

    results["V1 节点规模"] = n >= MIN_NODES, f"n_nodes={n} (≥{MIN_NODES})"

    lv = Counter(nd["level"] for nd in nodes)
    missing = [l for l in ("L1", "L2", "L3", "L4") if lv.get(l, 0) < 1]
    results["V2 层级覆盖"] = not missing, \
        f"L1..L4={'全覆盖' if not missing else '缺 ' + ','.join(missing)} {dict(sorted(lv.items()))}"

    n_l1 = lv.get("L1", 0)
    results["V3 L1扇出"] = L1_MIN <= n_l1 <= L1_MAX, f"n_L1={n_l1} (∈[{L1_MIN},{L1_MAX}])"

    v = sum(1 for nd in nodes if nd.get("status") == "verified")
    frac = v / n if n else 0.0
    results["V4 核验覆盖"] = frac >= MIN_VERIFIED_FRAC, \
        f"verified={v}/{n}={frac:.2f} (≥{MIN_VERIFIED_FRAC})"

    short = sum(1 for nd in nodes if len(str(nd.get("claim", ""))) < MIN_CLAIM_LEN)
    results["V5 claim非空"] = short == 0, f"超短claim(<{MIN_CLAIM_LEN}char)={short} (须=0)"

    l1_claims = [str(nd["claim"]) for nd in nodes if nd["level"] == "L1"]
    max_ov = max((ngram_jaccard(a, b) for a, b in itertools.combinations(l1_claims, 2)),
                 default=0.0)
    results["V6 L1正交"] = max_ov < MAX_L1_OVERLAP, \
        f"L1 pairwise max 2gram-Jaccard={max_ov:.3f} (<{MAX_L1_OVERLAP})"

    return results


def main():
    if len(sys.argv) < 2:
        print("用法: check_decomp_validity.py <run.json>")
        return 1
    fp = sys.argv[1]
    if not os.path.exists(fp):
        print(f"文件不存在: {fp}")
        return 1
    results = check(fp)
    print(f"== 有效分解判据: {os.path.basename(fp)} ==")
    allok = True
    for k, (ok, det) in results.items():
        allok &= ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {k} — {det}")
    print(f"== {'有效分解' if allok else '无效/待修'} ==")
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())

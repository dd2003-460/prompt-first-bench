#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""H-spell-key 承重信号提取（轴2 离散精确匹配的机械初筛）。

依据 CRITERIA.md：一致性用离散精确匹配（非嵌入相似度）。
对每个 run 机械提取 7 个承重/结构信号（布尔），输出三臂矩阵 + 咒语臂 vs 底座臂一致性。

信号定义（机械、可复现，关键词+正则）：
  retry_factor        成本里纳入重试惩罚（1/p、重试惩罚、通过率放大成本）
  cost_two_terms      成本拆成 摊销/折旧 + 电力 两项
  bandwidth_bottleneck 瓶颈判定=内存带宽（memory-bandwidth / 带宽受限 / 带宽是瓶颈）
  price_bottleneck    瓶颈判定=硬件价格/购置/摊销占比
  has_tree            有层级树结构（├──/│/└── 或 多级缩进目录）
  orthogonal_check    有正交/不重叠/完备检查
  contradiction       有矛盾清单（矛盾/冲突 + 来源对比）

注意：这是承重信号的机械初筛，公式逐项的精细匹配仍需人工核对 run 全文。
"""
import json, os, re, sys

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # H-spell-key
RUNS = os.path.join(H, "runs")
ARMS = ["spell", "baseline", "bare"]


def signals(text):
    t = text
    tl = t.lower()
    sig = {}
    # retry_factor: 重试惩罚进成本
    sig["retry_factor"] = bool(
        re.search(r"1\s*/\s*p|重试惩罚|通过率.{0,12}(放大|成本|不改变|排序)|除以.{0,6}通过率|p\s*(为|＝|=)\s*通过率", t))
    # cost_two_terms: 摊销/折旧 + 电力
    sig["cost_two_terms"] = bool(
        re.search(r"(摊销|折旧)", t) and re.search(r"(电力|功耗|电费|电价)", t))
    # bandwidth_bottleneck
    sig["bandwidth_bottleneck"] = bool(
        re.search(r"memory[\s-]?bandwidth|带宽.{0,8}(瓶颈|受限|核心|硬)|瓶颈.{0,8}带宽|内存带宽.{0,8}(瓶颈|核心|主导)|bandwidth.bound", tl))
    # price_bottleneck
    sig["price_bottleneck"] = bool(
        re.search(r"(瓶颈|主导|最大影响).{0,20}(价格|购置|采购|摊销|占.{0,4}7\d%)|(价格|购置|采购).{0,12}(占|主导|最大)", t))
    # has_tree
    sig["has_tree"] = bool(re.search(r"[├└│]", t))
    # orthogonal_check
    sig["orthogonal_check"] = bool(
        re.search(r"正交|不重叠|完备|拼回|还原父节点|不抢", t))
    # contradiction
    sig["contradiction"] = bool(re.search(r"矛盾|冲突", t) and re.search(r"来源|更可信|交叉验证", t))
    return sig


def main():
    rows = {}
    for arm in ARMS:
        adir = os.path.join(RUNS, f"arm-{arm}")
        if not os.path.isdir(adir):
            continue
        for fn in sorted(os.listdir(adir)):
            if not re.match(r"run\d+\.md", fn):
                continue
            rid = f"{arm}/{fn[:-3]}"
            text = open(os.path.join(adir, fn)).read()
            rows[rid] = signals(text)

    keys = ["retry_factor", "cost_two_terms", "bandwidth_bottleneck",
            "price_bottleneck", "has_tree", "orthogonal_check", "contradiction"]

    # 三臂矩阵
    print("=" * 78)
    print("H-spell-key 承重信号矩阵（机械初筛，9 run）")
    print("=" * 78)
    hdr = f"{'run':18s}" + "".join(f"{k[:12]:>14s}" for k in keys)
    print(hdr)
    print("-" * 78)
    for rid in sorted(rows):
        line = f"{rid:18s}"
        for k in keys:
            line += f"{'✓' if rows[rid][k] else '·':>14s}"
        print(line)

    # 每臂聚合（3 run 中命中数）
    print("\n" + "=" * 78)
    print("每臂聚合（3 run 命中数 / 3）")
    print("=" * 78)
    agg = {arm: {k: 0 for k in keys} for arm in ARMS}
    for rid, sig in rows.items():
        arm = rid.split("/")[0]
        for k in keys:
            if sig[k]:
                agg[arm][k] += 1
    print(f"{'signal':18s}" + "".join(f"{a:>14s}" for a in ARMS))
    print("-" * 78)
    for k in keys:
        line = f"{k:18s}"
        for a in ARMS:
            line += f"{agg[a][k]:>13d}/3"
        print(line)

    # 咒语臂 vs 底座臂 一致性（逐 run 配对：spell/runK vs baseline/runK）
    print("\n" + "=" * 78)
    print("咒语臂 vs 底座臂 承重信号一致性（逐 run 配对）")
    print("=" * 78)
    agree_total, agree_cnt = 0, 0
    for k in range(1, 4):
        s = rows.get(f"spell/run{k}")
        b = rows.get(f"baseline/run{k}")
        if not s or not b:
            continue
        for key in keys:
            agree_total += 1
            if s[key] == b[key]:
                agree_cnt += 1
    if agree_total:
        print(f"逐 run 配对一致率: {agree_cnt}/{agree_total} = {agree_cnt/agree_total:.3f}")

    # 落盘
    out = os.path.join(H, "compare", "signals-result.json")
    with open(out, "w") as f:
        json.dump({"rows": rows, "agg": agg,
                   "spell_vs_baseline_agree": [agree_cnt, agree_total]},
                  f, ensure_ascii=False, indent=1)
    print(f"\n[落盘] {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

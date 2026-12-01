#!/usr/bin/env python3
"""rubric-v3 O3 surprisal 加权 coverage — 用 bare 多 rep 命中率作 p̃ 经验先验。

背景: rubric-v3 O3 主分 = Σ w_v·h_v / Σ w_v, w_v = 1 + min(−log2 p̃_v, log2(1/ε)), ε=0.01。
p̃_v = 盲生成时该节点出现率(模型自然提到它的概率)。rubric 规定用 ≥3 个 LLM 盲生成估计,
本脚本用同一 27b 的 n 个 bare rep 命中率作单模型 p̃ 代理(标注: 非 rubric 规定的多 LLM, conf 降档)。

送分节点 p̃≈1 → w≈1; 边缘/判别节点 p̃ 小 → w 最大 1+log2(100)≈8。
加权后 coverage 自动把判别力集中到模型"不自然会说"的节点上, 缓解二值 coverage 被送分稀释。

用法: python3 o3-surprisal-weighted.py
输入: sm-q3v2-bare-r{1..5}-goldcov-v3.json (存在的 rep)
输出: 每 rep 的二值 coverage vs 加权 O3 + 节点权重表
"""
import json, os, math, sys

BASE = os.path.dirname(os.path.abspath(__file__))
EPS = 0.01
MAX_W = 1 + math.log2(1/EPS)  # ≈ 8

def load(rep):
    p = os.path.join(BASE, f"sm-q3v2-bare-r{rep}-goldcov-v3.json")
    return json.load(open(p)) if os.path.exists(p) else None

def main():
    reps = [r for r in range(1, 6) if load(r)]
    if len(reps) < 2:
        print(f"[fail] 只有 {len(reps)} 个 rep, 不足以估 p̃")
        sys.exit(1)
    n = len(reps)

    # 收集每 rep 的命中 gold_id 集合
    hitsets = {r: set(i["gold_id"] for i in load(r)["covered_nodes"]) for r in reps}
    all_nodes = set()
    for s in hitsets.values():
        all_nodes |= s
    # gold 30 节点全集: 从任一 rep 的 gold 推断不了未命中节点, 用固定 30 节点表
    # (从 scorer preset 的 gold tree 读; 这里用命中过的 + 已知 N-0..N-7.x 全集)
    gold_nodes = set(all_nodes)
    # 补齐未在任何 rep 命中的节点(判别题可能全漏) — 从 gold tree 读
    try:
        import re
        tree = open("/Users/a1-6/Desktop/workspace/projects/decomp/bench/gold-inference-infra/tree.md").read()
        for m in re.finditer(r"^### (N-\d+(?:\.\d+)?)", tree, re.M):
            gold_nodes.add(m.group(1))
    except Exception as e:
        print(f"[warn] 读 gold tree 失败 {e}, 只用命中过的节点")

    # p̃ 经验先验 = 命中率 (单模型 n rep)
    ptilde = {v: sum(1 for r in reps if v in hitsets[r]) / n for v in gold_nodes}
    weight = {v: 1 + min(-math.log2(max(ptilde[v], 1e-9)), MAX_W - 1) if ptilde[v] > 0 else MAX_W for v in gold_nodes}

    print(f"=== rubric-v3 O3 surprisal 加权 (n={n} bare rep, 单模型 p̃ 代理, ε=0.01, w_max={MAX_W:.1f}) ===")
    print(f"{'node':<10} {'p̃':>6} {'w':>6}  角色")
    for v in sorted(gold_nodes, key=lambda x: (-weight[x], x)):
        role = "送分" if ptilde[v] >= 0.8 else ("判别" if ptilde[v] <= 0.4 else "边缘")
        print(f"{v:<10} {ptilde[v]:>6.2f} {weight[v]:>6.2f}  {role}")

    print(f"\n=== 每 rep: 二值 coverage vs 加权 O3 ===")
    wsum = sum(weight.values())
    for r in reps:
        d = load(r)
        bin_cov = d["coverage"]
        wsum_hit = sum(weight[v] for v in hitsets[r])
        o3 = wsum_hit / wsum
        print(f"r{r}: binary={bin_cov:.3f} ({d['coverage_n']}/{d['gold_total']})  O3_weighted={o3:.3f}  Δ={o3-bin_cov:+.3f}")

    # 落盘
    out = os.path.join(BASE, "o3-surprisal-v3.json")
    json.dump({
        "n_reps": n, "reps": reps, "eps": EPS, "w_max": MAX_W,
        "ptilde": ptilde, "weight": weight,
        "per_rep": {str(r): {"binary": load(r)["coverage"], "o3_weighted": sum(weight[v] for v in hitsets[r])/wsum} for r in reps},
        "note": "单模型 p̃ 代理(非 rubric 规定的 ≥3 LLM 盲生成), conf 降档; 仅相对有效",
    }, open(out, "w"), ensure_ascii=False, indent=2)
    print(f"\n[written] {out}")

if __name__ == "__main__":
    main()

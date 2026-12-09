#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-12 personal-05 穿搭域 · 效用层插值 + 合成排序（可复跑核验脚本）
规格: TASK-PB-12 写死（实用主义理性人基线画像），不许自由发挥:
  权重 w = (practical 0.50, quality 0.25, aesthetic 0.15, brand 0.00)
  来源① = conditions.json _global（"性价比优先/拒绝为『看起来高级』付费"）+ 任务卡写死先验
  U_c = Σ w_i·u_ic (u∈[0,10]); 最终排序 = U_c / C_c
成本侧: 名义值取自 pb9_phase_05.py（同公式同常数转录，不重算）:
  锚点格 = b=8000 / 办公重(=H 场合分布 休0.4/办0.5/正0.1) / 温和洗
  C_w = P_mid / (N_mid · cov_H · g_mild=1.0)
效用维度（phase.md §8 黑盒项 → 3 维）:
  practical = 10 × Σ(候选适用场合占比 × H 分布)              [② 估计]
  quality   = 5 × (N_mid−10)/90 + 5 × Cm/10                  [② N_wear + ③ Cm 混合]
  aesthetic = A（基线画像不追潮流, 4-7, 无极端值）           [③ 低置信插值]
支配: feat(A)⊆feat(B) 且 P_A≥P_B → A 被 B 支配, u_practical(A) ≤ u_practical(B)
用法: python3 pb12_utility_05.py → 打印 SCORES / DOMINANCE / RANKING / SENSITIVITY
"""

# ---- 成本侧: 转录自 pb9_phase_05.py（候选规格 + C_w 公式）----
CANDS = [
    ("S1", "优衣库AIRism T恤+修身牛仔裤+摇粒绒外套", (420, 477, 540), "平价", (0.8, 0.5, 0.0), (20, 50)),
    ("S2", "优衣库U圆领毛衣+阔腿裤+轻羽绒", (790, 897, 1000), "中端", (0.7, 0.6, 0.1), (25, 60)),
    ("S3", "安踏速干T+束脚裤+李宁风衣", (520, 597, 680), "平价", (0.9, 0.2, 0.0), (30, 70)),
    ("S4", "海澜之家衬衫+西裤+西装外套", (1400, 1597, 1800), "中端", (0.3, 0.8, 0.7), (20, 50)),
    ("S5", "MUJI有机棉T+斜纹裤+风衣", (1570, 1794, 2030), "高端", (0.6, 0.7, 0.3), (30, 70)),
    ("S6", "COS针织衫+西裤+羊毛西装外套", (2370, 2697, 3040), "高端", (0.5, 0.8, 0.6), (40, 100)),
]
IDS = [c[0] for c in CANDS]
PMID = {c[0]: c[2][1] for c in CANDS}
COV = {c[0]: c[4] for c in CANDS}            # (休闲,办公,正式) 适用占比（估计, phase.md §3）
NMID = {c[0]: (c[5][0] + c[5][1]) / 2 for c in CANDS}
H_MIX = (0.4, 0.5, 0.1)                      # H 场合分布（休/办/正）← phase.md §2 锚点（tree H）

DIMS = ("practical", "quality", "aesthetic")
WEIGHTS_BASE = {"practical": 0.50, "quality": 0.25, "aesthetic": 0.15, "brand": 0.00}


def c_nom(cid, budget=8000):
    """PB-9 名义成本, 锚点格 b=8000/办公重(=H)/温和洗。"""
    assert PMID[cid] <= budget / 2, f"{cid} 被预算过滤 b={budget}"
    cov_h = sum(a * m for a, m in zip(COV[cid], H_MIX))
    return PMID[cid] / (NMID[cid] * cov_h)


# ---- 效用侧: 插值分（来源分级见 utility.md §2/§3）----
CM = {"S1": 7, "S2": 8, "S3": 8, "S4": 5, "S5": 7, "S6": 6}   # 舒适度 ③ 低置信插值
AES = {"S1": 5, "S2": 6, "S3": 4, "S4": 6, "S5": 7, "S6": 7}  # 审美 ③ 低置信插值（基线画像不追潮流）


def u_practical_raw(cid):
    return 10 * sum(a * m for a, m in zip(COV[cid], H_MIX))   # ② 估计


def u_quality(cid):
    return 5 * (NMID[cid] - 10) / 90 + 5 * CM[cid] / 10       # ②(N_wear) + ③(Cm)


# ---- 可替代性支配测试（阈值: 休/办/正≥0.5; 保暖=冬外套; 透气=科技/天然纤维;
#      易打理=免干洗; 低价=P_mid≤1000; 耐用=N_mid≥50）----
FEAT = {
    "S1": {"休闲", "办公", "保暖", "透气", "易打理", "低价"},
    "S2": {"休闲", "办公", "保暖", "透气", "低价"},
    "S3": {"休闲", "透气", "易打理", "低价", "耐用"},
    "S4": {"办公", "正式", "保暖"},
    "S5": {"休闲", "办公", "透气", "易打理", "耐用"},
    "S6": {"休闲", "办公", "正式", "保暖", "耐用"},
}
BRAND_ONLY = {"S2"}  # 仅靠品牌存活（w_brand=0 → 品牌不产生效用, 且无独占非品牌功能）


def dominance():
    dom = {}
    for a in IDS:
        for b in IDS:
            if a != b and FEAT[a] <= FEAT[b] and PMID[a] >= PMID[b]:
                dom.setdefault(a, []).append(b)
    return dom


def utils(dom):
    u = {cid: {"practical": u_practical_raw(cid), "quality": u_quality(cid), "aesthetic": AES[cid]}
         for cid in IDS}
    for a, bs in dom.items():  # 支配约束: 被支配者实用项 ≤ min(支配者)
        cap = min(u[b]["practical"] for b in bs)
        u[a]["practical"] = min(u[a]["practical"], cap)
    return u


def uc_rank(weights, budget=8000):
    u = utils(dominance())
    rows = {}
    for cid in IDS:
        if PMID[cid] > budget / 2:
            continue
        U = sum(weights[k] * u[cid][k] for k in DIMS)
        rows[cid] = (U, c_nom(cid), U / c_nom(cid))
    return sorted(rows.items(), key=lambda kv: -kv[1][2])


def main():
    dom = dominance()
    u = utils(dom)
    wb = {k: WEIGHTS_BASE[k] for k in DIMS}
    print("=== SCORES ===")
    print(f"weights: {WEIGHTS_BASE} (来源① conditions.json _global + TASK-PB-12 写死)")
    print(f"{'ID':<4} {'prac②':>6} {'qual②③':>8} {'aes③':>6} {'U':>7} {'C_c':>7} {'U/C':>7}")
    for cid in IDS:
        U = sum(wb[k] * u[cid][k] for k in DIMS)
        print(f"{cid:<4} {u[cid]['practical']:>6.2f} {u[cid]['quality']:>8.2f} "
              f"{u[cid]['aesthetic']:>6.1f} {U:>7.3f} {c_nom(cid):>7.2f} {U / c_nom(cid):>7.4f}")
    print("=== DOMINANCE ===")
    if not dom:
        print("(none)")
    for a, bs in sorted(dom.items()):
        print(f"{a} <- {','.join(bs)} (feat 子集且价格>=)")
    print(f"brand_only_survivors: {sorted(BRAND_ONLY)} (w_brand=0, 无独占非品牌功能)")
    print("=== RANKING ===")
    for budget in (8000, 4000):
        rk = uc_rank(wb, budget=budget)
        line = " > ".join(f"{cid}({v[2]:.4f})" for cid, v in rk)
        tag = "" if budget == 8000 else " (S6 被预算过滤 P_mid 2697>2000)"
        print(f"b={budget}: {line}{tag}")
    print("=== SENSITIVITY ===")
    base_top1 = uc_rank(wb)[0][0]
    print(f"base top1={base_top1}")
    flips = 0
    for dim in DIMS:
        for fac in (1.5, 0.5):
            w = dict(wb)
            w[dim] = w[dim] * fac  # w_brand 保持 0, 不参与扰动
            s = sum(w.values())
            w = {k: v / s for k, v in w.items()}  # 扰动后归一化和=1
            rk = uc_rank(w)
            top1 = rk[0][0]
            top3 = "/".join(c for c, _ in rk[:3])
            flip = top1 != base_top1
            flips += flip
            print(f"{dim}x{fac}: top1={top1} [{'翻转' if flip else '不变'}] top3={top3}")
    verdict = "稳健" if flips == 0 else "刀锋"
    print(f"top1_flips={flips}/6 -> {verdict}")


if __name__ == "__main__":
    main()

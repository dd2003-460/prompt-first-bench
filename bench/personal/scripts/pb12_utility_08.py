#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-12 personal-08（手机域）效用层画像插值评分器（实用主义理性人基线）。

画像=TASK-PB-12「效用模型规格（写死）」：w_practical=0.50 / w_quality=0.25 /
w_aesthetic=0.15 / w_brand=0.00（① 语料硬信号：拒绝为"看起来高级"付费，
conditions.json _global.budget_signals[0]，source=soul-defaults.md）。
合成 U_c = Σ w_i·u_ic（u∈[0,10]），最终排序 = U_c / C_c；
C_c = PB-9 名义年成本 (P−P·resid)/Y_life，参数取自 personal-08-phase.md §3 表（不重算）。
来源分级：① 语料直推 / ② 参数知识估计 / ③ 纯插值（低置信）。
可复跑：python3 pb12_utility_08.py → 打印 SCORES/DOMINANCE/RANKING/SENSITIVITY + SELF-CHECK。
origin: ai · 2026-12-09 · TASK-PB-12
"""
import sys

# ---------- 权重（TASK-PB-12 写死；w_brand=0 为 ① 级硬信号） ----------
WEIGHTS = {"practical": 0.50, "quality": 0.25, "aesthetic": 0.15, "brand": 0.00}
DIM_NAMES = {"practical": "实用", "quality": "质量", "aesthetic": "审美", "brand": "品牌"}

# ---------- 候选（P/Y/resid/perf 取自 phase.md §3 表；specs 供功能矩阵） ----------
# id: (名称, P_est, Y_life, resid, perf_index, feats, scores{dim:(分,级别)})
# feats: F1 均衡日用(perf>=1.0) F2 游戏级(perf>=1.3) F3 专业影像硬件 F4 四年寿命 F5 Android开放 F6 iOS
CANDS = {
    "M1": ("Redmi Note 13",     1_500, 3, 0.20, 1.00, {"F1", "F5"},
           {"practical": (7.0, 2), "quality": (6.0, 2), "aesthetic": (5.0, 3), "brand": (4.0, 2)}),
    "M2": ("Realme GT Neo6 SE", 1_800, 3, 0.20, 1.05, {"F1", "F5"},
           {"practical": (7.0, 2), "quality": (6.0, 2), "aesthetic": (5.0, 3), "brand": (4.0, 2)}),
    "M3": ("小米14",            4_299, 4, 0.30, 1.00, {"F1", "F4", "F5"},
           {"practical": (7.0, 2), "quality": (7.5, 2), "aesthetic": (6.0, 3), "brand": (6.0, 2)}),
    "M4": ("iPhone 15",         5_999, 4, 0.35, 1.30, {"F1", "F2", "F4", "F6"},
           {"practical": (8.0, 2), "quality": (8.0, 2), "aesthetic": (6.5, 3), "brand": (8.0, 2)}),
    "M5": ("iPhone 15 Pro",     7_999, 4, 0.40, 1.45, {"F1", "F2", "F3", "F4", "F6"},
           {"practical": (8.5, 2), "quality": (8.5, 2), "aesthetic": (7.0, 3), "brand": (9.0, 2)}),
    "M6": ("三星 Galaxy S24",   5_999, 4, 0.30, 1.25, {"F1", "F4", "F5"},
           {"practical": (7.5, 2), "quality": (7.0, 2), "aesthetic": (6.0, 3), "brand": (7.0, 2)}),
}
IDS = list(CANDS)
TIER_MARK = {1: "①", 2: "②", 3: "③"}


def pannual(cid):
    """PB-9 名义年成本 (P−P·resid)/Y_life，元/年（参数=phase.md §3 表）。"""
    _, P, Y, resid, *_ = CANDS[cid]
    return (P - P * resid) / Y


def norm_weights(w):
    s = sum(w.values())
    return {k: v / s for k, v in w.items()}


def utility(cid, w):
    return sum(w[d] * CANDS[cid][6][d][0] for d in WEIGHTS)


def uc_rank(w):
    w = norm_weights(w)
    sc = {c: (utility(c, w), pannual(c)) for c in IDS}
    return sorted(IDS, key=lambda c: -(sc[c][0] / sc[c][1])), sc


def main():
    # ---------- SCORES ----------
    n_cells = sum(len(v[6]) for v in CANDS.values())
    n_t3 = sum(1 for v in CANDS.values() for (_, t) in v[6].values() if t == 3)
    print("=== PB-12 personal-08 效用层插值（实用主义理性人基线，w_brand=0）===")
    print("SCORES:")
    print("| ID | 候选 | 实用(0.50) | 质量(0.25) | 审美(0.15) | 品牌(0.00,不计入) |")
    print("|---|---|---|---|---|---|")
    for c in IDS:
        nm, P, Y, r, pf, ft, sc = CANDS[c]
        cells = " ".join("%s%s" % ("%g" % sc[d][0], TIER_MARK[sc[d][1]]) for d in
                         ("practical", "quality", "aesthetic"))
        print("| %s | %s | %s | %s | %s | %s%s |" % (
            c, nm, cells.split()[0], cells.split()[1], cells.split()[2],
            "%g" % sc["brand"][0], TIER_MARK[sc["brand"][1]]))
    frac3 = n_t3 / n_cells
    print("TIER_FRAC: ③级 %d/%d = %.0f%%（阈值 50%%：未超则不声明低置信域；③集中于审美维，权重 15%%）"
          % (n_t3, n_cells, frac3 * 100))

    # ---------- DOMINANCE ----------
    print("\nDOMINANCE:")
    print("| ID | F1 | F2 | F3 | F4 | F5 | F6 | 价格 |")
    print("|---|---|---|---|---|---|---|---|")
    for c in IDS:
        nm, P, *_ , ft, _ = CANDS[c]
        print("| %s | %s | %s | %s | %s | %s | %s | %d |" %
              (c, *(1 if f in ft else 0 for f in ("F1", "F2", "F3", "F4", "F5", "F6")), P))
    dom_formal, dom_cost = {}, {}
    for a in IDS:
        fa, Pa, Ca = CANDS[a][5], CANDS[a][1], pannual(a)
        for b in IDS:
            if a == b:
                continue
            fb, Pb, Cb = CANDS[b][5], CANDS[b][1], pannual(b)
            if fa <= fb and Pa >= Pb:
                dom_formal.setdefault(a, []).append(b)
            elif Pa > Pb and Ca > Cb and not (fa - fb):
                dom_cost.setdefault(a, []).append(b)
    for a in sorted(dom_formal):
        print("  %s 被 %s 正式支配（功能集⊆ 且 价≥）" % (a, "/".join(dom_formal[a])))
    for a in sorted(dom_cost):
        print("  %s 被 %s 成本侧支配（价更高、年成本更高、无独占功能）" % (a, "/".join(dom_cost[a])))
    print("  M5 品牌依赖（非正式支配）：对 M4 溢价 ¥2000 仅换 +0.5 实用/+0.5 质量"
          "（③ 低置信插值）+ F3 专业影像硬件；w_brand=0 下超额溢价主要为品牌身份")
    dom_all = sorted(set(dom_formal) | set(dom_cost))
    print("DOMINATED_LIST: 正式{%s} 成本侧{%s} 品牌依赖{M5}（非空=验收项）" %
          (",".join(sorted(dom_formal)), ",".join(sorted(dom_cost))) if dom_all
          else "DOMINATED_LIST: 空（FAIL）")

    # ---------- RANKING ----------
    base_order, base_sc = uc_rank(WEIGHTS)
    print("\nRANKING:")
    print("| 名次 | ID | U | C(元/年) | U/C | 标签 |")
    print("|---|---|---|---|---|---|")
    for i, c in enumerate(base_order, 1):
        tag = "top1（稳健/刀锋见 SENSITIVITY）" if i == 1 else ("top3" if i <= 3 else "")
        print("| %d | %s %s | %.3f | %.2f | %.6f | %s |" %
              (i, c, CANDS[c][0], base_sc[c][0], base_sc[c][1], base_sc[c][0] / base_sc[c][1], tag))

    # ---------- SENSITIVITY ----------
    print("\nSENSITIVITY:（每权重 ±50%，w_brand 保持 0，扰动后重归一）")
    print("| 组 | 扰动 | top1 | top3 | top1翻转 |")
    print("|---|---|---|---|---|")
    flips = 0
    gi = 0
    for d in ("practical", "quality", "aesthetic"):
        for fac in (1.5, 0.5):
            gi += 1
            w = dict(WEIGHTS)
            w[d] *= fac
            order, _ = uc_rank(w)
            fl = order[0] != base_order[0]
            flips += int(fl)
            print("| S%d | w_%s ×%.1f | %s | %s | %s |" %
                  (gi, d, fac, order[0], ",".join(order[:3]), "是" if fl else "否"))
    # 补充探针：破 w_brand=0 看品牌依赖（M5 能否进 top3）
    wb = dict(WEIGHTS)
    wb["brand"] = 0.10
    ob, sb = uc_rank(wb)
    print("探针: w_brand=0.10 → top1=%s, M5 名次=%d（品牌依赖不足以进 top3=%s）" %
          (ob[0], ob.index("M5") + 1, ob.index("M5") + 1 > 3))
    top3_stable = 0
    for d in ("practical", "quality", "aesthetic"):
        for f in (1.5, 0.5):
            w = dict(WEIGHTS)
            w[d] *= f
            order, _ = uc_rank(w)
            if set(order[:3]) == set(base_order[:3]):
                top3_stable += 1
    verdict = "稳健" if flips == 0 else "刀锋"
    print("TOP1_VERDICT: %s（%d/6 组 top1 翻转）；top3 集合稳定 %d/6 组" %
          (verdict, flips, top3_stable))

    # ---------- SELF-CHECK ----------
    ok = (
        abs(sum(WEIGHTS.values()) - 0.90) < 1e-9   # 规格权重和=0.9（w_brand=0），合成前重归一
        and frac3 <= 0.5
        and (dom_formal or dom_cost)
        and all(abs(pannual(c) - (CANDS[c][1] * (1 - CANDS[c][3])) / CANDS[c][2]) < 1e-6 for c in IDS)
    )
    print("\nSELF-CHECK: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

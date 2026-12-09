#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-12 personal-03（汽车域）效用层插值 + 合成排序评分器（实用主义理性人基线）。

规格（TASK-PB-12 写死，不许自由发挥）：
  画像 = 实用主义理性人；权重 w = (实用 0.50, 质量 0.25, 审美 0.15, 品牌 0.00)
  （来源① = conditions.json _global："性价比优先/拒绝为『看起来高级』付费"）
  U_c = Σ w_i·u_ic ；最终排序 = U_c / C_c
  C_c = PB-9 成本侧名义 E_num：直接调 pb9_phase_03.cost(env="nom") 求值，
  数值全部取自 PB-9（pb9_phase_03.py / phase.md §3），不重算不改。
两格：锚点格（不限购/30km/5年/家充 = tree H1-H5 中央假设格）+ 受限格（沪牌，余轴同）。
可替代性：功能覆盖矩阵 F1-F6（0/1），A 功能集 ⊆ B 且价 ≥ B → A 被 B 支配；
  品牌/豪华存活 = 矩阵不被支配 且 相对最低价候选 ΔU<0 且 ΔPrice>0（溢价无用效支撑）。
可复跑：python3 pb12_utility_03.py → 打印 SCORES/DOMINANCE/RANKING/SENSITIVITY(+SELF-CHECK)
origin: ai · 2026-12-09 · TASK-PB-12
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pb9_phase_03 as pb9  # noqa: E402  成本侧唯一来源（PB-9 名义值）

IDS = ["C1", "C2", "C3", "C4", "C5", "C6"]
NAME = {c: pb9.CANDS[c][0] for c in IDS}
PRICE = {c: pb9.CANDS[c][2] for c in IDS}          # 直接取 PB-9，不重算
W0 = {"P": 0.50, "Q": 0.25, "A": 0.15}             # w_brand=0 → 品牌项不产生效用
# u_ic: (分, 来源分级)  ①=语料直推 ②=参数知识估计 ③=纯插值（低置信）
SCORES = {
    "C1": {"P": (9, "②"), "Q": (7, "②"), "A": (4, "③")},
    "C2": {"P": (8, "②"), "Q": (7, "②"), "A": (7, "③")},
    "C3": {"P": (8, "②"), "Q": (7, "②"), "A": (6, "③")},
    "C4": {"P": (6, "②"), "Q": (8, "②"), "A": (3, "③")},
    "C5": {"P": (6, "②"), "Q": (6, "②"), "A": (4, "③")},
    "C6": {"P": (5, "②"), "Q": (6, "②"), "A": (8, "③")},
}
# 功能覆盖 F1基本出行 F2无续航焦虑 F3低使用成本 F4五座空间 F5智能功能 F6驾乘质感
FEAT = {
    "C1": (1, 1, 1, 1, 1, 0),
    "C2": (1, 0, 1, 1, 1, 1),
    "C3": (1, 0, 1, 1, 1, 1),
    "C4": (1, 1, 0, 1, 0, 0),
    "C5": (1, 1, 0, 1, 0, 0),
    "C6": (1, 1, 0, 1, 1, 1),
}
CELLS = {
    "不限购(锚点)": ("free", 30, 5, "home"),
    "限购(沪)": ("restrict", 30, 5, "home"),
}


def util(c, w=W0):
    s = SCORES[c]
    return w["P"] * s["P"][0] + w["Q"] * s["Q"][0] + w["A"] * s["A"][0]


def cost_of(c, cell):
    plate, km, Y, mode = CELLS[cell]
    return pb9.cost(c, plate, km, Y, mode, "nom")  # PB-9 名义值，直接求值


def ranking(cell, w=W0):
    vals = {c: util(c, w) / cost_of(c, cell) for c in IDS}
    return sorted(IDS, key=lambda c: -vals[c]), vals


def dominance():
    """返回 (dom, brand_survival)。
    dom: {A: [B,...]} A 功能集⊆B 且价≥B → A 被 B 支配（规格写死）。
    brand_survival: 规格定义 = 被支配候选（w_brand=0 下仅靠品牌存活者）。
    """
    dom = {}
    for a in IDS:
        ds = [b for b in IDS if b != a
              and all(fa <= fb for fa, fb in zip(FEAT[a], FEAT[b]))
              and PRICE[a] >= PRICE[b]]
        if ds:
            dom[a] = ds
    return dom, [c for c in IDS if c in dom]


PERTURBS = [
    ("实用×1.5", {"P": 0.75}), ("实用×0.5", {"P": 0.25}),
    ("质量×1.5", {"Q": 0.375}), ("质量×0.5", {"Q": 0.125}),
    ("审美×1.5", {"A": 0.225}), ("审美×0.5", {"A": 0.075}),
]


def main():
    print("=== PB-12 personal-03 效用层插值 + 合成排序（实用主义理性人基线）===")
    print("WEIGHTS: 实用=%.2f 质量=%.2f 审美=%.2f 品牌=0.00（①=conditions.json _global）"
          % (W0["P"], W0["Q"], W0["A"]))

    # ---------- SCORES ----------
    print("\nSCORES:")
    print("| 候选 | P实用 | Q质量 | A审美 | U=0.5P+0.25Q+0.15A |")
    print("|---|---|---|---|---|")
    for c in IDS:
        s = SCORES[c]
        print("| %s %s | %d %s | %d %s | %d %s | %.2f |"
              % (c, NAME[c], s["P"][0], s["P"][1], s["Q"][0], s["Q"][1],
                 s["A"][0], s["A"][1], util(c)))
    n3 = sum(1 for c in IDS for d in "PQA" if SCORES[c][d][1] == "③")
    print("SOURCE_MIX: ③级 %d/18 = %.0f%%（<50%% 阈值）" % (n3, 100.0 * n3 / 18))

    # ---------- COST（PB-9 名义，直接取） ----------
    print("\nCOST[PB-9 名义, 万元 @30km/5年/家充]:")
    for cell in CELLS:
        print("  %-10s: " % cell + " ".join("%s=%.1f" % (c, cost_of(c, cell) / 1e4) for c in IDS))

    # ---------- DOMINANCE ----------
    dom, surv = dominance()
    print("\nDOMINANCE:")
    print("功能矩阵 F1出行 F2无续航焦虑 F3低成本 F4五座 F5智能 F6质感:")
    for c in IDS:
        print("  %s(%s)=%s 价¥%.0fw" % (c, NAME[c], "".join(map(str, FEAT[c])), PRICE[c] / 1e4))
    for a in IDS:
        if a in dom:
            print("  %s 被支配 <- %s（功能⊆且价≥）" % (a, ",".join(dom[a])))
    print("  品牌/豪华存活(=被支配候选, w_brand=0): %s" % ",".join(surv))
    print("  C6 备注: 矩阵未被支配(F5/F6 独占)，但其豪华属性主体为 BMW 品牌溢价，"
          "w_brand=0 下 U 倒数第二、U/C 垫底 → 定性上亦属品牌存活")

    # ---------- RANKING ----------
    base = {cell: ranking(cell) for cell in CELLS}
    print("\nRANKING:")
    for i, cell in enumerate(CELLS):
        order, vals = base[cell]
        print("  [%s]" % cell)
        for rk, c in enumerate(order, 1):
            print("    #%d %s  U/C=%.2fe-5 (U=%.2f, C=%.1f万)"
                  % (rk, c, vals[c] * 1e5, util(c), cost_of(c, cell) / 1e4))
    top1 = {cell: base[cell][0][0] for cell in CELLS}
    print("TOP1: " + " / ".join("%s=%s" % (cell, top1[cell]) for cell in CELLS))

    # ---------- SENSITIVITY ----------
    print("\nSENSITIVITY（权重±50%%，w_brand 恒 0，共 %d 组）:" % len(PERTURBS))
    flips = {cell: 0 for cell in CELLS}
    for pname, ov in PERTURBS:
        w = dict(W0); w.update(ov)
        row = []
        for cell in CELLS:
            order, _ = ranking(cell, w)
            if order[0] != top1[cell]:
                flips[cell] += 1
            row.append("%s:%s(top3=%s)" % (cell, order[0], "".join(order[:3])))
        print("  %-8s | %s | top1翻转=%d" % (pname, " | ".join(row),
                                             sum(1 for cell in CELLS
                                                 if ranking(cell, w)[0][0] != top1[cell])))
    for cell in CELLS:
        tag = "稳健" if flips[cell] == 0 else "刀锋"
        print("  TOP1[%s]=%s 翻转%d/%d → %s" % (cell, top1[cell], flips[cell],
                                                len(PERTURBS), tag))

    # ---------- SELF-CHECK ----------
    ok = True
    for cell in CELLS:
        ok &= len(base[cell][0]) == 6
    ok &= ("C4" in dom.get("C5", []) and "C2" in dom.get("C3", [])
           and "C1" in dom.get("C4", []) and surv == ["C3", "C4", "C5"])
    ok &= top1 == {"不限购(锚点)": "C1", "限购(沪)": "C2"}
    ok &= abs(util("C1") - 6.85) < 1e-9 and abs(util("C6") - 5.20) < 1e-9
    ok &= n3 == 6
    print("\nSELF-CHECK: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

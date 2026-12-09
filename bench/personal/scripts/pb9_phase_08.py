#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-9 personal-08（手机域）成本侧相图评分器。

方法：4 轴离散网格（5 预算 × 3 用途分布 × 3 换机周期 × 2 生态偏好 = 90 格）× 6 候选，
成本侧目标 = tree N-0 分母 P_annual = (P − Res) / Y_life（每年净成本），
每格在预算可行的候选中 argmin(P_annual)；乐观/悲观 = 残值率 note 区间 [10%,40%] 两端点；
两 argmin 不同 = 不确定带。A2 用途分布与生态偏好不进入成本公式（效用/约束因子），
仅作为相图坐标展开参数空间（A1 无现役锁定假设 → 切换成本≈0，无成本项）。
数值纪律：残值率 [10%,40%]×P、耐用年限 [2,4] 年、旗舰 ¥4000-7000 / 中端 ¥1500-3000
均为 tree note 区间；候选价格为参数知识估计（EST 逐条声明）。
可复跑：python3 pb9_phase_08.py → 打印 CELLS/BANDS/WINS/SENSITIVITY + 区域表。
origin: ai · 2026-12-09 · TASK-PB-9
"""
import sys
from collections import Counter

# ---------- 值层：tree note 区间 ----------
RESID_LO, RESID_HI = 0.10, 0.40   # N-1.3 B2 残值率 [10%,40%]×P
YIFE_BBOX = (2, 4)                 # N-1.2 B1 耐用年限 [2,4] 年（黑盒区间，候选值在其内估计）

# ---------- 候选（价格=note 价格带内取值；耐用年限=厂商更新支持周期估计；规格=公开量级估计；均**估计**） ----------
# id: (名称, 价位档, P_est, Y_life_est, 残值率点估, 相机规格[50MP主摄,OIS], 性能指数)
CANDS = {
    "M1": ("Redmi Note 13",          "中端", 1_500, 3, 0.20, (50, True), 1.00),
    "M2": ("Realme GT Neo6 SE",      "中端", 1_800, 3, 0.20, (50, True), 1.05),
    "M3": ("小米14",                 "旗舰", 4_299, 4, 0.30, (50, True), 1.00),
    "M4": ("iPhone 15",              "旗舰", 5_999, 4, 0.35, (48, True), 1.30),
    "M5": ("iPhone 15 Pro",          "旗舰", 7_999, 4, 0.40, (48, True), 1.45),
    "M6": ("三星 Galaxy S24",        "旗舰", 5_999, 4, 0.30, (50, True), 1.25),
}
IDS = list(CANDS)

# ---------- A2 用途 → 机械规格地板（"够用性"的最小客观化：低于地板=该用途下不可行，剔除出成本比较） ----------
# 只保留有客观规格的轴：游戏主导 = 旗舰级 SoC（性能指数 ≥1.3）；均衡/拍照主导不设硬地板
# （拍照"够用性"无闭式——48MP 计算摄影 vs 50MP 传统传感器不可机械排序，归效用黑盒 N-2.3）
PERF_GAME, PERF_BAL = 1.3, 1.0


def meets_floor(cid, use_idx):
    perf = CANDS[cid][6]
    perf_need = PERF_GAME if use_idx == 2 else PERF_BAL
    return perf >= perf_need

BUDGETS = [1_500, 2_000, 3_000, 5_000, 7_000]   # A4 预算（H 假设 ¥2000-4000 居中，翻转 <1500）
USES = [("均衡", "40/30/20/10"), ("拍照主导", "70/15/10/5"), ("游戏主导", "15/20/10/55")]  # A2（中性先验/翻转条件）
CYCLES = [2, 3, 4]                              # A5 换机周期（H 假设 3 年，翻转 2 年）
ECOS = ["Android", "iOS"]                       # A3 生态偏好（H 假设无强偏好）


def pannual(cid, Y, resid, pmult=1.0):
    """P_annual = (P − Res)/Y_life，元/年。"""
    _, _, P, _, _ = CANDS[cid]
    P *= pmult
    return (P - P * resid) / Y


def cell(b_idx, u_idx, c_idx, e_idx, env="nom", pmult=1.0):
    """返回 (argmin候选, 候选P_annual字典, 可行集)；env: nom=点估, opt=残值乐观端, pes=残值悲观端。"""
    bud = BUDGETS[b_idx]
    Y = CYCLES[c_idx]
    vals, feas = {}, []
    for cid in IDS:
        P = CANDS[cid][2] * (pmult.get(cid, 1.0) if isinstance(pmult, dict) else pmult)
        if P > bud or not meets_floor(cid, u_idx):
            continue
        feas.append(cid)
        r = RESID_HI if env == "opt" else (RESID_LO if env == "pes" else CANDS[cid][4])
        vals[cid] = (P - P * r) / Y
    if not feas:
        return None, vals, feas
    best = min(vals, key=lambda c: vals[c])
    return best, vals, feas


ALL_IDX = [(b, u, c, e) for b in range(len(BUDGETS)) for u in range(len(USES))
           for c in range(len(CYCLES)) for e in range(len(ECOS))]


def main():
    nom = {k: cell(*k) for k in ALL_IDX}
    opt = {k: cell(*k, env="opt") for k in ALL_IDX}
    pes = {k: cell(*k, env="pes") for k in ALL_IDX}
    n = len(ALL_IDX)
    assert n == 90, n

    bands = [k for k in ALL_IDX if nom[k][0] is not None and opt[k][0] != pes[k][0]]
    win_n = Counter(v[0] for v in nom.values() if v[0])
    infeasible = [k for k in ALL_IDX if nom[k][0] is None]

    print("=== PB-9 personal-08 成本侧相图（argmin P_annual=(P-Res)/Y_life, tree N-0 分母）===")
    print("CELLS: %d = 5预算 × 3用途 × 3周期 × 2生态" % n)
    print("FEASIBILITY: %d/%d 格有可行候选；%d 格全不可行（游戏主导×预算≤5000：性能地板剔除全部候选）"
          % (n - len(infeasible), n, len(infeasible)))
    print("BANDS: %d/%d = %.1f%%（残值率 [10%%,40%%] 包络下 argmin 不同）"
          % (len(bands), n - len(infeasible), 100.0 * len(bands) / (n - len(infeasible))))
    print("WINS[nom]: " + " ".join("%s=%d" % (c, win_n.get(c, 0)) for c in IDS))

    # 敏感性：成本主导变量扰动 → 名义 argmin 翻转格数（仅在名义可行的格上计）
    print("SENSITIVITY:")
    specs = [
        ("耐用年限 −30%", None),
        ("残值率 ×1.5(截断40%)", None),
        ("M3(小米14)价 ×1.3", dict(pmult={"M3": 1.3})),
        ("M4(iPhone15)价 ×0.7", dict(pmult={"M4": 0.7})),
    ]
    for name, kw in specs:
        if kw is None and "耐用" in name:
            saved = {c: list(CANDS[c]) for c in IDS}
            for c in IDS:
                lst = list(saved[c])
                lst[3] = max(YIFE_BBOX[0], int(round(lst[3] * 0.7)))
                CANDS[c] = tuple(lst)
            g2 = {k: cell(*k) for k in ALL_IDX}
            for c in IDS:
                CANDS[c] = tuple(saved[c])
        elif kw is None:
            saved = {c: list(CANDS[c]) for c in IDS}
            for c in IDS:
                lst = list(saved[c])
                lst[4] = min(RESID_HI, lst[4] * 1.5)
                CANDS[c] = tuple(lst)
            g2 = {k: cell(*k) for k in ALL_IDX}
            for c in IDS:
                CANDS[c] = tuple(saved[c])
        else:
            g2 = {k: cell(*k, **kw) for k in ALL_IDX}
        flips = sum(1 for k in ALL_IDX if nom[k][0] and g2[k][0] != nom[k][0])
        print("  %-22s 翻转 %d/%d" % (name, flips, n))

    # 区域表（预算×周期为主结构；用途/生态不改变成本 argmin，按代表行列出并声明）
    print("\nREGION_TABLE:")
    print("| 预算 | 用途 | 周期 | 生态 | 乐观 | 悲观 | 名义 | 次优(名义) | 领先(名义) | 带 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for k in ALL_IDX:
        b, u, c, e = k
        wo, _, _ = opt[k]
        wp, _, _ = pes[k]
        wn, vals, feas = nom[k]
        if wn is None:
            print("| %d | %s | %d | %s | - | - | 不可行 | - | - | |"
                  % (BUDGETS[b], USES[u][1], CYCLES[c], ECOS[e]))
            continue
        ranked = sorted(vals.items(), key=lambda kv: kv[1])
        if len(ranked) >= 2 and ranked[1][1]:
            runner = ranked[1][0]
            margin = 1.0 - ranked[0][1] / ranked[1][1]
        else:
            runner, margin = "-", 0.0
        print("| %d | %s | %d | %s | %s | %s | %s | %s | %.0f%% | %s |"
              % (BUDGETS[b], USES[u][1], CYCLES[c], ECOS[e], wo, wp, wn, runner,
                 margin * 100, "✱" if k in bands else ""))

    # 不确定带清单
    print("\nBAND_LIST:")
    print("| 模式 | 格数 | 乐观→ | 悲观→ |")
    print("|---|---|---|---|")
    bg = {}
    for k in bands:
        bg.setdefault((opt[k][0], pes[k][0]), []).append(k)
    tot = 0
    for (wo, wp), ks in sorted(bg.items()):
        desc = ",".join("%d×%s×y%d×%s" % (BUDGETS[k[0]], USES[k[1]][0], CYCLES[k[2]], ECOS[k[3]]) for k in ks)
        tot += len(ks)
        print("| %s | %d | %s | %s |" % (desc, len(ks), wo, wp))
    print("BAND_TOTAL_CHECK: %d == %d %s" % (tot, len(bands), "OK" if tot == len(bands) else "MISMATCH"))

    ok = (n == 90 and tot == len(bands) and all(v[0] is not None or not v[2] for v in nom.values()))
    print("SELF-CHECK: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

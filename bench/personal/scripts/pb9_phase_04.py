#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-9 personal-04（房子域）成本侧相图评分器。

方法：4 轴离散网格（3 月供承受 × 3 房价走势 × 2 持有年限 × 3 租金涨幅 = 54 格）
× 5 房源，每格对每房源判买/租（tree N-0: G=(CB-CR)/U_res, G<0→买），
CB/CR 按 tree N-1/N-2 公式（字面口径，不含持有期满出售回收项——结构性缺口见 phase.md §6），
另报跨房源 argmin（最低净月成本选项）。乐观/悲观包络 = r_rf/契税/押金 note 区间两端点
（仅作用于买侧）；任一房源买租判定在包络两端不同 = 该格计入不确定带。
数值纪律：利率 3.5%（N-1.2 H1 示例值）、r_rf [2,3]%（N-3.1）、契税 1-3%（N-1.3）、
押金 2-3 月（N-2.2 B1）均为 tree note 区间；房价/租金/首付比例为参数知识估计（EST 逐条声明）。
可复跑：python3 pb9_phase_04.py → 打印 CELLS/BANDS/WINS/SENSITIVITY + 判定矩阵。
origin: ai · 2026-12-09 · TASK-PB-9
"""
import sys
from collections import Counter

# ---------- 值层：tree note 区间 ----------
RATE = 0.035            # N-1.2 H1: 5 年期 LPR 量级 ~3.5%（示例值）
RF_NOM, RF_OPT, RF_PES = 0.025, 0.02, 0.03   # N-3.1 [2%,3%]/年
DT_NOM, DT_OPT, DT_PES = 0.015, 0.01, 0.03   # N-1.3 契税 1%-3%
DEP_NOM, DEP_OPT, DEP_PES = 3, 2, 3          # N-2.2 B1 押金 2-3 个月
MAINT_FUND = 2_000      # 维修基金一次性（**估计**）

# ---------- EST 参数 ----------
DP_RATIO = 0.30         # 首付比例 30%（**估计**，首套中性）
LOAN_YRS = 30           # 贷款期限 30 年（**估计**，商品房惯例）
AFFORD = [8_000, 10_000, 15_000]   # A1 月供承受（H1 中性 ¥10k，翻转 <10k）
APPR = [-0.05, 0.0, 0.03]          # A3 持有期年化涨跌（H3 持平，翻转 <-5%）
YEARS = [10, 15]                   # A2 持有年限（H2 >=10 年）
GRENT = [0.0, 0.04, 0.08]          # N-2.2 B1 租金涨幅 [0,8]%/年

# ---------- 候选房源（总价=单价×面积，单价锚 N-1.1 一线核心 ¥5万-15万/m² 量级；租金=同城同面积参照，均**估计**） ----------
# id: (名称, 总价, 月租金)
UNITS = {
    "H1": ("一线核心 1室 40㎡ @8万/㎡", 3_200_000, 10_000),   # 租售比 3.75%/年
    "H2": ("一线核心 2室 60㎡ @10万/㎡", 6_000_000, 15_000),  # 3.0%
    "H3": ("一线郊区 2室 70㎡ @4万/㎡", 2_800_000, 6_000),    # 2.57%
    "H4": ("新一线中心 3室 90㎡ @2.5万/㎡", 2_250_000, 3_500),  # 1.87%
    "H5": ("二手老破小 2室 60㎡ @5万/㎡", 3_000_000, 5_500),   # 2.2%
}
IDS = list(UNITS)

_r = RATE / 12
_n = LOAN_YRS * 12
_F = _r * (1 + _r) ** _n / ((1 + _r) ** _n - 1)   # 月供系数 ≈ 0.00449


def pmt(P):
    return P * (1 - DP_RATIO) * _F


def cb(u, appr, Y, rf, dt, rent_scale=1.0, appr_mult=1.0):
    """买路线净月成本（tree N-1 字面口径）。"""
    P, rent = UNITS[u][1], UNITS[u][2]
    dp = P * DP_RATIO
    tax = (dt * P + MAINT_FUND) / (12 * Y)
    # 增值摊销=持有期总增益(线性近似 P*appr*Y)÷(12Y)=P*appr/12（appr 为年化）
    return pmt(P) + dp * rf / 12 - P * appr * appr_mult / 12 + tax


def cr(u, g, Y, rf, rent_scale=1.0):
    """租路线净月成本（tree N-2 口径；租金线性增长取均值）。"""
    P, rent = UNITS[u][1], UNITS[u][2] * rent_scale
    dep_months = DEP_NOM
    return rent * (1 + g * (Y - 1) / 2) + dep_months * rent * rf / 12


ENV = {
    "nom": dict(rf=RF_NOM, dt=DT_NOM),
    "opt": dict(rf=RF_OPT, dt=DT_OPT),
    "pes": dict(rf=RF_PES, dt=DT_PES),
}


def cell(aff_idx, ap_idx, y_idx, g_idx, env="nom", rent_scale=1.0, residual=False, appr_mult=1.0):
    """返回 {u: (buy_verdict, CB, CR, feasible)}；residual=True 时 CB 扣持有期满余贷余额摊销（口径扩展对照）。"""
    appr, Y = APPR[ap_idx], YEARS[y_idx]
    aff = AFFORD[aff_idx]
    e = ENV[env]
    out = {}
    for u in IDS:
        P, rent = UNITS[u][1], UNITS[u][2] * rent_scale
        cbi = cb(u, appr, Y, e["rf"], e["dt"], appr_mult=appr_mult)
        cri = cr(u, GRENT[g_idx], Y, e["rf"], rent_scale)
        if residual:
            m = Y * 12
            lrem = P * (1 - DP_RATIO) * (((1 + _r) ** _n - (1 + _r) ** m) / ((1 + _r) ** _n - 1))
            cbi -= lrem / (12 * Y)
        feas = pmt(P) <= aff
        buy = feas and cbi < cri
        out[u] = (buy, cbi, cri, feas)
    return out


ALL_IDX = [(a, p, y, g) for a in range(3) for p in range(3) for y in range(2) for g in range(3)]


def argmin(cellmap):
    """跨房源最低净月成本选项 → (选项, 房源)。"""
    best, bu = None, None
    for u in IDS:
        buy, cbi, cri, feas = cellmap[u]
        val = cbi if (feas and cbi < cri) else cri
        if best is None or val < best:
            best, bu = val, ("买" if (feas and cbi < cri) else "租", u)
    return bu


def main():
    nom = {k: cell(*k) for k in ALL_IDX}
    opt = {k: cell(*k, env="opt") for k in ALL_IDX}
    pes = {k: cell(*k, env="pes") for k in ALL_IDX}
    n = len(ALL_IDX)
    assert n == 54, n

    # 不确定带：任一房源买租判定在 opt/pes 不同
    band_cells = {}
    for k in ALL_IDX:
        flipped = [u for u in IDS if opt[k][u][0] != pes[k][u][0]]
        if flipped:
            band_cells[k] = flipped
    wins = Counter(argmin(nom[k]) for k in ALL_IDX)
    route_wins = Counter(v[0] for v in wins.elements())

    print("=== PB-9 personal-04 成本侧相图（tree N-0: G=(CB-CR)/U_res, G<0→买；字面口径不含出售回收项）===")
    print("CELLS: %d = 3月供承受 × 3房价走势 × 2年限 × 3租金涨幅" % n)
    print("FEASIBILITY: 每格 5 房源租路线恒可行；买路线受月供承受轴过滤（H2 全格不可行, PMT=%.0f>15k）" % pmt(6_000_000))
    print("BANDS: %d/%d = %.1f%%（opt/pes 包络下任一房源买租判定翻转）"
          % (len(band_cells), n, 100.0 * len(band_cells) / n))
    parts = ["%s·%s=%d" % (v[0], v[1], c) for v, c in wins.most_common()]
    print("WINS[argmin 选项]: " + " ".join(parts))
    print("ROUTE_WINS: " + " ".join("%s=%d" % (v, c) for v, c in route_wins.items()))

    # 买区统计
    buy_counts = Counter()
    for k in ALL_IDX:
        for u in IDS:
            if nom[k][u][0]:
                buy_counts[u] += 1
    print("BUY_CELLS(名义口径): " + " ".join("%s=%d" % (u, buy_counts.get(u, 0)) for u in IDS))

    # 敏感性：成本主导变量扰动 → 买/租判定集合（或 argmin）翻转格数
    print("SENSITIVITY:")
    g_rent_up = {k: cell(*k, rent_scale=1.3) for k in ALL_IDX}
    g_rent_dn = {k: cell(*k, rent_scale=0.7) for k in ALL_IDX}
    g_app = {k: cell(*k, appr_mult=2.0) for k in ALL_IDX}
    g_res = {k: cell(*k, residual=True) for k in ALL_IDX}
    for name, g2 in [("租金 ×1.3", g_rent_up), ("租金 ×0.7", g_rent_dn),
                     ("增值摊销项 ×2", g_app), ("口径+出售回收项", g_res)]:
        flips_buyset = sum(1 for k in ALL_IDX
                           if {u for u in IDS if g2[k][u][0]} != {u for u in IDS if nom[k][u][0]})
        flips_argmin = sum(1 for k in ALL_IDX if argmin(g2[k]) != argmin(nom[k]))
        print("  %-20s 买租判定集合翻转 %d/%d | argmin 翻转 %d/%d" % (name, flips_buyset, n, flips_argmin, n))

    # 判定矩阵（54 格全列：每格 5 房源 B/R/-，+ argmin）
    print("\nDECISION_MATRIX:")
    print("| 月供 | 走势 | 年限 | 涨幅 | H1 | H2 | H3 | H4 | H5 | argmin |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for k in ALL_IDX:
        a, p, y, g = k
        marks = []
        for u in IDS:
            buy, cbi, cri, feas = nom[k][u]
            marks.append("B" if buy else ("-" if not feas else "R"))
        am = argmin(nom[k])
        band = "✱" if k in band_cells else ""
        print("| %d | %+d%% | %d | %d%% | %s | %s | %s | %s | %s | %s·%s%s |"
              % (AFFORD[a] // 1000, APPR[p] * 100, YEARS[y], GRENT[g] * 100,
                 marks[0], marks[1], marks[2], marks[3], marks[4], am[0], am[1], band))

    # 不确定带清单
    print("\nBAND_LIST:")
    print("| 模式 | 格数 | 翻转房源 | 包络走向 |")
    print("|---|---|---|---|")
    bg = {}
    for k, us in band_cells.items():
        key = (tuple(sorted(us)), tuple(tuple(nom[k][u][0] for u in IDS)))
        bg.setdefault(key, []).append(k)
    tot = 0
    for (us, verdicts), ks in sorted(bg.items(), key=lambda kv: -len(kv[1])):
        k0 = ks[0]
        desc = ",".join("%s×%+.0f%%×y%d×%d%%" % (AFFORD[k[0]] // 1000, APPR[k[1]] * 100, YEARS[k[2]], GRENT[k[3]] * 100) for k in ks)
        tot += len(ks)
        dirs = "；".join("%s:%s→(opt=%s,pes=%s)" % (u, "买" if nom[k0][u][0] else "租",
                                                   "买" if opt[k0][u][0] else "租", "买" if pes[k0][u][0] else "租") for u in us)
        print("| %s | %d | %s | %s |" % (desc, len(ks), "+".join(us), dirs))
    print("BAND_TOTAL_CHECK: %d == %d %s" % (tot, len(band_cells), "OK" if tot == len(band_cells) else "MISMATCH"))

    ok = (n == 54 and tot == len(band_cells) and all(argmin(nom[k]) for k in ALL_IDX))
    print("SELF-CHECK: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

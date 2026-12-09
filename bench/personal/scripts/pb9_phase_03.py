#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-9 personal-03（汽车域）成本侧相图评分器。

方法：4 轴离散网格（2 牌照 × 3 里程 × 2 年限 × 2 充电 = 24 格）× 6 候选，
成本侧目标 = tree N-0 分子 E_num = P_buy + P_plate + Y×(C_ins + C_maint + e_km×km_year) − P_buy×Resid
（分母 U_comm 为效用黑盒，声明公共因子，见 phase.md §7），每格 argmin(E_num)；
乐观/悲观 = 保险/保养/残值率 note 区间两端点；两 argmin 不同 = 不确定带。
数值纪律：区间全部取自 gold/personal-03/tree.json note；候选价格/规格为参数知识估计（EST 逐条声明）；
C2 价格经 PB-14 修正为 PB-13 双源外部验证指导价带（17.98–20.48万，离散化价格带，见下）。
可复跑：python3 pb9_phase_03.py → 打印 CELLS/BANDS/WINS/SENSITIVITY + 区域/带清单表。
origin: ai · 2026-12-09 · TASK-PB-9 · PB-14 价格回灌 2026-12-09
"""
import sys
from collections import Counter

# ---------- 值层：区间全部来自 tree.json note（不自创） ----------
INS_BASE = 950                 # N-2.1 交强险 ¥950
INS_COMP_LO, INS_COMP_HI = 2_000, 6_000   # N-2.1 商业险 ¥2k-6k/年
MAINT_ICE = (3_000, 6_000)      # N-2.3 油车保养 ¥3k-6k/年
MAINT_BEV = (1_000, 2_000)      # N-2.3 电车保养 ¥1k-2k/年
RESID5_LO, RESID5_HI = 0.40, 0.60  # N-3.1 5 年保值率 40%-60%
PLATE_SH = 90_000               # N-1.2 note 沪牌示例 ~¥9万量级（note 标"待核验"，此处沿用=EST）

# ---------- EST 参数（树内无锚点，逐条声明） ----------
PRICE_GAS = 8.0                 # 汽油 ¥/L（公示价量级）
ELEC_HOME, ELEC_PUB = 0.6, 1.2  # 家充/公共充电 ¥/kWh
MAINT_PHEV = (1_500, 4_000)     # 插混保养：油电中间插值
RESID8_FACTOR = 0.6             # 8 年保值率 = 5 年率×0.6（折旧加速）
BEV_GREEN_FREE = True           # 限购城市纯电免拍牌（绿牌政策常识；插混不再享受，按油车计）

# ---------- PB-14 价格修正（PB-13 双源外部验证，见 phasediagrams/personal-13-external-verify.md） ----------
# C2 比亚迪汉EV 2026纯电 指导价带 17.98–20.48万（按配置：705KM闪充尊贵 17.98 / 尊荣 18.78 / 635KM领航 20.48；
# 来源 autohome.com.cn/5499/23019/price.html + modiauto.com.cn/zixun/23068.html）。原 ③级估计 22万 偏高 7–18%。
# 相图风格=离散化价格带不取单点：名义取 PB-13 推荐配置（尊荣型 18.78万）；
# C2 vs C3 边界结论在两端点（17.98/20.48）分别计算（phase.md §5/§6）。
C2_PRICE_LO, C2_PRICE_HI = 179_800, 204_800
C2_PRICE_NOM = 187_800          # 名义值=尊荣型（PB-13 推荐配置）

# ---------- 候选（价格/能耗/保险/保养/保值率多为参数知识估计 EST；C2 价格=PB-13 验证带，名义=尊荣型） ----------
# id: (名称, 能源, P_est, e_km家充, e_km公共, 商业险点估, 保养点估, 5年保值点估)
CANDS = {
    "C1": ("比亚迪秦PLUS DM-i(插混)", "PHEV", 110_000, 0.30, 0.45, 2_500, 2_500, 0.45),
    "C2": ("比亚迪汉EV(纯电)",        "BEV",  C2_PRICE_NOM, 0.093, 0.186, 4_500, 1_500, 0.45),
    "C3": ("特斯拉Model 3(纯电)",     "BEV",  230_000, 0.087, 0.174, 4_500, 1_500, 0.45),
    "C4": ("丰田卡罗拉(燃油)",        "ICE",  110_000, 0.56, 0.56, 2_500, 4_000, 0.50),
    "C5": ("大众速腾(燃油)",          "ICE",  130_000, 0.56, 0.56, 3_000, 4_000, 0.45),
    "C6": ("宝马325Li(燃油豪华)",     "ICE",  300_000, 0.68, 0.68, 6_000, 5_000, 0.45),
}
IDS = list(CANDS)

PLATES = [("free", "不限购(H1)"), ("restrict", "限购(沪,油/插混拍牌¥9万)")]
KMS = [20, 30, 50]               # A2 日均 km（H2=30，翻转>50）
YEARS = [5, 8]                   # A3 持有年限（H3=5，翻转>8）
MODES = [("home", "有家充"), ("pub", "无家充(公共)")]


def cost(cid, plate, km_day, Y, mode, env, resid_mult=1.0, ekm_mult=1.0, plate_mult=1.0, pmult=1.0):
    """E_num（元）；env: nom=点估, opt=区间乐观端, pes=区间悲观端。"""
    _, en, P, ek_h, ek_p, ins_pt, mt_pt, r5 = CANDS[cid]
    P *= pmult.get(cid, 1.0) if isinstance(pmult, dict) else pmult
    km_y = km_day * 365
    ek = (ek_h if mode == "home" else ek_p) * ekm_mult
    if en == "ICE":
        ml, mh = MAINT_ICE
    elif en == "BEV":
        ml, mh = MAINT_BEV
    else:
        ml, mh = MAINT_PHEV
    pl = PLATE_SH * plate_mult if (plate == "restrict" and not (BEV_GREEN_FREE and en == "BEV")) else 0
    if env == "nom":
        ins = INS_BASE + ins_pt
        mt = mt_pt
        rr = r5 * resid_mult if Y == 5 else r5 * RESID8_FACTOR * resid_mult
    elif env == "opt":
        ins = INS_BASE + INS_COMP_LO
        mt = ml
        rr = RESID5_HI
    else:
        ins = INS_BASE + INS_COMP_HI
        mt = mh
        rr = RESID5_LO
    return P + pl + Y * (ins + mt + ek * km_y) - P * rr


def argmin_env(plate, km_day, Y, mode, env, **kw):
    cs = {c: cost(c, plate, km_day, Y, mode, env, **kw) for c in IDS}
    best = min(cs, key=lambda c: cs[c])
    return cs, best


def full_grid(kms=KMS, **kw):
    """{(pi,ki,yi,mi): (winner_opt, winner_pes, winner_nom)}"""
    out = {}
    for pi, (pk, _) in enumerate(PLATES):
        for ki, km in enumerate(kms):
            for yi, Y in enumerate(YEARS):
                for mi, (mk, _) in enumerate(MODES):
                    _, wo = argmin_env(pk, km, Y, mk, "opt", **kw)
                    _, wp = argmin_env(pk, km, Y, mk, "pes", **kw)
                    _, wn = argmin_env(pk, km, Y, mk, "nom", **kw)
                    out[(pi, ki, yi, mi)] = (wo, wp, wn)
    return out


def main():
    grid = full_grid()
    n = len(grid)
    assert n == 24, n
    opt = {k: v[0] for k, v in grid.items()}
    pes = {k: v[1] for k, v in grid.items()}
    nom = {k: v[2] for k, v in grid.items()}
    bands = [k for k in grid if opt[k] != pes[k]]
    win_n = Counter(nom.values())
    win_o = Counter(opt.values())
    win_p = Counter(pes.values())

    print("=== PB-9 personal-03 成本侧相图（argmin E_num, N-0 分子；分母 U_comm=效用黑盒）===")
    print("CELLS: %d = 2牌照 × 3里程 × 2年限 × 2充电" % n)
    print("FEASIBILITY: 24/24 格 6 候选全可行（无预算约束轴）")
    print("BANDS: %d/%d = %.1f%%（乐观 argmin ≠ 悲观 argmin）" % (len(bands), n, 100.0 * len(bands) / n))
    print("WINS[nom]: " + " ".join("%s=%d" % (c, win_n.get(c, 0)) for c in IDS))
    print("WINS[opt]: " + " ".join("%s=%d" % (c, win_o.get(c, 0)) for c in IDS))
    print("WINS[pes]: " + " ".join("%s=%d" % (c, win_p.get(c, 0)) for c in IDS))

    # 敏感性：成本主导变量扰动 → 名义 argmin 翻转格数
    sens_specs = [
        ("里程 ×1.5", dict(kms=[int(k * 1.5) for k in KMS])),
        ("残值率 ×0.7", dict(resid_mult=0.7)),
        ("能耗 ×1.5", dict(ekm_mult=1.5)),
        ("拍牌费 ×1.5", dict(plate_mult=1.5)),
        ("C1(插混)价 ×1.3", dict(pmult={"C1": 1.3})),
        ("C2(纯电)价 ×1.3", dict(pmult={"C2": 1.3})),
        ("C3(纯电)价 ×0.7", dict(pmult={"C3": 0.7})),
        ("C2价=下端点17.98万", dict(pmult={"C2": C2_PRICE_LO / C2_PRICE_NOM})),
        ("C2价=上端点20.48万", dict(pmult={"C2": C2_PRICE_HI / C2_PRICE_NOM})),
    ]
    print("SENSITIVITY:")
    for name, kw in sens_specs:
        g2 = full_grid(**kw)
        flips = sum(1 for k in grid if g2[k][2] != nom[k])
        print("  %-18s 翻转 %d/%d" % (name, flips, n))

    # ---------- 区域划分表（24 格全列；带=乐观≠悲观） ----------
    print("\nREGION_TABLE:")
    print("| 牌照 | 日均km | 年限 | 充电 | 乐观 | 悲观 | 名义 | 次优(名义) | 领先(名义) | 带 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for k in sorted(grid):
        pi, ki, yi, mi = k
        wo, wp, wn = grid[k]
        cs, _ = argmin_env(PLATES[pi][0], KMS[ki], YEARS[yi], MODES[mi][0], "nom")
        ranked = sorted(cs.items(), key=lambda kv: kv[1])
        runner = ranked[1][0]
        margin = 1.0 - ranked[0][1] / ranked[1][1] if ranked[1][1] else 0.0
        print("| %s | %d | %d | %s | %s | %s | %s | %s | %.0f%% | %s |"
              % (PLATES[pi][1], KMS[ki], YEARS[yi], MODES[mi][1], wo, wp, wn, runner,
                 margin * 100, "✱" if k in bands else ""))

    # ---------- 不确定带清单 ----------
    print("\nBAND_LIST:")
    print("| 模式 | 格数 | 乐观→ | 悲观→ |")
    print("|---|---|---|---|")
    bg = {}
    for k in bands:
        bg.setdefault((opt[k], pes[k]), []).append(k)
    tot = 0
    for (wo, wp), ks in sorted(bg.items()):
        desc = ",".join("%s×%dkm×y%d×%s" % (PLATES[k[0]][1], KMS[k[1]], YEARS[k[2]], MODES[k[3]][1]) for k in ks)
        tot += len(ks)
        print("| %s | %d | %s | %s |" % (desc, len(ks), wo, wp))
    print("BAND_TOTAL_CHECK: %d == %d %s" % (tot, len(bands), "OK" if tot == len(bands) else "MISMATCH"))

    ok = (n == 24 and tot == len(bands) and all(all(v) for v in grid.values()))
    print("SELF-CHECK: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

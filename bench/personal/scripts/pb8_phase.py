#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-8 personal-01（永生计划域）区间包络相图评分器。

方法：5 轴离散网格（3 资金 × 2 风险 × 3 P_物理 × 3 P_数字 × 3 Q = 162 格）× 5 候选，
U = P×Q/C（tree N-0），每格求乐观/悲观双 argmax（乐观=成本区间低端，悲观=高端）；
两 argmax 不同 = 阴影区（不确定带）。
数值纪律：区间全部取自 gold/personal-01/tree.json note（值层）；区间外估计逐条标 EST。
可复跑：python3 pb8_phase.py → 打印 CELLS/BANDS/WINS/SENSITIVITY + 区域/带清单表。
origin: ai · 2026-12-09 · TASK-PB-8
"""
import sys
from collections import Counter

# ---------- 值层：区间全部来自 tree.json note（不自创） ----------
CRYO_ONCE_LO, CRYO_ONCE_HI = 20_000, 100_000  # N-1.1 note 一次性 $20k-100k（量级估计）
CRYO_YR_LO, CRYO_YR_HI = 500, 2_000           # N-1.1 note 年保管 $500-2k
DIG_MO_HI = 10                                 # N-1.2 note 商用 app $0-10/月
BIO_TRIAL_HI = 50_000                          # N-1.3 note 试验参与 $0-50k
BIO_DAY_CNY_HI = 50                            # N-1.3 note 日干预 ¥0-50
PP_LO, PP_HI = 0.001, 0.1                      # N-2.1 黑盒 [0.001,0.1]
PD_LO, PD_HI = 0.5, 0.9                        # N-2.2 黑盒 [0.5,0.9]
Q31_LO, Q31_HI, Q32_LO, Q32_HI = 0.3, 0.9, 0.2, 0.8  # N-3.1/N-3.2 黑盒
# N-1.4 note：成本=时间+现金流无闭式 → 不可计算，定性处理（不入数值 argmax）
# N-1.5 note：成本=分量之和 → C_hyb = C_cryo + C_dig

# ---------- 估计参数（EST：树内无锚点，逐条声明） ----------
H_YEARS = 50            # EST 全周期评估窗（年）：复活为无限期事件，取 50 年折算经常性成本
FX_CNY_USD = 7.0        # EST 人民币/美元汇率（¥ 换算）
DIG_OPT_FLOOR_MO = 1.0  # EST 乐观月度成本地板（note 低端 $0，除零保护，非实质估计）
BIO_OPT_FLOOR = 1.0     # EST 乐观总成本地板（note 低端 $0，除零保护，非实质估计）
RISK_POW = 2.0          # EST 高风险厌恶 P_eff=P^2（N-5.3“低P策略系统性降权”操作化：单调、P 越低罚越狠）
HYB_INDEPENDENT = True  # EST N-1.5 并集概率 P=1-(1-PP)(1-PD)（独立假设，note 未给公式）

FUNDS = [(0, "<$20k"), (1, "$20k-100k"), (2, ">$100k")]
RISKS = ["R-low", "R-high"]
PP_GRID = [0.001, 0.03, 0.1]    # N-2.1 端点+几何中点 0.03（任务书指定）
PD_GRID = [0.5, 0.7, 0.9]       # N-2.2 端点+算术中点 0.7
Q_GRID = [0.25, 0.5, 0.85]      # 任务书 3 点；低端=sqrt(.3×.2)=.245，高端=sqrt(.9×.8)=.849
CANDS = ["N-1.1", "N-1.2", "N-1.3", "N-1.5"]  # N-1.4 不可计算，不入数值 argmax


def candidate_costs(env, cmult=1.0, cryomult=1.0, digmult=1.0, biomult=1.0):
    """全周期成本 {候选: $}；env='opt' 取区间低端，'pes' 取高端。"""
    if env == "opt":
        cryo = (CRYO_ONCE_LO + CRYO_YR_LO * H_YEARS) * cmult * cryomult
        dig = DIG_OPT_FLOOR_MO * 12 * H_YEARS * cmult * digmult
        bio = BIO_OPT_FLOOR * cmult * biomult
    else:
        cryo = (CRYO_ONCE_HI + CRYO_YR_HI * H_YEARS) * cmult * cryomult
        dig = DIG_MO_HI * 12 * H_YEARS * cmult * digmult
        bio = (BIO_TRIAL_HI + BIO_DAY_CNY_HI / FX_CNY_USD * 365 * H_YEARS) * cmult * biomult
    return {"N-1.1": cryo, "N-1.2": dig, "N-1.3": bio, "N-1.5": cryo + dig}


def candidate_prob(cand, pp, pd, risk):
    p = {"N-1.1": pp, "N-1.3": pp, "N-1.2": pd,
         "N-1.5": 1.0 - (1.0 - pp) * (1.0 - pd)}[cand]
    return p ** RISK_POW if risk == "R-high" else p


def score_cell(fi, risk, pp, pd, q, env, **kw):
    """返回 ({候选: U}, winner)；fi=0(<$20k) 时 N-1.1/N-1.5 出局（N-5.3 翻转条件）。"""
    cs = candidate_costs(env, **kw)
    us = {}
    for c in CANDS:
        if fi == 0 and c in ("N-1.1", "N-1.5"):
            continue
        us[c] = candidate_prob(c, pp, pd, risk) * q / cs[c]
    best = max(us, key=lambda c: us[c])
    return us, best


def full_grid(pp_grid=PP_GRID, **kw):
    """返回 {cell_key: (winner_opt, winner_pes)}，cell_key=(fi,ri,pi,di,qi) 全用索引。"""
    out = {}
    for fi in range(3):
        for ri, r in enumerate(RISKS):
            for pi in range(3):
                for di in range(3):
                    for qi in range(3):
                        _, wo = score_cell(fi, r, pp_grid[pi], PD_GRID[di], Q_GRID[qi], "opt", **kw)
                        _, wp = score_cell(fi, r, pp_grid[pi], PD_GRID[di], Q_GRID[qi], "pes", **kw)
                        out[(fi, ri, pi, di, qi)] = (wo, wp)
    return out


def idx_range_str(idxs, grid):
    vals = sorted(idxs)
    if len(vals) == 1:
        return repr(grid[vals[0]])
    parts = [repr(grid[i]) for i in vals]
    if all(vals[i + 1] == vals[i] + 1 for i in range(len(vals) - 1)):
        return "%s-%s" % (parts[0], parts[-1])
    return ",".join(parts)


def main():
    grid = full_grid()
    n = len(grid)
    assert n == 162, n

    # Q 中性断言：Q 是所有候选的公共乘子，argmax 不应随 Q 变
    for fi in range(3):
        for ri in range(2):
            for pi in range(3):
                for di in range(3):
                    wo = {grid[(fi, ri, pi, di, qi)][0] for qi in range(3)}
                    wp = {grid[(fi, ri, pi, di, qi)][1] for qi in range(3)}
                    assert len(wo) == 1 and len(wp) == 1, (fi, ri, pi, di)
    # 资金轴均匀断言：winner pair 不随资金档变（F-low 排除的 N-1.1/N-1.5 恒被支配，
    # 移除不影响 argmax）→ 带清单可按“资金全部”合并行
    for ri in range(2):
        for pi in range(3):
            for di in range(3):
                assert len({grid[(fi, ri, pi, di, 0)] for fi in range(3)}) == 1, (ri, pi, di)

    opt = {k: v[0] for k, v in grid.items()}
    pes = {k: v[1] for k, v in grid.items()}
    bands = [k for k in grid if opt[k] != pes[k]]
    win_o = Counter(opt.values())
    win_p = Counter(pes.values())
    win_s = Counter(opt[k] for k in grid if opt[k] == pes[k])

    print("=== PB-8 personal-01 区间包络相图（U=P×Q/C, N-0）===")
    print("CELLS: %d = 3资金 × 2风险 × 3P_物理 × 3P_数字 × 3Q" % n)
    print("FEASIBILITY: F-low(<$20k) 排除 N-1.1/N-1.5：%d 格（N-5.3 翻转条件：资金<冷冻一次性费用）"
          % sum(1 for k in grid if k[0] == 0))
    print("Q-NEUTRALITY: OK（argmax 沿 Q 轴不变，Q 为公共乘子）")
    print("BANDS: %d/%d = %.1f%%（乐观 argmax ≠ 悲观 argmax）"
          % (len(bands), n, 100.0 * len(bands) / n))
    print("WINS[opt]: " + " ".join("%s=%d" % (c, win_o.get(c, 0)) for c in CANDS))
    print("WINS[pes]: " + " ".join("%s=%d" % (c, win_p.get(c, 0)) for c in CANDS))
    print("WINS[stable]: " + " ".join("%s=%d" % (c, win_s.get(c, 0)) for c in CANDS))

    # 敏感性：翻转格数 = 乐观或悲观 argmax 之一改变的格（每格计一次）
    sens_specs = [
        ("P_物理 ×10", dict(pp_grid=[min(p * 10, 1.0) for p in PP_GRID])),
        ("P_物理 ÷10", dict(pp_grid=[p / 10 for p in PP_GRID])),
        ("成本 ×1.5(均匀)", dict(cmult=1.5)),
        ("成本 ×0.5(均匀)", dict(cmult=0.5)),
        ("补:冷冻成本 ×2", dict(cryomult=2.0)),
        ("补:数字月费 ×10", dict(digmult=10.0)),
        ("补:生物成本→note中位尺度", dict(biomult=BIO_DAY_CNY_HI / FX_CNY_USD * 365 * H_YEARS)),
    ]
    print("SENSITIVITY:")
    for name, kw in sens_specs:
        g2 = full_grid(**kw)
        flips = sum(1 for k in grid
                    if g2[k][0] != grid[k][0] or g2[k][1] != grid[k][1])
        print("  %-24s 翻转 %d/%d" % (name, flips, n))

    # 支配核查（全格严格性：所有格 U 比值最大值 < 1 ⇒ 严格支配）
    ratio_cb, ratio_hd = 0.0, 0.0
    for fi in range(3):
        for ri in range(2):
            for pi in range(3):
                for di in range(3):
                    for env in ("opt", "pes"):
                        us, _ = score_cell(fi, RISKS[ri], PP_GRID[pi], PD_GRID[di], 1.0, env)
                        if "N-1.1" in us:
                            ratio_cb = max(ratio_cb, us["N-1.1"] / us["N-1.3"])
                        if fi > 0 and "N-1.5" in us:
                            ratio_hd = max(ratio_hd, us["N-1.5"] / us["N-1.2"])
    print("DOMINANCE: max(U_N-1.1/U_N-1.3)=%.4g, max(U_N-1.5/U_N-1.2)=%.4g（<1 ⇒ 严格支配成立）"
          % (ratio_cb, ratio_hd))

    # ---------- 区域划分表（Q 中性 → 按 4 轴 54 组合分组；组内格数=组合数×3 Q 格） ----------
    print("\nREGION_TABLE:")
    print("| 资金 | 风险 | P_物理 | P_数字 | 乐观 | 悲观 | 次优(乐观) | 领先 | 格数 | 带 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    groups = {}
    order = []
    for fi in range(3):
        for ri in range(2):
            for pi in range(3):
                for di in range(3):
                    wo = opt[(fi, ri, pi, di, 0)]
                    wp = pes[(fi, ri, pi, di, 0)]
                    us, _ = score_cell(fi, RISKS[ri], PP_GRID[pi], PD_GRID[di], 1.0, "opt")
                    rank = sorted(us.items(), key=lambda kv: -kv[1])
                    runner, margin = rank[1][0], 1.0 - rank[1][1] / rank[0][1]
                    key = (fi, ri, wo, wp, wo != wp)
                    if key not in groups:
                        groups[key] = {"pi": set(), "di": set(), "margins": [],
                                       "runners": set(), "combos": 0}
                        order.append(key)
                    g = groups[key]
                    g["pi"].add(pi); g["di"].add(di)
                    g["margins"].append(margin); g["runners"].add(runner)
                    g["combos"] += 1
    for key in order:
        fi, ri, wo, wp, has_band = key
        g = groups[key]
        nm = "✱" if has_band else ""
        run = ",".join(sorted(g["runners"]))
        print("| %s | %s | %s | %s | %s | %s | %s | %.0f-%.0f%% | %d | %s |"
              % (FUNDS[fi][1], RISKS[ri], idx_range_str(g["pi"], PP_GRID),
                 idx_range_str(g["di"], PD_GRID), wo, wp, run,
                 min(g["margins"]) * 100, max(g["margins"]) * 100,
                 g["combos"] * 3, nm))

    # ---------- 不确定带清单（按 风险×P_数字×走向 分组，连续 P_物理 合并） ----------
    print("\nBAND_LIST:")
    print("| 模式 | 格数 | 名义(乐观) | 悲观→ |")
    print("|---|---|---|---|")
    bg = {}
    for k in bands:
        fi, ri, pi, di, qi = k
        bg.setdefault((ri, di, opt[k], pes[k]), set()).add(pi)
    tot = 0
    for bk in sorted(bg, key=lambda b: (b[0], b[1])):
        ri, di, wo, wp = bk
        pis = bg[bk]
        cnt = len(pis) * 3 * 3  # 每组 3 资金 × 3 Q 格
        tot += cnt
        print("| 资金全部 × %s × P_物理=%s × P_数字=%s | %d | %s | %s |"
              % (RISKS[ri], idx_range_str(pis, PP_GRID), repr(PD_GRID[di]), cnt, wo, wp))
    print("BAND_TOTAL_CHECK: %d == %d %s" % (tot, len(bands), "OK" if tot == len(bands) else "MISMATCH"))

    # 自验：162 格全有双 argmax + 带清单加总一致
    ok = (n == 162 and tot == len(bands)
          and all(all(v) for v in grid.values()))
    print("SELF-CHECK: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

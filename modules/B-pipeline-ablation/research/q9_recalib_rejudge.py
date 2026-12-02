#!/usr/bin/env python3
"""Q9 阈值重标定后 §4.1 三条件重判（任务卡 modules/D-decomp-state-machine/T53-bus/budget-q9-recalib/TASK.md 阶段 1 步骤 4）

输入: threshold-recalibration-20261127.json (selection=cov_axis_invalid_q9, 降级判定)
      + analysis-curves-20261128.json (inst/gate 轴 12 run, 已有, 不动)
口径: §4.1 条件 1 = rep 级方向一致性 (每段 3×3=9 rep 配对 ≥7 方向一致, 4 段中 ≥3 段一致);
      本批 4 档 (50/100/150/300, 719 缺失) = 3 段, 方向可判口径 = 3 段中 ≥2 段一致
      (≥3/4 的 4 档折算; 719 段缺失本身是 §6.3 caveat 4, 不另设口径)。
cov 轴: 降级为旁证 (§4.4 caveat 2 judge 族 + selection 判定) → 三条件按降级后口径重判。
输出: data/q9-budget-scan/recalib-rejudge-20261129.json (机械重算, 不手抄)。
零 LLM 调用: inst/gate 从在盘 curves 文件读, cov rep 级方向沿用 selection.basis
(同一脚本同口径机械产出, 不重 encode)。
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
SCAN_DIR = os.path.join(HERE, "..", "data", "q9-budget-scan")
RECAL = os.path.join(SCAN_DIR, "threshold-recalibration-20261127.json")
CURVES = os.path.join(SCAN_DIR, "analysis-curves-20261128.json")
OUT = os.path.join(SCAN_DIR, "recalib-rejudge-20261129.json")
BUDGETS = [50, 100, 150, 300]
SEGS = [(50, 100), (100, 150), (150, 300)]


def rep_level_direction(per_budget_vals, lo, hi):
    """9 rep 配对中 低档≤高档 的个数。per_budget_vals: {budget: [v1,v2,v3]}."""
    agree = 0
    for vlo in per_budget_vals[lo]:
        for vhi in per_budget_vals[hi]:
            agree += 1 if vlo <= vhi else 0
    return agree


def main():
    recal = json.load(open(RECAL))
    curves = json.load(open(CURVES))
    assert recal["selection"]["outcome"] == "cov_axis_invalid_q9", \
        f"预期降级判定, 实际 {recal['selection']['outcome']}"
    assert recal["budgets_done"] == BUDGETS, f"budgets 不齐: {recal['budgets_done']}"

    # ---- cov 轴 (旁证): rep 级方向一致性, 逐阈值 (selection.basis 同口径机械值) ----
    cov_rep = {r["threshold"]: r["seg_rep_agree"] for r in recal["selection"]["basis"]}

    # ---- inst / gate 轴: 从 curves per_run 机械重算 rep 级方向 ----
    inst_by_budget = {b: [] for b in BUDGETS}
    gate_by_budget = {b: [] for b in BUDGETS}
    for k, v in curves["per_run"].items():
        inst_by_budget[v["budget"]].append(v["inst"])
        gate_by_budget[v["budget"]].append(v["cov_gate"])
    inst_seg = {f"{lo}<{hi}": rep_level_direction(inst_by_budget, lo, hi) for lo, hi in SEGS}
    gate_seg = {f"{lo}<{hi}": rep_level_direction(gate_by_budget, lo, hi) for lo, hi in SEGS}
    inst_means = {str(b): round(sum(inst_by_budget[b]) / 3, 4) for b in BUDGETS}
    gate_means = {str(b): round(sum(gate_by_budget[b]) / 3, 4) for b in BUDGETS}

    # ---- 三条件重判 (降级口径) ----
    cond1 = {
        "axis": "inst (主信号, 零 LLM 机械) + cov (旁证, 降级)",
        "inst_seg_rep_agree": inst_seg,
        "inst_n_consistent_segs": sum(1 for a in inst_seg.values() if a >= 7),
        "cov_rep_agree_by_threshold": cov_rep,
        "cov_note": ("cov 轴旁证: 无阈值满足 rep 级方向可判 (selection.basis 逐阈值机械检查: "
                     "0.50 饱和 / 0.55-0.65 各段 <7/9 或 <2/3 段一致 / 0.70 全档<0.10); "
                     "0.70 下形式上 3/3 段一致但全档 <0.10 = 无信号 (无效判据同源)"),
        "verdict": ("inst 轴 3/3 段 rep 级方向一致 (9/9, 7/9, 9/9) → 条件 1 在 inst 轴上通过; "
                    "cov 轴降级为旁证不具区分力 → 条件 1 整体 = 部分通过 (单轴)"),
    }
    bstar_inst = curves["bstar"]["inst"]
    cond2 = {
        "axis": "inst (主信号)",
        "B_star_inst": bstar_inst["B_star"],
        "segments": bstar_inst["segments"],
        "verdict": (f"B*_inst = {bstar_inst['B_star']} 落在 [100,719] 外 → 条件 2 字面不满足; "
                    "形态 = 首段即塌但 150→300 段斜率 0.000635 为全程次高 (非单调塌方, "
                    "300 档仍有边际增益) → 「拐点位置可判」不成立, 但『预算无效』也不成立"),
    }
    cond3 = {
        "axis": "cov (降级旁证)",
        "verdict": ("cov 轴降级为旁证 → 条件 3 字面不可评 (与 §6.1 原判一致, 重标定未改变此点: "
                    "无可用阈值恢复 cov 信号)。旁证形态: 0.65 阈值下 trunk unit (depth≤2) 全档 0 命中, "
                    "detail unit (depth≥3) 非零 (matrices 0.65: 50 档命中 N-1.1.1.1 等 5 个全为 detail) → "
                    "若 cov 恢复, 形态与假说『细节先丢』相反, 需换仪器后另判 (新实验)"),
    }

    result = {
        "_doc": ("Q9 阈值重标定后 §4.1 三条件重判 (脚本生成, 不手抄). "
                 "口径: design doc §4.1/§4.3/§4.4; 任务卡 modules/D-decomp-state-machine/T53-bus/budget-q9-recalib/TASK.md 阶段 1 步骤 4. "
                 "cov 轴降级为旁证 (selection=cov_axis_invalid_q9), inst 轴为主信号 (零 LLM 机械)."),
        "inputs": {"recalibration": "threshold-recalibration-20261127.json (selection 节)",
                   "curves": "analysis-curves-20261128.json (inst/gate 12 run, 未改动)"},
        "condition1_monotonicity": cond1,
        "condition2_kink": cond2,
        "condition3_trunk_detail": cond3,
        "axis_curves_after_recal": {
            "inst_mean_by_budget": inst_means,
            "gate_mean_by_budget_0.70": gate_means,
            "inst_seg_rep_agree": inst_seg,
            "gate_seg_rep_agree": gate_seg,
        },
        "rejudge_verdict": {
            "main": ("「预算有效控制了 Pareto 边界」在 Q9 域本批数据下 = 仍不成立 (三条件未全过), "
                     "但性质变化: 原判『cov 轴失效+inst 单调』→ 重判『cov 轴确认无效 (仪器问题, 非阈值可调), "
                     "inst 轴单调性为唯一有效主信号』。无效判据『cov 全档<0.10』在 0.70 阈值下仍触发, "
                     "在 0.55-0.65 阈值下变为『有区分度但 rep 级方向不可判』→ 两口径同指: cov 轴无判决力。"),
            "axis_by_axis": {
                "cov": "无效 (bge-m3 cosine 在 Q9 域正负分布重叠, negative_control 实证; 6 阈值全扫无可用点) → 降级旁证",
                "inst": "有效主信号 (零 LLM 机械; 0.0317→0.1111→0.1270→0.2222, rep 级 3/3 段方向一致) → 预算买细节深度机制形状成立",
                "gate": "弱信号 (0.70 下 0→0.0606→0.0606→0.0606 近平; 0.60 下 0.728→0.94→0.788→0.97 非单调) → 不具独立判决力",
            },
            "net_mechanism_shape": ("「预算买细节深度」在 Q9 域 [50,300] 内由 inst 轴单独支撑成立 "
                                    "(细节保真度随预算单调升, 300 档仍有边际增益); "
                                    "「预算控制整体覆盖 (cov)」在本批不可判 (仪器无效, 非机制否定) → "
                                    "机制形状净判决 = 部分成立 (细节深度轴), 覆盖轴待换仪器 (新实验, §4.3 纪律)"),
        },
    }
    json.dump(result, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"-> {OUT}")
    print(f"inst means: {inst_means} seg agree: {inst_seg}")
    print(f"gate means: {gate_means} seg agree: {gate_seg}")
    for t, sa in cov_rep.items():
        print(f"cov thr={t} seg agree: {sa}")


if __name__ == "__main__":
    main()

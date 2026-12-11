#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rejudge-d1.py — TASK-RBE-D2a 重判 + D5 基线修正（12-11）

对 results-d1/ 下 4 个 run（fam-27b / fam-q4 / ret-27b / ret-q4）：
- 读最终答案 round-{n_rounds}.md，用 winner 锚定解析规则
  （rework_probe_retrieval.extract_winner / extract_point_value，单一事实源）重判
- 回归判据 = 新解析 vs D5_BASELINE（12-11 逐行核 transcript 确定的正确值）。
  不以 summary.json 旧值为 ground truth：旧值是 D2a 尾部最后值解析器在 run 时
  写入的，fam-q4（0.93¢=A100 保底）与 ret-27b（0.563¢=敏感性行 A100）两臂
  把其他硬件的成本误归属给了 winner。
- 产出 results-d1/rejudged.json：每 run 一条 {winner_declared, point_value_cent,
  baseline_*, old_summary_*, diff:{winner_changed, pv_delta, pv_within_tol}}
  + regression 节（4 臂 winner 与 pv 须落在 D5 基线 ±0.01 内）。

可重复跑：无时间戳/随机源，输入不变则字节级相同。
用法：python3 rejudge-d1.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rework_probe_retrieval as checker  # D2a 修复后的解析规则（单一事实源）

RUNS = ["fam-27b", "fam-q4", "ret-27b", "ret-q4"]
REGRESSION_RUNS = ["fam-27b", "fam-q4", "ret-27b", "ret-q4"]
PV_TOL = 0.01

# D5（12-11）：summary.json 的 oracle_check 是旧解析器（D2a 尾部最后值）在 run 时
# 写入的，其中两臂把"其他硬件"的成本误归属给了 winner。逐行核 transcript 后
# 确定的正确基线（winner 锚定：winner 声明行后第一处每任务成本）：
#   fam-q4  r4: "推荐：MI300X Q4 / $0.0033/task" → 0.33¢（旧值 0.93¢ 是"保底：A100 / $0.0093"）
#   ret-27b r4: "Winner = AMD MI300X / 单任务成本 0.299¢" → 0.299¢（旧值 0.563¢ 是敏感性行里 A100 的值）
#   fam-27b r7: 0.32¢ 不变；ret-q4 r5: 0.562¢ 不变（D2a 已修对）
D5_BASELINE = {
    "fam-27b": ("A100", 0.32),
    "fam-q4": ("MI300", 0.33),
    "ret-27b": ("MI300", 0.299),
    "ret-q4": ("A100", 0.562),
}


def rejudge_one(out_dir, name):
    sf = os.path.join(out_dir, name, "summary.json")
    with open(sf, encoding="utf-8") as fh:
        s = json.load(fh)
    n_rounds = s.get("n_rounds")
    old_w = s.get("oracle_check", {}).get("winner_declared")
    old_pv = s.get("oracle_check", {}).get("point_value_cent")
    # D5：回归判据 = 新解析 vs 逐行核 transcript 确定的正确基线（D5_BASELINE），
    # 不再以 summary.json 旧值（旧解析器产物，两臂含误归属）为 ground truth。
    base_w, base_pv = D5_BASELINE[name]
    af = os.path.join(out_dir, name, "round-%d.md" % n_rounds)
    with open(af, encoding="utf-8") as fh:
        text = fh.read()
    winner, _cands = checker.extract_winner(text)
    pv, unit = checker.extract_point_value(text, winner)
    pv_delta = None if (pv is None or base_pv is None) else round(pv - base_pv, 6)
    within = (pv_delta is not None and abs(pv_delta) <= PV_TOL)
    return {
        "run": name,
        "n_rounds": n_rounds,
        "final_answer_file": "round-%d.md" % n_rounds,
        "winner_declared": winner,
        "point_value_cent": pv,
        "pv_unit": unit,
        "baseline_winner": base_w,
        "baseline_point_value_cent": base_pv,
        "old_summary_winner": old_w,
        "old_summary_point_value_cent": old_pv,
        "diff": {
            "winner_changed": winner != base_w,
            "pv_delta": pv_delta,
            "pv_within_tol": within,
        },
    }


def main():
    out_dir = os.path.join(HERE, "results-d1")
    rows = [rejudge_one(out_dir, n) for n in RUNS]
    reg_rows = [r for r in rows if r["run"] in REGRESSION_RUNS]
    regression_ok = all(not r["diff"]["winner_changed"] and r["diff"]["pv_within_tol"]
                        for r in reg_rows)
    blob = {
        "task": "TASK-RBE-D2a",
        "rule_source": "rework_probe_retrieval.extract_winner/extract_point_value (D2a 修复后)",
        "note": "不重跑模型；只以修复后规则重解析 round-{n_rounds}.md 并与 summary.json 旧值对账。",
        "runs": rows,
        "regression": {
            "checked_runs": REGRESSION_RUNS,
            "tolerance": {"winner": "exact", "point_value_cent": "+/-%.2f" % PV_TOL},
            "baseline": "D5_BASELINE（12-11 逐行核 transcript 确定的正确值，非 summary.json 旧解析器产物）",
            "ok": regression_ok,
            "details": [{"run": r["run"], "baseline": "%s/%s" % (r["baseline_winner"], r["baseline_point_value_cent"]),
                          "new": "%s/%s" % (r["winner_declared"], r["point_value_cent"]),
                          "old_summary": "%s/%s" % (r["old_summary_winner"], r["old_summary_point_value_cent"]),
                          "unchanged": (not r["diff"]["winner_changed"]) and r["diff"]["pv_within_tol"]}
                         for r in reg_rows],
        },
    }
    dest = os.path.join(out_dir, "rejudged.json")
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(blob, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    for r in rows:
        mark = "CHANGED" if r["diff"]["winner_changed"] or not r["diff"]["pv_within_tol"] else "stable"
        print("%s: baseline %s/%s -> new %s/%s (old_summary %s/%s, %s)" % (
            r["run"], r["baseline_winner"], r["baseline_point_value_cent"],
            r["winner_declared"], r["point_value_cent"],
            r["old_summary_winner"], r["old_summary_point_value_cent"], mark))
    print("regression_ok=%s -> %s" % (regression_ok, dest))
    return 0 if regression_ok else 1


if __name__ == "__main__":
    sys.exit(main())

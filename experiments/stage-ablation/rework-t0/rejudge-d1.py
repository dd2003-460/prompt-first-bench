#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rejudge-d1.py — TASK-RBE-D2a 重判（不重跑模型，只重新解析）

对 results-d1/ 下 4 个 run（fam-27b / fam-q4 / ret-27b / ret-q4）：
- 读 summary.json 的 n_rounds 与旧值 oracle_check.{winner_declared, point_value_cent}
- 读最终答案 round-{n_rounds}.md，用 D2a 修复后的解析规则
  （rework_probe_retrieval.extract_winner / extract_point_value，单一事实源）重判
- 产出 results-d1/rejudged.json：每 run 一条 {winner_declared, point_value_cent,
  old_winner, old_pv, diff:{winner_changed, pv_delta, pv_within_tol}}
  + regression 节（fam-27b/fam-q4/ret-27b 三臂 winner 必须与旧值一致、pv ±0.01 内）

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
REGRESSION_RUNS = ["fam-27b", "fam-q4", "ret-27b"]  # 不许变动的三臂
PV_TOL = 0.01


def rejudge_one(out_dir, name):
    sf = os.path.join(out_dir, name, "summary.json")
    with open(sf, encoding="utf-8") as fh:
        s = json.load(fh)
    n_rounds = s.get("n_rounds")
    old_w = s.get("oracle_check", {}).get("winner_declared")
    old_pv = s.get("oracle_check", {}).get("point_value_cent")
    af = os.path.join(out_dir, name, "round-%d.md" % n_rounds)
    with open(af, encoding="utf-8") as fh:
        text = fh.read()
    winner, _cands = checker.extract_winner(text)
    pv, unit = checker.extract_point_value(text, winner)
    pv_delta = None if (pv is None or old_pv is None) else round(pv - old_pv, 6)
    within = (pv_delta is not None and abs(pv_delta) <= PV_TOL)
    return {
        "run": name,
        "n_rounds": n_rounds,
        "final_answer_file": "round-%d.md" % n_rounds,
        "winner_declared": winner,
        "point_value_cent": pv,
        "pv_unit": unit,
        "old_winner": old_w,
        "old_point_value_cent": old_pv,
        "diff": {
            "winner_changed": winner != old_w,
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
            "ok": regression_ok,
            "details": [{"run": r["run"], "old": "%s/%s" % (r["old_winner"], r["old_point_value_cent"]),
                          "new": "%s/%s" % (r["winner_declared"], r["point_value_cent"]),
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
        print("%s: %s/%s -> %s/%s (%s)" % (r["run"], r["old_winner"], r["old_point_value_cent"],
                                          r["winner_declared"], r["point_value_cent"], mark))
    print("regression_ok=%s -> %s" % (regression_ok, dest))
    return 0 if regression_ok else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T5 Goal Contract 变更接受判据 · 回归检查薄封装（复用 T2 漂移探针, 不重写判定逻辑）。

两种模式:
  - 只 --before: 子进程跑 judge_drift_probe.py --probe（探针当前状态 vs 基线）,
    透传探针报警结论（探针 exit 2=ALERT → 本脚本 exit 1=拒收; 0→0; 1→1）。
  - --before + --after: 离线成对比较（纯字典操作, 不 import 任何 LLM/网络, 不调端点）——
    两份 verdicts 对同一校准集锚点逐条比:
      ① 翻转数 > 阈值(默认 3) → 拒收
      ② 方向性退化（agree 变 disagree: 锚点 before 与机械真值一致, after 变得不一致）→ 拒收
    拒收 → exit 1 + 打印拒收理由; 否则 exit 0。

verdicts-json 格式（与 judge_drift_probe.py 的 verdict 向量一致）:
  {"C1": true, "C2": false, ...}   # candidate_id → judge hit/miss; null = judge_error（排除比较）

真值来源（只读, 不改）: 同目录 judge-calibration-set.json 的 l1_verdict
  （definite_hit → 期望 hit=true; definite_miss → 期望 hit=false; 非 definite 排除方向性检查,
  与 judge_drift_probe.accuracy_vs_l1 同口径）。

用法:
  python3 contract_regression_check.py --before before.json
  python3 contract_regression_check.py --before before.json --after after.json
  python3 contract_regression_check.py --before before.json --after after.json --threshold 3
"""
import argparse
import json
import os
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
PROBE_FP = os.path.join(BASE, "judge_drift_probe.py")
CALIB_FP = os.path.join(BASE, "judge-calibration-set.json")
DEFAULT_THRESHOLD = 3


def die(msg):
    print(f"[contract-check] ERROR: {msg}", file=sys.stderr, flush=True)
    sys.exit(1)


def load_verdicts(fp):
    if not os.path.exists(fp):
        die(f"verdicts 文件不存在: {fp}")
    with open(fp, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict) or not d:
        die(f"verdicts 格式非法（应为 candidate_id→bool 字典）: {fp}")
    return d


def expected_map():
    """校准集机械真值 → 期望 verdict（只读）。与探针 accuracy_vs_l1 同口径。"""
    if not os.path.exists(CALIB_FP):
        return {}
    with open(CALIB_FP, encoding="utf-8") as f:
        calib = json.load(f)
    exp = {}
    for a in calib.get("anchors", []):
        l1 = a.get("l1_verdict")
        if l1 == "definite_hit":
            exp[a["candidate_id"]] = True
        elif l1 == "definite_miss":
            exp[a["candidate_id"]] = False
    return exp


def run_probe_mode(before_fp):
    """只 --before: 跑探针（当前状态 vs 基线）, 透传报警结论。"""
    print(f"[contract-check] mode=probe（跑探针当前状态 vs 基线, 透传报警结论）", flush=True)
    print(f"[contract-check] before={before_fp}（记录用）", flush=True)
    r = subprocess.run([sys.executable, PROBE_FP, "--probe"])
    if r.returncode == 0:
        print("[contract-check] 探针 no-alert → 接受 (exit 0)", flush=True)
        sys.exit(0)
    if r.returncode == 2:
        print("[contract-check] 探针 ALERT → 拒收 (exit 1): 透传探针报警结论", flush=True)
        sys.exit(1)
    print(f"[contract-check] 探针 exit {r.returncode}（输入/运行错误）→ exit 1", flush=True)
    sys.exit(1)


def paired_mode(before_fp, after_fp, threshold):
    before, after = load_verdicts(before_fp), load_verdicts(after_fp)
    exp = expected_map()
    common = [ci for ci in before if ci in after
              and before[ci] is not None and after[ci] is not None]
    if not common:
        die("无可比锚点（两份 verdicts 交集为空或全为 null）")
    unmatched = sorted(set(before) ^ set(after))
    if unmatched:
        print(f"[contract-check] 警告: 仅单侧存在的锚点（不计入比较）: {', '.join(unmatched)}", flush=True)
    flips = [ci for ci in common if before[ci] != after[ci]]
    degraded = [ci for ci in common if ci in exp
                and before[ci] == exp[ci] and after[ci] != exp[ci]]
    reasons = []
    if len(flips) > threshold:
        reasons.append(f"翻转数 {len(flips)} > 阈值 {threshold}: {', '.join(flips)}")
    if degraded:
        reasons.append(f"方向性退化 agree→disagree: {', '.join(degraded)}")
    print(f"[contract-check] mode=paired compared={len(common)} flips={len(flips)} degraded={len(degraded)}", flush=True)
    if reasons:
        print("[contract-check] REJECT (exit 1) 拒收理由:", flush=True)
        for r in reasons:
            print(f"  - {r}", flush=True)
        sys.exit(1)
    print("[contract-check] ACCEPT (exit 0): 翻转数未超阈值且无方向性退化", flush=True)
    sys.exit(0)


def main():
    ap = argparse.ArgumentParser(description="T5 contract 变更接受回归检查（薄封装复用 T2 探针）")
    ap.add_argument("--before", required=True, metavar="VERDICTS_JSON", help="改动前 verdicts（candidate_id→bool）")
    ap.add_argument("--after", metavar="VERDICTS_JSON", help="改动后 verdicts; 给出 → 离线成对比较")
    ap.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD,
                    help=f"成对比较翻转数阈值（> 该值拒收, 默认 {DEFAULT_THRESHOLD}）")
    a = ap.parse_args()
    if a.after:
        paired_mode(a.before, a.after, a.threshold)
    else:
        run_probe_mode(a.before)


if __name__ == "__main__":
    main()

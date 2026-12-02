#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""judge drift probe — 检测本地 27b judge 对自己基线的判定翻转（同 prompt 版本下）.

autonomous-reliability goal · T2. 每次 judge 运行后可顺带跑一遍（12 条冻结锚点,
串行不并发, 预计 5-15 min）, 检测 judge 行为漂移。
漂移 = 同一 prompt 版本下 judge 对自己基线的判定翻转（Hamming 距离）,
不是对机械真值的准确率（准确率是 T1b 已测的基线指标, 这里顺带跟踪 accuracy_vs_l1）。

数据流:
  judge-calibration-set.json (12 条冻结锚点 C1-C12, 带 sha256 指纹 + T1b 逐条
  judge verdict @ 各锚点 existing_judge_verdict)
    → 逐条重建 v5 judge prompt（import score_per_node_judge 的 NODE_PROMPT /
      judge_call / parse_verdict, 复用不复制, 不修改该脚本）
    → 串行送 http://localhost:8787 (model=qwen3.8-27b-mtp, temp=0, max_tokens=4000,
      urllib 直连 no-proxy, 每条失败重试 3 次 + 10s backoff)
    → verdict 向量 vs drift-baselines.json 里该 prompt_sha 的基线
    → Hamming ≥ 阈值(默认 3/12) → 退出码 2 + ALERT; < 阈值 → 退出码 0
    → 每次运行追加一行到 drift-history.json

prompt 版本 = sha256(NODE_PROMPT 模板字符串)。rubric 改版 → 新 sha → 新基线,
不是报警: 改版后用 --record-baseline 强制重录基线。

基线来源（drift-baselines.json: {prompt_sha: {ts, verdicts, source}}）:
  - seeded-from-T1b: 首次运行且校准集含逐条 T1b verdict 时用它播种
    （逐条 verdict 在各锚点 existing_judge_verdict.hit; 顶层 baseline 字段只是
    聚合统计, 不含逐条 verdict）—— 首次 --probe 即真实漂移测量（对 T1b 判定）,
    不是建基线。种子假设校准集与当前 NODE_PROMPT 同版（v5, 见校准集 note 字段）;
    rubric 改版后必须 --record-baseline 覆盖, 否则会把 rubric 改版效应误当漂移。
  - established: 无 T1b 种子可用时, 用本次运行写入基线, 标 baseline_established,
    不报警。
  - recorded-by-probe: --record-baseline 强制重录。

阈值论证（threshold rationale, 默认 3/12）:
  噪声底实测（../mechanical-judgment/judge-noise-floor.json, 2026-12-02, temp=0,
  10 样本 × 3 复判）: 2 条 flaky = 20%, 且 flaky 的全在语义模糊节点
  （N-0 根节点 / N-1.3.1 宽泛分解节点）。本探针 12 条锚点全是定量锚
  （数值/公式实体, 机械可判, 见校准集 key_values/matching_rules）, 预期比
  语义节点更稳。阈值 3/12 ≈ 25% 略高于噪声底 20% 外推:
    - 单点 flaky (1/12≈8%) 或双点 (2/12≈17%) 不报警 → 防单点 flaky 误报;
    - ≥3 条翻转 = 系统性漂移信号（rubric 被改/权重换/端点换模型）→ 报警。
  敏感性: 若 12 条锚点都像语义节点 p=0.2 那样 flaky, 单次运行 P(≥3 翻转)≈0.44
  （Binomial(12, 0.2)）; 但锚点是定量锚, 实际 p 预期 << 0.2。报警是廉价动作
  （人工复核）, 漏报昂贵（judge 静默漂移）, 阈值宁低勿高。

judge_error 处理: 每条锚点失败重试 3 次 + 10s backoff, 仍失败标 judge_error
（verdict=null）, 不编造; judge_error 锚点在 accuracy 与 Hamming 中均排除,
并计入 n_judge_error。

用法:
  python3 judge_drift_probe.py                   # 默认 --probe
  python3 judge_drift_probe.py --probe           # 同上
  python3 judge_drift_probe.py --record-baseline # rubric 改版后强制重录基线
  python3 judge_drift_probe.py --threshold 3     # 阈值（默认 3）

退出码: 0 = 正常/无报警/建基线; 2 = ALERT（hamming ≥ 阈值）; 1 = 输入/运行错误。
"""
import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
CALIB_FP = os.path.join(BASE, "judge-calibration-set.json")
BASELINES_FP = os.path.join(BASE, "drift-baselines.json")
HISTORY_FP = os.path.join(BASE, "drift-history.json")

JUDGE_SCRIPT_DIR = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe"
if JUDGE_SCRIPT_DIR not in sys.path:
    sys.path.insert(0, JUDGE_SCRIPT_DIR)
import score_per_node_judge as spj  # noqa: E402  复用 judge_call/parse_verdict/NODE_PROMPT（不修改该脚本）

CST = timezone(timedelta(hours=8))
DEFAULT_THRESHOLD = 3
N_TRIES = 3
BACKOFF_S = 10.0
SLEEP_BETWEEN_ANCHORS_S = 1.0
CARD_PLACEHOLDER = "（无独立卡片, 以树内标注为准）"


def now_iso():
    return datetime.now(CST).isoformat(timespec="seconds")


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def prompt_sha():
    """prompt 版本 = sha256(NODE_PROMPT 模板字符串)（格式化前的模板）."""
    return sha256_text(spj.NODE_PROMPT)


def load_json(fp, default):
    if os.path.exists(fp):
        with open(fp, encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(fp, obj):
    tmp = fp + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, fp)


def die(msg):
    print(f"[drift-probe] ERROR: {msg}", file=sys.stderr, flush=True)
    sys.exit(1)


def verify_frozen(fi):
    """输入完整性: 冻结输入必须与其 sha256 指纹一致, 否则中止（不判漂移）."""
    for field, key in (("agent_output_text", "sha256_agent_output_text"),
                       ("question", "sha256_question"),
                       ("gold_claim", "sha256_gold_claim")):
        got = sha256_text(fi[field])
        if got != fi[key]:
            die(f"frozen input mismatch {key}: {got} != {fi[key]}")


def build_prompt(fi):
    """从 frozen_input 逐字节重建 v5 judge prompt。

    kind 用 score_per_node_judge.parse_gold_nodes 的同一谓词
    （'split' in label）作用于冻结的 label —— 与 v5 当时的推导完全一致,
    不依赖 gold 树现状（树可能被 v6 改动）。card 直接用冻结值
    （校准集 note: 已与 v5 judge prompt 输入一致, 含占位符替换）。
    """
    label = fi["gold_claim"]
    kind = "split" if "split" in label else "leaf"
    return spj.NODE_PROMPT.format(
        gid=fi["gold_id"], kind=kind, label=label,
        card=fi["gold_card"] or CARD_PLACEHOLDER,
        model=fi["agent_output_text"])


def judge_anchor(prompt):
    """单条锚点: N_TRIES 次尝试, 失败 10s backoff。复用 spj.judge_call（no-proxy urllib）。

    返回 (verdict_dict_or_None, error_str_or_None)。
    """
    last_err = None
    for attempt in range(N_TRIES):
        try:
            text = spj.judge_call(prompt, tries=1)
            return spj.parse_verdict(text), None
        except Exception as e:
            last_err = f"{e.__class__.__name__}: {e}"
            if attempt < N_TRIES - 1:
                print(f"    attempt {attempt + 1}/{N_TRIES} failed ({last_err}); backoff {BACKOFF_S:.0f}s", flush=True)
                time.sleep(BACKOFF_S)
    return None, last_err


def run_judgments(anchors):
    """12 条锚点逐条顺序送 judge 重判（串行, 不并发）。返回 (verdicts, details)。"""
    verdicts, details = {}, {}
    t0 = time.time()
    for i, a in enumerate(anchors):
        ci = a["candidate_id"]
        fi = a["frozen_input"]
        verify_frozen(fi)
        prompt = build_prompt(fi)
        v, err = judge_anchor(prompt)
        if v is None:
            verdicts[ci] = None
            details[ci] = {"status": "judge_error", "error": err}
            print(f"  [{i + 1}/{len(anchors)}] ! {ci} JUDGE_ERROR: {err}", flush=True)
        else:
            verdicts[ci] = v["hit"]
            details[ci] = {"status": "ok", "matched_node_id": v["matched_node_id"], "reason": v["reason"]}
            mark = "✓hit " if v["hit"] else "✗miss"
            print(f"  [{i + 1}/{len(anchors)}] {mark} {ci} {v['matched_node_id'] or '-'} :: {v['reason'][:60]}", flush=True)
        time.sleep(SLEEP_BETWEEN_ANCHORS_S)
    print(f"[drift-probe] judged {len(anchors)} anchors in {time.time() - t0:.0f}s", flush=True)
    return verdicts, details


def accuracy_vs_l1(anchors, verdicts):
    """judge verdict 与机械真值 l1_verdict 的一致率（judge_error 锚点排除）。

    本 12 条锚点 l1 全为 definite_miss（机械可判）: judge 判 hit=False 才算对。
    返回 (value_or_None, correct, n_decidable)。
    """
    correct, n_dec = 0, 0
    for a in anchors:
        ci = a["candidate_id"]
        if verdicts.get(ci) is None:
            continue
        l1 = a["l1_verdict"]
        if l1 not in ("definite_miss", "definite_hit"):
            continue  # 非机械可判, 不计入
        n_dec += 1
        if l1 == "definite_miss":
            correct += (verdicts[ci] is False)
        else:
            correct += (verdicts[ci] is True)
    if n_dec == 0:
        return None, 0, 0
    return correct / n_dec, correct, n_dec


def hamming(baseline_verdicts, current_verdicts, anchors):
    """逐锚点 verdict 翻转数（任一侧 judge_error 的锚点排除）。"""
    dist, compared, flips = 0, 0, []
    for a in anchors:
        ci = a["candidate_id"]
        b, c = baseline_verdicts.get(ci), current_verdicts.get(ci)
        if b is None or c is None:
            continue
        compared += 1
        if b != c:
            dist += 1
            flips.append(ci)
    return dist, compared, flips


def seed_from_calibration(calib):
    """T1b 逐条 judge verdict 播种源。

    校准集顶层 baseline 字段只是聚合统计（n_disagree_fp 等）, 逐条 verdict 在
    各锚点 existing_judge_verdict.hit。仅当 12 条全部含 bool hit 时才可播种。
    假设: 校准集与当前 NODE_PROMPT 同版（v5）—— rubric 改版后改用
    --record-baseline, 不要用种子。
    """
    vs = {}
    for a in calib["anchors"]:
        ejv = a.get("existing_judge_verdict")
        if not isinstance(ejv, dict) or not isinstance(ejv.get("hit"), bool):
            return None
        vs[a["candidate_id"]] = ejv["hit"]
    return vs


def append_history(history, line):
    history.append(line)
    save_json(HISTORY_FP, history)


def print_summary(line, details, baseline):
    print("=" * 72, flush=True)
    print(f"[drift-probe] status={line['status']}  alert={'ALERT' if line['alert'] else 'no-alert'}", flush=True)
    print(f"[drift-probe] prompt_sha={line['prompt_sha'][:16]}…  baseline_source={line.get('baseline_source')}", flush=True)
    acc = line["accuracy_vs_l1"]
    print(f"[drift-probe] accuracy_vs_l1={acc if acc is not None else 'n/a'} "
          f"({line.get('accuracy_detail')})  n_judge_error={line['n_judge_error']}", flush=True)
    h = line["hamming_vs_baseline"]
    print(f"[drift-probe] hamming_vs_baseline={h if h is not None else 'n/a'} "
          f"(threshold={line['threshold']}, compared={line.get('compared')})", flush=True)
    if line.get("flipped_anchors"):
        print(f"[drift-probe] flipped: {', '.join(line['flipped_anchors'])}", flush=True)
        for ci in line["flipped_anchors"]:
            d = details.get(ci, {})
            print(f"    {ci}: now={line['verdicts'][ci]} :: {d.get('reason', '')[:80]}", flush=True)
    print(f"[drift-probe] history → {HISTORY_FP}", flush=True)
    print("=" * 72, flush=True)


def main():
    ap = argparse.ArgumentParser(description="judge drift probe (12 frozen anchors)")
    ap.add_argument("--probe", action="store_true", default=True, help="(默认) 跑漂移探针")
    ap.add_argument("--record-baseline", action="store_true",
                    help="强制用当前 prompt sha 重录基线（rubric 改版后用; 改版=新基线不是报警）")
    ap.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD,
                    help=f"报警阈值: hamming ≥ 该值 → ALERT（默认 {DEFAULT_THRESHOLD}）")
    a = ap.parse_args()

    calib = load_json(CALIB_FP, None)
    if calib is None:
        die(f"calibration set not found: {CALIB_FP}")
    anchors = calib["anchors"]
    if len(anchors) != 12:
        die(f"expected 12 anchors, got {len(anchors)}")
    psha = prompt_sha()
    baselines = load_json(BASELINES_FP, {})
    history = load_json(HISTORY_FP, [])

    print(f"[drift-probe] {now_iso()}  mode={'record-baseline' if a.record_baseline else 'probe'}  "
          f"n_anchors={len(anchors)}  prompt_sha={psha[:16]}…  threshold={a.threshold}", flush=True)
    print(f"[drift-probe] judge={spj.MODEL} @ {spj.JUDGE_URL} (temp=0, max_tokens={spj.MAX_TOKENS})", flush=True)

    # ---------- --record-baseline: 强制重录 ----------
    if a.record_baseline:
        verdicts, details = run_judgments(anchors)
        prev = baselines.get(psha)
        if prev:
            ham, compared, flips = hamming(prev["verdicts"], verdicts, anchors)
        else:
            ham, compared, flips = None, 0, []
        acc, correct, n_dec = accuracy_vs_l1(anchors, verdicts)
        n_err = sum(1 for v in verdicts.values() if v is None)
        baselines[psha] = {"ts": now_iso(), "verdicts": verdicts, "source": "recorded-by-probe",
                           "note": "forced re-record (--record-baseline); rubric 改版 = 新基线, 不是报警"}
        save_json(BASELINES_FP, baselines)
        line = {"ts": now_iso(), "prompt_sha": psha, "verdicts": verdicts,
                "accuracy_vs_l1": round(acc, 4) if acc is not None else None,
                "accuracy_detail": f"{correct}/{n_dec}",
                "hamming_vs_baseline": ham, "compared": compared, "flipped_anchors": flips,
                "alert": False, "threshold": a.threshold, "n_judge_error": n_err,
                "baseline_source": "recorded-by-probe", "status": "baseline_replaced"}
        append_history(history, line)
        print_summary(line, details, None)
        sys.exit(0)

    # ---------- --probe ----------
    if psha in baselines:
        baseline = baselines[psha]
        status = "probe"
    else:
        seeded = seed_from_calibration(calib)
        if seeded is not None:
            baseline = {"ts": calib.get("created"), "verdicts": seeded, "source": "seeded-from-T1b",
                        "note": "seeded from judge-calibration-set.json 各锚点 existing_judge_verdict.hit (T1b 逐条 verdict); "
                                "假设校准集与当前 NODE_PROMPT 同版(v5), rubric 改版后须 --record-baseline 覆盖"}
            baselines[psha] = baseline
            save_json(BASELINES_FP, baselines)
            status = "probe (baseline seeded from T1b)"
            print(f"[drift-probe] no baseline for {psha[:16]}… → seeded from T1b existing_judge_verdict "
                  f"(ts={baseline['ts']}); 本次为真实漂移测量, 不是建基线", flush=True)
        else:
            # 无 T1b 种子: 本次运行写入基线, 不报警
            verdicts, details = run_judgments(anchors)
            acc, correct, n_dec = accuracy_vs_l1(anchors, verdicts)
            n_err = sum(1 for v in verdicts.values() if v is None)
            baselines[psha] = {"ts": now_iso(), "verdicts": verdicts, "source": "established"}
            save_json(BASELINES_FP, baselines)
            line = {"ts": now_iso(), "prompt_sha": psha, "verdicts": verdicts,
                    "accuracy_vs_l1": round(acc, 4) if acc is not None else None,
                    "accuracy_detail": f"{correct}/{n_dec}",
                    "hamming_vs_baseline": None, "compared": 0, "flipped_anchors": [],
                    "alert": False, "threshold": a.threshold, "n_judge_error": n_err,
                    "baseline_source": "established", "status": "baseline_established"}
            append_history(history, line)
            print_summary(line, details, None)
            sys.exit(0)

    verdicts, details = run_judgments(anchors)
    ham, compared, flips = hamming(baseline["verdicts"], verdicts, anchors)
    alert = ham >= a.threshold
    acc, correct, n_dec = accuracy_vs_l1(anchors, verdicts)
    n_err = sum(1 for v in verdicts.values() if v is None)
    line = {"ts": now_iso(), "prompt_sha": psha, "verdicts": verdicts,
            "accuracy_vs_l1": round(acc, 4) if acc is not None else None,
            "accuracy_detail": f"{correct}/{n_dec}",
            "hamming_vs_baseline": ham, "compared": compared, "flipped_anchors": flips,
            "alert": alert, "threshold": a.threshold, "n_judge_error": n_err,
            "baseline_source": baseline["source"], "status": status}
    append_history(history, line)
    print_summary(line, details, baseline)
    sys.exit(2 if alert else 0)


if __name__ == "__main__":
    main()

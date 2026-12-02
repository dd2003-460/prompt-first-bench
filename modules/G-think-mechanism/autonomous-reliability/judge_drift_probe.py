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
  python3 judge_drift_probe.py --prompt-source v5 # T2c: prompt 版本开关（默认 v6, v5 保留回滚）
  python3 judge_drift_probe.py --calibrate       # T2b: 离线算 Lee-Lab 校正层 (0 LLM)
                                                  # (q0/q1 从校准集重算, p 默认取
                                                  # 输入2 rubric-v6-analysis.json 的
                                                  # hits_v6/n_judgments, 不调 judge 端点)

报警判据（T2b 后, 两道都报并标注触发者）:
  1. hamming ≥ 阈值 (默认 3/12) → 第二道（诊断量, 保留原判据, 不删不改）
  2. 本次 theta CI 下界 < 基线 theta（锚定值, 写进回执）→ 第一道（统计校正, 真漂移）
  校正层不可用（q1 无定义 / q0 无定义 / q0+q1<=1 / scipy 缺失 / 基线无 theta 字段）→ 只报 hamming。

退出码: 0 = 正常/无报警/建基线; 2 = ALERT（任一判据触发）; 1 = 输入/运行错误。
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
# 输入 2: judge 判命中率 p 的来源 (T2b 校正层, 只读, 不改)
RUBRIC_FP = "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/mechanical-judgment/rubric-v6-analysis.json"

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
PROMPT_SOURCE = "v6"  # 由 main() 的 --prompt-source 覆盖（v5 保留回滚用）


# ---- T2c: v6 prompt 模板（来源: rejudge_rubric_v6.py, 2026-12-02 生产 judge 已切 v6）----
# 构造逻辑与 rejudge_rubric_v6.mk_prompt 逐字一致（OLD_SEG_END + ADDITIVE 追加式条款,
# 不删原句）; 常量在此复制并注明来源, 不修改 rejudge_rubric_v6.py 本身。
# 调用/解析仍复用 spj.judge_call / spj.parse_verdict（端点/模型/temp/max_tokens 与 v6 脚本一致）。
V6_OLD_SEG_END = """**方向一致性必须**：数值方向相反、结论与 gold 核心主张矛盾（包括与 gold 卡片中标注的已核验事实矛盾）= 未覆盖，并在 reason 中指出矛盾。"""
V6_ADDITIVE = """**定量锚一致性（追加条款）**：若 gold 节点标签中含明确定量值（百分比/数值/倍数/档位），则覆盖要求模型输出给出与之兼容的定量内容（相同值、等价换算、或不矛盾的机制推导）；仅方向一致而无任何定量内容 = 未覆盖。若 gold 标签不含定量值（纯机制/结构主张），则按上述原有口径判定。"""
assert V6_OLD_SEG_END in spj.NODE_PROMPT and spj.NODE_PROMPT.count(V6_OLD_SEG_END) == 1, \
    "v6 模板构造前提破坏: OLD_SEG_END 在 NODE_PROMPT 中不存在或不唯一"
NODE_PROMPT_V6 = spj.NODE_PROMPT.replace(V6_OLD_SEG_END, V6_OLD_SEG_END + "\n" + V6_ADDITIVE)


def node_prompt_template(src):
    """prompt 模板字符串: v5 = spj.NODE_PROMPT（原版）; v6 = 追加定量锚一致性条款."""
    if src == "v6":
        return NODE_PROMPT_V6
    if src == "v5":
        return spj.NODE_PROMPT
    die(f"unknown --prompt-source: {src} (v5|v6)")


def now_iso():
    return datetime.now(CST).isoformat(timespec="seconds")


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def prompt_sha(src=None):
    """prompt 版本 = sha256(prompt 模板字符串)（格式化前的模板）.

    src=None → 用模块级 PROMPT_SOURCE（main 解析 --prompt-source 后设置）。
    """
    return sha256_text(node_prompt_template(PROMPT_SOURCE if src is None else src))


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
    """从 frozen_input 逐字节重建 judge prompt（v5 或 v6, 由 --prompt-source 定）。

    kind 用 score_per_node_judge.parse_gold_nodes 的同一谓词
    （'split' in label）作用于冻结的 label —— 与 v5 当时的推导完全一致,
    不依赖 gold 树现状（树可能被 v6 改动）。card 直接用冻结值
    （校准集 note: 已与 v5 judge prompt 输入一致, 含占位符替换）。
    v6 仅替换模板（追加定量锚一致性条款）, 格式化字段与 v5 相同。
    """
    label = fi["gold_claim"]
    kind = "split" if "split" in label else "leaf"
    return node_prompt_template(PROMPT_SOURCE).format(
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


# ============================================================================
# T2b: Lee-Lab 诊断试验校正层 (arXiv 2511.21140, UW-Madison-Lee-Lab/LLM-judge-reporting)
#
# 把 LLM-judge 当诊断试验: judge 的 hit/miss 判定本身有假阴/假阳 (q1/q0),
# 裸命中率 p 是有偏的。用 2x2 混淆矩阵校正出无偏真值命中率 theta:
#
#   theta = (p + q0 - 1) / (q0 + q1 - 1)
#
#   p  = 测试集上 judge 判 hit 的比例 (本次运行)
#   q0 = 特异度 = Pr(judge 判 miss | 真 miss)  (校准集 m0 个真 miss 锚点)
#   q1 = 敏感度 = Pr(judge 判 hit  | 真 hit)   (校准集 m1 个真 hit 锚点)
#
# 前提: q0 + q1 > 1 (judge 优于随机), 否则分母 <= 0, theta 无定义。
#
# 置信区间: Lee-Lab confidence_interval (平滑插值法, 同时计入测试集 n 与
# 校准集 m0/m1 的不确定性): 对 p/q0/q1 各加平滑, 再一阶 delta 近似 + 二阶
# 修正项 dth, 95% CI = clip(θ + dth ± z·SE)。两函数逐字抄自 Lee-Lab 源码
# (leelab-calibration.py, 48 行, 含 clip/point_estimator/confidence_interval),
# 不自己改公式。CI 函数依赖 scipy.stats.norm (缺失时校正层降级, 不硬算)。
#
# 退化情形 (本校准集当前状态): 12 锚点全是"可疑"边缘案例, 机械真值全为
# definite_miss (m0=12, m1=0)。此时 q1 无定义 (0/0), q0+q1 无法验证 >1,
# theta 无定义 → 校正层如实报告并退回 Hamming-only 报警 (见任务书硬约束)。
# 一旦 T6 扩充锚点加入真 hit 条目 (m1>0) 且 q0+q1>1, 校正层自动启用。
# ============================================================================
# ---- Lee-Lab 两函数 (逐字抄自 leelab-calibration.py, 48 行, 不自己改公式) ----
from math import sqrt  # noqa: E402
try:
    from scipy.stats import norm  # noqa: E402
    import numpy as np  # noqa: E402
    HAS_SCIPY = True
except ImportError:  # scipy 缺失 → 校正层降级 (point_estimator 仍可算, CI 不可算)
    HAS_SCIPY = False


def leelab_clip(x, low=0.0, high=1.0):
    return max(low, min(high, x))


def leelab_point_estimator(p, q0, q1):
    """Compute the bias-adjusted point estimate.

    Args:
        p: Proportion judged "correct" on test set (Pr(Predict = correct)).
        q0: Specificity (Pr(Predict = incorrect | True = incorrect)).
        q1: Sensitivity (Pr(Predict = correct | True = correct)).
    Returns:
        float in [0, 1]
    """
    assert 0 <= p <= 1, "p must be in [0, 1]"
    assert 0 <= q0 <= 1, "q0 must be in [0, 1]"
    assert 0 <= q1 <= 1, "q1 must be in [0, 1]"

    th = (p + q0 - 1) / (q0 + q1 - 1)
    return leelab_clip(th)


def leelab_confidence_interval(p, q0, q1, n, m0, m1, alpha=0.05):
    """Compute the adjusted (1 - alpha) confidence interval.

    Uses a plug-in approach with smoothing to reflect uncertainty from
    both the test set (p) and the calibration set (q0, q1).
    """
    assert 0 <= alpha <= 1, "alpha must be in [0, 1]"
    assert 0 <= p <= 1, "p must be in [0, 1]"
    assert 0 <= q0 <= 1, "q0 must be in [0, 1]"
    assert 0 <= q1 <= 1, "q1 must be in [0, 1]"
    assert isinstance(n, (int, np.integer)) and n > 0, "n must be a positive integer"
    assert isinstance(m0, (int, np.integer)) and m0 > 0, "m0 must be a positive integer"
    assert isinstance(m1, (int, np.integer)) and m1 > 0, "m1 must be a positive integer"

    z = norm.ppf(1 - alpha / 2)
    p, q0, q1 = (n*p + z**2/2)/(n + z**2), (m0*q0 + 1)/(m0 + 2), (m1*q1 + 1)/(m1 + 2)
    n, m0, m1 = n+z**2, m0+2, m1+2
    th = (p + q0 - 1)/(q0 + q1 - 1)
    dth = 2*z**2 * (-(1-th)*q0*(1-q0)/m0 + th*q1*(1-q1)/m1)
    se = sqrt(p*(1-p)/n + (1-th)**2*q0*(1-q0)/m0 + th**2*q1*(1-q1)/m1) / (q0+q1-1)
    return leelab_clip(th + dth - z*se), leelab_clip(th + dth + z*se)


def load_p_from_rubric(fp=RUBRIC_FP):
    """输入 2: p = judge 判 hit 比例 = hits_v6 / n_judgments (只读, 不改)。

    返回 (p, n, source_str) 或 (None, None, reason)。
    """
    if not os.path.exists(fp):
        return None, None, f"rubric 文件不存在: {fp}"
    try:
        with open(fp, encoding="utf-8") as f:
            d = json.load(f)
        n = int(d["n_judgments"])
        hv6 = int(d["hits_v6"])
        if n <= 0:
            return None, None, f"n_judgments 非法: {n}"
        return hv6 / n, n, f"{os.path.basename(fp)} hits_v6/n_judgments = {hv6}/{n}"
    except (ValueError, KeyError, TypeError, OSError) as e:
        return None, None, f"rubric 解析失败: {e.__class__.__name__}: {e}"


def calibration_matrix(anchors):
    """从校准集重算 2x2 混淆矩阵 (机械真值 × existing_judge_verdict)。

    真值 = mechanical_truth.any_key_value_present (bool, 机械在场=真 hit);
    judge = existing_judge_verdict.hit (bool)。q0/q1 必须从这里重算, 不硬编码。
    返回 dict: {TP, FP, TN, FN, m0, m1, q0, q1, premise_ok, detail[]}
    m0 = 真 miss 数 (FP+TN), m1 = 真 hit 数 (TP+FN)。
    q0 = TN/m0 (m0>0 时), q1 = TP/m1 (m1>0 时, 否则 None)。
    premise_ok = q0+q1 > 1 (两值都存在时才可判)。
    """
    TP = FP = TN = FN = 0
    detail = []
    for a in anchors:
        ci = a["candidate_id"]
        truth_hit = bool(a["mechanical_truth"]["any_key_value_present"])
        ejv = a.get("existing_judge_verdict")
        jh = bool(ejv["hit"]) if isinstance(ejv, dict) and isinstance(ejv.get("hit"), bool) else None
        if jh is None:
            detail.append((ci, truth_hit, None, "judge_na"))
            continue
        if truth_hit and jh:
            cell, TP = "TP", TP + 1
        elif truth_hit and not jh:
            cell, FN = "FN", FN + 1
        elif not truth_hit and jh:
            cell, FP = "FP", FP + 1
        else:
            cell, TN = "TN", TN + 1
        detail.append((ci, truth_hit, jh, cell))
    m0 = FP + TN
    m1 = TP + FN
    q0 = (TN / m0) if m0 > 0 else None
    q1 = (TP / m1) if m1 > 0 else None
    premise_ok = (q0 is not None and q1 is not None and (q0 + q1) > 1.0)
    return {"TP": TP, "FP": FP, "TN": TN, "FN": FN, "m0": m0, "m1": m1,
            "q0": q0, "q1": q1, "premise_ok": premise_ok, "detail": detail}


def leelab_block(anchors, p, n):
    """T2b 校正层主入口: 重算 q0/q1 + 套 Lee-Lab 公式 → theta + CI。

    p = judge 判 hit 比例 (n 条测试判定); q0/q1 从 anchors 重算。
    返回 dict:
      status ∈ {ok, undefined_q1, undefined_q0, premise_fail, no_scipy}
      ok: 附 theta/lo/hi + q0/q1/m0/m1/2x2
      undefined_q1: m1=0 (无真 hit 锚点), q1 无定义, 不硬算 theta
      undefined_q0: m0=0 (无真 miss 锚点), q0 无定义, 不硬算 theta
      premise_fail: q0+q1 <= 1 (judge 不优于随机), 公式前提不成立
      no_scipy: scipy 缺失, CI 不可算 (theta 点估计仍可算)
    注: 逐字 Lee-Lab confidence_interval 只返回 (lo, hi), 不暴露 se; 本块不硬造 se。
    """
    cm = calibration_matrix(anchors)
    block = {"status": None, "matrix": cm, "p": p, "n": n}
    if cm["q1"] is None:
        block["status"] = "undefined_q1"
        block["note"] = (f"m1=0 (校准集无真 hit 锚点) → q1 无定义 (0/0), "
                         f"theta 公式不适用; 报警退回 Hamming-only。T6 扩充真 hit 锚点后自动启用。")
        return block
    if cm["q0"] is None:
        block["status"] = "undefined_q0"
        block["note"] = (f"m0=0 (校准集无真 miss 锚点) → q0 无定义 (0/0), "
                         f"theta 公式不适用; 报警退回 Hamming-only。")
        return block
    if not cm["premise_ok"]:
        block["status"] = "premise_fail"
        block["note"] = (f"q0+q1={cm['q0'] + cm['q1']:.4f} <= 1 (judge 不优于随机) → "
                         f"theta 公式前提不成立, 不硬算; 报警退回 Hamming-only。")
        return block
    # 到此 q0/q1 均有定义且 q0+q1>1, m0/m1 均 >0, 可套 Lee-Lab 公式
    th = leelab_point_estimator(p, cm["q0"], cm["q1"])
    if not HAS_SCIPY:
        block.update({"status": "no_scipy", "theta": th, "lo": None, "hi": None,
                      "note": "scipy 缺失 → Lee-Lab confidence_interval 不可算; "
                              "theta 点估计已给出, 报警退回 Hamming-only。"})
        return block
    lo, hi = leelab_confidence_interval(p, cm["q0"], cm["q1"], n, cm["m0"], cm["m1"], 0.05)
    block.update({"status": "ok", "theta": th, "lo": lo, "hi": hi})
    return block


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


def hit_rate(verdicts):
    """judge 判 hit 比例 p (judge_error 锚点排除)。返回 (p, n_hit, n_valid) 或 (None,0,0)。"""
    valid = [v for v in verdicts.values() if v is not None]
    if not valid:
        return None, 0, 0
    nh = sum(1 for v in valid if v)
    return nh / len(valid), nh, len(valid)


def baseline_theta_block(baseline):
    """基线 theta ± CI: 优先用基线记录的 theta 字段（向后兼容: 旧基线无该字段 → None）。

    基线记录格式 {theta, lo, hi, se, p, n, q0, q1, m0, m1, status}（T2b 起写入）。
    """
    tb = baseline.get("theta") if isinstance(baseline, dict) else None
    if not isinstance(tb, dict) or tb.get("status") != "ok" or tb.get("theta") is None:
        return None
    return tb


def decide_alerts(ham, threshold, cur_tb, base_tb):
    """T2b 双判据: 两道都算, 标注触发者。

    trig_hamming: hamming ≥ 阈值（第二道, 诊断量, 保留原判据, 不删不改）。
    trig_theta: 本次 theta CI 下界 < 基线 theta（锚定值, 第一道, 统计校正）。
      基线 theta = 本次算出并写进回执的锚定值; 后续 run 的 CI 下界跌破它才报警。
    校正层任一不可用（cur_tb/base_tb 为 None）→ trig_theta=False, 只报 hamming。
    返回 (alert, trig_hamming, trig_theta, reason_str)。
    """
    trig_h = (ham is not None and ham >= threshold)
    trig_t = False
    reasons = []
    if cur_tb is not None and base_tb is not None:
        trig_t = cur_tb["lo"] < base_tb["theta"]
        if trig_t:
            reasons.append(f"theta_CI_lo {cur_tb['lo']:.4f} < baseline_theta {base_tb['theta']:.4f}")
    if trig_h:
        reasons.append(f"hamming {ham} >= threshold {threshold}")
    alert = trig_h or trig_t
    reason = "; ".join(reasons) if reasons else "none"
    return alert, trig_h, trig_t, reason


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
    # ---- T2b Lee-Lab 校正层 ----
    tb = line.get("theta")
    if tb is not None:
        if tb.get("status") == "ok":
            m = tb["matrix"]
            print(f"[drift-probe] T2b theta={tb['theta']:.4f} 95%CI[{tb['lo']:.4f},{tb['hi']:.4f}] "
                  f"(p={tb['p']:.4f} n={tb['n']}, q0={m['q0']:.4f} q1={m['q1']:.4f} "
                  f"m0={m['m0']} m1={m['m1']}; Lee-Lab 逐字公式)", flush=True)
            bt = baseline_theta_block(baseline) if baseline else None
            if bt is not None:
                print(f"[drift-probe] T2b baseline_theta={bt['theta']:.4f} 95%CI[{bt['lo']:.4f},{bt['hi']:.4f}]", flush=True)
                print(f"[drift-probe] T2b alert: trig_theta={line.get('trig_theta')} trig_hamming={line.get('trig_hamming')}", flush=True)
            else:
                print("[drift-probe] T2b baseline 无 theta 字段 → 只报 hamming (向后兼容)", flush=True)
        else:
            print(f"[drift-probe] T2b 校正层不可用: {tb['status']} → 只报 hamming", flush=True)
            if tb.get("note"):
                print(f"[drift-probe]   {tb['note']}", flush=True)
            m = tb["matrix"]
            q1s = f"{m['q1']:.4f}" if m["q1"] is not None else "n/a"
            q0s = f"{m['q0']:.4f}" if m["q0"] is not None else "n/a"
            print(f"[drift-probe]   2x2: TP={m['TP']} FP={m['FP']} TN={m['TN']} FN={m['FN']} "
                  f"m0={m['m0']} m1={m['m1']} q0={q0s} q1={q1s}", flush=True)
    print(f"[drift-probe] history → {HISTORY_FP}", flush=True)
    print("=" * 72, flush=True)


def main():
    ap = argparse.ArgumentParser(description="judge drift probe (12 frozen anchors)")
    ap.add_argument("--probe", action="store_true", default=True, help="(默认) 跑漂移探针")
    ap.add_argument("--record-baseline", action="store_true",
                    help="强制用当前 prompt sha 重录基线（rubric 改版后用; 改版=新基线不是报警）")
    ap.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD,
                    help=f"报警阈值: hamming ≥ 该值 → ALERT（默认 {DEFAULT_THRESHOLD}）")
    ap.add_argument("--prompt-source", choices=["v5", "v6"], default="v6",
                    help="T2c: judge prompt 版本（默认 v6 = 生产 rejudge_rubric_v6 追加条款; "
                         "v5 = 原版 NODE_PROMPT, 保留回滚用）")
    ap.add_argument("--calibrate", action="store_true",
                    help="T2b: 离线算 Lee-Lab 校正层 (不调 judge 端点, 不写基线/历史)。"
                         "p 默认取校准集 existing_judge_verdict 当前水位, 可用 --p 覆盖; "
                         "n 默认 = 有效锚点数, 可用 --n 覆盖。")
    ap.add_argument("--p", type=float, default=None, metavar="P",
                    help="--calibrate 用: 指定 judge 判 hit 比例 p (0-1), 覆盖校准集水位")
    ap.add_argument("--n", type=int, default=None, metavar="N",
                    help="--calibrate 用: 指定测试集大小 n (p 的分母), 默认 = 有效锚点数")
    a = ap.parse_args()
    global PROMPT_SOURCE
    PROMPT_SOURCE = a.prompt_source

    calib = load_json(CALIB_FP, None)
    if calib is None:
        die(f"calibration set not found: {CALIB_FP}")
    anchors = calib["anchors"]
    # T6 (2026-12-03): 锚点集从 12 扩到 20 (v2, 补 8 个真 hit 锚点)。
    # 原硬校验 ==12 会让 v2 在任何模式下中止; 放宽为 >=12 (12 = v1 下限,
    # 少于 12 仍是异常状态, 保留 die)。
    if len(anchors) < 12:
        die(f"expected >= 12 anchors, got {len(anchors)}")

    # ---------- --calibrate: 离线校正层 (不调端点) ----------
    if a.calibrate:
        if a.p is not None:
            p, n = a.p, (a.n if a.n is not None else 440)
            p_src = f"--p {a.p} (显式传入)"
        elif a.n is not None:
            # 显式给了 n 但未给 p → 沿用旧行为 (校准集 existing_judge_verdict 当前水位)
            valid = [a_["existing_judge_verdict"]["hit"] for a_ in anchors
                     if isinstance(a_.get("existing_judge_verdict"), dict)
                     and isinstance(a_["existing_judge_verdict"].get("hit"), bool)]
            if not valid:
                die("calibrate: 校准集无有效 existing_judge_verdict, p 不可算")
            p = sum(valid) / len(valid)
            n = a.n
            p_src = f"existing_judge_verdict 当前水位 ({sum(valid)}/{len(valid)})"
        else:
            # T2b 默认: p = 输入 2 (rubric-v6-analysis.json) hits_v6/n_judgments
            p, n, p_src = load_p_from_rubric()
            if p is None:
                die(f"calibrate: 输入 2 不可用 → {p_src}")
        block = leelab_block(anchors, p, n)
        m = block["matrix"]
        # ---- 0-LLM Hamming 诊断量 (不重判, 只读已有判定数据 vs 最新基线) ----
        cur_verdicts = {a_["candidate_id"]: a_["existing_judge_verdict"]["hit"]
                        for a_ in anchors
                        if isinstance(a_.get("existing_judge_verdict"), dict)
                        and isinstance(a_["existing_judge_verdict"].get("hit"), bool)}
        baselines_cal = load_json(BASELINES_FP, {})
        latest_bl = None
        if baselines_cal:
            latest_bl = max(baselines_cal.values(), key=lambda b: b.get("ts", ""))
        if latest_bl is not None:
            ham_c, compared_c, flips_c = hamming(latest_bl["verdicts"], cur_verdicts, anchors)
        else:
            ham_c, compared_c, flips_c = None, 0, []
        print("=" * 72, flush=True)
        print(f"[drift-probe] T2b --calibrate  {now_iso()}", flush=True)
        print(f"[drift-probe] p={p:.4f} (n={n}, source: {p_src})", flush=True)
        q1s = f"{m['q1']:.4f}" if m["q1"] is not None else "n/a (m1=0, 0/0)"
        q0s = f"{m['q0']:.4f}" if m["q0"] is not None else "n/a (m0=0, 0/0)"
        print(f"[drift-probe] 2x2: TP={m['TP']} FP={m['FP']} TN={m['TN']} FN={m['FN']}  "
              f"m0={m['m0']} m1={m['m1']}", flush=True)
        print(f"[drift-probe] q0(特异度)={q0s}  q1(敏感度)={q1s}  "
              f"q0+q1>{'1 ✓' if m['premise_ok'] else '1 ✗/不可判'}", flush=True)
        if block["status"] == "ok":
            print(f"[drift-probe] theta={block['theta']:.4f}  95%CI[{block['lo']:.4f},{block['hi']:.4f}]  "
                  f"(Lee-Lab point_estimator + confidence_interval, 逐字公式)", flush=True)
        else:
            print(f"[drift-probe] theta=UNDEFINED ({block['status']})  → 报警退回 Hamming-only", flush=True)
            print(f"[drift-probe] {block['note']}", flush=True)
        ham_s = ham_c if ham_c is not None else "n/a (无基线)"
        print(f"[drift-probe] Hamming 诊断量 (0-LLM, vs 最新基线 {latest_bl.get('ts','?') if latest_bl else '?'}): "
              f"ham={ham_s} (threshold={a.threshold}, compared={compared_c})", flush=True)
        if flips_c:
            print(f"[drift-probe] flipped: {', '.join(flips_c)}", flush=True)
        print("=" * 72, flush=True)
        sys.exit(0)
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
    acc, correct, n_dec = accuracy_vs_l1(anchors, verdicts)
    n_err = sum(1 for v in verdicts.values() if v is None)
    # ---- T2b Lee-Lab 校正层: p = 本次 judge 判 hit 比例 (n 条有效判定) ----
    p, n_hit, n_valid = hit_rate(verdicts)
    if p is not None:
        t2b = leelab_block(calib["anchors"], p, n_valid)
    else:
        t2b = {"status": "no_valid_verdicts", "note": "无有效判定, p 不可算",
               "matrix": calibration_matrix(calib["anchors"]), "p": None, "n": 0}
    base_tb = baseline_theta_block(baseline)
    alert, trig_h, trig_t, reason = decide_alerts(
        ham, a.threshold, t2b if t2b.get("status") == "ok" else None, base_tb)
    line = {"ts": now_iso(), "prompt_sha": psha, "verdicts": verdicts,
            "accuracy_vs_l1": round(acc, 4) if acc is not None else None,
            "accuracy_detail": f"{correct}/{n_dec}",
            "hamming_vs_baseline": ham, "compared": compared, "flipped_anchors": flips,
            "alert": alert, "threshold": a.threshold, "n_judge_error": n_err,
            "trig_theta": trig_t, "trig_hamming": trig_h, "alert_reason": reason,
            "theta": t2b,
            "baseline_source": baseline["source"], "status": status}
    append_history(history, line)
    print_summary(line, details, baseline)
    sys.exit(2 if alert else 0)


if __name__ == "__main__":
    main()

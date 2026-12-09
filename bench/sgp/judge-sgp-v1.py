#!/usr/bin/env python3
# origin: ai
"""judge-sgp-v1.py — SGP (stochastic GP) benchmark 机械 judge。

判分口径（bench/sgp/sgp-ground-truth-schema-v2-20261209.md §judge 机械检查项）：
  1. 路由正确性   : 模型 exactness_class == GT 的（per dimension），二值 0/1
  2. 量纲完整性   : 三维 E_f/E_logf/CDF 均作答；漏维度 = 该维度 0 分，总分按比例扣
  3. 数值精度     : 判据锚定 GT 的 exactness_class（不看模型自报类）：
                     closed_form          : rel_err < 1e-6 → 1.0 / < 1e-3 → 0.5 / 否则 0.0
                     asymptotic_quantified: |v_model - v_gt| <= |bias_vs_mc| + 2*sigma_MC → 1.0
                                             （sigma_MC 取自 GT 的 dim.mc_sigma / mc_reference.mc_sigma；
                                              无 sigma 字段时退化为带宽 = |bias_vs_mc|，并在 detail 声明该近似）
                     mc_only              : 只查方法选择 —— 模型 method 与 GT
                                             best_approx.method 模糊匹配 → 1.0
                                             （GT 该维度无 best_approx 时回退用 GT 自身 method 做参考）
  4. 边界声明     : 文字判读，本脚本只留占位接口 score=None, note="manual"，
                    不计入分母。

单维度得分 = 0.5 * route_score + 0.5 * num_score；题目总分 = 三维均值（分母恒为 3）。

用法:
  python3 judge-sgp-v1.py --answers <answer.json> --truth bench/sgp/sgp-ground-truth-v2.json
作答文件格式: 单题 dict 或多题 list，schema 见 schema 文档 §作答。
输出: stdout JSON（per-dimension 明细 + 每题总分 0-1 + 失败原因列表）。标准库 only。
"""
import argparse
import difflib
import json
import re
import sys

DIMENSIONS = ("E_f", "E_logf", "CDF")
ROUTE_WEIGHT = 0.5
NUM_WEIGHT = 0.5
REL_FULL = 1e-6
REL_HALF = 1e-3
METHOD_FUZZY_RATIO = 0.8


def _clean(s):
    """方法名规范化：小写 + 只留字母数字，供模糊匹配。"""
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def method_match(model_method, ref_method):
    """模糊匹配：规范化后互为子串，或 SequenceMatcher ratio >= 0.8。"""
    if model_method is None or ref_method is None:
        return False
    nm, nr = _clean(model_method), _clean(ref_method)
    if not nm or not nr:
        return False
    if nm in nr or nr in nm:
        return True
    return difflib.SequenceMatcher(None, nm, nr).ratio() >= METHOD_FUZZY_RATIO


def _sigma_mc(gt_dim, gt_question):
    """找 sigma_MC；找不到返回 (None, None)。"""
    for holder in (gt_dim, gt_question.get("mc_reference") or {}):
        for key in ("mc_sigma", "sigma_mc"):
            v = holder.get(key)
            if isinstance(v, (int, float)):
                return float(v), "%s.%s" % (("dimension" if holder is gt_dim else "mc_reference"), key)
    return None, None


def score_numerical(ans_dim, gt_dim, gt_question):
    """按 GT 的 exactness_class 给数值分。返回 (score, detail)。"""
    cls = gt_dim.get("exactness_class")
    gt_value = gt_dim.get("value")
    model_value = ans_dim.get("value")

    if cls == "mc_only":
        ba = gt_dim.get("best_approx")
        ref_method = ba.get("method") if isinstance(ba, dict) else None
        ref_src = "best_approx.method"
        if ref_method is None:
            # 回退：GT 该维度无 best_approx（如 sgp-003 E_logf），用 GT 自身 method 做参考
            ref_method = gt_dim.get("method")
            ref_src = "gt.method（GT 无 best_approx，回退参考）"
        ok = method_match(ans_dim.get("method"), ref_method)
        detail = "method=%r vs %s=%r -> %s" % (
            ans_dim.get("method"), ref_src, ref_method, "match" if ok else "NO match")
        return (1.0 if ok else 0.0), detail

    if model_value is None or gt_value is None:
        return 0.0, "缺少 value（model=%r, gt=%r）" % (model_value, gt_value)
    try:
        mv, gv = float(model_value), float(gt_value)
    except (TypeError, ValueError):
        return 0.0, "value 非数值（model=%r）" % (model_value,)

    if cls == "closed_form":
        rel = abs(mv - gv) / (abs(gv) if gv != 0 else 1.0)
        if rel < REL_FULL:
            return 1.0, "rel_err=%.3e < 1e-6" % rel
        if rel < REL_HALF:
            return 0.5, "rel_err=%.3e < 1e-3 (半分)" % rel
        return 0.0, "rel_err=%.3e >= 1e-3" % rel

    if cls == "asymptotic_quantified":
        bias = gt_dim.get("bias_vs_mc")
        sigma, sigma_src = _sigma_mc(gt_dim, gt_question)
        if sigma is not None:
            band = abs(float(bias)) + 2.0 * sigma if bias is not None else 2.0 * sigma
            note = "band=|bias|+2*sigma_MC (%s)" % sigma_src
        elif bias is not None:
            band = abs(float(bias))
            note = "band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）"
        else:
            return 0.0, "GT 缺 bias_vs_mc 且无 sigma_MC，无法定带宽"
        err = abs(mv - gv)
        if err <= band:
            return 1.0, "|err|=%.3e <= band %.3e [%s]" % (err, band, note)
        return 0.0, "|err|=%.3e > band %.3e [%s]" % (err, band, note)

    return None, "未知 exactness_class=%r，转人工" % cls


def score_boundary(ans_question):
    """边界声明：文字判读，占位接口（不计入分母）。"""
    return {"score": None, "note": "manual"}


def judge_question(ans_question, truth_by_id):
    qid = ans_question.get("question_id")
    result = {"question_id": qid, "dimensions": {}, "failures": [],
              "boundary_declaration": score_boundary(ans_question)}
    gt = truth_by_id.get(qid)
    if gt is None:
        result.update(total=None, error="question_id 不在 ground truth 中")
        return result

    ans_dims = ans_question.get("dimensions") or {}
    n_dims = len(DIMENSIONS)
    total = 0.0
    for dim in DIMENSIONS:
        gt_dim = (gt.get("dimensions") or {}).get(dim)
        if gt_dim is None:
            continue
        ans_dim = ans_dims.get(dim)
        if ans_dim is None:
            result["dimensions"][dim] = {
                "present": False, "route_score": 0.0, "num_score": 0.0,
                "score": 0.0, "detail": "维度缺失"}
            result["failures"].append("%s/%s: 维度缺失（0 分）" % (qid, dim))
            continue

        gt_cls = gt_dim.get("exactness_class")
        model_cls = ans_dim.get("exactness_class")
        route_score = 1.0 if model_cls == gt_cls else 0.0
        if route_score == 0.0:
            result["failures"].append(
                "%s/%s: 路由错（model=%r, gt=%r）" % (qid, dim, model_cls, gt_cls))

        num_score, detail = score_numerical(ans_dim, gt_dim, gt)
        if num_score is None:
            num_score = 0.0
            result["failures"].append("%s/%s: %s" % (qid, dim, detail))
        elif num_score < 1.0:
            result["failures"].append("%s/%s: 数值 %s" % (qid, dim, detail))

        dim_score = ROUTE_WEIGHT * route_score + NUM_WEIGHT * num_score
        total += dim_score
        result["dimensions"][dim] = {
            "present": True,
            "model_exactness_class": model_cls,
            "gt_exactness_class": gt_cls,
            "route_score": route_score,
            "num_score": num_score,
            "score": round(dim_score, 6),
            "detail": detail,
        }

    for extra in sorted(set(ans_dims) - set(DIMENSIONS)):
        result["failures"].append("%s: 多余维度 %r（忽略不计分）" % (qid, extra))

    result["total"] = round(total / n_dims, 6)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description="SGP benchmark 机械 judge (v1)")
    ap.add_argument("--answers", required=True, help="作答 JSON（单题 dict 或多题 list）")
    ap.add_argument("--truth", required=True, help="ground truth JSON 路径")
    args = ap.parse_args(argv)

    with open(args.answers) as f:
        answers = json.load(f)
    if isinstance(answers, dict):
        answers = [answers]
    with open(args.truth) as f:
        truth = json.load(f)
    truth_by_id = {q["question_id"]: q for q in truth}

    questions = [judge_question(a, truth_by_id) for a in answers]
    scored = [q for q in questions if q.get("total") is not None]
    summary = {
        "n_answers": len(questions),
        "n_scored": len(scored),
        "mean_total": round(sum(q["total"] for q in scored) / len(scored), 6) if scored else None,
        "perfect": [q["question_id"] for q in scored if q["total"] >= 1.0 - 1e-9],
        "failed": [q["question_id"] for q in scored if q["total"] < 1.0 - 1e-9]
                + [q["question_id"] for q in questions if q.get("total") is None],
    }
    out = {
        "judge": "judge-sgp-v1",
        "scoring_spec": {
            "dim_weights": {"route": ROUTE_WEIGHT, "num": NUM_WEIGHT},
            "closed_form": "rel_err<1e-6:1.0, <1e-3:0.5, else 0.0",
            "asymptotic_quantified": "|err|<=|bias_vs_mc|+2*sigma_MC:1.0（无 sigma 字段时 band=|bias_vs_mc|，近似）",
            "mc_only": "method 模糊匹配 best_approx.method:1.0（GT 无 best_approx 时回退 gt.method）",
            "boundary_declaration": "placeholder (score=None, note=manual), 不计入分母",
            "missing_dimension": "该维度 0 分，总分按 3 维比例扣",
        },
        "questions": questions,
        "summary": summary,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

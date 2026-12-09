#!/usr/bin/env python3
# origin: ai
"""sgp34-two-arm-27b.py — SGP-3b (blind) + SGP-4 (router) 双臂高精度对照 runner。

两臂唯一差异 = system prompt 里有没有路由器规则段；user prompt 两臂一致，
均在 sgp3 原版末尾追加精度指令 "Report every numeric value with at least 8
significant digits."（judge 满分门槛 rel_err<1e-6，首跑只报 4 位小数卡死数值分；
两臂同指令保证 delta 纯归因路由器）。

流程:
  1. 组装两臂 prompt（blind = sgp3 原样 + 精度句；router = sgp3 + 路由器规则段 + 精度句）
  2. 请求本地 vLLM（OpenAI 兼容）@ http://127.0.0.1:8787/v1，temp=0.0，max_tokens=32000
     MTP 特性: reasoning 与 content 共享预算；content 空 → 重试一次，再空标 model_empty_output
     API 失败 → 重试一次，仍失败标 status=api_error 并继续其余题
  3. 模型输出缓存到 ~/.hermes/cache/scratch/sgp34-model-outputs-20261209.json，
     key = "arm|qid"（如 "blind|sgp-001"），每格存完整 attempts 记录，与 sgp3 缓存同构
  4. 两臂各拼一份 answers JSON（P_flip→CDF 映射），各跑一次 judge-sgp-v1.py
  5. 生成 research/sgp34-two-arm-27b.md（prompt 原文 / 逐题逐臂明细 / 两臂分数表 /
     delta 表 / 路由正确率对比 / 观察）

标准库 only。用法: python3 sgp34-two-arm-27b.py
"""
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent            # <repo>/modules/F-theory/idea53-goal/research
REPO_ROOT = HERE.parents[3]                       # <repo>
MODEL = "qwen3.8-27b-mtp"
BASE_URL = "http://127.0.0.1:8787/v1"
CHAT_URL = BASE_URL + "/chat/completions"
MAX_TOKENS = 32000
TEMPERATURE = 0.0
DATE_TAG = "20261209"
CACHE_PATH = Path.home() / ".hermes" / "cache" / "scratch" / "sgp34-model-outputs-20261209.json"
TRUTH_REL = "bench/sgp/sgp-ground-truth-v2.json"
JUDGE_REL = "bench/sgp/judge-sgp-v1.py"

# ---- prompts -------------------------------------------------------------

SYSTEM_BASE = (
    "You are a probabilistic-numerics expert. For each random quantity, determine the "
    "best analytical treatment: classify each requested dimension as one of "
    "(a) closed_form (exact analytic formula exists), "
    "(b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or "
    "(c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). "
    "Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate."
)

ROUTING_RULES = (
    "ROUTING RULES (apply mechanically to the expression tree): "
    "1. Compute E[f] by linearity whenever possible: for any sum of terms, E[f] = sum of E[term]; "
    "for a product of independent lognormals X_i=exp(Z_i), E[product]=exp(sum mu_i + sum sigma_i^2/2) exactly. "
    "These are exact closed forms. "
    "2. E[log f]: exact iff log f is a linear combination of the Z_i (i.e. f is a pure product/quotient of the X_i, "
    "possibly scaled); then E[log f]=sum of signed mu_i exactly. Otherwise use a 2nd-order delta-method "
    "approximation and label it asymptotic_quantified. "
    "3. CDF of f: exact closed form only for pure products/quotients of lognormals (log f is Gaussian) and for "
    "max/min of independent normals via the product of marginal CDFs; otherwise label mc_only (a fitted-distribution "
    "or MC route) and give the median anchor value_at_c. "
    "4. Mixed trees (products inside sums or vice versa): classify EACH dimension separately by the rules above "
    "- a product subtree being exact does NOT make the whole tree exact."
)

PRECISION_LINE = "Report every numeric value with at least 8 significant digits."

ARM_SYSTEMS = {
    "blind": SYSTEM_BASE,
    "router": SYSTEM_BASE + "\n\n" + ROUTING_RULES,
}

SCHEMA_HINT = (
    '{"E_f":{"exactness_class":"...","value":...,"method":"short name"}, '
    '"E_logf":{...}, '
    '"CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}}'
    ' (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1))'
)

QUESTIONS = [
    {"qid": "sgp-001", "expr": "X1+X2+X3",   "mu": [0, 0.5, -0.3], "sym": "f"},
    {"qid": "sgp-002", "expr": "X1*X2/X3",   "mu": [0, 0.5, -0.3], "sym": "f"},
    {"qid": "sgp-003", "expr": "max(X1,X2)", "mu": [0, 0.5],       "sym": "f"},
    {"qid": "sgp-004", "expr": "X1+X2+X3",   "mu": [0, 0, 0],      "sym": "f"},
    {"qid": "sgp-005", "expr": "X1*X2+X3",   "mu": [0, 0.5, -0.3], "sym": "f"},
    {"qid": "sgp-006", "expr": "X1*X2/X3",   "mu": [0, 0.5, -0.3], "sym": "t"},
]


def fmt_num(x):
    return str(int(x)) if float(x) == int(x) else str(x)


def build_user_prompt(q):
    """sgp3 原版 user prompt + 末尾追加精度指令（两臂共用，一字不差）。"""
    mu_str = "[" + ", ".join(fmt_num(x) for x in q["mu"]) + "]"
    sym = q["sym"]
    base = (
        "Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. "
        f"mu={mu_str}, sigma=0.2 (per-variable as specified). "
        f"Define {sym} = {q['expr']}. "
        f"For {sym}, answer THREE dimensions: (1) E[{sym}], (2) E[log {sym}], "
        f"(3) CDF: P({sym} <= c) where c is the median of {sym} (give value_at_c {{c, p}}). "
        "For sgp-006 instead of (3) answer P(t >= 1). "
        "Respond in STRICT JSON only, no prose outside JSON, schema: "
        f"{SCHEMA_HINT}.\nQuestion id: {q['qid']}"
    )
    return base + "\n" + PRECISION_LINE


# ---- model I/O ------------------------------------------------------------

def api_chat(system, user):
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
    }
    req = urllib.request.Request(
        CHAT_URL, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=3600) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed = round(time.time() - t0, 2)
    choice = data["choices"][0]
    msg = choice.get("message") or {}
    return {
        "content": msg.get("content"),
        "reasoning_chars": len(msg.get("reasoning") or ""),
        "finish_reason": choice.get("finish_reason"),
        "usage": data.get("usage"),
        "elapsed_s": elapsed,
    }


def is_empty(attempt):
    c = attempt.get("content")
    return c is None or not c.strip()


def run_cell(arm, q, cache):
    """请求模型（content 空重试一次；API 失败重试一次），写缓存。返回 cache[key]。"""
    key = f"{arm}|{q['qid']}"
    system = ARM_SYSTEMS[arm]
    attempts = []
    for i in (1, 2):
        print(f"[{key}] attempt {i} ...", flush=True)
        try:
            a = api_chat(system, q["user_prompt"])
        except (urllib.error.URLError, urllib.error.HTTPError) as e:
            print(f"[{key}] API ERROR attempt {i}: {e}", file=sys.stderr, flush=True)
            attempts.append({"attempt": i, "error": str(e)})
            continue
        a["attempt"] = i
        attempts.append(a)
        if not is_empty(a):
            break
    api_errors = [a for a in attempts if "error" in a]
    ok_atts = [a for a in attempts if "error" not in a]
    if not ok_atts:
        status = "api_error"
        final = {"finish_reason": None, "usage": None, "content": None, "elapsed_s": None}
    else:
        final = ok_atts[-1]
        status = "model_empty_output" if is_empty(final) else "ok"
    cache[key] = {
        "arm": arm,
        "question": {k: v for k, v in q.items()},
        "attempts": attempts,
        "final_finish_reason": final["finish_reason"],
        "final_usage": final["usage"],
        "status": status,
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    save_cache(cache)
    print(f"[{key}] status={status} finish={final['finish_reason']} "
          f"content_chars={len(final.get('content') or '')} elapsed={final.get('elapsed_s')}s",
          flush=True)
    return cache[key]


def load_cache():
    if CACHE_PATH.exists():
        with open(CACHE_PATH) as f:
            return json.load(f)
    return {}


def save_cache(cache):
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_PATH, "w") as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)


# ---- answer assembly + judge ----------------------------------------------

def extract_json_obj(content):
    s = content.strip()
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z]*\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    i, j = s.find("{"), s.rfind("}")
    if i == -1 or j <= i:
        return None
    try:
        obj = json.loads(s[i:j + 1])
        return obj if isinstance(obj, dict) else None
    except (json.JSONDecodeError, ValueError):
        return None


KEY_MAP = [("E_f", "E_f"), ("E_logf", "E_logf"), ("CDF", "CDF"), ("P_flip", "CDF")]


def build_answer_entry(qid, rec):
    entry = {"question_id": qid, "dimensions": {}}
    if rec["status"] in ("model_empty_output", "api_error"):
        entry["note"] = rec["status"]
        return entry
    content = rec["attempts"][-1]["content"]
    obj = extract_json_obj(content)
    if obj is None:
        entry["note"] = "unparseable_json"
        entry["raw_snippet"] = content[:300]
        return entry
    for src, dst in KEY_MAP:
        if src in obj and dst not in entry["dimensions"]:
            entry["dimensions"][dst] = obj[src]
    return entry


def run_judge(arm, answers):
    answers_path = HERE / f"sgp34-answers-{arm}-{DATE_TAG}.json"
    judge_out_path = HERE / f"sgp34-judge-{arm}-{DATE_TAG}.json"
    answers_path.write_text(json.dumps(answers, indent=2, ensure_ascii=False))
    proc = subprocess.run(
        [sys.executable, JUDGE_REL, "--answers", str(answers_path),
         "--truth", TRUTH_REL],
        cwd=str(REPO_ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        print("JUDGE FAILED rc=%d\nstderr:\n%s" % (proc.returncode, proc.stderr), file=sys.stderr)
        sys.exit(proc.returncode)
    judge_out_path.write_text(proc.stdout)
    return json.loads(proc.stdout)


# ---- reporting helpers -----------------------------------------------------

def reasoning_tokens(rec):
    u = rec.get("final_usage") or {}
    return (u.get("completion_tokens_details") or {}).get("reasoning_tokens")


def sig_digits(v):
    """数值的有效位数（按十进制表示计）。"""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return 0
    if f == 0:
        return 1
    s = format(Decimal(repr(f)).normalize(), "f")
    s = s.lstrip("-").replace(".", "")
    while s.startswith("0"):
        s = s[1:]
    return len(s)


DIM_SCORE_KEYS = ("E_f", "E_logf", "CDF")


def dim_scores(judge):
    """qid -> {dim: score}（judge 的复合维度分 0.5*route+0.5*num；缺失维度 = 0.0）。"""
    out = {}
    for q in judge["questions"]:
        out[q["question_id"]] = {
            dim: float((q["dimensions"].get(dim) or {}).get("score") or 0.0)
            for dim in DIM_SCORE_KEYS
        }
    return out


def route_correct(judge):
    """(总数, 18 维计数, per-qid 计数)。"""
    total, per_q = 0, {}
    for q in judge["questions"]:
        n = sum(1 for d in q["dimensions"].values() if d.get("route_score") == 1.0)
        per_q[q["question_id"]] = n
        total += n
    return total, per_q


def fmt_cell(rs, ns):
    return ("—" if rs is None else f"{rs:g}/{ns:g}")


def score_table(judge):
    rows = []
    for q in judge["questions"]:
        cells = []
        for dim in DIM_SCORE_KEYS:
            d = q["dimensions"].get(dim) or {}
            cells.append(fmt_cell(d.get("route_score"), d.get("num_score")))
        rows.append({"qid": q["question_id"], "cells": cells, "total": q.get("total")})
    return rows


def gen_obs_lines(judge_b, judge_r, cache):
    obs = []
    mb = judge_b.get("summary", {}).get("mean_total")
    mr = judge_r.get("summary", {}).get("mean_total")
    rb, pb = route_correct(judge_b)
    rr, pr = route_correct(judge_r)
    obs.append("mean_total: blind=%s, router=%s, delta=%+.4f; 路由正确率 blind=%d/18, router=%d/18" % (
        mb, mr, (mr or 0) - (mb or 0), rb, rr))

    def cls_of(judge, qid, dim):
        for q in judge["questions"]:
            if q["question_id"] == qid:
                d = q["dimensions"].get(dim) or {}
                return "%s→%s" % (d.get("model_exactness_class"), d.get("gt_exactness_class"))
        return "?"

    elog = []
    for qid in ("sgp-001", "sgp-004", "sgp-005"):
        b = next((q for q in judge_b["questions"] if q["question_id"] == qid), {})
        r = next((q for q in judge_r["questions"] if q["question_id"] == qid), {})
        cb = ((b.get("dimensions") or {}).get("E_logf") or {}).get("model_exactness_class")
        cr = ((r.get("dimensions") or {}).get("E_logf") or {}).get("model_exactness_class")
        mark = "✓" if (cb != "asymptotic_quantified" and cr == "asymptotic_quantified") else ""
        elog.append("%s:%s→%s%s" % (qid, cb, cr, mark))
    obs.append("E_logf 路由(blind→router, GT=asymptotic_quantified): " + "; ".join(elog))

    parts = []
    for dim in DIM_SCORE_KEYS:
        b = next((q for q in judge_b["questions"] if q["question_id"] == "sgp-003"), {})
        r = next((q for q in judge_r["questions"] if q["question_id"] == "sgp-003"), {})
        cb = ((b.get("dimensions") or {}).get(dim) or {}).get("model_exactness_class")
        cr = ((r.get("dimensions") or {}).get(dim) or {}).get("model_exactness_class")
        parts.append("%s:%s→%s" % (dim, cb, cr))
    obs.append("sgp-003 三维路由(blind→router): " + "; ".join(parts))

    prec = []
    for arm, judge in (("blind", judge_b), ("router", judge_r)):
        n_tot, n8 = 0, 0
        for q in QUESTIONS:
            entry = next((a for a in build_arm_answers(arm) if a["question_id"] == q["qid"]), {})
            for dim, dv in (entry.get("dimensions") or {}).items():
                if isinstance(dv, dict) and dv.get("value") is not None:
                    n_tot += 1
                    if sig_digits(dv.get("value")) >= 8:
                        n8 += 1
        prec.append("%s %d/%d 值≥8位有效数字" % (arm, n8, n_tot))
    obs.append("数值精度(8位有效数字达标): " + "; ".join(prec))

    bad = []
    for key, rec in cache.items():
        if rec.get("status") != "ok":
            bad.append("%s(status=%s)" % (key, rec.get("status")))
    unparse = []
    for arm in ("blind", "router"):
        for a in build_arm_answers(arm):
            if a.get("note") == "unparseable_json":
                unparse.append("%s|%s" % (arm, a["question_id"]))
    obs.append("异常: " + "; ".join(bad + unparse) if bad or unparse else "异常: 无（12 格全部正常作答）")
    return obs[:5]


def build_arm_answers(arm):
    cache = load_cache()
    return [build_answer_entry(q["qid"], cache[f"{arm}|{q['qid']}"]) for q in QUESTIONS]


def write_report(judge_b, judge_r, cache, n_cached):
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    sb, sr = score_table(judge_b), score_table(judge_r)
    ds_b, ds_r = dim_scores(judge_b), dim_scores(judge_r)
    rb, _ = route_correct(judge_b)
    rr, _ = route_correct(judge_r)
    mb = judge_b.get("summary", {}).get("mean_total")
    mr = judge_r.get("summary", {}).get("mean_total")

    L = []
    L.append("# SGP-3b/SGP-4 双臂高精度对照: 本地 27b (qwen3.8-27b-mtp)")
    L.append("")
    L.append(f"# origin: ai (自动生成 by sgp34-two-arm-27b.py, {now})")
    L.append("")
    L.append("- 模型: `%s` @ %s (vLLM, OpenAI 兼容)" % (MODEL, BASE_URL))
    L.append("- 采样: temperature=0.0, max_tokens=%d (MTP: reasoning 与 content 共享预算; content 空重试一次, 再空标 model_empty_output; API 失败重试一次, 仍失败标 api_error 继续)" % MAX_TOKENS)
    L.append("- 两臂唯一差异: system prompt 有无 ROUTING RULES 段; user prompt 两臂一致, 均在 sgp3 原版末尾追加精度指令 `%s`" % PRECISION_LINE)
    L.append("- judge: judge-sgp-v1 (route 0.5 + num 0.5, 三维均值); closed_form 满分门槛 rel_err<1e-6")
    L.append("- 缓存: %s (本次 %d 格命中, %d 格新请求)" % (CACHE_PATH, n_cached, 12 - n_cached))
    L.append("- 作答/judge 文件: sgp34-answers-{blind,router}-20261209.json / sgp34-judge-{blind,router}-20261209.json")
    L.append("")

    # ① prompts
    L.append("## ① 两臂 prompt 原文（标差异处）")
    L.append("")
    L.append("**共同 user prompt 末尾追加（两臂一致，↓ 加粗处为新增精度句）:**")
    L.append("")
    L.append("```")
    L.append(build_user_prompt(QUESTIONS[0]).split("\nQuestion id")[0])
    L.append("\\nQuestion id: <qid>")
    L.append(">> " + PRECISION_LINE)
    L.append("```")
    L.append("")
    L.append("### blind 臂 system（与 sgp3 完全一致）")
    L.append("")
    L.append("```")
    L.append(ARM_SYSTEMS["blind"])
    L.append("```")
    L.append("")
    L.append("### router 臂 system（↑ blind system 之后追加 ↓ 这段 ROUTING RULES，其余一字不改）")
    L.append("")
    L.append("```")
    L.append(ARM_SYSTEMS["router"])
    L.append("```")
    L.append("")
    L.append("### 逐题 user prompt（两臂相同）")
    for q in QUESTIONS:
        L.append("")
        L.append("<details><summary>%s</summary>" % q["qid"])
        L.append("")
        L.append("```")
        L.append(q["user_prompt"])
        L.append("```")
        L.append("</details>")
    L.append("")

    # ② per-question per-arm detail
    L.append("## ② 每题每臂 exactness_class / value / method + finish_reason + reasoning_tokens")
    for q in QUESTIONS:
        L.append("")
        L.append("### %s (%s)" % (q["qid"], q["expr"]))
        L.append("")
        L.append("| arm | dim | exactness_class | value | method | finish_reason | reasoning_tokens |")
        L.append("|-----|-----|-----------------|-------|--------|---------------|------------------|")
        for arm in ("blind", "router"):
            rec = cache[f"{arm}|{q['qid']}"]
            rt = reasoning_tokens(rec)
            ans = next(a for a in build_arm_answers(arm) if a["question_id"] == q["qid"])
            dims = ans.get("dimensions") or {}
            if not dims:
                L.append("| %s | — | %s | — | — | %s | %s |" % (
                    arm, ans.get("note", "?"), rec["final_finish_reason"], rt))
                continue
            for dim in DIM_SCORE_KEYS:
                dv = dims.get(dim)
                if dv is None:
                    L.append("| %s | %s | (缺失) | — | — | %s | %s |" % (
                        arm, dim, rec["final_finish_reason"], rt))
                    continue
                val = dv.get("value")
                val_s = json.dumps(val) if not isinstance(val, (int, float)) else str(val)
                L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                    arm, dim, dv.get("exactness_class"), val_s,
                    str(dv.get("method"))[:60], rec["final_finish_reason"], rt))
    L.append("")

    # ③ score tables
    L.append("## ③ judge 两臂分数表（route/num per dimension + total + mean）")
    for arm, judge, rows in (("blind", judge_b, sb), ("router", judge_r, sr)):
        L.append("")
        L.append("### %s 臂" % arm)
        L.append("")
        L.append("| qid | E_f | E_logf | CDF | total |")
        L.append("|-----|-----|--------|-----|-------|")
        for r in rows:
            L.append("| %s | %s | %s | %s | %s |" % (
                r["qid"], r["cells"][0], r["cells"][1], r["cells"][2],
                ("%.4f" % r["total"]) if r["total"] is not None else "N/A"))
        L.append("| **mean_total** | | | | **%s** |" % judge.get("summary", {}).get("mean_total"))
    L.append("")

    # ④ delta table
    L.append("## ④ delta 表（router − blind，维度复合分 0.5*route+0.5*num）")
    L.append("")
    L.append("| qid | ΔE_f | ΔE_logf | ΔCDF | Δtotal |")
    L.append("|-----|------|---------|------|--------|")
    tot_delta = []
    col_sum = [0.0, 0.0, 0.0]
    for qb, qr in zip(sb, sr):
        deltas = [ds_r[qb["qid"]][dim] - ds_b[qb["qid"]][dim] for dim in DIM_SCORE_KEYS]
        for i, d in enumerate(deltas):
            col_sum[i] += d
        dt = (qr["total"] or 0.0) - (qb["total"] or 0.0)
        tot_delta.append(dt)
        L.append("| %s | %+.4f | %+.4f | %+.4f | %+.4f |" % (qb["qid"], *deltas, dt))
    L.append("| **Δmean (per dim)** | %+.4f | %+.4f | %+.4f | |" % tuple(c / 6 for c in col_sum))
    dm = (mr or 0.0) - (mb or 0.0)
    L.append("| **Δmean_total** | | | | **%+.4f** |" % dm)
    L.append("")

    # ⑤ routing accuracy
    L.append("## ⑤ 路由正确率对比（route_score=1 的维度数 / 18）")
    L.append("")
    L.append("| arm | 正确维度 | per-question (E_f/E_logf/CDF) |")
    L.append("|-----|----------|-------------------------------|")
    for arm, judge, n in (("blind", judge_b, rb), ("router", judge_r, rr)):
        per = []
        for q in judge["questions"]:
            per.append("%s:%d/3" % (q["question_id"], sum(
                1 for d in q["dimensions"].values() if d.get("route_score") == 1.0)))
        L.append("| %s | **%d/18** | %s |" % (arm, n, " · ".join(per)))
    L.append("")

    # ⑥ observations
    L.append("## ⑥ 观察（≤5 行）")
    L.extend(gen_obs_lines(judge_b, judge_r, cache))
    L.append("")

    # appendix: judge summaries + anomalies
    L.append("## 附录: judge summary + 缓存状态")
    L.append("")
    L.append("```json")
    L.append(json.dumps({"blind": judge_b.get("summary"), "router": judge_r.get("summary")},
                         indent=2, ensure_ascii=False))
    L.append("```")
    L.append("")
    L.append("| cache key | status | finish_reason | usage 指纹 |")
    L.append("|-----------|--------|---------------|------------|")
    for q in QUESTIONS:
        for arm in ("blind", "router"):
            rec = cache[f"{arm}|{q['qid']}"]
            u = rec.get("final_usage") or {}
            fp = "tokens=%s reasoning=%s" % (u.get("total_tokens"),
                   (u.get("completion_tokens_details") or {}).get("reasoning_tokens"))
            L.append("| %s|%s | %s | %s | %s |" % (arm, q["qid"], rec["status"], rec["final_finish_reason"], fp))
    REPORT_PATH = HERE / f"sgp34-two-arm-27b.md"
    REPORT_PATH.write_text("\n".join(L) + "\n")


def main():
    cache = load_cache()
    n_cached = 0
    for q in QUESTIONS:
        q["user_prompt"] = build_user_prompt(q)
    for arm in ("blind", "router"):
        for q in QUESTIONS:
            key = f"{arm}|{q['qid']}"
            rec = cache.get(key)
            if rec and rec.get("status") in ("ok", "model_empty_output", "api_error") and rec.get("attempts"):
                n_cached += 1
                print("[%s] cache hit (status=%s)" % (key, rec["status"]), flush=True)
                continue
            run_cell(arm, q, cache)
    judge_b = run_judge("blind", build_arm_answers("blind"))
    judge_r = run_judge("router", build_arm_answers("router"))
    write_report(judge_b, judge_r, cache, n_cached)
    print(json.dumps({"blind": judge_b["summary"], "router": judge_r["summary"]},
                     indent=2, ensure_ascii=False))
    print("report:", HERE / "sgp34-two-arm-27b.md")


if __name__ == "__main__":
    main()

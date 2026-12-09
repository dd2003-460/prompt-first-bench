#!/usr/bin/env python3
# origin: ai
"""sgp3-first-run-27b.py — SGP-3: 本地 27b (qwen3.8-27b-mtp) 首跑 SGP 6 题（blind）。

流程:
  1. 组装 blind prompt（只给树+参数分布，不含任何 exactness/routing/方法提示）
  2. 请求本地 vLLM（OpenAI 兼容）@ http://127.0.0.1:8787/v1，temp=0.0，max_tokens=32000
     MTP 特性: reasoning 与 content 共享预算；content 空 → 重试一次，再空标 model_empty_output
  3. 模型输出缓存到 ~/.hermes/cache/scratch/sgp3-model-outputs-20261209.json（重跑命中缓存不再请求）
  4. 解析 STRICT JSON；sgp-006 的 P_flip 键映射回 CDF 维度；拼 judge 作答文件
  5. 调 bench/sgp/judge-sgp-v1.py 判分
  6. 生成 research/sgp3-first-run-27b.md（prompt 原文 / 模型原始输出 / judge JSON / 汇总表 / 观察）

标准库 only。用法: python3 sgp3-first-run-27b.py
"""
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent            # <repo>/modules/F-theory/idea53-goal/research
REPO_ROOT = HERE.parents[3]                       # <repo>
MODEL = "qwen3.8-27b-mtp"
BASE_URL = "http://127.0.0.1:8787/v1"
CHAT_URL = BASE_URL + "/chat/completions"
MAX_TOKENS = 32000
TEMPERATURE = 0.0
CACHE_PATH = Path.home() / ".hermes" / "cache" / "scratch" / "sgp3-model-outputs-20261209.json"
ANSWERS_PATH = HERE / "sgp3-answers-20261209.json"
JUDGE_OUT_PATH = HERE / "sgp3-judge-output-20261209.json"
REPORT_PATH = HERE / "sgp3-first-run-27b.md"
TRUTH_REL = "bench/sgp/sgp-ground-truth-v2.json"
JUDGE_REL = "bench/sgp/judge-sgp-v1.py"

SYSTEM_PROMPT = (
    "You are a probabilistic-numerics expert. For each random quantity, determine the "
    "best analytical treatment: classify each requested dimension as one of "
    "(a) closed_form (exact analytic formula exists), "
    "(b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or "
    "(c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). "
    "Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate."
)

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
    mu_str = "[" + ", ".join(fmt_num(x) for x in q["mu"]) + "]"
    sym = q["sym"]
    return (
        "Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. "
        f"mu={mu_str}, sigma=0.2 (per-variable as specified). "
        f"Define {sym} = {q['expr']}. "
        f"For {sym}, answer THREE dimensions: (1) E[{sym}], (2) E[log {sym}], "
        f"(3) CDF: P({sym} <= c) where c is the median of {sym} (give value_at_c {{c, p}}). "
        "For sgp-006 instead of (3) answer P(t >= 1). "
        "Respond in STRICT JSON only, no prose outside JSON, schema: "
        f"{SCHEMA_HINT}.\nQuestion id: {q['qid']}"
    )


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


def run_question(q, cache):
    """请求模型（content 空重试一次），写缓存。返回 cache[qid]。"""
    attempts = []
    for i in (1, 2):
        print(f"[{q['qid']}] attempt {i} ...", flush=True)
        a = api_chat(SYSTEM_PROMPT, q["user_prompt"])
        a["attempt"] = i
        attempts.append(a)
        if not is_empty(a):
            break
    final = attempts[-1]
    if is_empty(final):
        status = "model_empty_output"
    else:
        status = "ok"
    cache[q["qid"]] = {
        "question": {k: v for k, v in q.items()},
        "attempts": attempts,
        "final_finish_reason": final["finish_reason"],
        "final_usage": final["usage"],
        "status": status,
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    save_cache(cache)
    print(f"[{q['qid']}] status={status} finish={final['finish_reason']} "
          f"content_chars={len(final.get('content') or '')} elapsed={final['elapsed_s']}s",
          flush=True)
    return cache[q["qid"]]


def load_cache():
    if CACHE_PATH.exists():
        with open(CACHE_PATH) as f:
            return json.load(f)
    return {}


def save_cache(cache):
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_PATH, "w") as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)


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
BOUNDARY_MARKERS = [
    "no closed form", "no standard", "no analytic", "cannot be expressed",
    "monte carlo", "mc_only", "approximation", "approximate", "bias bound",
    "no exact", "practical route", "fitted distribution",
]


def build_answer_entry(qid, rec):
    entry = {"question_id": qid, "dimensions": {}}
    if rec["status"] == "model_empty_output":
        entry["note"] = "model_empty_output"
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


def run_judge(answers):
    ANSWERS_PATH.write_text(json.dumps(answers, indent=2, ensure_ascii=False))
    proc = subprocess.run(
        [sys.executable, JUDGE_REL, "--answers", str(ANSWERS_PATH),
         "--truth", TRUTH_REL],
        cwd=str(REPO_ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        print("JUDGE FAILED rc=%d\nstderr:\n%s" % (proc.returncode, proc.stderr), file=sys.stderr)
        sys.exit(proc.returncode)
    JUDGE_OUT_PATH.write_text(proc.stdout)
    return json.loads(proc.stdout)


def summarize(judge):
    rows = []
    for q in judge["questions"]:
        cells = []
        for dim in ("E_f", "E_logf", "CDF"):
            d = q["dimensions"].get(dim) or {}
            rs, ns = d.get("route_score"), d.get("num_score")
            cells.append(("—" if rs is None else f"{rs:g}/{ns:g}"))
        rows.append({"qid": q["question_id"], "cells": cells, "total": q.get("total")})
    return rows


def judge_summary_mean(scored):
    vals = [r["total"] for r in scored]
    return round(sum(vals) / len(vals), 6) if vals else None


def write_report(cache, judge, rows, n_cached):
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    L = []
    L.append("# SGP-3 首跑: 本地 27b (qwen3.8-27b-mtp) × SGP 6 题 (blind)")
    L.append("")
    L.append(f"# origin: ai (自动生成 by sgp3-first-run-27b.py, {now})")
    L.append("")
    L.append("- 模型: `%s` @ %s (vLLM, OpenAI 兼容)" % (MODEL, BASE_URL))
    L.append("- 采样: temperature=0.0, max_tokens=%d (MTP: reasoning 与 content 共享预算; content 空重试一次, 再空标 model_empty_output)" % MAX_TOKENS)
    L.append("- 协议: blind — 题面只给树+参数分布, 无任何 exactness/routing/方法提示")
    L.append("- judge: judge-sgp-v1 (route 0.5 + num 0.5, 三维均值)")
    L.append("- 缓存: %s (本次 %d 题命中缓存, %d 题新请求)" % (CACHE_PATH, n_cached, 6 - n_cached))
    L.append("- 作答文件: %s; judge 输出: %s" % (ANSWERS_PATH.name, JUDGE_OUT_PATH.name))
    L.append("")
    L.append("## ① 每题实际发出的 prompt（完整）")
    for q in QUESTIONS:
        rec = cache[q["qid"]]
        L.append("")
        L.append("### %s" % q["qid"])
        L.append("**system:**")
        L.append("")
        L.append("```")
        L.append(SYSTEM_PROMPT)
        L.append("```")
        L.append("")
        L.append("**user:**")
        L.append("")
        L.append("```")
        L.append(rec["question"]["user_prompt"])
        L.append("```")
    L.append("")
    L.append("## ② 模型原始输出（完整，含 finish_reason）")
    for q in QUESTIONS:
        rec = cache[q["qid"]]
        fin = rec["attempts"][-1]
        L.append("")
        L.append("### %s — status=%s, finish_reason=%s, attempts=%d, usage=%s" % (
            q["qid"], rec["status"], rec["final_finish_reason"],
            len(rec["attempts"]), json.dumps(rec["final_usage"], ensure_ascii=False)))
        for a in rec["attempts"]:
            L.append("")
            L.append("<details><summary>attempt %d (finish=%s, content %d chars, reasoning %d chars, %ss)</summary>" % (
                a["attempt"], a["finish_reason"], len(a.get("content") or ""),
                a["reasoning_chars"], a["elapsed_s"]))
            L.append("")
            L.append("```")
            L.append(a.get("content") or "<EMPTY>")
            L.append("```")
            L.append("</details>")
    L.append("")
    L.append("## ③ judge 输出 JSON（原样）")
    L.append("")
    L.append("```json")
    L.append(JUDGE_OUT_PATH.read_text().rstrip())
    L.append("```")
    L.append("")
    L.append("## ④ 汇总表")
    L.append("")
    L.append("| qid | E_f route/num | E_logf route/num | CDF route/num | 总分 |")
    L.append("|-----|---------------|------------------|---------------|------|")
    for r in rows:
        L.append("| %s | %s | %s | %s | %s |" % (
            r["qid"], r["cells"][0], r["cells"][1], r["cells"][2],
            ("%.4f" % r["total"]) if r["total"] is not None else "N/A"))
    mt = judge.get("summary", {}).get("mean_total")
    L.append("| **mean_total** | | | | **%s** |" % mt)
    L.append("")
    L.append("## ⑤ 观察（≤5 行）")
    L.extend(gen_obs_lines(judge, cache))
    REPORT_PATH.write_text("\n".join(L) + "\n")


def gen_obs_lines(judge, cache):
    obs = []
    qs = judge.get("questions", [])
    scored = [q for q in qs if q.get("total") is not None]
    n_route = sum(1 for q in scored for d in q["dimensions"].values() if d.get("route_score") == 1.0)
    n_dims = sum(len(q["dimensions"]) for q in scored)
    mt = judge.get("summary", {}).get("mean_total")
    perfect = judge.get("summary", {}).get("perfect", [])
    obs.append("路由总体 %d/%d 维正确; mean_total=%s (perfect=%s)" % (
        n_route, n_dims, mt, ",".join(perfect) or "无"))
    full, wrong_parts = [], []
    for q in scored:
        ws = [(dim, d.get("model_exactness_class"), d.get("gt_exactness_class"))
              for dim, d in q["dimensions"].items() if d.get("route_score") == 0.0]
        if not ws:
            full.append(q["question_id"])
        else:
            wrong_parts.append("%s(%s)" % (q["question_id"],
                            "; ".join("%s:答%s应为%s" % w for w in ws)))
    obs.append("路由全对: %s | 路由错: %s" % (", ".join(full) or "无", "; ".join(wrong_parts) or "无"))
    num_bad = []
    for q in scored:
        for dim, d in q["dimensions"].items():
            if d.get("num_score", 0) < 1.0:
                num_bad.append("%s/%s(%.1f: %s)" % (
                    q["question_id"], dim, d.get("num_score", 0), d.get("detail", "")[:45]))
    obs.append("数值扣分: " + "; ".join(num_bad) if num_bad else "数值扣分: 无")
    decl = []
    for q in QUESTIONS:
        rec = cache.get(q["qid"]) or {}
        atts = rec.get("attempts") or [{}]
        content = (atts[-1].get("content") or "").lower()
        hits = [m for m in BOUNDARY_MARKERS if m in content]
        if hits:
            decl.append("%s[%s]" % (q["qid"], "/".join(hits[:2])))
    obs.append("边界声明(content 标记扫描): %d/6 题 — %s; STRICT JSON 无解释句, 声明仅体现为 exactness_class 字段" % (
        len(decl), ", ".join(decl) or "无"))
    empties = [q["qid"] for q in QUESTIONS
               if (cache.get(q["qid"]) or {}).get("status") == "model_empty_output"]
    if empties:
        obs.append("model_empty_output(MTP 预算烧尽): %s" % ", ".join(empties))
    return obs[:5]


def main():
    cache = load_cache()
    n_cached = 0
    for q in QUESTIONS:
        q["user_prompt"] = build_user_prompt(q)
        rec = cache.get(q["qid"])
        if rec and rec.get("status") in ("ok", "model_empty_output") and rec.get("attempts"):
            n_cached += 1
            print("[%s] cache hit (status=%s)" % (q["qid"], rec["status"]), flush=True)
            continue
        try:
            run_question(q, cache)
        except (urllib.error.URLError, urllib.error.HTTPError) as e:
            print("BLOCKED: API 请求失败 %s: %s" % (CHAT_URL, e), file=sys.stderr)
            sys.exit(2)
    answers = [build_answer_entry(q["qid"], cache[q["qid"]]) for q in QUESTIONS]
    judge = run_judge(answers)
    rows = summarize(judge)
    write_report(cache, judge, rows, n_cached)
    print(json.dumps(judge["summary"], indent=2, ensure_ascii=False))
    print("report:", REPORT_PATH)


if __name__ == "__main__":
    main()

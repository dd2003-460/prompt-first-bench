#!/usr/bin/env python3
# origin: ai
"""sgp4b-filler-arm-27b.py — SGP-4b filler 控制臂（第三臂）runner。

目的: 隔离 prompt 长度混杂。SGP-4 的 router 臂 system prompt 比 blind 臂长约 1000 字符,
delta +0.1389 里可能含 "prompt 更长 → 多想" 的成分。filler 臂 = blind system + 一段内容中性、
长度可比的 GENERAL NUMERICS GUIDANCE 填充段（原样使用, 一字不改）; user prompt 与 blind 臂
完全一致（含 8 位有效数字指令）。三臂 blind/filler/router 才能把 delta 纯归因路由内容。

流程:
  1. 从 sgp34-two-arm-27b.py import 题定义/user prompt/API/缓存/judge 辅助函数
  2. 请求本地 vLLM @ http://127.0.0.1:8787/v1, temp=0.0, max_tokens=32000;
     每格最多 3 次尝试（content 空或 STRICT JSON 不可解析则重试 —— MTP 陷阱:
     reasoning 与 content 共享预算, 烧穿后 content 空且 finish=stop 静默）
     3 次全空 → model_empty_output; 末次非空但不可解析 → unparseable_json; 全 API 失败 → api_error
  3. 缓存 ~/.hermes/cache/scratch/sgp4b-filler-outputs-20261209.json, key="filler|qid",
     attempts 结构与 sgp34 缓存同构
  4. 拼 answers（P_flip→CDF 映射）→ sgp4b-answers-filler-20261209.json, 跑 judge-sgp-v1
  5. 生成 research/sgp4b-filler-arm-27b.md: ① 长度对比测量 ② 逐题明细 ③ 三臂分数表
     （blind/router 分数直接读 sgp34 judge 文件, 不重跑）④ 三臂 delta 表
     ⑤ 路由正确率 ⑥ 观察

标准库 only。用法: python3 sgp4b-filler-arm-27b.py
"""
import importlib.util
import json
import subprocess
import sys
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent            # <repo>/modules/F-theory/idea53-goal/research
REPO_ROOT = HERE.parents[3]                       # <repo>
DATE_TAG = "20261209"
ARM = "filler"
MAX_ATTEMPTS = 3
FILLER_CACHE_PATH = Path.home() / ".hermes" / "cache" / "scratch" / f"sgp4b-filler-outputs-{DATE_TAG}.json"
ANSWERS_PATH = HERE / f"sgp4b-answers-{ARM}-{DATE_TAG}.json"
JUDGE_OUT_PATH = HERE / f"sgp4b-judge-{ARM}-{DATE_TAG}.json"
REPORT_PATH = HERE / f"sgp4b-filler-arm-27b.md"
BLIND_JUDGE_PATH = HERE / f"sgp34-judge-blind-{DATE_TAG}.json"
ROUTER_JUDGE_PATH = HERE / f"sgp34-judge-router-{DATE_TAG}.json"
TRUTH_REL = "bench/sgp/sgp-ground-truth-v2.json"
JUDGE_REL = "bench/sgp/judge-sgp-v1.py"

# 填充段（加长版, 任务书初版 741 字符比 router 段短 25% 超 ±10% 带, D 中途指令换加长版;
# 全程用加长版, 未发起过旧版 API 调用。原样使用, 一字不改。）
FILLER_GUIDANCE = (
    "GENERAL NUMERICS GUIDANCE (apply carefully to any quantitative problem): "
    "1. Show your intermediate quantities explicitly: list each sub-expression you evaluate, "
    "with its numeric value, before combining them into the final answer. "
    "2. Keep at least 12 significant digits in intermediate computations and only round at the "
    "final step; avoid premature rounding that accumulates error in combined results. "
    "3. Cross-check your final value by an independent route whenever feasible (a second formula, "
    "a limiting case, or a quick order-of-magnitude estimate) and note which route you used. "
    "4. State clearly which parts of your answer are exact and which are approximations, and give "
    "the uncertainty or error bound of every approximation you rely on. "
    "5. Handle edge cases deliberately: state what happens when a denominator approaches zero or "
    "a parameter takes a boundary value, rather than assuming the generic case. "
    "6. Document every formula you use by name or by the quantity it computes, so that each step "
    "is reproducible from the written record alone."
)


def load_sgp34():
    spec = importlib.util.spec_from_file_location(
        "sgp34_two_arm_27b", HERE / "sgp34-two-arm-27b.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot import sgp34-two-arm-27b.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.CACHE_PATH = FILLER_CACHE_PATH           # 缓存函数读模块全局, 指向本臂缓存
    return mod


MOD = load_sgp34()
FILLER_SYSTEM = MOD.SYSTEM_BASE + "\n\n" + FILLER_GUIDANCE
load_cache, save_cache = MOD.load_cache, MOD.save_cache


# ---- model I/O -------------------------------------------------------------

def attempt_good(a):
    """成功判据: content 非空 且 STRICT JSON 可解析。"""
    return (not MOD.is_empty(a)) and MOD.extract_json_obj(a["content"]) is not None


def run_cell(q, cache):
    key = f"{ARM}|{q['qid']}"
    attempts = []
    for i in range(1, MAX_ATTEMPTS + 1):
        print(f"[{key}] attempt {i}/{MAX_ATTEMPTS} ...", flush=True)
        try:
            a = MOD.api_chat(FILLER_SYSTEM, q["user_prompt"])
        except (urllib.error.URLError, urllib.error.HTTPError) as e:
            print(f"[{key}] API ERROR attempt {i}: {e}", file=sys.stderr, flush=True)
            attempts.append({"attempt": i, "error": str(e)})
            continue
        a["attempt"] = i
        attempts.append(a)
        if attempt_good(a):
            break
    ok_atts = [a for a in attempts if "error" not in a]
    if not ok_atts:
        status = "api_error"
        final = {"finish_reason": None, "usage": None, "content": None,
                 "reasoning_chars": 0, "elapsed_s": None}
    else:
        final = ok_atts[-1]
        if MOD.is_empty(final):
            status = "model_empty_output"
        elif MOD.extract_json_obj(final["content"]) is None:
            status = "unparseable_json"
        else:
            status = "ok"
    cache[key] = {
        "arm": ARM,
        "question": {k: v for k, v in q.items()},
        "attempts": attempts,
        "final_finish_reason": final["finish_reason"],
        "final_usage": final["usage"],
        "status": status,
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    save_cache(cache)
    print(f"[{key}] status={status} finish={final['finish_reason']} "
          f"content_chars={len(final.get('content') or '')} "
          f"reasoning_chars={final.get('reasoning_chars')} elapsed={final.get('elapsed_s')}s",
          flush=True)
    return cache[key]


def usable(rec):
    """缓存命中判据: ok 直接命中; 否则 attempts 已用满 3 次才算耗尽（未耗尽的重跑）。"""
    if not rec or not rec.get("attempts"):
        return False
    if rec.get("status") == "ok":
        return True
    return len(rec["attempts"]) >= MAX_ATTEMPTS


def final_att(rec):
    oks = [a for a in rec["attempts"] if "error" not in a]
    return oks[-1] if oks else None


def build_answers(cache):
    return [MOD.build_answer_entry(q["qid"], cache[f"{ARM}|{q['qid']}"])
            for q in MOD.QUESTIONS]


def run_judge(answers):
    ANSWERS_PATH.write_text(json.dumps(answers, indent=2, ensure_ascii=False))
    proc = subprocess.run(
        [sys.executable, JUDGE_REL, "--answers", str(ANSWERS_PATH), "--truth", TRUTH_REL],
        cwd=str(REPO_ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        print("JUDGE FAILED rc=%d\nstderr:\n%s" % (proc.returncode, proc.stderr), file=sys.stderr)
        sys.exit(proc.returncode)
    JUDGE_OUT_PATH.write_text(proc.stdout)
    return json.loads(proc.stdout)


# ---- reporting -------------------------------------------------------------

DIM_SCORE_KEYS = ("E_f", "E_logf", "CDF")


def tok_est(s):
    """英文散文 ~4 字符/token 的粗略估计（标准库 only, 无本地 tokenizer）。"""
    return round(len(s) / 4)


def totals_map(judge):
    return {q["question_id"]: q.get("total") for q in judge["questions"]}


def mean_total(judge):
    return judge.get("summary", {}).get("mean_total")


def usage_fp(rec):
    u = rec.get("final_usage") or {}
    rt = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
    return "tokens=%s reasoning=%s" % (u.get("total_tokens"), rt)


def gen_obs_lines(judge_b, judge_f, judge_r, cache):
    mb, mf, mr = mean_total(judge_b), mean_total(judge_f), mean_total(judge_r)
    db = (mr or 0) - (mb or 0)      # router - blind
    df = (mf or 0) - (mb or 0)      # filler - blind
    drf = (mr or 0) - (mf or 0)     # router - filler
    obs = []
    obs.append("三臂 mean_total: blind=%.4f, filler=%.4f, router=%.4f; "
               "Δrouter−blind=%+.4f, Δfiller−blind=%+.4f, Δrouter−filler=%+.4f"
               % (mb or 0, mf or 0, mr or 0, db, df, drf))
    if abs(db) > 1e-9 and abs(df) / abs(db) >= 0.5:
        obs.append("混杂成立: 内容中性的 filler 也提升 %+.4f（占 router delta 的 %.0f%%），"
                   "+%.4f 中相当部分来自 prompt 更长→多想; 路由内容净贡献 ≈ Δrouter−filler=%+.4f, delta 需重新归因"
                   % (df, 100 * abs(df) / abs(db), db, drf))
    elif df > 0.02:
        obs.append("部分混杂: filler 提升 %+.4f 小于 router delta 但显著非零, "
                   "路由内容净贡献 ≈ %+.4f" % (df, drf))
    else:
        obs.append("混杂弱: filler 提升 %+.4f ≈ 0, delta 主要归因路由内容" % df)
    rb, rf, rr = route_counts(judge_b, judge_f, judge_r)
    obs.append("路由正确率: blind=%d/18, filler=%d/18, router=%d/18" % (rb, rf, rr))
    trans = []
    for qid in ("sgp-001", "sgp-004", "sgp-005"):
        bcls = fcls = None
        for q in judge_b["questions"]:
            if q["question_id"] == qid:
                bcls = ((q.get("dimensions") or {}).get("E_logf") or {}).get("model_exactness_class")
        for q in judge_f["questions"]:
            if q["question_id"] == qid:
                fcls = ((q.get("dimensions") or {}).get("E_logf") or {}).get("model_exactness_class")
        mark = "✓" if (bcls != "asymptotic_quantified" and fcls == "asymptotic_quantified") else ""
        trans.append("%s:%s→%s%s" % (qid, bcls, fcls, mark))
    obs.append("E_logf 路由(blind→filler, GT=asymptotic_quantified): " + "; ".join(trans))
    bad = ["%s|%s(status=%s)" % (k.split("|")[0], k.split("|")[1], rec.get("status"))
           for k, rec in cache.items() if rec.get("status") != "ok"]
    unparse = [a["question_id"] for a in build_answers(cache) if a.get("note") == "unparseable_json"]
    obs.append("异常: " + "; ".join(bad + unparse) if bad or unparse
               else "异常: 无（6 格全部正常作答）")
    return obs[:5]


def route_counts(*judges):
    out = []
    for j in judges:
        t, _ = MOD.route_correct(j)
        out.append(t)
    return out


def write_report(judge_b, judge_f, judge_r, cache, n_cached, cache_existed_before):
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    tb, tf, tr = totals_map(judge_b), totals_map(judge_f), totals_map(judge_r)
    mb, mf, mr = mean_total(judge_b), mean_total(judge_f), mean_total(judge_r)
    seg_f, seg_r = len(FILLER_GUIDANCE), len(MOD.ROUTING_RULES)
    pct = (seg_f - seg_r) / seg_r * 100
    within = abs(seg_f - seg_r) / seg_r <= 0.10
    answers = build_answers(cache)

    L = []
    L.append("# SGP-4b filler 控制臂（三臂对照）: 本地 27b (qwen3.8-27b-mtp)")
    L.append("")
    L.append("# origin: ai (自动生成 by sgp4b-filler-arm-27b.py, %s)" % now)
    L.append("")
    L.append("- 模型: `%s` @ %s (vLLM, OpenAI 兼容)" % (MOD.MODEL, MOD.BASE_URL))
    L.append("- 采样: temperature=0.0, max_tokens=%d; 每格最多 %d 次尝试（content 空或 STRICT JSON 不可解析则重试; "
             "MTP 陷阱: reasoning 烧穿共享预算 → content 空 + finish=stop 静默; 全空标 model_empty_output）"
             % (MOD.MAX_TOKENS, MAX_ATTEMPTS))
    L.append("- filler 臂 system = blind system + '\\n\\n' + GENERAL NUMERICS GUIDANCE 填充段（原样, 一字不改）; "
             "user prompt 与 blind 臂完全一致（含 8 位有效数字指令）")
    L.append("- judge: judge-sgp-v1（同 sgp34）; blind/router 分数直接读 sgp34 judge 文件, 未重跑")
    if cache_existed_before:
        req = "%d 格命中缓存, %d 格新请求" % (n_cached, 6 - n_cached)
        if n_cached == 6:
            req += ", 6 格均在首次运行时发出"
        L.append("- 缓存: %s（%s）" % (FILLER_CACHE_PATH, req))
    else:
        L.append("- 缓存: %s（首次运行, 6 格全部新请求）" % FILLER_CACHE_PATH)
    L.append("")

    # ① 长度对比
    L.append("## ① filler 段 vs router 段 长度对比（机械测量）")
    L.append("")
    L.append("| 段落 | 字符数 | token 估计 (chars/4, 粗估) |")
    L.append("|------|--------|---------------------------|")
    L.append("| filler 段 (GENERAL NUMERICS GUIDANCE) | %d | ~%d |" % (seg_f, tok_est(FILLER_GUIDANCE)))
    L.append("| router 段 (ROUTING RULES) | %d | ~%d |" % (seg_r, tok_est(MOD.ROUTING_RULES)))
    L.append("| 差值 (filler − router) | %+d | ~%+d |" % (seg_f - seg_r, tok_est(FILLER_GUIDANCE) - tok_est(MOD.ROUTING_RULES)))
    L.append("")
    L.append("相对差 = (filler − router)/router = **%+.1f%%** → %s" % (
        pct, "长度可比（≤±10%）" if within else "**超出 ±10%，长度不完全可比（按要求不改 filler，如实标注）**"))
    L.append("")
    L.append("完整 system prompt: blind=%d 字符, filler=%d 字符, router=%d 字符; "
             "filler 臂 system 比 router 臂长 %d 字符（%+.1f%%），方向与 router 臂一致（均比 blind 长 ~1000 字符）。" % (
                 len(MOD.SYSTEM_BASE), len(FILLER_SYSTEM),
                 len(MOD.ARM_SYSTEMS["router"]),
                 len(FILLER_SYSTEM) - len(MOD.ARM_SYSTEMS["router"]),
                 (len(FILLER_SYSTEM) - len(MOD.ARM_SYSTEMS["router"])) / len(MOD.ARM_SYSTEMS["router"]) * 100))
    L.append("")
    L.append("<details><summary>filler 段原文（一字不改）</summary>")
    L.append("")
    L.append("```")
    L.append(FILLER_GUIDANCE)
    L.append("```")
    L.append("</details>")
    L.append("")

    # ② 逐题明细
    L.append("## ② filler 臂逐题 exactness_class / value / method + finish_reason + reasoning_chars")
    for q in MOD.QUESTIONS:
        rec = cache[f"{ARM}|{q['qid']}"]
        fa = final_att(rec)
        rc = fa.get("reasoning_chars") if fa else None
        L.append("")
        L.append("### %s (%s) [%s, %d 次尝试, finish=%s, reasoning_chars=%s]" % (
            q["qid"], q["expr"], rec["status"], len(rec["attempts"]),
            rec["final_finish_reason"], rc))
        L.append("")
        L.append("| dim | exactness_class | value | method | finish_reason | reasoning_chars |")
        L.append("|-----|-----------------|-------|--------|---------------|-----------------|")
        ans = next(a for a in answers if a["question_id"] == q["qid"])
        dims = ans.get("dimensions") or {}
        if not dims:
            L.append("| — | %s | — | — | %s | %s |" % (
                ans.get("note", "?"), rec["final_finish_reason"], rc))
        else:
            for dim in DIM_SCORE_KEYS:
                dv = dims.get(dim)
                if dv is None:
                    L.append("| %s | (缺失) | — | — | %s | %s |" % (dim, rec["final_finish_reason"], rc))
                    continue
                val = dv.get("value")
                val_s = json.dumps(val) if not isinstance(val, (int, float)) else str(val)
                L.append("| %s | %s | %s | %s | %s | %s |" % (
                    dim, dv.get("exactness_class"), val_s, str(dv.get("method"))[:60],
                    rec["final_finish_reason"], rc))
    L.append("")

    # ③ 三臂分数表
    L.append("## ③ 三臂分数表（route/num 复合分 per dimension + total + mean）")
    for arm, judge, tm in (("blind", judge_b, tb), ("filler", judge_f, tf), ("router", judge_r, tr)):
        mt = mean_total(judge)
        L.append("")
        L.append("### %s 臂%s" % (arm, "（读自 sgp34 judge 文件, 未重跑）" if arm != "filler" else ""))
        L.append("")
        L.append("| qid | total |")
        L.append("|-----|-------|")
        for q in MOD.QUESTIONS:
            t = tm[q["qid"]]
            L.append("| %s | %s |" % (q["qid"], ("%.4f" % t) if t is not None else "N/A"))
        L.append("| **mean_total** | **%s** |" % mt)
    L.append("")

    # ④ 三臂 delta 表
    L.append("## ④ 三臂 delta 表（per-question total + mean）")
    L.append("")
    L.append("| qid | Δ(router−blind) | Δ(router−filler) | Δ(filler−blind) |")
    L.append("|-----|-----------------|-------------------|-----------------|")
    for q in MOD.QUESTIONS:
        qb = (tb[q["qid"]] or 0.0)
        qf = (tf[q["qid"]] or 0.0)
        qr = (tr[q["qid"]] or 0.0)
        L.append("| %s | %+.4f | %+.4f | %+.4f |" % (
            q["qid"], qr - qb, qr - qf, qf - qb))
    db = (mr or 0) - (mb or 0)
    drf = (mr or 0) - (mf or 0)
    df = (mf or 0) - (mb or 0)
    L.append("| **Δmean_total** | **%+.4f** | **%+.4f** | **%+.4f** |" % (db, drf, df))
    L.append("")

    # ⑤ 路由正确率
    L.append("## ⑤ 路由正确率三臂对比（route_score=1 的维度数 / 18）")
    L.append("")
    L.append("| arm | 正确维度 | per-question (E_f/E_logf/CDF) |")
    L.append("|-----|----------|-------------------------------|")
    for arm, judge in (("blind", judge_b), ("filler", judge_f), ("router", judge_r)):
        n, _ = MOD.route_correct(judge)
        per = ["%s:%d/3" % (q["question_id"], sum(
            1 for d in q["dimensions"].values() if d.get("route_score") == 1.0))
            for q in judge["questions"]]
        L.append("| %s | **%d/18** | %s |" % (arm, n, " · ".join(per)))
    L.append("")

    # ⑥ 观察
    L.append("## ⑥ 观察（≤5 行）")
    L.extend(gen_obs_lines(judge_b, judge_f, judge_r, cache))
    L.append("")

    # 附录
    L.append("## 附录: judge summary + 缓存状态")
    L.append("")
    L.append("```json")
    L.append(json.dumps({"blind": judge_b.get("summary"), "filler": judge_f.get("summary"),
                         "router": judge_r.get("summary")}, indent=2, ensure_ascii=False))
    L.append("```")
    L.append("")
    L.append("| cache key | status | attempts | finish_reason | usage 指纹 |")
    L.append("|-----------|--------|----------|---------------|------------|")
    for q in MOD.QUESTIONS:
        rec = cache[f"{ARM}|{q['qid']}"]
        L.append("| filler|%s | %s | %d | %s | %s |" % (
            q["qid"], rec["status"], len(rec["attempts"]),
            rec["final_finish_reason"], usage_fp(rec)))
    REPORT_PATH.write_text("\n".join(L) + "\n")


def main():
    for p in (BLIND_JUDGE_PATH, ROUTER_JUDGE_PATH):
        if not p.exists():
            print("MISSING sgp34 judge file: %s" % p, file=sys.stderr)
            sys.exit(1)
    cache_existed_before = FILLER_CACHE_PATH.exists()
    cache = load_cache()
    n_cached = 0
    for q in MOD.QUESTIONS:
        q["user_prompt"] = MOD.build_user_prompt(q)
    for q in MOD.QUESTIONS:
        key = f"{ARM}|{q['qid']}"
        rec = cache.get(key)
        if usable(rec):
            n_cached += 1
            print("[%s] cache hit (status=%s)" % (key, rec["status"]), flush=True)
            continue
        run_cell(q, cache)
    judge_f = run_judge(build_answers(cache))
    judge_b = json.loads(BLIND_JUDGE_PATH.read_text())
    judge_r = json.loads(ROUTER_JUDGE_PATH.read_text())
    write_report(judge_b, judge_f, judge_r, cache, n_cached, cache_existed_before)
    rb, rf, rr = route_counts(judge_b, judge_f, judge_r)
    mb, mf, mr = mean_total(judge_b), mean_total(judge_f), mean_total(judge_r)
    print(json.dumps({
        "filler_mean": mf,
        "blind_mean": mb,
        "router_mean": mr,
        "delta_router_blind": (mr or 0) - (mb or 0),
        "delta_router_filler": (mr or 0) - (mf or 0),
        "delta_filler_blind": (mf or 0) - (mb or 0),
        "routing": {"blind": rb, "filler": rf, "router": rr},
        "filler_chars": len(FILLER_GUIDANCE),
        "router_chars": len(MOD.ROUTING_RULES),
        "statuses": {k: v["status"] for k, v in cache.items()},
    }, indent=2, ensure_ascii=False))
    print("report:", REPORT_PATH)


if __name__ == "__main__":
    main()

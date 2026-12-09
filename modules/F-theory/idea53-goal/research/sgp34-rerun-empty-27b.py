#!/usr/bin/env python3
# origin: ai
"""sgp34-rerun-empty-27b.py — 重跑 SGP 双臂实验中 router 臂的 model_empty_output 格。

背景: router|sgp-003 与 router|sgp-006 首跑 reasoning 烧光 max_tokens 预算后
content 为空（MTP 预算陷阱），被判 0 分污染 delta 表。本脚本:
  1. 对两格各最多 3 次新尝试调 http://127.0.0.1:8787/v1/chat/completions
     （prompt 一字不改，从 sgp34-two-arm-27b.py 复用）
  2. content 非空且可解析 STRICT JSON 即停；3 次全空保持 model_empty_output
  3. 新 attempts 追加进缓存（保留旧 attempts，attempt 序号续编），
     更新 status/final_usage/final_finish_reason/ts
  4. 从更新后的缓存重新生成两臂 answers JSON（覆盖，含 P_flip→CDF 映射），
     重跑 judge（blind 臂 answers 内容不变，重跑只为确认分数无漂移）
  5. stdout 打印汇总 JSON（两臂 summary + 各格新 attempts 指纹）

标准库 only。用法: python3 sgp34-rerun-empty-27b.py
"""
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER_PATH = HERE / "sgp34-two-arm-27b.py"

spec = importlib.util.spec_from_file_location("sgp34_runner", RUNNER_PATH)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

TARGET_CELLS = [("router", "sgp-003"), ("router", "sgp-006")]
MAX_NEW_ATTEMPTS = 3


def rerun_cell(arm, qid, cache):
    """对一格最多 MAX_NEW_ATTEMPTS 次新尝试；成功（非空+可解析）即停。"""
    key = f"{arm}|{qid}"
    rec = cache[key]
    system = runner.ARM_SYSTEMS[arm]
    user = rec["question"]["user_prompt"]  # 缓存里的 user prompt，与 build_user_prompt 一字不差
    n0 = len(rec["attempts"])
    new_attempts = []
    for i in range(n0 + 1, n0 + 1 + MAX_NEW_ATTEMPTS):
        print(f"[{key}] new attempt {i} ...", flush=True)
        try:
            a = runner.api_chat(system, user)
        except Exception as e:  # URLError/HTTPError 及解析异常都记录后继续
            print(f"[{key}] ATTEMPT {i} EXCEPTION: {e}", file=sys.stderr, flush=True)
            new_attempts.append({"attempt": i, "error": str(e)})
            continue
        a["attempt"] = i
        new_attempts.append(a)
        parsed = runner.extract_json_obj(a["content"] or "")
        print(f"[{key}] attempt {i}: content={'non-empty' if not runner.is_empty(a) else 'EMPTY'} "
              f"parsed_json={parsed is not None} finish={a['finish_reason']} "
              f"reasoning_chars={a['reasoning_chars']} elapsed={a['elapsed_s']}s", flush=True)
        if not runner.is_empty(a) and parsed is not None:
            break
    rec["attempts"].extend(new_attempts)
    ok_atts = [a for a in rec["attempts"] if "error" not in a]
    if not ok_atts:
        rec["status"] = "api_error"
        final = {"finish_reason": None, "usage": None, "content": None, "elapsed_s": None}
    else:
        final = ok_atts[-1]
        rec["status"] = "model_empty_output" if runner.is_empty(final) else "ok"
    rec["final_finish_reason"] = final["finish_reason"]
    rec["final_usage"] = final["usage"]
    rec["ts"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rec.setdefault("rerun_history", []).append({
        "ts": rec["ts"], "new_attempts": new_attempts, "result_status": rec["status"]})
    runner.save_cache(cache)
    print(f"[{key}] final status={rec['status']} attempts_total={len(rec['attempts'])}", flush=True)
    return rec


def main():
    cache = runner.load_cache()
    results = {}
    for arm, qid in TARGET_CELLS:
        key = f"{arm}|{qid}"
        if cache[key].get("status") != "model_empty_output":
            print(f"[{key}] status={cache[key].get('status')} != model_empty_output, skip", flush=True)
            results[key] = {"skipped": True, "status": cache[key].get("status")}
            continue
        rec = rerun_cell(arm, qid, cache)
        results[key] = {
            "status": rec["status"],
            "n_attempts_total": len(rec["attempts"]),
            "last_attempt": {k: rec["attempts"][-1].get(k) for k in
                             ("attempt", "finish_reason", "reasoning_chars", "elapsed_s")},
            "final_usage_fp": "tokens=%s reasoning=%s" % (
                (rec["final_usage"] or {}).get("total_tokens"),
                ((rec["final_usage"] or {}).get("completion_tokens_details") or {}).get("reasoning_tokens")),
        }

    # 重新生成两臂 answers（覆盖）并重跑 judge
    judges = {}
    for arm in ("blind", "router"):
        answers = runner.build_arm_answers(arm)
        judges[arm] = runner.run_judge(arm, answers)

    summary = {
        "cell_results": results,
        "blind_summary": judges["blind"]["summary"],
        "router_summary": judges["router"]["summary"],
        "blind_mean_total": judges["blind"]["summary"]["mean_total"],
        "router_mean_total": judges["router"]["summary"]["mean_total"],
    }
    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

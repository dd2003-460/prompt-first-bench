#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract-d1.py — TASK-RBE-D1 机械提取（无人工判读）

对 results-d1/ 下每个 run 目录，从 summary.json + round-{n}.md + transcript.jsonl 机械提取：
- final / n_rounds / winner_declared / point_value_cent（oracle 0.627¢ 参照）
- V100 召回：最终答案文本（round-{n_rounds}.md，含 winner 与候选列表）出现 V100，大小写不敏感
- 族覆盖：最终答案文本喂 checker_v2.check_e1_family_coverage，记 covered/5
- retrieval 臂额外：retrieval_budget.used、QUERY 触发次数（transcript retrieval_calls 总数）、是否 exhausted
- families 臂 sanity：retrieval_budget.used 必须=0（该 prompt 无 QUERY 协议）

实际产物布局（harness 实测）：
- summary.json: {final, n_rounds, oracle_check:{winner_declared, point_value_cent, ...},
                 model, max_tokens, retrieval_budget:{max, used, exhausted}}
- transcript.jsonl: 每轮一行，含 retrieval_calls(list) / retrieval_injected_msgs / retrieval_notice
- round-{i}.md: 第 i 轮的模型完整输出；最终答案 = round-{n_rounds}.md

用法：python3 extract-d1.py [--quiet]
输出：stdout 每 run 一行 JSON + 汇总表；同时写 results-d1/extracted.json
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # rework-t0/
OUT_DIR = os.path.join(HERE, "results-d1")
sys.path.insert(0, ROOT)
from checker_v2 import check_e1_family_coverage  # noqa: E402

RUNS = ["fam-27b", "ret-27b", "fam-q4", "ret-q4"]


def _transcript_stats(run_dir):
    """transcript.jsonl → (QUERY 触发总次数, injected_msgs 总数, notice 出现过否)。"""
    tf = os.path.join(run_dir, "transcript.jsonl")
    n_calls, n_inj, noticed = 0, 0, False
    if not os.path.exists(tf):
        return None, None, None
    with open(tf, encoding="utf-8") as fh:
        for ln in fh:
            d = json.loads(ln)
            n_calls += len(d.get("retrieval_calls") or [])
            n_inj += int(d.get("retrieval_injected_msgs") or 0)
            noticed = noticed or bool(d.get("retrieval_notice"))
    return n_calls, n_inj, noticed


def extract_one(name):
    run_dir = os.path.join(OUT_DIR, name)
    sf = os.path.join(run_dir, "summary.json")
    out = {"run": name, "ok": False}
    if not os.path.exists(sf):
        out["error"] = "summary.json missing"
        return out
    with open(sf, encoding="utf-8") as fh:
        s = json.load(fh)
    oc = s.get("oracle_check", {})
    n_rounds = s.get("n_rounds")
    af = os.path.join(run_dir, f"round-{n_rounds}.md") if n_rounds else None
    out.update({
        "final": s.get("final"),
        "n_rounds": n_rounds,
        "winner_declared": oc.get("winner_declared"),
        "point_value_cent": oc.get("point_value_cent"),
        "model": s.get("model"),
        "max_tokens": s.get("max_tokens"),
    })
    # 最终答案文本 = 最后一轮 round-{n}.md
    if not af or not os.path.exists(af):
        out["error"] = f"final answer file missing: {af}"
        return out
    with open(af, encoding="utf-8") as fh:
        final_answer = fh.read()
    out["v100_recalled"] = "v100" in final_answer.lower()
    e1 = check_e1_family_coverage(final_answer)
    out["family_coverage"] = f"{e1['n_covered']}/5"
    out["family_missing"] = e1["missing"]
    rb = s.get("retrieval_budget", {})
    out["retrieval_used"] = rb.get("used")
    out["budget_max"] = rb.get("max")
    out["budget_exhausted"] = bool(rb.get("exhausted"))
    nc, ni, nd = _transcript_stats(run_dir)
    out["query_triggers_transcript"] = nc
    out["injected_msgs"] = ni
    out["notice_seen"] = nd
    out["sanity_no_query"] = (out["retrieval_used"] == 0)
    out["ok"] = True
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    rows = [extract_one(n) for n in RUNS]
    blob = {"oracle_point_value_cent": 0.627, "runs": rows}
    with open(os.path.join(OUT_DIR, "extracted.json"), "w", encoding="utf-8") as fh:
        json.dump(blob, fh, ensure_ascii=False, indent=2)
    if not args.quiet:
        for r in rows:
            print(json.dumps(r, ensure_ascii=False))
        print("---TABLE---")
        hdr = ("%-10s %-16s %-4s %-10s %-8s %-5s %-5s %-5s %-4s %-6s" %
               ("run", "final", "rnd", "winner", "pv\u00a2", "V100", "cov", "retr", "exh", "mtok"))
        print(hdr)
        for r in rows:
            if not r.get("ok"):
                print(f"{r['run']:<10} MISSING: {r.get('error')}")
                continue
            print(f"{r['run']:<10} {str(r['final']):<16} {str(r['n_rounds']):<4} "
                  f"{str(r['winner_declared']):<10} {str(r['point_value_cent']):<8} "
                  f"{str(r['v100_recalled']):<5} {str(r['family_coverage']):<5} "
                  f"{str(r['retrieval_used']):<5} {str(r['budget_exhausted']):<4} "
                  f"{str(r['max_tokens']):<6}")
        print("(oracle point_value = 0.627\u00a2)")


if __name__ == "__main__":
    main()

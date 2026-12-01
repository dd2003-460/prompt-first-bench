#!/usr/bin/env python3
# origin: ai
# judge 纯噪声底探针驱动 (2026-12-01, Lead 直跑 — worker 幻影锁卡死, 确定性批处理降级 Lead 后台跑)
# 任务书: pfb/research/idea53-judge-noisefloor-prereg-20261201.md
# 口径: q2/q3 用脚本预设; t0 用 --qid-label t0 + gold-tree.md + gold_total=37 +
#       t0-landmarks.json + to_gold_n=30 (verdict 规则 "coverage ≥ 30/37" 反推,
#       to_gold_n 只影响 verdict 字段, 不影响本探针三指标 — 假设已标注)
import json, glob, subprocess, os, statistics, sys

D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, "noisefloor")
os.makedirs(OUT, exist_ok=True)

def norm(nodes):
    # covered_nodes 元素可能是 dict(含 id)或 str, 统一成可哈希键
    out = set()
    for n in nodes or []:
        if isinstance(n, dict):
            out.add(n.get("id") or n.get("gold_id") or json.dumps(n, sort_keys=True, ensure_ascii=False))
        else:
            out.add(str(n))
    return out

def jaccard(a, b):
    A, B = norm(a), norm(b)
    return len(A & B) / len(A | B) if (A | B) else 1.0

rows = []
for gf in sorted(glob.glob(os.path.join(D, "*goldcov*.json"))):
    base = os.path.basename(gf)
    orig_name = base.replace("-goldcov", "-rejudge")
    d = json.load(open(gf))
    qid, run, gold = d["qid"], d["run"], d["gold"]
    out = os.path.join(OUT, orig_name)
    cmd = ["python3", os.path.join(D, "score_gold_coverage.py"),
           "--run", run, "--out", out]
    if qid in ("q2", "q3"):
        cmd += ["--qid", qid]
    else:  # t0
        cmd += ["--qid-label", qid, "--gold",
                "/Users/a1-6/Desktop/workspace/pfb/bench/rubric-v3/ablation/gold-tree.md",
                "--gold-total", "37",
                "--to-gold-n", "30", "--landmarks-json",
                os.path.join(D, "t0-landmarks.json")]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0 or not os.path.exists(out):
        print(f"FAIL {base}: {r.stderr[-300:]}", flush=True)
        continue
    o = json.load(open(out))
    cov_nodes_o = norm(d.get("covered_nodes", []))
    cov_nodes_n = norm(o.get("covered_nodes", []))
    lm_o = {k: v for k, v in (d.get("landmarks") or {}).items()}
    lm_n = {k: v for k, v in (o.get("landmarks") or {}).items()}
    flips = sum(1 for k in set(lm_o) | set(lm_n) if lm_o.get(k) != lm_n.get(k))
    row = {
        "run": run, "qid": qid,
        "node_jaccard": round(jaccard(cov_nodes_o, cov_nodes_n), 4),
        "coverage_delta": round(abs(d.get("coverage", 0) - o.get("coverage", 0)), 4),
        "landmark_flip": flips,
        "cov_orig": d.get("coverage"), "cov_rejudge": o.get("coverage"),
    }
    rows.append(row)
    print(f"OK {row['run']}: J={row['node_jaccard']} dC={row['coverage_delta']} flip={flips}", flush=True)

med = lambda k: statistics.median(r[k] for r in rows) if rows else None
summary = {
    "n": len(rows), "rows": rows,
    "median_node_jaccard": med("node_jaccard"),
    "median_coverage_delta": med("coverage_delta"),
    "median_landmark_flip": med("landmark_flip"),
    "criteria": {
        "stable": "J>=0.90 and dC<=0.05 and flip<=1",
        "unstable": "J<0.80 or dC>0.10",
        "assumption": "t0 to_gold_n=30 从 verdict 规则反推, 不影响三指标",
    },
}
with open(os.path.join(OUT, "summary.json"), "w") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
print(f"\nDONE n={len(rows)} median J={summary['median_node_jaccard']} "
      f"dC={summary['median_coverage_delta']} flip={summary['median_landmark_flip']}", flush=True)

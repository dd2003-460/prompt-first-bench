#!/bin/bash
# Q7 holdout 判分：8 个 run 各自全量判分（同族 27b judge，--gold 换 q7 44 节点树）
# 用法: ./judge_q7_holdout.sh [rep...]  缺省 = 1-8 全部
cd "$(dirname "$0")"
Q7_GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/personal/gold/q7/tree.md"
reps=("$@")
[ ${#reps[@]} -eq 0 ] && reps=(1 2 3 4 5 6 7 8)
for rep in "${reps[@]}"; do
  run="sm-q7-holdout-r${rep}.json"
  [ -f "$run" ] || { echo "r${rep}: MISSING $run"; continue; }
  out="pernode-q7-holdout-r${rep}.json"
  echo "=== judging r${rep} ($run) ==="
  python3 ruler/score_per_node_judge.py --run "$run" --out "$out" --gold "$Q7_GOLD" --sleep 1.0
done
echo "=== SUMMARY ==="
python3 - <<'EOF'
import json, glob
rows = []
for f in sorted(glob.glob("pernode-q7-holdout-r*.json")):
    d = json.load(open(f))
    rows.append((f, d.get("coverage"), d.get("n_hit"), len(d.get("results", []))))
print(f"{'run':<34} {'cov':<8} {'hit/total'}")
covs = []
for f, c, h, t in rows:
    print(f"{f:<34} {c:<8.4f} {h}/{t}")
    covs.append(c)
if covs:
    print(f"\nmean={sum(covs)/len(covs):.4f}  min={min(covs):.4f}  max={max(covs):.4f}  n={len(covs)}")
    print(f"noise floor ±0.054 → 95% band mean±2σ")
import statistics
if len(covs) >= 2:
    sd = statistics.stdev(covs)
    print(f"sd={sd:.4f}  mean±1sd=[{sum(covs)/len(covs)-sd:.4f},{sum(covs)/len(covs)+sd:.4f}]")
EOF

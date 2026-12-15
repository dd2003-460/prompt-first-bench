#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date '+%m-%d %H:%M:%S')] score-batch-1214 start" >> score-batch-1214.log
for T in "sm-t0-mech8-gs-r18.json r18" "sm-t0-structfirst-r1.json sf-r1" "sm-t0-structfirst-r2.json sf-r2" "sm-t0-structfirst-minq-r1.json sf-minq" "sm-t0-structfirst-minq-slim-27b-r1.json sf-minq-slim" "sm-t0-structfirst-minq-qwen435a3b-r1.json sf-minq-qwen4"; do
  set -- $T
  python3 score_per_node_judge.py --run "$1" --gold "$GOLD" --out "pernode56-${2}.json" --align --sleep 1 >> score-batch-1214.log 2>&1
  echo "[$(date +%H:%M:%S)] $2 done" >> score-batch-1214.log
done
echo "[$(date '+%m-%d %H:%M:%S')] score-batch-1214 ALLDONE" >> score-batch-1214.log

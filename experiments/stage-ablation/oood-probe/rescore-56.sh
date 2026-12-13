#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date '+%m-%d %H:%M:%S')] rescore-56 start" >> rescore-56.log
for T in "sm-t0-mech8-gs-r13.json r13" "sm-t0-mech8-gs-r15.json r15" "sm-t0-mech8-gs-r16-smoke.json r16s"; do
  set -- $T
  python3 score_per_node_judge.py --run "$1" --gold "$GOLD" --out "pernode56-${2}.json" --align --sleep 1 >> rescore-56.log 2>&1
  echo "[$(date +%H:%M:%S)] $2 done" >> rescore-56.log
done
echo "[$(date '+%m-%d %H:%M:%S')] rescore-56 ALLDONE" >> rescore-56.log

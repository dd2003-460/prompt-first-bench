#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date '+%m-%d %H:%M:%S')] align sweep start" >> align-sweep.log
for T in "sm-t0-mech6-r1.json m6r1" "sm-t0-mech6-r2.json m6r2" "sm-t0-mech6-r3.json m6r3" "sm-t0-mech6-r5.json m6r5" "sm-t0-mech11-r4.json ensr4" "sm-t0-mech8-gs-r12.json gs12"; do
  set -- $T
  python3 score_per_node_judge.py --run "$1" --gold "$GOLD" --out "${2}-align.json" --align --sleep 1 >> align-sweep.log 2>&1
  echo "[$(date +%H:%M:%S)] $2 align done" >> align-sweep.log
done
echo "[$(date '+%m-%d %H:%M:%S')] align sweep ALLDONE" >> align-sweep.log

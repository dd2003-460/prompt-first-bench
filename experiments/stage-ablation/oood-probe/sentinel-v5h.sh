#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5h start" >> sentinel-v5h.log
while true; do
  [ -f sm-t0-mech8-gs-r27.json ] && break
  sleep 300
done
echo "[$(date '+%m-%d %H:%M:%S')] r27 landed, scoring" >> sentinel-v5h.log
python3 score_per_node_judge.py --run sm-t0-mech8-gs-r27.json --gold "$GOLD" --out pernode56-r27.json --align --sleep 1 >> sentinel-v5h.log 2>&1
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5h ALLDONE" >> sentinel-v5h.log

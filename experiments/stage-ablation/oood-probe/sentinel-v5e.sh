#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5e start" >> sentinel-v5e.log
while true; do
  [ -f sm-t0-mech8-gs-r24.json ] && break
  sleep 300
done
echo "[$(date '+%m-%d %H:%M:%S')] r24 landed, scoring" >> sentinel-v5e.log
python3 score_per_node_judge.py --run sm-t0-mech8-gs-r24.json --gold "$GOLD" --out pernode56-r24.json --align --sleep 1 >> sentinel-v5e.log 2>&1
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5e ALLDONE" >> sentinel-v5e.log

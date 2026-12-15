#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5d start" >> sentinel-v5d.log
while true; do
  [ -f sm-t0-mech8-gs-r23.json ] && break
  sleep 300
done
echo "[$(date '+%m-%d %H:%M:%S')] r23 landed, scoring" >> sentinel-v5d.log
python3 score_per_node_judge.py --run sm-t0-mech8-gs-r23.json --gold "$GOLD" --out pernode56-r23.json --align --sleep 1 >> sentinel-v5d.log 2>&1
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5d ALLDONE" >> sentinel-v5d.log

#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5c start" >> sentinel-v5c.log
while true; do
  [ -f sm-t0-mech8-gs-r22.json ] && break
  sleep 300
done
echo "[$(date '+%m-%d %H:%M:%S')] r22 landed, scoring" >> sentinel-v5c.log
python3 score_per_node_judge.py --run sm-t0-mech8-gs-r22.json --gold "$GOLD" --out pernode56-r22.json --align --sleep 1 >> sentinel-v5c.log 2>&1
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5c ALLDONE" >> sentinel-v5c.log

#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5 start" >> sentinel-v5.log
# 等两棵树都落盘（非 ckpt，是最终 json）
while true; do
  if [ -f sm-t0-mech8-gs-r19.json ] && [ -f sm-t0-mech8-gs-r20.json ]; then break; fi
  sleep 300
done
echo "[$(date '+%m-%d %H:%M:%S')] both trees landed, scoring" >> sentinel-v5.log
python3 score_per_node_judge.py --run sm-t0-mech8-gs-r19.json --gold "$GOLD" --out pernode56-r19.json --align --sleep 1 >> sentinel-v5.log 2>&1
python3 score_per_node_judge.py --run sm-t0-mech8-gs-r20.json --gold "$GOLD" --out pernode56-r20.json --align --sleep 1 >> sentinel-v5.log 2>&1
echo "[$(date '+%m-%d %H:%M:%S')] sentinel-v5 ALLDONE" >> sentinel-v5.log

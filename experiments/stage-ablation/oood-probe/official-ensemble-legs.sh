#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
# 对照 r11 已完成：39/52（重判确认，4 JUDGE_ERROR 非模型 miss）→ 直接跑三腿
echo "[$(date '+%m-%d %H:%M:%S')] OFFICIAL legs start (control r11=39 reused)" >> official-ensemble.log
for S in a b c; do
  python3 run_t0_mech11.py 4 $S >> official-ensemble.log 2>&1
  echo "[$(date +%H:%M:%S)] leg-$S done" >> official-ensemble.log
done
MERGE_CAP=400 python3 merge_trees.py sm-t0-mech11-4-a.raw.json sm-t0-mech11-4-b.raw.json sm-t0-mech11-4-c.raw.json sm-t0-mech11-r4.json >> official-ensemble.log 2>&1
python3 score_per_node_judge.py --run sm-t0-mech11-r4.json --gold "/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md" --out pernode-v6-mech11-r4.json >> official-ensemble.log 2>&1
python3 -c "
import json
for f in ['pernode-v6-mech6-r11.json','pernode-v6-mech11-r4.json']:
    j=json.load(open(f)); print(f, j['n_hit'],'/52 =',round(j['coverage'],4))
" >> official-ensemble.log 2>&1
echo "[$(date '+%m-%d %H:%M:%S')] ALLDONE" >> official-ensemble.log

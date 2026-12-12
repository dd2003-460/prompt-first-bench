#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date '+%m-%d %H:%M:%S')] OFFICIAL ensemble start" >> official-ensemble.log
# 先跑单腿对照测当前服务质量（<35 则中止，等服务恢复）
python3 run_t0_mech6.py 11 >> official-ensemble.log 2>&1
python3 score_per_node_judge.py --run sm-t0-mech6-r11.json --gold "$GOLD" --out pernode-v6-mech6-r11.json >> official-ensemble.log 2>&1
CTRL=$(python3 -c "import json;print(json.load(open('pernode-v6-mech6-r11.json'))['n_hit'])")
echo "control-r11: $CTRL/52" >> official-ensemble.log
if [ "$CTRL" -lt 40 ]; then
  echo "SERVICE DEGRADED (ctrl=$CTRL<40) — ABORT, retry later" >> official-ensemble.log
  exit 1
fi
for S in a b c; do
  python3 run_t0_mech11.py 4 $S >> official-ensemble.log 2>&1
  echo "[$(date +%H:%M:%S)] leg-$S done" >> official-ensemble.log
done
MERGE_CAP=400 python3 merge_trees.py sm-t0-mech11-4-a.raw.json sm-t0-mech11-4-b.raw.json sm-t0-mech11-4-c.raw.json sm-t0-mech11-r4.json >> official-ensemble.log 2>&1
python3 score_per_node_judge.py --run sm-t0-mech11-r4.json --gold "$GOLD" --out pernode-v6-mech11-r4.json >> official-ensemble.log 2>&1
python3 -c "
import json
for f in ['pernode-v6-mech6-r11.json','pernode-v6-mech11-r4.json']:
    j=json.load(open(f)); print(f, j['n_hit'],'/52 =',round(j['coverage'],4))
" >> official-ensemble.log 2>&1
echo "[$(date '+%m-%d %H:%M:%S')] ALLDONE" >> official-ensemble.log

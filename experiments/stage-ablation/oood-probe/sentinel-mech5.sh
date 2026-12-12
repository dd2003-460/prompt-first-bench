#!/bin/bash
# 哨兵: 等 mech5 三 rep 树全部落盘 → 逐个送判分 → 汇总
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/projects/decomp/bench/archive/non-t0-golds-20261209/gold-t0-27b-hardware/tree.md"
[ -f "$GOLD" ] || GOLD=$(ls /Users/a1-6/Desktop/workspace/projects/decomp/bench/archive/non-t0-golds-20261209/*/tree.md 2>/dev/null | head -1)
echo "[$(date +%H:%M:%S)] sentinel start, GOLD=$GOLD" >> sentinel-mech5.log
for i in $(seq 1 240); do
  n=$(ls sm-t0-mech5-r1.json sm-t0-mech5-r2.json sm-t0-mech5-r3.json 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" = "3" ] && break
  sleep 60
done
echo "[$(date +%H:%M:%S)] trees: $(ls sm-t0-mech5-r*.json 2>/dev/null | wc -l | tr -d ' ')/3" >> sentinel-mech5.log
for r in 1 2 3; do
  if [ -f sm-t0-mech5-r$r.json ] && [ ! -f pernode-v6-mech5-r$r.json ]; then
    python3 score_per_node_judge.py --run sm-t0-mech5-r$r.json --gold "$GOLD" --out pernode-v6-mech5-r$r.json >> sentinel-mech5.log 2>&1
  fi
done
echo "[$(date +%H:%M:%S)] ALLDONE" >> sentinel-mech5.log
python3 -c "
import json, glob
rows=[]
for f in sorted(glob.glob('pernode-v6-mech5-r*.json')):
    j=json.load(open(f)); rows.append((f, j['n_hit'], j['n_gold'], round(j['coverage'],4)))
for r in rows: print(r)
" >> sentinel-mech5.log 2>&1

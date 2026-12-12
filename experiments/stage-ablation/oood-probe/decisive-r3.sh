#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date +%H:%M:%S)] decisive-r3 start" >> decisive-r3.log
# control single leg first (measure current service quality)
python3 run_t0_mech6.py 10 >> decisive-r3.log 2>&1
python3 score_per_node_judge.py --run sm-t0-mech6-r10.json --gold "$GOLD" --out pernode-v6-mech6-r10.json >> decisive-r3.log 2>&1
echo "[$(date +%H:%M:%S)] control-r10 done" >> decisive-r3.log
# fresh 3-leg ensemble
for S in a b c; do
  python3 run_t0_mech11.py 3 $S >> decisive-r3.log 2>&1
  echo "[$(date +%H:%M:%S)] leg-$S done" >> decisive-r3.log
done
MERGE_CAP=400 python3 merge_trees.py sm-t0-mech11-3-a.raw.json sm-t0-mech11-3-b.raw.json sm-t0-mech11-3-c.raw.json sm-t0-mech11-r3.json >> decisive-r3.log 2>&1
python3 score_per_node_judge.py --run sm-t0-mech11-r3.json --gold "$GOLD" --out pernode-v6-mech11-r3.json >> decisive-r3.log 2>&1
python3 -c "
import json
for f in ['pernode-v6-mech6-r10.json','pernode-v6-mech11-r3.json']:
    j=json.load(open(f)); print(f, j['n_hit'],'/52 =',round(j['coverage'],4))
" >> decisive-r3.log 2>&1
echo "[$(date +%H:%M:%S)] ALLDONE" >> decisive-r3.log

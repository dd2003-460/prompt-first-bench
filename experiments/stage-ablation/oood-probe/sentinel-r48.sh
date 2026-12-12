#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/projects/decomp/bench/gold/tree.md"
echo "[$(date +%H:%M:%S)] sentinel-r48 start" >> sentinel-r48.log
for i in $(seq 1 240); do
  n=$(ls sm-t0-mech6-r3.json sm-t0-mech6-r4.json sm-t0-mech6-r5.json 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" = "3" ] && break
  sleep 60
done
echo "[$(date +%H:%M:%S)] trees ready: $n/3" >> sentinel-r48.log
for R in 3 4 5; do
  if [ -f "sm-t0-mech6-r${R}.json" ] && [ ! -f "pernode-v6-mech6-r${R}.json" ]; then
    python3 score_per_node_judge.py --run "sm-t0-mech6-r${R}.json" --gold "$GOLD" --out "pernode-v6-mech6-r${R}.json" >> sentinel-r48.log 2>&1
    ng=$(python3 -c "import json;print(json.load(open('pernode-v6-mech6-r${R}.json'))['n_gold'])" 2>/dev/null)
    [ "$ng" != "52" ] && echo "WARNING: r${R} n_gold=$ng != 52 INVALID" >> sentinel-r48.log
  fi
done
echo "[$(date +%H:%M:%S)] ALLDONE" >> sentinel-r48.log
python3 -c "
import json, glob
for f in sorted(glob.glob('pernode-v6-mech6-r*.json')):
    j=json.load(open(f)); print(f, j['n_hit'],'/',j['n_gold'],'=',round(j['coverage'],4))
" >> sentinel-r48.log 2>&1

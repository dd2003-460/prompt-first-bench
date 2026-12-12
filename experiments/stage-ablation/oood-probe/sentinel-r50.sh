#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date +%H:%M:%S)] sentinel-r50 start" >> sentinel-r50.log
for i in $(seq 1 180); do
  n=$(ls sm-t0-mech6-r6.json sm-t0-mech6-r7.json sm-t0-mech6-r8.json 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" = "3" ] && break
  sleep 60
done
echo "[$(date +%H:%M:%S)] trees ready: $n/3" >> sentinel-r50.log
for R in 6 7 8; do
  if [ -f "sm-t0-mech6-r${R}.json" ] && [ ! -f "pernode-v6-mech6-r${R}.json" ]; then
    python3 score_per_node_judge.py --run "sm-t0-mech6-r${R}.json" --gold "$GOLD" --out "pernode-v6-mech6-r${R}.json" >> sentinel-r50.log 2>&1
    ng=$(python3 -c "import json;print(json.load(open('pernode-v6-mech6-r${R}.json'))['n_gold'])" 2>/dev/null)
    [ "$ng" != "52" ] && echo "WARNING: r${R} n_gold=$ng != 52 INVALID" >> sentinel-r50.log
  fi
done
echo "[$(date +%H:%M:%S)] ALLDONE" >> sentinel-r50.log
python3 -c "
import json, glob
for f in sorted(glob.glob('pernode-v6-mech6-r[678].json')):
    try:
        j=json.load(open(f)); print(f, j['n_hit'],'/',j['n_gold'],'=',round(j['coverage'],4))
    except Exception as e: print(f,'ERR',e)
" >> sentinel-r50.log 2>&1

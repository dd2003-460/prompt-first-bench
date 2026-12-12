#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date +%H:%M:%S)] sentinel-r49 start" >> sentinel-r49.log
# wait up to 3h for all 4 trees
for i in $(seq 1 180); do
  n=$(ls sm-t0-mech8-r1.json sm-t0-mech9-r1.json sm-t0-mech9-r2.json sm-t0-mech9-r3.json 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" = "4" ] && break
  sleep 60
done
echo "[$(date +%H:%M:%S)] trees ready: $n/4" >> sentinel-r49.log
for spec in "sm-t0-mech8-r1 pernode-v6-mech8-r1" "sm-t0-mech9-r1 pernode-v6-mech9-r1" "sm-t0-mech9-r2 pernode-v6-mech9-r2" "sm-t0-mech9-r3 pernode-v6-mech9-r3"; do
  set -- $spec; run=$1; out=$2
  if [ -f "$run.json" ] && [ ! -f "$out.json" ]; then
    python3 score_per_node_judge.py --run "$run.json" --gold "$GOLD" --out "$out.json" >> sentinel-r49.log 2>&1
    ng=$(python3 -c "import json;print(json.load(open('$out.json'))['n_gold'])" 2>/dev/null)
    [ "$ng" != "52" ] && echo "WARNING: $out n_gold=$ng != 52 INVALID" >> sentinel-r49.log
  fi
done
echo "[$(date +%H:%M:%S)] ALLDONE" >> sentinel-r49.log
python3 -c "
import json, glob
for f in sorted(glob.glob('pernode-v6-mech8-r*.json')+glob.glob('pernode-v6-mech9-r*.json')):
    try:
        j=json.load(open(f)); print(f, j['n_hit'],'/',j['n_gold'],'=',round(j['coverage'],4))
    except Exception as e: print(f,'ERR',e)
" >> sentinel-r49.log 2>&1

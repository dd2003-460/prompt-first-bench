#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/projects/decomp/bench/gold/tree.md"
echo "[$(date +%H:%M:%S)] sentinel-r46 start" >> sentinel-r46.log
# 等 5 棵树全部落盘（最多 3 小时）
for i in $(seq 1 180); do
  n=$(ls sm-t0-mech5-r4.json sm-t0-mech5-r5.json sm-t0-mech5-r6.json sm-t0-mech6-r1.json sm-t0-mech6-r2.json 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" = "5" ] && break
  sleep 60
done
echo "[$(date +%H:%M:%S)] trees ready: $n/5" >> sentinel-r46.log
for spec in "sm-t0-mech5-r4 pernode-v6-mech5-r4" "sm-t0-mech5-r5 pernode-v6-mech5-r5" "sm-t0-mech5-r6 pernode-v6-mech5-r6" "sm-t0-mech6-r1 pernode-v6-mech6-r1" "sm-t0-mech6-r2 pernode-v6-mech6-r2"; do
  set -- $spec; run=$1; out=$2
  if [ -f "$run.json" ] && [ ! -f "$out.json" ]; then
    python3 score_per_node_judge.py --run "$run.json" --gold "$GOLD" --out "$out.json" >> sentinel-r46.log 2>&1
    ng=$(python3 -c "import json;print(json.load(open('$out.json'))['n_gold'])" 2>/dev/null)
    [ "$ng" != "52" ] && echo "WARNING: $out n_gold=$ng != 52, INVALID" >> sentinel-r46.log
  fi
done
echo "[$(date +%H:%M:%S)] ALLDONE" >> sentinel-r46.log
python3 -c "
import json,glob
for f in sorted(glob.glob('pernode-v6-mech5-r[456].json')+glob.glob('pernode-v6-mech6-r*.json')):
    j=json.load(open(f)); print(f, j['n_hit'],'/',j['n_gold'],'=',round(j['coverage'],4))
" >> sentinel-r46.log 2>&1

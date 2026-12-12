#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
echo "[$(date +%H:%M:%S)] sentinel-r47 start" >> sentinel-r47.log
for i in $(seq 1 120); do
  n=$(ls pernode-v6-mech6-r1.json pernode-v6-mech6-r2.json 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" = "2" ] && break
  sleep 60
done
echo "[$(date +%H:%M:%S)] mech6 pernode ready: $n/2" >> sentinel-r47.log
python3 -c "
import json, glob
for f in sorted(glob.glob('pernode-v6-mech5-r6.json')+glob.glob('pernode-v6-mech6-r*.json')):
    try:
        j=json.load(open(f)); print(f, j['n_hit'],'/',j['n_gold'],'=',round(j['coverage'],4))
    except Exception as e: print(f,'ERR',e)
" >> sentinel-r47.log 2>&1
echo "[$(date +%H:%M:%S)] ALLDONE" >> sentinel-r47.log

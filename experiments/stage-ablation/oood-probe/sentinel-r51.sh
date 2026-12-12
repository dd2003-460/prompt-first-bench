#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date +%H:%M:%S)] sentinel-r51 start (mech11 rep1)" >> sentinel-r51.log
for i in $(seq 1 240); do
  n=$(ls sm-t0-mech11-1-a.raw.json sm-t0-mech11-1-b.raw.json sm-t0-mech11-1-c.raw.json 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" = "3" ] && break
  sleep 60
done
echo "[$(date +%H:%M:%S)] legs ready: $n/3" >> sentinel-r51.log
[ "$n" = "3" ] || { echo "ERROR: legs incomplete" >> sentinel-r51.log; exit 1; }
python3 merge_trees.py sm-t0-mech11-1-a.raw.json sm-t0-mech11-1-b.raw.json sm-t0-mech11-1-c.raw.json sm-t0-mech11-r1.json >> sentinel-r51.log 2>&1
python3 score_per_node_judge.py --run sm-t0-mech11-r1.json --gold "$GOLD" --out pernode-v6-mech11-r1.json >> sentinel-r51.log 2>&1
ng=$(python3 -c "import json;print(json.load(open('pernode-v6-mech11-r1.json'))['n_gold'])" 2>/dev/null)
[ "$ng" != "52" ] && echo "WARNING: n_gold=$ng != 52 INVALID" >> sentinel-r51.log
echo "[$(date +%H:%M:%S)] ALLDONE" >> sentinel-r51.log
python3 -c "import json;j=json.load(open('pernode-v6-mech11-r1.json'));print('mech11-r1:',j['n_hit'],'/',j['n_gold'],'=',round(j['coverage'],4))" >> sentinel-r51.log

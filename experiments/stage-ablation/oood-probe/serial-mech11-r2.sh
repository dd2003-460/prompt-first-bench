#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD="/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
echo "[$(date +%H:%M:%S)] serial-mech11-r2 start" >> serial-mech11-r2.log
for S in a b c; do
  python3 run_t0_mech11.py 2 $S >> serial-mech11-r2.log 2>&1
  echo "[$(date +%H:%M:%S)] leg-$S done" >> serial-mech11-r2.log
done
python3 merge_trees.py sm-t0-mech11-2-a.raw.json sm-t0-mech11-2-b.raw.json sm-t0-mech11-2-c.raw.json sm-t0-mech11-r2.json >> serial-mech11-r2.log 2>&1
python3 score_per_node_judge.py --run sm-t0-mech11-r2.json --gold "$GOLD" --out pernode-v6-mech11-r2.json >> serial-mech11-r2.log 2>&1
ng=$(python3 -c "import json;print(json.load(open('pernode-v6-mech11-r2.json'))['n_gold'])" 2>/dev/null)
[ "$ng" != "52" ] && echo "WARNING: n_gold=$ng INVALID" >> serial-mech11-r2.log
python3 -c "
import json
j=json.load(open('pernode-v6-mech11-r2.json'))
print('mech11-r2(serial):', j['n_hit'],'/52 =',round(j['coverage'],4))
print('MISS:', sorted(n['gold_id'] for n in j['verdicts'] if not n.get('hit')))
" >> serial-mech11-r2.log 2>&1
echo "[$(date +%H:%M:%S)] ALLDONE" >> serial-mech11-r2.log

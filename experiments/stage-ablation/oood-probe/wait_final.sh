#!/bin/bash
# Monitor: wait Q8 r7/r8 + consensus800 judge, then Q8 8-run union judge, then summary
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
export VLLM_API_KEY=${VLLM_API_KEY:-sk-placeholder}

echo "[monitor] $(date '+%H:%M:%S') waiting for Q8 r7/r8 + consensus800 judge..."
# Phase 1: wait for Q8 r7+r8 files AND consensus800 output
START=$(date +%s)
while true; do
  NOW=$(date +%s)
  [ $((NOW-START)) -gt 28800 ] && { echo "[monitor] TIMEOUT 8h, aborting wait"; break; }
  # self-heal: if Q8 runner died with missing files, relaunch missing reps
  if ! pgrep -f "run_q8_holdout.py" >/dev/null; then
    missing=""
    [ -f sm-q8-holdout-r7.json ] || missing="$missing 7"
    [ -f sm-q8-holdout-r8.json ] || missing="$missing 8"
    if [ -n "$missing" ]; then
      echo "[monitor] $(date '+%H:%M:%S') Q8 runner dead, relaunching missing:$missing"
      nohup python3 run_q8_holdout.py $missing >> q8-holdout-r6-8.log 2>&1 &
    fi
  fi
  q8done=1
  [ -f sm-q8-holdout-r7.json ] || q8done=0
  [ -f sm-q8-holdout-r8.json ] || q8done=0
  [ -f pernode-consensus800.json ] || q8done=0
  [ $q8done -eq 1 ] && break
  sleep 120
done
echo "[monitor] $(date '+%H:%M:%S') Q8 r7/r8 + consensus800 done."

echo "[monitor] building Q8 8-run union (r1-r8)..."
python3 - <<'PYEOF'
import json, glob
runs = []
for r in [1,2,3,4,5,6,7,8]:
    f = f'sm-q8-holdout-r{r}.json'
    try:
        d = json.load(open(f)); runs.append((r, d['nodes']))
    except Exception as e:
        print(f'WARN r{r}: {e}')
alln = []
for r, nodes in runs:
    for nd in nodes:
        nd = dict(nd); nd['_run'] = r; alln.append(nd)
out = {'qid':'q8-phone','arm':'q8_8run_union','audit_source':'union-of-8-q8-holdout-runs',
       'cfg':{'union':True,'runs':[r for r,_ in runs]},
       'question':'','wall_sec':0,'final_state':'union','n_nodes':len(alln),'nodes':alln}
json.dump(out, open('sm-q8-8union.json','w'), ensure_ascii=False)
print(f'wrote sm-q8-8union.json: {len(alln)} nodes from {len(runs)} runs')
PYEOF

echo "[monitor] judging Q8 8-run union (chunk 150)..."
nohup python3 -u chunked_judge.py --run sm-q8-8union.json --out pernode-q8-8union.json --chunk 150 --gold /Users/a1-6/Desktop/workspace/pfb/bench/personal/gold/q8/tree.md > judge-q8-8union.log 2>&1 &
JPID=$!
echo "[monitor] q8-8union judge pid $JPID"
wait $JPID
echo "[monitor] q8-8union judge done."

echo "=== FINAL SCORES ==="
python3 - <<'PYEOF'
import json, os
def score(f):
    if not os.path.exists(f): return f'{f}: MISSING'
    d = json.load(open(f))
    vs = d['verdicts'] if isinstance(d,dict) and 'verdicts' in d else d
    items = vs.items() if isinstance(vs,dict) else [(v['gold_id'],v) for v in vs]
    hits = sum(1 for k,v in items if v.get('hit'))
    return f'{f}: {hits}/{len(items)} = {hits/len(items):.4f}'
for f in ['pernode-consensus800.json','pernode-q8-8union.json','pernode-fresh8-union.json']:
    print(score(f))
PYEOF
echo "[monitor] running (a-prime) smoke test (1 run, serial after judge)..."
python3 smoke_aprime.py > smoke-aprime.log 2>&1
echo "[monitor] smoke exit=$? — see smoke-aprime.log / smoke-aprime-check.txt"
echo "[monitor] ALL DONE $(date '+%H:%M:%S')"

echo "[monitor] evaluating (a-prime) smoke gate..."
python3 - <<'PYEOF'
import re, sys
try:
    txt = open('smoke-aprime-check.txt').read()
except Exception as e:
    print(f'[gate] FAIL: no smoke check file ({e})'); sys.exit(2)
nodes = int(re.search(r'nodes=(\d+)', txt).group(1))
cands = int(re.search(r'product_decomp_candidates=(\d+)', txt).group(1))
print(f'[gate] nodes={nodes} product_decomp_candidates={cands}')
ok = (nodes < 600) and (cands >= 1)
print(f'[gate] {"PASS -> launching aprime r1 arm" if ok else "FAIL -> arm skipped (stop-loss: no trigger or node explosion)"}')
sys.exit(0 if ok else 2)
PYEOF
GATE=$?
if [ $GATE -eq 0 ]; then
  echo "[monitor] $(date '+%H:%M:%S') launching aprime r1 arm (8-run + judge + pass1)..."
  bash aprime_r1_arm.sh
else
  echo "[monitor] $(date '+%H:%M:%S') aprime arm SKIPPED by gate (exit=$GATE) — see smoke-aprime-check.txt"
fi
echo "[monitor] CHAIN COMPLETE $(date '+%H:%M:%S')"

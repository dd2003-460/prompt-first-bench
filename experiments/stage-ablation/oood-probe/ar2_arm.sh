#!/bin/bash
# (a-prime + h) r2 arm: 8-run union regression test (军师 strategist-miss2-strategy.md 修改2)
# 前置: aprime r1 臂完成（r1 止损只回滚 (a′) 单变量；r2 是 (a′)+(h) 组合臂，独立判定）
# 协议: ar2_1..8 = 8 i.i.d. runs → union → 逐 gold 节点判分
# 预注册止损线: 同 r1（N-2 仍 miss 且已有 hit 掉 >=2 → 该臂弃用）
set -u
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
export VLLM_API_KEY=${VLLM_API_KEY:-sk-placeholder}
export PFB_PROMPT_P1H_OVERLAY="$(pwd)/s1/prompts/p1h_index_t0_overlay.md.r2-base"

echo "[ar2-arm] $(date '+%H:%M:%S') starting 8-run arm (ar2_1..8, overlay=a-prime+h)..."

# Phase 1: sequential runs
for rep in ar2_1 ar2_2 ar2_3 ar2_4 ar2_5 ar2_6 ar2_7 ar2_8; do
  if [ -f "sm-t0-mech8-gs-r${rep}.json" ]; then
    echo "[ar2-arm] ${rep} exists, skipping"
    continue
  fi
  echo "[ar2-arm] $(date '+%H:%M:%S') running ${rep}..."
  python3 -u run_t0_mech8_gs.py ${rep} > "run-${rep}.log" 2>&1
  rc=$?
  if [ $rc -ne 0 ]; then
    echo "[ar2-arm] ${rep} FAILED rc=$rc, retrying once..."
    sleep 60
    python3 -u run_t0_mech8_gs.py ${rep} > "run-${rep}-retry.log" 2>&1
    rc=$?
    [ $rc -ne 0 ] && { echo "[ar2-arm] ${rep} FAILED twice, aborting arm"; exit 1; }
  fi
  echo "[ar2-arm] ${rep} done ($(date '+%H:%M:%S'))"
done

# Phase 2: build 8-run union
echo "[ar2-arm] building 8-run union..."
python3 - <<'PYEOF'
import json
runs = []
for rep in ["ar2_1","ar2_2","ar2_3","ar2_4","ar2_5","ar2_6","ar2_7","ar2_8"]:
    f = f'sm-t0-mech8-gs-r{rep}.json'
    d = json.load(open(f)); runs.append((rep, d['nodes']))
alln = []
for rep, nodes in runs:
    for nd in nodes:
        nd = dict(nd); nd['_run'] = rep; alln.append(nd)
out = {'qid':'t0','arm':'t0_mech8_gs_ar2_8run_union',
       'audit_source':'union-of-8-ar2-runs-with-gates-(a-prime)+(h)',
       'cfg':{'union':True,'runs':[r for r,_ in runs],'overlay':'p1h_index_t0_overlay.md.r2-base(+a-prime,+h)'},
       'question':'','wall_sec':0,'final_state':'union','n_nodes':len(alln),'nodes':alln}
json.dump(out, open('sm-t0-ar2-8union.json','w'), ensure_ascii=False)
print(f'wrote sm-t0-ar2-8union.json: {len(alln)} nodes from {len(runs)} runs')
PYEOF

# Phase 3: judge union (chunk 150)
echo "[ar2-arm] judging union (chunk 150)..."
python3 -u chunked_judge.py --run sm-t0-ar2-8union.json --out pernode-ar2-8union.json --chunk 150 > judge-ar2-8union.log 2>&1

# Phase 4: score + stop-loss
echo "=== (a-prime + h) r2 ARM RESULT ==="
python3 - <<'PYEOF'
import json
d = json.load(open('pernode-ar2-8union.json'))
vs = d['verdicts'] if isinstance(d,dict) and 'verdicts' in d else d
items = vs.items() if isinstance(vs,dict) else [(v['gold_id'],v) for v in vs]
hits = sum(1 for k,v in items if v.get('hit'))
new_hits = {k for k,v in items if v.get('hit')}
base = json.load(open('pernode-fresh8-union.json'))
bvs = base['verdicts'] if isinstance(base,dict) and 'verdicts' in base else base
bitems = bvs.items() if isinstance(bvs,dict) else [(v['gold_id'],v) for v in bvs]
base_hits = {k for k,v in bitems if v.get('hit')}
lost = sorted(base_hits - new_hits)
gained = sorted(new_hits - base_hits)
n2 = 'N-2' in new_hits
dcrit = 'N-1.1.2.2.3' in new_hits
stoploss = ('N-2' not in new_hits) and (len(lost) >= 2)
print(f'ar2-8union: {hits}/{len(items)} = {hits/len(items):.4f}')
print(f'baseline fresh8: {len(base_hits)}/{len(bitems)} = {len(base_hits)/len(bitems):.4f}')
print(f'gained: {gained}')
print(f'lost: {lost}')
print(f'N-2 hit: {n2} | N-1.1.2.2.3 (D_crit) hit: {dcrit}')
print(f'STOP-LOSS TRIGGERED (rollback (a-prime)+(h)): {stoploss}')
with open('ar2-arm-verdict.txt','w') as f:
    f.write(f'score={hits/len(items):.4f} ({hits}/{len(items)})\nbaseline=0.9643 (54/56)\n')
    f.write(f'gained={gained}\nlost={lost}\nn2_hit={n2}\ndcrit_hit={dcrit}\nstoploss={stoploss}\n')
PYEOF
echo "[ar2-arm] ALL DONE $(date '+%H:%M:%S') — see ar2-arm-verdict.txt"

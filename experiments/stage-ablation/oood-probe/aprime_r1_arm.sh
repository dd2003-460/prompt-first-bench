#!/bin/bash
# (a-prime) r1 arm: 8-run union regression test (军师 strategist-miss2-strategy.md 方案)
# 前置: smoke_aprime.py 通过（乘法分解候选存在 + 节点数未爆炸）
# 协议: aprime1(smoke 已跑) + aprime2..8 = 8 i.i.d. runs → union → 逐 gold 节点判分
# 预注册止损线: N-2 仍 miss 且已有 hit 掉 >=2 → (a′) 弃用回滚（overlay 还原 .bak-pre-aprime）
set -u
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
export VLLM_API_KEY=${VLLM_API_KEY:-sk-placeholder}
export PFB_PROMPT_P1H_OVERLAY="$(pwd)/s1/prompts/p1h_index_t0_overlay.md"

echo "[aprime-arm] $(date '+%H:%M:%S') starting 8-run arm (aprime1..8)..."

# Phase 1: sequential runs aprime2..8 (aprime1 = smoke run)
for rep in aprime2 aprime3 aprime4 aprime5 aprime6 aprime7 aprime8; do
  if [ -f "sm-t0-mech8-gs-r${rep}.json" ]; then
    echo "[aprime-arm] ${rep} exists, skipping"
    continue
  fi
  echo "[aprime-arm] $(date '+%H:%M:%S') running ${rep}..."
  python3 -u run_t0_mech8_gs.py ${rep} > "run-${rep}.log" 2>&1
  rc=$?
  if [ $rc -ne 0 ]; then
    echo "[aprime-arm] ${rep} FAILED rc=$rc, retrying once..."
    sleep 60
    python3 -u run_t0_mech8_gs.py ${rep} > "run-${rep}-retry.log" 2>&1
    rc=$?
    [ $rc -ne 0 ] && { echo "[aprime-arm] ${rep} FAILED twice, aborting arm"; exit 1; }
  fi
  echo "[aprime-arm] ${rep} done ($(date '+%H:%M:%S'))"
done

# Phase 2: build 8-run union
echo "[aprime-arm] building 8-run union..."
python3 - <<'PYEOF'
import json
runs = []
for rep in ["aprime1","aprime2","aprime3","aprime4","aprime5","aprime6","aprime7","aprime8"]:
    f = f'sm-t0-mech8-gs-r{rep}.json'
    d = json.load(open(f)); runs.append((rep, d['nodes']))
alln = []
for rep, nodes in runs:
    for nd in nodes:
        nd = dict(nd); nd['_run'] = rep; alln.append(nd)
out = {'qid':'t0','arm':'t0_mech8_gs_aprime_8run_union',
       'audit_source':'union-of-8-aprime-runs-with-gate-(a-prime)',
       'cfg':{'union':True,'runs':[r for r,_ in runs],'overlay':'p1h_index_t0_overlay.md(+a-prime)'},
       'question':'','wall_sec':0,'final_state':'union','n_nodes':len(alln),'nodes':alln}
json.dump(out, open('sm-t0-aprime-8union.json','w'), ensure_ascii=False)
print(f'wrote sm-t0-aprime-8union.json: {len(alln)} nodes from {len(runs)} runs')
PYEOF

# Phase 3: judge union (chunk 150, 同族 27b judge)
echo "[aprime-arm] judging union (chunk 150)..."
python3 -u chunked_judge.py --run sm-t0-aprime-8union.json --out pernode-aprime-8union.json --chunk 150 > judge-aprime-8union.log 2>&1

# Phase 4: score + stop-loss check
echo "=== (a-prime) r1 ARM RESULT ==="
python3 - <<'PYEOF'
import json
d = json.load(open('pernode-aprime-8union.json'))
vs = d['verdicts'] if isinstance(d,dict) and 'verdicts' in d else d
items = vs.items() if isinstance(vs,dict) else [(v['gold_id'],v) for v in vs]
hits = sum(1 for k,v in items if v.get('hit'))
base = json.load(open('pernode-fresh8-union.json'))
bvs = base['verdicts'] if isinstance(base,dict) and 'verdicts' in base else base
bitems = bvs.items() if isinstance(bvs,dict) else [(v['gold_id'],v) for v in bvs]
base_hits = {k for k,v in bitems if v.get('hit')}
new_hits = {k for k,v in items if v.get('hit')}
lost = sorted(base_hits - new_hits)
gained = sorted(new_hits - base_hits)
print(f'aprime-8union: {hits}/{len(items)} = {hits/len(items):.4f}')
print(f'baseline fresh8: {len(base_hits)}/{len(bitems)} = {len(base_hits)/len(bitems):.4f}')
print(f'gained: {gained}')
print(f'lost: {lost}')
n2 = 'N-2' in new_hits
stoploss = ('N-2' not in new_hits) and (len(lost) >= 2)
print(f'N-2 hit: {n2}')
print(f'STOP-LOSS TRIGGERED (rollback (a-prime)): {stoploss}')
with open('aprime-arm-verdict.txt','w') as f:
    f.write(f'score={hits/len(items):.4f} ({hits}/{len(items)})\nbaseline=0.9643 (54/56)\n')
    f.write(f'gained={gained}\nlost={lost}\nn2_hit={n2}\nstoploss={stoploss}\n')
PYEOF
echo "[aprime-arm] ALL DONE $(date '+%H:%M:%S') — see aprime-arm-verdict.txt"

# Phase 5: per-run Pass@1 distribution (fresh8 r201-r208, 串行在 aprime 臂之后避免抢 GPU)
# 注: per-run-pass1.sh 开头的等待条件此时已满足（q8-8union + smoke 均已完成），直接进入判分
echo "[aprime-arm] launching per-run Pass@1 distribution (8 single-run judges)..."
bash per-run-pass1.sh
echo "[aprime-arm] PASS1 DONE $(date '+%H:%M:%S')"

# Phase 6: (a-prime + h) r2 arm (军师修改2, 组合臂, 独立止损判定)
echo "[aprime-arm] launching (a-prime + h) r2 arm (8-run + judge)..."
bash ar2_arm.sh
echo "[aprime-arm] AR2 DONE $(date '+%H:%M:%S')"

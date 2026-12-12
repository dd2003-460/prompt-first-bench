#!/bin/bash
# 等 r5 (pid 55480) 跑完 → 依次判 r4, r5 (LLM judge 52节点gold覆盖)
# 用法: bash judge-after-r5.sh
set -u
PID=55480
DIR=/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
cd "$DIR" || exit 1

echo "[watch] waiting for r5 pid=$PID ..."
while kill -0 $PID 2>/dev/null; do sleep 60; done
echo "[watch] r5 exited at $(date '+%H:%M:%S')"
ls -la sm-t0-mech8-r5.json 2>/dev/null || { echo "[watch] ERROR: r5 json 不存在, 不判"; exit 1; }

# r4 先判 (r4 已收口, 一直没判过)
python3 score_per_node_judge.py --run sm-t0-mech8-r4.json --out pernode-v6-mech8-r4.json 2>&1 | tail -5
echo "[watch] r4 judged"

# r5 判
python3 score_per_node_judge.py --run sm-t0-mech8-r5.json --out pernode-v6-mech8-r5.json 2>&1 | tail -5
echo "[watch] r5 judged"

python3 - << 'PY'
import json
rows=[]
for r in [1,4,5]:
    try:
        d=json.load(open(f'pernode-v6-mech8-r{r}.json'))
        rows.append((r, d['n_hit'], d['n_gold'], d['coverage']))
    except Exception as e:
        rows.append((r,'ERR',str(e),None))
print("TREND r1->r4->r5:")
for r,h,g,c in rows:
    print(f"  r{r}: {h}/{g} cov={c}")
PY
echo "JUDGE-ALL-DONE"

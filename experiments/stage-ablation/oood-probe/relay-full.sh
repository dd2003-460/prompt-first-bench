#!/bin/bash
# 全链接力: 等 r5(pid 55480) 完 → 判 r4 → 判 r5 → 起 r6(general_stages 臂) → 等 r6 完 → 判 r6 → 趋势
# 用法: bash relay-full.sh
set -u
R5PID=55480
DIR=/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
cd "$DIR" || exit 1

echo "[relay] $(date '+%H:%M:%S') waiting for r5 pid=$R5PID ..."
while kill -0 $R5PID 2>/dev/null; do sleep 60; done
echo "[relay] r5 exited $(date '+%H:%M:%S')"
[ -f sm-t0-mech8-r5.json ] || { echo "[relay] ERROR: r5 json 不存在"; exit 1; }

python3 score_per_node_judge.py --run sm-t0-mech8-r4.json --out pernode-v6-mech8-r4.json 2>&1 | tail -3
echo "[relay] r4 judged $(date '+%H:%M:%S')"
python3 score_per_node_judge.py --run sm-t0-mech8-r5.json --out pernode-v6-mech8-r5.json 2>&1 | tail -3
echo "[relay] r5 judged $(date '+%H:%M:%S')"

# 起 r6 (general_stages=True 臂) — 独立进程, 脱离本脚本
nohup python3 run_t0_mech8_gs.py 1 > r6_stdout.log 2>&1 &
R6PID=$!
echo "[relay] r6 started pid=$R6PID $(date '+%H:%M:%S')"
while kill -0 $R6PID 2>/dev/null; do sleep 60; done
echo "[relay] r6 exited $(date '+%H:%M:%S')"
[ -f sm-t0-mech8-gs-r1.json ] || { echo "[relay] ERROR: r6 json 不存在"; tail -20 r6_stdout.log; exit 1; }
python3 score_per_node_judge.py --run sm-t0-mech8-gs-r1.json --out pernode-v6-mech8-gs-r1.json 2>&1 | tail -3
echo "[relay] r6 judged $(date '+%H:%M:%S')"

python3 - << 'PY'
import json
rows=[]
for tag,f in [("r1","pernode-v6-mech8-r1.json"),("r4","pernode-v6-mech8-r4.json"),
              ("r5","pernode-v6-mech8-r5.json"),("r6(gs)","pernode-v6-mech8-gs-r1.json")]:
    try:
        d=json.load(open(f))
        rows.append((tag, f"{d['n_hit']}/{d['n_gold']}", d['coverage']))
    except Exception as e:
        rows.append((tag,'ERR',str(e)[:60]))
print("TREND 覆盖 (gold 52 节点):")
for t,h,c in rows:
    print(f"  {t}: {h} cov={c}")
PY
echo "RELAY-ALL-DONE"

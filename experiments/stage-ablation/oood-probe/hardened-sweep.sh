#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
echo "[$(date '+%m-%d %H:%M:%S')] hardened sweep start" >> hardened-sweep.log
# 日间 5 rep 中 r4 已有 3 pass（orig+rej1+rej2）→ 只需 r1,r2,r3,r5；加 ensemble r4
for T in "sm-t0-mech6-r1.json m6r1" "sm-t0-mech6-r2.json m6r2" "sm-t0-mech6-r3.json m6r3" "sm-t0-mech6-r5.json m6r5" "sm-t0-mech11-r4.json ensr4"; do
  set -- $T
  python3 judge_hardened.py --run "$1" --k 3 --prefix "$2" >> hardened-sweep.log 2>&1
  echo "[$(date +%H:%M:%S)] $2 done" >> hardened-sweep.log
done
# m6r4: 复用已有 3 pass，手工汇总
python3 - <<'PY' >> hardened-sweep.log 2>&1
import json
fs=['pernode-v6-mech6-r4.json','pernode-v6-mech6-r4-rej1.json','pernode-v6-mech6-r4-rej2.json']
passes=[{n['gold_id']:(1 if n.get('hit') else 0) for n in json.load(open(f))['verdicts']} for f in fs]
ids=list(passes[0]); maj=sum(1 for g in ids if sum(p[g] for p in passes)*2>=3)
print(f"m6r4 (reused 3 passes): majority={maj}/52 per-pass={[sum(p.values()) for p in passes]}")
PY
echo "[$(date '+%m-%d %H:%M:%S')] hardened sweep ALLDONE" >> hardened-sweep.log

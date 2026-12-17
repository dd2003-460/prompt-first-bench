#!/bin/bash
# Per-run Pass@1 distribution for fresh8 (r201-r208).
# 目的: 把"单 run 天花板 0.63-0.65"从断言变成 8 点实测分布（ChatGPT 缺证据③ Pass@1/2/4/8 曲线的 Pass@1 列），
#       并给出每 gold 节点的 8-run 命中频率 → 识别"稳定 miss vs 随机 miss"（压方差主杠杆的靶子）。
# 前置: 等 monitor 链完成（pernode-q8-8union.json + smoke-aprime-check.txt 都存在）再跑，避免抢 8787 GPU。
# origin: ai
set -u
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
export VLLM_API_KEY=${VLLM_API_KEY:-sk-placeholder}

echo "[pass1] $(date '+%H:%M:%S') waiting for monitor chain (q8-8union judged + smoke done)..."
START=$(date +%s)
while true; do
  [ $(( $(date +%s) - START )) -gt 43200 ] && { echo "[pass1] TIMEOUT 12h"; exit 1; }
  [ -f pernode-q8-8union.json ] && [ -f smoke-aprime-check.txt ] && break
  sleep 120
done
echo "[pass1] $(date '+%H:%M:%S') monitor chain done, judging 8 single runs..."

for r in 201 202 203 204 205 206 207 208; do
  if [ -f "pernode-fresh-r${r}.json" ]; then
    echo "[pass1] r${r} already judged, skipping"
    continue
  fi
  echo "[pass1] $(date '+%H:%M:%S') judging r${r}..."
  python3 -u chunked_judge.py --run "sm-t0-mech8-gs-r${r}.json" --out "pernode-fresh-r${r}.json" --chunk 150 > "judge-r${r}.log" 2>&1
  echo "[pass1] r${r} done ($(date '+%H:%M:%S'))"
done

echo "[pass1] aggregating Pass@1 distribution + per-gold hit frequency..."
python3 - <<'PYEOF'
import json, statistics
runs = [201,202,203,204,205,206,207,208]
scores = {}
freq = {}   # gold_id -> hit count across runs
for r in runs:
    d = json.load(open(f'pernode-fresh-r{r}.json'))
    vs = d['verdicts']
    items = vs.items() if isinstance(vs, dict) else [(v['gold_id'], v) for v in vs]
    hits = {k for k, v in items if v.get('hit')}
    scores[r] = len(hits) / len(items)
    for k in hits:
        freq[k] = freq.get(k, 0) + 1
vals = list(scores.values())
with open('pass1-distribution.txt', 'w') as f:
    f.write("# Pass@1 分布（fresh8 单 run 实测，判官同族 27b temp=0）\n# origin: ai\n")
    for r in runs:
        f.write(f"r{r}: {scores[r]:.4f}\n")
    f.write(f"\nmean={statistics.mean(vals):.4f} std={statistics.stdev(vals):.4f} min={min(vals):.4f} max={max(vals):.4f}\n")
    f.write(f"\n# 每 gold 节点 8-run 命中频率（8=稳定命中, 0=系统性盲区, 1-7=随机）:\n")
    stable = sorted([k for k, c in freq.items() if c >= 5], key=lambda k: -freq[k])
    stochastic = sorted([k for k, c in freq.items() if 1 <= c < 5], key=lambda k: -freq[k])
    blind = sorted(set([v['gold_id'] for v in json.load(open('pernode-fresh8-union.json'))['verdicts']]) - set(freq))
    f.write(f"stable(>=5/8): {[(k, freq[k]) for k in stable]}\n")
    f.write(f"stochastic(1-4/8): {[(k, freq[k]) for k in stochastic]}\n")
    f.write(f"blind(0/8, 系统性盲区): {blind}\n")
print(open('pass1-distribution.txt').read())
PYEOF
echo "[pass1] ALL DONE $(date '+%H:%M:%S')"

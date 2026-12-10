#!/bin/bash
# GW6 标定 runner: 机械层(judge-52 确定性) + LLM per-node 层(27b 同族 ×5 + 35B 异族 ×1)
# 对象: 现有 5 个 sm-t0-mech6 run (不烧新推理)
# 落盘: bench/calibration/gw6-<tag>-r<i>.json + gw6-manifest.jsonl
set -u
CAL=/Users/a1-6/Desktop/workspace/pfb/bench/calibration
RUNS=/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
GOLD=/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md
mkdir -p "$CAL"
LOG="$CAL/gw6-runner.log"
echo "[start] $(date '+%F %T')" > "$LOG"

log(){ echo "[$(date '+%H:%M:%S')] $*" >> "$LOG"; }

# ── 1. 机械层: mech_predicate_layer (21 谓词, 确定性, 吃真实 run) ──
# 注: judge-52.py --run 接口要结构化 {values,formulas}, 真实 run 是 claim 节点树,
#     喂真实 run 恒 score=0.0 (GW5 遗留缺陷, 自测 1.0 只证接线) — 机械层以 ruler/ 为准
for i in 1 2 3 4 5; do
  RUN="$RUNS/sm-t0-mech6-r$i.json"
  OUT="$CAL/gw6-mech-r$i.json"
  python3 "$RUNS/ruler/mech_predicate_layer.py" --run "$RUN" --out "$OUT" >>"$LOG" 2>&1
  log "mech r$i done"
done

# ── 2. LLM per-node: 27b 同族 ×5 (mech6-r1) ──
for i in 1 2 3 4 5; do
  RUN="$RUNS/sm-t0-mech6-r1.json"
  OUT="$CAL/gw6-pernode-27b-r$i.json"
  if [ ! -f "$OUT" ]; then
    python3 "$RUNS/ruler/score_per_node_judge.py" --run "$RUN" --out "$OUT" \
      --gold "$GOLD" --sleep 1.0 >>"$LOG" 2>&1
    log "pernode 27b r$i done"
  fi
done

# ── 3. LLM per-node: 35B 异族 ×1 (mech6-r1, 环外校验) ──
OUT="$CAL/gw6-pernode-35b-r1.json"
if [ ! -f "$OUT" ]; then
  python3 "$RUNS/ruler/score_per_node_judge.py" --run "$RUNS/sm-t0-mech6-r1.json" --out "$OUT" \
    --gold "$GOLD" --sleep 1.0 \
    --judge-url "http://localhost:8000/v1/chat/completions" \
    --judge-model "Qwen4-35B-A3B-oQ4e-mtp" >>"$LOG" 2>&1
  log "pernode 35b r1 done"
fi

# ── 4. manifest ──
python3 - "$CAL" <<'EOF' >> "$LOG" 2>&1
import json, sys, hashlib
cal = sys.argv[1]
rows = []
for f in sorted(__import__('os').listdir(cal)):
    if not f.startswith('gw6-') or f.endswith('.log'):
        continue
    d = json.load(open(f"{cal}/{f}"))
    fp = d.get('gold_fingerprint') or d.get('gold_fp') or {}
    rows.append({'file': f, 'run': d.get('run'), 'judge': d.get('judge') or d.get('judge_version'),
                 'coverage': d.get('coverage'), 'n_hit': d.get('n_hit'), 'n_gold': d.get('n_gold'),
                 'gold_sha16': fp.get('sha256_16') if isinstance(fp, dict) else None})
with open(f"{cal}/gw6-manifest.jsonl", 'w') as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + '\n')
print(f"[manifest] {len(rows)} receipts")
EOF

log "[all-done] $(date '+%F %T')"
echo "DONE" >> "$LOG"

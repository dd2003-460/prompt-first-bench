#!/bin/bash
# Q9 扩展下界队列 (2026-11-29): 补 10/20/30 × 3 rep, 回答 B*=50 落区间外的拐点位置问题
# 继承 q9_budget_scan_queue_v2.sh 全部教训: 幂等 / 独立 ckpt / 重试1次 / mtime 防 STALE
# 差异: 路径全改 main worktree (pfb-thinkmech 已退役 2026-11-29)
set -u
export PYTHONPATH="/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts:/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts:/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation || exit 1
QFILE=/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/questions/q20-agi-pure.txt
OUT=/Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/data/q9-budget-scan
LOG=/tmp/q9-lower-bound-queue.log
mkdir -p "$OUT/ckpts"
echo "=== q9-lower-bound QUEUE started $(date '+%F %T') ===" | tee -a "$LOG"

already_done() {
  local budget=$1 rep=$2 f
  for f in "$OUT"/q9-${budget}-r${rep}-*.json; do
    [ -f "$f" ] || continue
    local nn
    nn=$(python3 -c "import json;print(json.load(open('$f'))['n_nodes'])" 2>/dev/null || echo 0)
    local need=$((budget * 99 / 100))
    if [ "$nn" -ge "$need" ] 2>/dev/null; then
      echo "$f"; return 0
    fi
  done
  return 1
}

for spec in "10 1" "10 2" "10 3" "20 1" "20 2" "20 3" "30 1" "30 2" "30 3"; do
  budget=${spec% *}; rep=${spec#* }
  done_file=$(already_done $budget $rep)
  if [ -n "$done_file" ]; then
    echo "budget=$budget rep=$rep SKIP (existing: $(basename $done_file))" | tee -a "$LOG"
    continue
  fi
  CKPT="$OUT/ckpts/${budget}-r${rep}"
  mkdir -p "$CKPT"
  for attempt in 1 2; do
    ts=$(date '+%Y%m%d-%H%M%S')
    t0=$(date +%s)
    SM_CKPT_DIR="$CKPT" python3 s5_state_machine.py \
      --question-file "$QFILE" --qid q9-agi --max-nodes $budget --max-depth 10 \
      > "$OUT/q9-${budget}-r${rep}.stdout" 2>&1
    rc=$?
    t1=$(date +%s)
    dur=$((t1 - t0))
    if [ -f runs-s5-sm-q9-agi.json ]; then
      # mtime 必须晚于本次 run 开始 (v2 教训: 残留旧文件冒充产出)
      if [ "$(stat -f %m runs-s5-sm-q9-agi.json)" -gt "$t0" ]; then
        cp runs-s5-sm-q9-agi.json "$OUT/q9-${budget}-r${rep}-${ts}.json"
        nn=$(python3 -c "import json;print(json.load(open('$OUT/q9-${budget}-r${rep}-${ts}.json'))['n_nodes'])" 2>/dev/null || echo "?")
        echo "budget=$budget rep=$rep rc=$rc wall_s=$dur n_nodes=$nn out=q9-${budget}-r${rep}-${ts}.json attempt=$attempt" | tee -a "$LOG"
        [ $rc -eq 0 ] && break
      else
        echo "budget=$budget rep=$rep rc=$rc wall_s=$dur out=STALE_SKIP (mtime<=t0) attempt=$attempt" | tee -a "$LOG"
      fi
    else
      echo "budget=$budget rep=$rep rc=$rc wall_s=$dur out=MISSING attempt=$attempt" | tee -a "$LOG"
    fi
    [ $attempt -eq 1 ] && { echo "retry in 60s..." | tee -a "$LOG"; sleep 60; }
  done
done
echo "=== q9-lower-bound QUEUE DONE $(date '+%F %T') ===" | tee -a "$LOG"

set -u
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation
for R in 1 2 3; do
  if [ -f oood-probe/sm-a2-d4-r${R}.json ]; then echo "[skip] sm-r${R}"; else
    echo "[start] sm-r${R} $(date '+%H:%M:%S')"
    python3 oood-probe/run_a2_d4.py ${R}
    echo "[done] sm-r${R} $(date '+%H:%M:%S')"
  fi
done
echo "[all-done] $(date '+%H:%M:%S')"

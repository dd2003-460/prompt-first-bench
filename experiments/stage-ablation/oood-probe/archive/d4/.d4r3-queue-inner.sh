set -u
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation
for R in 2 3; do
  if [ -f oood-probe/d4r3-sm-audit-r${R}.json ]; then echo "[skip] rep ${R}"; else
    echo "[start] rep ${R} $(date +%H:%M:%S)"
    python3 oood-probe/run_d4r3_sm_audit.py ${R}
    echo "[done] rep ${R} $(date +%H:%M:%S)"
  fi
done
echo "[all-done] $(date +%H:%M:%S)"

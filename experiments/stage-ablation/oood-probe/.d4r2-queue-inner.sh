cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation
set -u
if [ -f oood-probe/d4r2-s1-arm-r1.json ]; then echo "[skip] sm-r1"; else
  echo "[start] sm-r1 $(date '+%H:%M:%S')"
  python3 oood-probe/run_d4r2_sm.py 1
  echo "[done] sm-r1 $(date '+%H:%M:%S')"
fi
if [ -f oood-probe/d4r2-baseline-arm-r1.txt ]; then echo "[skip] bl-r1"; else
  echo "[start] bl-r1 $(date '+%H:%M:%S')"
  python3 oood-probe/run_d4r2_baseline.py 1
  echo "[done] bl-r1 $(date '+%H:%M:%S')"
fi
if [ -f oood-probe/d4r2-s1-arm-r2.json ]; then echo "[skip] sm-r2"; else
  echo "[start] sm-r2 $(date '+%H:%M:%S')"
  python3 oood-probe/run_d4r2_sm.py 2
  echo "[done] sm-r2 $(date '+%H:%M:%S')"
fi
if [ -f oood-probe/d4r2-baseline-arm-r2.txt ]; then echo "[skip] bl-r2"; else
  echo "[start] bl-r2 $(date '+%H:%M:%S')"
  python3 oood-probe/run_d4r2_baseline.py 2
  echo "[done] bl-r2 $(date '+%H:%M:%S')"
fi
if [ -f oood-probe/d4r2-s1-arm-r3.json ]; then echo "[skip] sm-r3"; else
  echo "[start] sm-r3 $(date '+%H:%M:%S')"
  python3 oood-probe/run_d4r2_sm.py 3
  echo "[done] sm-r3 $(date '+%H:%M:%S')"
fi
if [ -f oood-probe/d4r2-baseline-arm-r3.txt ]; then echo "[skip] bl-r3"; else
  echo "[start] bl-r3 $(date '+%H:%M:%S')"
  python3 oood-probe/run_d4r2_baseline.py 3
  echo "[done] bl-r3 $(date '+%H:%M:%S')"
fi
echo "[all-done] $(date '+%H:%M:%S')"

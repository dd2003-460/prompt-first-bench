#!/bin/zsh
# E1-E3 串跑 driver (t30-b6on, 12-27): r1→r2→r3 → E1 后处理 → E2 → E3。
# 长跑无人值守: 单进程串到底, 每步日志分文件, 末尾打 [DRIVER-DONE]。
set -u
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/data/t30-b6on
PY=python3
for r in 1 2 3; do
  echo "=== [driver] r$r start $(date '+%H:%M:%S') ===" | tee -a result/logs/driver.log
  $PY scripts/run.py $r >> result/logs/r$r.log 2>&1
  echo "=== [driver] r$r exit=$? $(date '+%H:%M:%S') ===" | tee -a result/logs/driver.log
done
echo "=== [driver] e1-postprocess $(date '+%H:%M:%S') ===" | tee -a result/logs/driver.log
$PY scripts/e1_postprocess.py 1 2 3 >> result/logs/e1-post.log 2>&1
echo "=== [driver] e2 $(date '+%H:%M:%S') ===" | tee -a result/logs/driver.log
$PY scripts/e2_check.py >> result/logs/e2.log 2>&1
echo "=== [driver] e3 $(date '+%H:%M:%S') ===" | tee -a result/logs/driver.log
$PY scripts/e3_assemble.py >> result/logs/e3.log 2>&1
echo "[DRIVER-DONE] $(date '+%H:%M:%S')" | tee -a result/logs/driver.log

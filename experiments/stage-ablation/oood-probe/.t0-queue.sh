#!/bin/bash
# T0 4 连串行: bare r1 -> bare r2 -> closure r1 -> closure r2（严格顺序）
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
mkdir -p logs
echo "[queue-start] $(date '+%H:%M:%S')" >> logs/t0-queue.log
python3 run_t0_bare.py 1 >> logs/t0-bare-r1.log 2>&1
echo "[bare-r1 exit=$?] $(date '+%H:%M:%S')" >> logs/t0-queue.log
python3 run_t0_bare.py 2 >> logs/t0-bare-r2.log 2>&1
echo "[bare-r2 exit=$?] $(date '+%H:%M:%S')" >> logs/t0-queue.log
python3 run_t0_closure.py 1 >> logs/t0-closure-r1.log 2>&1
echo "[closure-r1 exit=$?] $(date '+%H:%M:%S')" >> logs/t0-queue.log
python3 run_t0_closure.py 2 >> logs/t0-closure-r2.log 2>&1
echo "[closure-r2 exit=$?] $(date '+%H:%M:%S')" >> logs/t0-queue.log
echo "[queue-done] $(date '+%H:%M:%S')" >> logs/t0-queue.log

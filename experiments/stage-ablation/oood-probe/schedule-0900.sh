#!/bin/bash
# 等到 09:00 再跑正式 ensemble（服务质量恢复窗口）
while true; do
  h=$(date +%H)
  if [ "$h" -ge 9 ]; then break; fi
  sleep 300
done
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
./official-ensemble.sh

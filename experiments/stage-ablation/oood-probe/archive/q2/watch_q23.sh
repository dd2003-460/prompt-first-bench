#!/bin/bash
# Q2/Q3 裸核 run 看守: 两个 PID 都退出后自动跑判分, 落 watch.done 唤醒 Lead
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe || exit 1
p2=$(cat q2-bare.pid 2>/dev/null)
p3=$(cat q3-bare.pid 2>/dev/null)
echo "watcher start $(date '+%F %T') p2=$p2 p3=$p3"
while kill -0 "$p2" 2>/dev/null || kill -0 "$p3" 2>/dev/null; do sleep 60; done
sleep 10
echo "both runs exited $(date '+%F %T')"
python3 score_q2_bare.py 1 2 >> q2-score.log 2>&1
python3 score_q3_bare.py 1 2 >> q3-score.log 2>&1
echo "WATCHER_DONE $(date '+%F %T')" > q23-watch.done

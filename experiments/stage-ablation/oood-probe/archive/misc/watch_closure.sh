#!/bin/bash
# Q2/Q3 收口臂 (R4 closure) run 看守: 全部 run PID 退出后自动跑判分, 落 closure-watch.done 唤醒 Lead
# 判分用 score_q{2,3}_closure.py（克隆自 bare, 输入/输出路径已改为 closure 产物）
# PID 布局: Q2 = q2-closure-r1.pid / q2-closure-r2.pid (2 单-rep 进程); Q3 = q3-closure.pid (1 进程串行 2 reps)
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe || exit 1
p1=$(cat q2-closure-r1.pid 2>/dev/null)
p2=$(cat q2-closure-r2.pid 2>/dev/null)
p3=$(cat q3-closure.pid 2>/dev/null)
echo "watcher start $(date '+%F %T') q2r1=$p1 q2r2=$p2 q3=$p3"
while kill -0 "$p1" 2>/dev/null || kill -0 "$p2" 2>/dev/null || kill -0 "$p3" 2>/dev/null; do
  sleep 60
done
sleep 10
echo "all runs exited $(date '+%F %T')"
# 判分: 增量合并, 缺哪个 rep 就 skip 哪个
python3 score_q2_closure.py 1 2 >> q2-closure-score.log 2>&1
python3 score_q3_closure.py 1 2 >> q3-closure-score.log 2>&1
echo "WATCHER_DONE $(date '+%F %T')" > closure-watch.done

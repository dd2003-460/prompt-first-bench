#!/bin/bash
# dsh-r5-dispatch-watch.sh — 等 [屏幕解锁 AND r4(pid 15337) 跑完] 双条件满足, 打印 READY 后退出
# 由 hermes terminal background 起, notify_on_complete=true; 就绪后 Lead 用 computer_use 派发给 DSH
R4_PID=15337
LOG=/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/dsh-r5-dispatch-watch.log
echo "[$(date '+%F %T')] watcher start (r4 pid=$R4_PID)" >> "$LOG"
while true; do
  LOCKED=$(ioreg -n Root -r 2>/dev/null | grep -c '"kCGSSessionScreenIsLocked"=Yes')
  R4_ALIVE=0
  kill -0 "$R4_PID" 2>/dev/null && R4_ALIVE=1
  if [ "$LOCKED" = "0" ] && [ "$R4_ALIVE" = "0" ]; then
    echo "[$(date '+%F %T')] READY: screen unlocked + r4 done" >> "$LOG"
    echo "READY"
    exit 0
  fi
  sleep 60
done

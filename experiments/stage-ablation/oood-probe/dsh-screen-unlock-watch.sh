#!/bin/bash
# 盯屏幕解锁: 解锁后打印 UNLOCKED 退出 (供 notify_on_complete 捕获)
while true; do
  if ! ioreg -n Root -r 2>/dev/null | grep -q 'CGSSessionScreenIsLocked"=Yes'; then
    echo "UNLOCKED $(date '+%H:%M:%S')"
    exit 0
  fi
  sleep 60
done

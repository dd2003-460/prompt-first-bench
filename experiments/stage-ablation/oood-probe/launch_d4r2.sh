#!/bin/bash
# D4 r2 串行队列: sm-r1, bl-r1, sm-r2, bl-r2, sm-r3, bl-r3
# 幂等: 输出文件存在则 skip
# macOS 无 setsid 二进制 → 队列整体经 python fork+os.setsid 脱离会话/进程组
# （仓库先例 launch_m3.sh 同款；队列内 sm rep 前台串行，天然满足"前一个退出才起下一个"）
set -u
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation
LOG=oood-probe/d4r2-s1-arm.log
PIDF=oood-probe/d4r2-queue.pid
QSCRIPT=oood-probe/.d4r2-queue-inner.sh

# 队列本体（sm rep 前台串行；bl rep 亦前台，~10s）
{
  echo 'cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation'
  echo 'set -u'
  for R in 1 2 3; do
    SM_OUT="oood-probe/d4r2-s1-arm-r${R}.json"
    BL_OUT="oood-probe/d4r2-baseline-arm-r${R}.txt"
    echo "if [ -f ${SM_OUT} ]; then echo \"[skip] sm-r${R}\"; else"
    echo "  echo \"[start] sm-r${R} \$(date '+%H:%M:%S')\""
    echo "  python3 oood-probe/run_d4r2_sm.py ${R}"
    echo "  echo \"[done] sm-r${R} \$(date '+%H:%M:%S')\""
    echo "fi"
    echo "if [ -f ${BL_OUT} ]; then echo \"[skip] bl-r${R}\"; else"
    echo "  echo \"[start] bl-r${R} \$(date '+%H:%M:%S')\""
    echo "  python3 oood-probe/run_d4r2_baseline.py ${R}"
    echo "  echo \"[done] bl-r${R} \$(date '+%H:%M:%S')\""
    echo "fi"
  done
  echo 'echo "[all-done] $(date '\''+%H:%M:%S'\'')"'
} > "$QSCRIPT"
chmod +x "$QSCRIPT"

# 幂等: 队列已在跑则不重复起
if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then
  echo "queue already running pid=$(cat "$PIDF"), skipping launch"
  exit 0
fi

# fork → setsid → bash 队列脚本；stdout/stderr 追加进 LOG；真实 PID 写 PIDF
pid=$(python3 -c '
import os, sys
pid = os.fork()
if pid == 0:
    os.setsid()
    fd = os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    os.dup2(fd, 1); os.dup2(fd, 2)
    devnull = os.open(os.devnull, os.O_RDONLY)
    os.dup2(devnull, 0)
    os.execvp("bash", ["bash", sys.argv[2]])
else:
    print(pid)
' "$LOG" "$QSCRIPT")
echo "$pid" > "$PIDF"
echo "launched detached queue pid=$pid (log: $LOG)"

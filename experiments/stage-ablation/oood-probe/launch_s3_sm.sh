#!/bin/bash
# S3 A2×D4 SM 3 reps 串行队列 (premise-audit 正式验证, spec §8 S3)
# 幂等: 输出文件存在则 skip
# macOS 无 setsid 二进制 → 队列整体经 python fork+os.setsid 脱离会话/进程组
# （仓库先例 launch_d4r2.sh 同款；队列内 sm rep 前台串行，天然满足"前一个退出才起下一个"）
# 队列本体 = 静态 .s3-queue-inner.sh（直接落盘，不经 echo 生成，避开嵌套引号陷阱）
set -u
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation
LOG=oood-probe/s3-sm.log
PIDF=oood-probe/s3-queue.pid
QSCRIPT=oood-probe/.s3-queue-inner.sh

# 幂等: 队列已在跑则不重复起
if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then
  echo "queue already running pid=$(cat "$PIDF"), skipping launch"
  exit 0
fi

# fork → setsid → bash 队列脚本（detach.py 承载脱离逻辑）
# stdout/stderr 追加进 LOG；真实 PID 写 PIDF
pid=$(python3 oood-probe/detach.py "$LOG" "$QSCRIPT")
echo "$pid" > "$PIDF"
echo "launched detached queue pid=$pid (log: $LOG)"

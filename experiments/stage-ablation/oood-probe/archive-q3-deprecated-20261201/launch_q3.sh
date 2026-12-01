#!/bin/zsh
# Q3 裸核臂 launch: 串行 2 reps, nohup+disown 脱离会话 (macOS 无 setsid)
cd "$(dirname "$0")"
rm -f sm-q3-bare-r1.json sm-q3-bare-r2.json
nohup python3 run_q3_bare.py 1 2 > q3-bare.log 2>&1 &
PID=$!
disown
echo $PID > q3-bare.pid
echo "PID=$PID"

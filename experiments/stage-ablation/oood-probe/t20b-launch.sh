#!/bin/bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
PY=/usr/bin/python3
nohup env SM_CKPT_DIR=t20b-ckpt-off $PY run_t20b_acceptance.py off > t20b-off.log 2>&1 &
PID_OFF=$!
disown
nohup env SM_CKPT_DIR=t20b-ckpt-on $PY run_t20b_acceptance.py on > t20b-on.log 2>&1 &
PID_ON=$!
disown
printf '{"pid_off": %s, "pid_on": %s, "launched_at": "%s"}\n' "$PID_OFF" "$PID_ON" "$(date +%FT%T%z)" > t20b-pids.json
echo "launched off=$PID_OFF on=$PID_ON"

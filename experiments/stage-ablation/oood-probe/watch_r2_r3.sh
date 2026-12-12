#!/bin/bash
# r2→r3 自动接力: r2(pre-split 基线) 结束 → 跑 r3(post-split) → r3 出 I1-I5
# r2 的 I1-I5 由 Lead 通过 process_manage poll 的 stdout 核对 (hermes 管理, 无本地日志文件)
# 全程日志 tee 到 watch_r2_r3.log
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
R2PID=62495
echo "[$(date '+%H:%M:%S')] watcher 启动, 盯 r2 pid=$R2PID"
while kill -0 "$R2PID" 2>/dev/null; do
  sleep 60
done
echo "[$(date '+%H:%M:%S')] r2 结束 (pid $R2PID 消失)"
sleep 20   # 等 r2 输出文件 flush 落盘
echo "[$(date '+%H:%M:%S')] r2 输出文件状态:"
ls -la sm-t0-mech8-r2.json 2>&1 | tee -a watch_r2_r3.log
echo "[$(date '+%H:%M:%S')] 启动 r3 (post-split)"
python3 run_t0_mech8.py 3 > r3_stdout.log 2>&1
R3EXIT=$?
echo "[$(date '+%H:%M:%S')] r3 结束 exit=$R3EXIT" | tee -a watch_r2_r3.log
python3 verify_i1_i5.py 3 r3_stdout.log 2>&1 | tee -a watch_r2_r3.log
echo "[$(date '+%H:%M:%S')] 接力完成, 结果见 watch_r2_r3.log"

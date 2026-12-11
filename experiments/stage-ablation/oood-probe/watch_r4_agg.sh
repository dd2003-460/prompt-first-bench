#!/bin/bash
# 二段接力: 一段 watcher (r2→r3) 结束 → 跑 r4 → 验 r4 → S1-S3 聚合 (2 3 4)
# 一段 watcher 会在 r3 结束 + verify 后退出
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
STAGE1_PID=79787
echo "[$(date '+%H:%M:%S')] stage2 watcher 启动, 盯一段 watcher pid=$STAGE1_PID"
while kill -0 "$STAGE1_PID" 2>/dev/null; do
  sleep 60
done
echo "[$(date '+%H:%M:%S')] 一段 watcher 结束 (r3 应已 verify)"
sleep 20
# 保险: 若 r3 输出还没 verify, 补跑一次 (幂等)
python3 verify_i1_i5.py 3 r3_stdout.log 2>&1 | tee -a watch_r4_agg.log
echo "[$(date '+%H:%M:%S')] 启动 r4"
python3 run_t0_mech8.py 4 > r4_stdout.log 2>&1
R4EXIT=$?
echo "[$(date '+%H:%M:%S')] r4 结束 exit=$R4EXIT" | tee -a watch_r4_agg.log
python3 verify_i1_i5.py 4 r4_stdout.log 2>&1 | tee -a watch_r4_agg.log
python3 s1_s3_aggregate.py 2 3 4 2>&1 | tee -a watch_r4_agg.log
echo "[$(date '+%H:%M:%S')] 全链完成: 结果见 watch_r4_agg.log + s1s3-aggregate.json"

#!/bin/bash
# relay-r18.sh — r17 结束 → 起 r18(带 drain) → 扫描 → 报告 → commit
# D 睡前指令 (2026-12-13): 这些写入 goal, 明天验收。本脚本自动接力, 不需人盯。
# 日志: relay-r18.log (本脚本) + sm-t0-mech8-gs-r18-full.log (r18 全程)
set -uo pipefail
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
LOG=relay-r18.log
ts(){ date '+%F %T'; }
log(){ echo "[$(ts)] $*" | tee -a "$LOG"; }

log "relay 启动, 监控 r17 PID 78510"

# 1. 等 r17 进程结束
while kill -0 78510 2>/dev/null; do sleep 60; done
log "r17 进程结束"

# 2. 确认 r17.json 落盘 (runner 写完 json 才退出, 最多等 10min)
for i in $(seq 1 60); do [ -f sm-t0-mech8-gs-r17.json ] && break; sleep 10; done
if [ ! -f sm-t0-mech8-gs-r17.json ]; then log "ERROR: r17.json 未落盘, 中止"; exit 1; fi
log "r17.json 已落盘"

# 3. 起 r18 (新代码: 带终态验证 drain + 值传播扫描)
log "启动 r18"
python3 run_t0_mech8_gs.py 18 --gate-split --max-nodes 320 2>&1 | tee sm-t0-mech8-gs-r18-full.log
log "r18 结束 (python rc=${PIPESTATUS[0]})"

# 4. 确认 r18.json
for i in $(seq 1 60); do [ -f sm-t0-mech8-gs-r18.json ] && break; sleep 10; done
[ -f sm-t0-mech8-gs-r18.json ] && log "r18.json 已落盘" || log "WARN: r18.json 未落盘 (r18 可能异常退出)"

# 5. 值传播扫描 (r17 + r18)
python3 s1/value_prop_stale_scan.py sm-t0-mech8-gs-r17.json tasks/value-prop-stale-r17.json >>"$LOG" 2>&1
python3 s1/value_prop_stale_scan.py sm-t0-mech8-gs-r18.json tasks/value-prop-stale-r18.json >>"$LOG" 2>&1
log "值传播扫描完成"

# 6. 生成验收报告
python3 gen_acceptance_report.py >>"$LOG" 2>&1
log "验收报告已生成: tasks/acceptance-report-1213.md"

# 7. commit 留痕
cd /Users/a1-6/Desktop/workspace/pfb
git add experiments/stage-ablation/oood-probe/tasks/ \
        experiments/stage-ablation/oood-probe/sm-t0-mech8-gs-r18.json \
        experiments/stage-ablation/oood-probe/sm-t0-mech8-gs-r18-full.log 2>/dev/null
git commit -q -m "r17/r18 接力验收: r18 带终态验证 drain, 对比 r17 基线 (D 睡前指令 12-13)" 2>>"$LOG" \
  && log "已 commit" || log "commit 跳过 (无变更或失败)"
log "relay 完成"

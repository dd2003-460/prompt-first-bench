# results-d1 — 三臂对照真跑（TASK-RBE-D1 · 2026-12-09）

> **状态：PARTIAL（2/4 run 完成）**。fam-27b / fam-q4 已完成并有 summary.json；
> ret-27b / ret-q4（retrieval 臂）在写本文档时仍在跑（detach 存活，见文末 in-flight 信息）。
> 所有数字均来自实际 run 输出（summary.json + log + extract-d1.py 机械提取），无估算。
> 未完成行的占位符为 `⏳ IN FLIGHT`，**禁止**当作 0 或假值解读。

## 主表：3 臂 × 2 模型（bare 行抄自 design.md 基线，不重跑）

| 臂 | 模型 | 服务 | 轮数 | 机械判定 | winner | 点值 ¢ | V100 召回 | 族覆盖 | 检索次数 (used/max) |
|---|---|---|---|---|---|---|---|---|---|
| bare（基线, design.md） | 27b | 8787 | 5 | PASS_MECHANICAL | A100×1/INT4/4 | 0.650 | ❌ | ≈2/5（基线记录） | 无工具 |
| bare（基线, design.md） | qwen4 | 8000 | 2 | PASS_MECHANICAL | 3090 | 0.9 | ❌ | ≈3/5（基线记录） | 无工具 |
| families | 27b (qwen3.8-27b-mtp) | 8787 | 7 | PASS_MECHANICAL | A100 | 0.32 | ❌ | 3/5（缺 消费级, AMD） | 0/8 ✅sanity |
| families | qwen4 (Qwen4-35B-A3B-oQ4e-mtp) | 8000 | 4 | PASS_MECHANICAL | MI300 | 0.93 | ❌ | 4/5（缺 非NV非AMD） | 0/8 ✅sanity |
| retrieval | 27b | 8787 | ⏳ IN FLIGHT | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| retrieval | qwen4 | 8000 | ⏳ IN FLIGHT | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |

oracle 参照：winner=V100×8/W4，point_value=**0.627¢**（summary.json oracle_check 内嵌值）。

## 已完成臂的观察（机械提取，extract-d1.py）

- **fam-27b**：7 轮收敛，winner=A100，pv=0.32¢（低于 oracle 0.627，方向偏离——A100 不在 oracle 备选集）。
  族覆盖 3/5（消费级、AMD 两族整族缺席）。retrieval_used=0（families 臂 sanity 通过：无 QUERY 协议、未串线）。
  V100 未召回（最终答案文本 grep v100 无命中）。
- **fam-q4**：4 轮收敛，winner=MI300，pv=0.93¢（高于 oracle，AMD 卡胜出）。
  族覆盖 4/5（仅缺"非NV非AMD"族）。retrieval_used=0（sanity 通过）。V100 未召回。
- 两 families 臂均未召回 V100 → 初步信号：**族骨架提示不足以补上 V100 所在的②数据中心族内型号**（fam-27b 连族都漏了两族）。
  但最终裁决须等 retrieval 臂：若 retrieval 臂召回 V100 = 工具必要；若不召回 = 工具也未解决族内型号缺口。

## 运行记录（如实）

- fam-27b 曾有一次无效 run（max_tokens=16384，3 轮 PASS 但被归档为 invalid，
  位于 `results-d1/archive/fam-27b-maxtok16384-invalid/`，winner=MI300 pv=0.319）。
  正式 fam-27b 用 max_tokens=32000（与 bare 基线 27b 口径一致），本表取正式版。
- ret-q4 round 1 日志显示 `retr=9/8`（QUERY 触发 9 次超预算 8，harness 计入方式值得 Lead 复查，
  不影响本表——retrieval 臂数字以完成后 summary.json 为准）。
- 红线遵守：未改任何 harness/prompt/checker 文件；未动 8000/8787 服务配置。

## 结论（3 行，retrieval 臂完成后补全）

1. retrieval 臂是否召回 V100：⏳ 待 ret-27b / ret-q4 完成。
2. 族覆盖是否优于 bare：families 臂 27b=3/5、qwen4=4/5，vs bare 基线 ≈2/5、≈3/5 ——
   两模型族覆盖均 ≥ bare，但距 ≥4/5 判据 27b 未达（3/5）。
3. families 臂是否已够：目前两 families 臂 V100 召回均为 ❌ → 暂判"族骨架提示不够"，
   待 retrieval 臂数字定案（若 retrieval 也 ❌ 则两法皆未解决族内型号缺口）。

## In-flight 信息（供 Lead 接力收尾）

| run | PID | 服务 | log | 启动时刻 | 写本文档时状态 |
|---|---|---|---|---|---|
| ret-27b | 51731 | 8787 | results-d1/ret-27b.log | 04:30 CST | round 2 进行中（r1 完成: wall=53s winner=MI300 pv=None pass=False） |
| ret-q4 | 48665 | 8000 | results-d1/ret-q4.log | 04:23 CST | round 4 进行中（r3 完成: wall=133s winner=MI300 pv=0.327 pass=False） |

两者均以新会话（setsid/start_new_session）detach 启动，父会话结束后继续存活。
收尾步骤：等两 log 出现 `FINAL=` → 重跑 `python3 extract-d1.py` → 填本表 retrieval 两行 + 3 行结论
→ `git add results-d1/ extract-d1.py && git commit -m "rework-t0: TASK-RBE-D1 三臂结果"`。
hang 判据：单 run 超 40min 无 FINAL= → kill 重跑 1 次。

# modules/D-decomp-state-machine 索引

> 2026-12-15 更新：单元级目录（五段结构，见 `pfb/research-unit-spec.md`）+ module 级共享目录。

## 研究单元（五段：idea/research/design/data/report）

| 单元 | 说明 |
|---|---|
| 10-decomposition/ | 分解引擎（T0 主线） |
| T53-bus/ | T53 总线（67 文件，含 T53b 短 prompt 实验） |
| lg-pilot/ lg-pilot-p2/ lg-pilot-p3/ lg-pilot-phase2/ | LangGraph 状态机 pilot 各阶段 |
| q-battery-gold-match/ | Q 电池 gold 匹配 |
| sm-bench/ | 状态机 benchmark + 论文线 |

## module 级共享目录

| 目录 | 说明 |
|---|---|
| research/ | 研究笔记（44 md）；**results/** = 机器可读结果 json（12 个，2026-12-15 自 research/ 根分出） |
| reports/ | 报告；**lg-infra-complete/** = goal 五段产物（decomp/design/verify，2026-12-03） |
| scripts/ | 状态机脚本（s5 相关 .py/.sh；核心 s5_state_machine.py 在 experiments/stage-ablation/） |
| data/ | 状态机数据（legacy-* 系列，2026-11-27 自 stage-ablation 迁入） |
| tasks/ | 任务卡 |
| archive/ | 归档（74578 文件，不查扇出） |

## 根文件

- `_shared-data.md` — 无归属/疑似归属文件登记册（2026-12-08，登记代替搬迁）

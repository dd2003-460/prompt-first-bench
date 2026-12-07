# origin: ai
# T53-bus 单元 · data（补写 2026-12-08）

## 原位产物（本单元目录下，不搬迁）
| 组 | 文件 | 角色 |
|---|---|---|
| 总线状态 | `cc-state.json` / `cc-state-sm-matched.json` / `cc-stop-block-count.json` / `lead-inbox.jsonl` | cc↔lead 通信总线状态（T53 名字由来） |
| 任务卡 | `data/cards/TASK-D01..D06-*.md` | T53 系列任务卡（decomp 主线/teamer brief/monitor loop/icl 机制/cc 审计/file bus） |
| 核验 | `data/checkpoints-and-tests.md`（2026-11-20 卡点清单+测试矩阵） | 04-verify 用 |
| 异常 | `data/anomaly-watchlist.md`（13/62 早期 run 分布核验） | 04-verify 待核验清单 |
| 通讯 | `data/cc-to-lead.md` | CC→Lead 汇报（2026-11-18） |
| 任务书 | `data/TASK-T53b-ablation-runs.md` | T53b 消融 run 任务书 |
| 预算臂 | `budget-inst-v2/`（ACCEPTANCE-NOTES/DESIGN/TASK/aggregate_gates/verify_independent 等） | inst-v2 预算臂验收与独立核验 |
| 子臂 | `budget-base-path/` / `budget-q9-recalib/` / `pilot-stage/` | 预算基线路径 / Q9 重标定 / pilot 阶段 |

## 关联（module 级原位）
- agi-budget-paper 单元引用的判官数据在本单元：`budget-inst-v2/web-llm/g5-*.json`（跨单元引用，硬编码路径）

## 素材缺口
- `data/cards/` 共几张未逐一清点（head 只见 D01-D06 前缀）；budget-* 子臂内部结构未深入，只登记入口。

# pfb 索引（prompt-first-bench 独立仓）

> 独立 git 仓（prompt-first-bench.git），外层 projects/INDEX.md 有替身行。纯索引。

| 目录 | 说明 |
|------|------|
| `bench/` | 评测资产：题面（questions/ 统一收口）+ gold + 判分尺（见 `bench/INDEX.md`） |
| `modules/` | 研究单元容器（8 模块，单元五段结构，见 `modules/INDEX.md`） |
| `experiments/` | 实验落盘（stage-ablation 为主：S0–S5 × D1 消融 + 历史 gold） |
| `tasks/` | 当前任务卡（临时状态，可改） |
| `memory/` | 完整探索记录（不删） |
| `loop/` | 1-loop 六阶段 SOP + ROUTING.md 路由表 + 阶段增强件 |
| `loop-artifacts/` | loop 运行产物（contracts/stages/fields/advance） |
| `sop/` | 本仓 SOP（pfb-domain/gold-tree.md 等） |
| `scripts/` | 工具脚本 |
| `tools/` | 工具（defgate 等） |
| `docs/` | 设计说明（pfb-steps-thinking-frame 等） |
| `knowledge-base/` | 知识库 |
| `arena-prompts/` | arena 派发 prompt |
| `receipts/` | 回执 |
| `checkpoints/` | 长跑 checkpoint |
| `outputs/` | 输出产物 |
| `demo/` | 演示（含 Q1 gold 拷贝） |
| `archive/` | 归档（不查扇出） |

状态：`loop-state.json`（唯一运行状态）+ `loop-events.md`（事件日志，只走 `ralph events . --tail`）。

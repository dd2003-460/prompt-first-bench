# origin: ai
# lg-pilot-p3 单元 · data（补写 2026-12-08）

## 原位产物（本单元内）
| 文件 | 角色 |
|---|---|
| `graph025.py` / `graph045.py` | 02.5 交叉核验 / 04.5 最终复核带环图 |
| `pipeline.py` | 跨阶段流水线（while 化 + 回退捕获 + SqliteSaver） |
| `run.py` / `worker.py` | driver / 节点执行（8787 单飞） |
| `lg_status.py` | 状态视图 writer（D 看项目进展的界面） |
| `receipts/p5a-status-view-*.md` | 状态视图回执 |
| `receipts/p5b-pipeline-*.md` / `p7-*.md` / `p7b-*.md` / `p6b-*.md` | resume 修复 / 回退边 / 回退捕获 / 02 桥接回执 |
| `receipts/_pipe-a-out.json` / `_pipe-d-1.json` / `_pipe-d-2.json` / `_regress-p2/p3.txt` | 场景轨迹 + 回归输出 |
| `result-live025.json` / `result-live045.json` / `result-p3.json` / `result.json` | LLM-live 与 pipeline 结果 |
| `ckpt*.sqlite` | checkpoint（含 ckpt-pipeline.sqlite 跨进程断点） |
| `_probe_carryover.py` / `_probe_reinvoke.py` | carryover/重 invoke 行为探针（P7b 设计依据） |

## 关联（module 级原位，不搬迁）
- `research/lg-pilot-p3-task.md`：任务书（交付物 + 工程要求引用 p2-task §4）
- `design.md`（本单元内）：P7b 任务书（while 化 + 回退捕获 + PIPE-E）

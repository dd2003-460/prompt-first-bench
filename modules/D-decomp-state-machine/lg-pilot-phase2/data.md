# origin: ai
# lg-pilot-phase2 单元 · data（补写 2026-12-08）

## 原位产物（本单元内）
| 文件 | 角色 |
|---|---|
| `graph.py` | 1-loop 02 信息调研 local-first 带环图（plan→search→verify→gate） |
| `run.py` | driver（A/B/C/D 场景） |
| `result-A.json` / `result-B.json` / `result-C.json` / `result-D.json` | 四场景结果 |
| `result-run-output-phase2.txt` | 场景轨迹文本（A_PASS/B_PASS/C_PASS 行 + TRACE） |
| `research-notes/` | 真实笔记语料（budget-control-local.md 等，search 节点检索对象） |
| `data/` / `ckpt*.sqlite` | 运行时数据 / checkpoint |

## 关联（module 级原位，不搬迁）
- `research/lg-pilot-phase2-task.md`：任务书（真实 goal 定义 + 图结构 + 验收）
- commit c17ef54a7（阶段 2 真实负载 PASS 落点，见 lg-migration-roadmap.md 前置判决行）

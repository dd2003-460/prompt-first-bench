# origin: ai
# lg-pilot 单元 · data（补写 2026-12-08）

## 原位产物（本单元内）
| 文件 | 角色 |
|---|---|
| `graph.py` | 最小带环图（纯 LLM 占位节点 + FORCE_FAIL 开关） |
| `pilot-run.py` | 探针 driver（A 正常 / B SIGKILL 续跑 / C 环转三场景） |
| `result-A.json` / `result-B.json` / `result-C.json` | 三探针机器可读结果 |
| `result-20261201.txt` | 探针轨迹文本（A_PASS/B_PASS/C_PASS 行） |
| `data/` | 运行时数据 |
| `ckpt*.sqlite` | LangGraph sqlite checkpoint（B 场景断点续跑证据） |

## 关联（module 级原位，不搬迁）
- `research/lg-pilot-plan.md`：代码+任务书（为什么做、派发前三问）
- `research/lg-pilot-hypotheses.md`：假设表 H1-H5 状态跟踪（成立/排除/待测/重新加入机制）
- commit 220435b13（阶段 1 表达力 PASS 落点）

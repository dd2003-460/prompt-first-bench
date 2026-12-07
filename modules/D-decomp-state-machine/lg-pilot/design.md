# origin: ai
# lg-pilot 单元 · design（补写 2026-12-08）

## 控制变量
| 变量 | 取值 | 说明 |
|---|---|---|
| 场景 | A=正常推进 / B=重启恢复 / C=质疑-检索回环 | 三探针场景，各自隔离测一类机制 |
| 图结构 | langgraph 带环子图（graph.py） | challenge→retrieve→verify 环 |
| 状态后端 | MemorySaver（本单元；p3 才换 SqliteSaver） | 跨进程 resume 是本单元已知短板 |
| LLM | 27b 本地（同族） | 判分/分解均单模型，未做异族对照 |
| 停止条件 | MAX_REWORKS 类上限 | 具体档位见 graph.py（未逐行核，[待核验]） |

## 操作化
- `graph.py`：带环状态机本体（节点=阶段，边=转移+回退）
- `pilot-run.py`：三场景驱动器，产物 result-A/B/C.json
- 假设 H1-H5 逐条挂探针场景（见 idea.md 假设表）
- 指标：场景 PASS/FAIL + 轨迹特征（restart 计数、challenge 次数、trace 长度）

## 素材缺口
- 具体 rework 上限数值与节点清单未逐行读 graph.py（防重复约束下只读了头部），标 [待核验]。

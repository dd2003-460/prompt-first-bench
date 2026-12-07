# origin: ai
# drb-bench — 控制变量矩阵 + 操作化（补段，据 TASK-B09/B10/B11/B12 任务书抽取）

## 臂矩阵（三臂对比，TASK-B09）
| 臂 | 思考 | 检索 | 备注 |
|---|---|---|---|
| A arena 裸跑 | frontier | arena 自带真搜索 | 外部参照 |
| B 27b 全流程 | 27b | 本地工具链 | 我方 baseline |
| C 混合 | 27b 拆解/推理/核验 | arena API | 干预变量：s5_state_machine.py 的 search_node 从 web-llm 换 arena API（TASK-B10 接口设计） |

## 固定维度
- 题：DRB queries/*.json（zh prompt 原题，不加方法论引导）
- 判分：四维 criteria.jsonl 0/1 加权，judge=qwen3.8-27b drb_judge.py
- 时间盒：每臂限时（B11 任务书）

## 泛化扩展（TASK-B12/B13）
≥5 题打赢 SOTA：新增 3 题 + 公开 SOTA 逐题基线 + judge n=3 median。

## 操作化
- 任务书：data/cards/TASK-B09..B13（arena 派发用）
- 回执：data/T53-B12-RECEIPT.json（指纹核验 + AC 逐条状态）

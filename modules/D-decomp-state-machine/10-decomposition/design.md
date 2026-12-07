# origin: ai
# 10-decomposition 单元 · design（补写 2026-12-08，抽自 research/TASK.md）

## 对象与场景
研究对象 = 「研究问题树分解五件套」：正交（子任务不重叠）+ 完备（覆盖全部目标）
+ 每层检查（执行不动才再拆）+ 回退重拆（错误推理器重规划）+ 留空标[待核验]（缺口/弃答）。
场景 = LLM agent 分解研究问题为树状子任务（#10 是 IDEA-review 排定的 top-1 主线论文候选）。

## 控制变量
| 变量 | 取值 | 说明 |
|---|---|---|
| 分解器 | LLM agent（27b 本地 + arena 交叉） | 分解树由 1-loop 01 阶段产出 |
| 核验 | arena 撞车核验（2026-11-24, 81be67cb9） | 近邻：ADaPT/VeriMAP/LODGE/覆盖率度量/DBA 弃答 |
| 终点指标 | 重叠率/覆盖率/回退率/留空率 | 可量化，可与 ADaPT/VeriMAP 头对头 |
| 负结果模块 | #53 收编为瓶颈定位/节点归因离线分析 | commit 5fa9dfe8b |

## 操作化
- 分解树产出走 1-loop 01 阶段 SOP（loop/prompt-first/01-goal-decomposition.md）
- 核验走 arena 外包（skill arena-outsource），回执落 `data/verify-receipt.md`
- 净增益实验（最难一击：证明五件套组合带来净增益 vs 拼凑）= 未做，见 report 素材缺口

## 素材缺口
- 分解树 v2 本体（commit b8f7a3691）在顶层 tasks/ 下已失踪，design 只能据 TASK.md 反推，降置信度。

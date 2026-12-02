# 调研笔记: 调研本地 27B autoresearch 系统的预算控制机制：有限推理预算如何在研究子任务间分配，本地 repo 已有哪些相关工作/结论
# goal_slug: budget-control-local


## [1] 子任务间预算分配的具体策略或实验结果未在现有摘录中体现，需定位相关设计文档或验证记录
检索词: 子预算
- 来源: /Users/a1-6/Desktop/workspace/knowledgebase/loop/prompt-first/01-goal-decomposition.md
  摘录: 82:- 预算/资源约束应以用户给出的总预算为约束；若讨论子预算视角，必须明确它只是待验证的下游分配问题，不得把未经阶段 02 成本核验的子预算写成阶段 01 结论。
- 来源: /Users/a1-6/Desktop/workspace/pfb/loop/01-goal-decomposition.md
  摘录: 82:- 预算/资源约束应以用户给出的总预算为约束；若讨论子预算视角，必须明确它只是待验证的下游分配问题，不得把未经阶段 02 成本核验的子预算写成阶段 01 结论。
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/objfunc/batches/b19.json
  摘录: 176:"content": "应用下述「阶段 01 方法论」（decomp 项目最终版，逐字遵循），对任务做完整的递归因素分解，产出阶段 01 工件并写入指定文件。\n\n## 任务句\n为本地部署 27B 级模型（以 Qwen3.8-27B 为基准）选出 2026 年 10 月中国市场性价比最高的硬件系统。\n\n## 背景（仅供理解任务，全部具体数值都只能作为「待研究假设」标注，不得当作已核验事实）\n- 时点：2026-10，中国大陆市场。\n- 用户现状：已有一台 

## [2] D1-think-token-budget 模块的 R3 前沿映射交付物中是否包含 token 预算分配算法或阈值设定
检索词: D1-think-token-budget
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-efficiency-optimization/INDEX.md
  摘录: 15:- `D1-think-token-budget` — thinking token 预算（R3 前沿映射已交付）
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-efficiency-optimization/tasks/D-decomp-state-machine/decomposition.md
  摘录: 15:| thinking-token-budget | `projects/AI-计算科学/D1-think-token-budget/` | R3 前沿映射（P1=prompt 级前沿，414.5ch/104tok 2.63x 短于 P0） |
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/memory/qanda-ledger.md
  摘录: 17:| 2026-10-18 | m00980 | 不是让你解决思考太长问题吗，为什么你主要让ai算数而且看起来也不像bench (D1-think-token-budget) | AIME 2025 本身就是 bench：Qwen3-32B 技术报告官方表里 thinking−non-thinking gap 52.7pt 的那行，官方公开 30 题（经 hf-mirror 取）；subagent 运行就是实验本身——同一题 × 3 个提示臂（P0 默认/P1 answe

## [3] reasoning-budget 参数在实际系统中的动态调整逻辑或配置规范未明确，需查找实现细节
检索词: reasoning-budget
- 来源: /Users/a1-6/Desktop/workspace/knowledgebase/loop/prompt-first/00-common-review.md
  摘录: 34:- **不要硬编码特定模型/服务的配置参数**（如 `enable_thinking`、`reasoning-budget`）
- 来源: /Users/a1-6/Desktop/workspace/pfb/loop/00-common-review.md
  摘录: 34:- **不要硬编码特定模型/服务的配置参数**（如 `enable_thinking`、`reasoning-budget`）
- 来源: /Users/a1-6/Desktop/workspace/pfb/loop/examples/00-common-review-examples.md
  摘录: 27:→ 硬编码：设置 reasoning-budget=1000

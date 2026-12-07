# origin: ai
# drb-bench — 命题与预言（补段，据 data/cards 任务书抽取，置信度高）

## 命题
在 DeepResearch Bench（DRB）上量出 pfb S5 管线的真实水位并对标 SOTA（CellCog Max 56.72）；同时检验"27b 做思考 + arena 做检索"的混合架构能否超过 arena 裸跑——若能，说明 27b 的拆解/核验能力是真实增量而非摆设。

## 可证伪预言
- P1: 本地 S5 管线在 DRB 上接近 0 的病根是检索通道对中文题全盲（drb-1/drb-2 = 0.0）。若换英文题仍近 0 → 病根在管线不在检索语言。
- P2: 混合架构（27b 拆解 + arena 检索）> arena 裸跑。若 ≤ → 27b 层无增量，混合架构否决。
- P3: 公开 SOTA 分数可得逐题（question-level）口径。若只有 bench-level → 对标只能做粗口径，须在报告里显式降级声明。

## 判分口径
四维 criteria.jsonl 逐条 0/1 加权；judge = 本地 qwen3.8-27b drb_judge.py；同族偏差仅相对有效。

# origin: ai
# g9-gold-independence 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 域 | nat 15 对 / soc 21 对 / gpu 105 对（共 141 对） |
| 判据 | LLM-judge 本体论反例（Decision 22） |
| 重构臂 | soc=链式 rubric（C 项=2 独立维度+链完整度）；gpu=hub 合并+元维度剔除；nat=方法/实例拆分 |
| 可逆性 | GOLD 旧值全保留，v2 可一键回退 |

## 操作化
- scripts/g9_independence.py 出判定分布；s8b_pilot.GOLD_V2 + compute_J 消费 v2。

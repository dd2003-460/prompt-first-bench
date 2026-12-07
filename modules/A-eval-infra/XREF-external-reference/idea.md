# origin: ai
# XREF-external-reference — 命题与预言（补段，据 design.md + report.md 抽取，置信度高）

## 命题
frontier 模型 + 真搜索在完整研究题（Q2 模型选型，gold 24 节点）上，能在覆盖/矛盾深度/gold 命中上超过 27b plain prompt（S0 基线），且差距可按维度归因到"模型能力缺口"vs"prompt/hook 缺口"。这是给 pfb 执行系统的**外部参照点**（组件参照，非系统对系统比较）。

## 可证伪预言
- P1: frontier+真搜索在 O1（候选覆盖）/O2（矛盾深度）/O3（gold 命中）上高于 27b plain（S0 3 rep）。
- P2（归因判据）：若 O3 差距大 = 模型能力缺口（27b 分解不出深层节点）；若 O1/O2 差距大而 O3 接近 = prompt/hook 缺口（有能力未触发）。两条都不成立（全面持平或反超反转）→ 参照点失效，需换题/换模型。
- P3: 外部参照臂的"不确定点清单"质量可与 27b defensive language 对照出高下（谁更知道自己不知道）。

## 判分口径
rubric-v3（O1-O5），gold = projects/decomp/bench/gold-model-selection/tree.md；跨模型比较标注"judge 同族偏差，仅相对有效"。

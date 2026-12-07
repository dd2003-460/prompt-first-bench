# origin: ai
# 单元: sm-bench-sota — SM-bench SOTA 基准线（S5）

## 命题
SM-bench 作为"结构质量"基准，其 SOTA 判据（闭卷/开放题分层 + 判分口径）可以稳定产出可复现的 SOTA 排名；判分口径（judge 版本 + rubric 档位）是排名有效性的前提。

## 可证伪预言
- P1: 同 judge 版本下，闭卷 SOTA 排名在跨日重跑中保持序关系（序翻转 → 判分口径不稳定，排名无效）。
- P2: SOTA 判据 v3（closed-sota-v3）相对早期版本的排名变化可完全归因于判据变化（若出现无法归因的翻转 → 判据仍有隐藏自由度）。

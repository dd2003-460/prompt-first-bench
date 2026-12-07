# origin: ai
# 单元: salpha-objective — S_α 树分解目标函数线（设计+审计+prior-art+hack 复现）

## 命题
树分解目标函数 S_α=Σ[n·ln kₙ + α·kₙ·ln n]（层级结构奖励）+ β 冗余罚项可作为 decomp 的过程监控指标；但其区分度主要来自 structural 项，真正防分解爆炸的是 fanout cap 而非 β 罚项；无冗余惩罚的历史版本（β=0）会复现 ICL hack 行为。

## 可证伪预言
- P1: S_α 的 redundancy 罚项贡献 <10%（r12 树上实测 5.5%）→ 若某树上 β 罚项贡献 >20% → "structural 主导"结论域受限。
- P2: β=0 臂（无冗余惩罚）的分解行为复现 v13 时代的 hack 形态（节点数膨胀/近义重复率显著高于 β=3 臂）。
- P3: S(T)=Σₙ n·ln(kₙ) 构造的 novelty 判定可被 prior-art 调研支撑或否定（T51 结论先行）。

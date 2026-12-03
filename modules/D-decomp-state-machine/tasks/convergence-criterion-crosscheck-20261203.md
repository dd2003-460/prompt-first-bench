# 交叉核验：递归分解收敛/终止条件的成熟做法

日期 2026-12-03 · 触发：无预算臂实测发现 necessary 过滤器 pass_rate 在同输入下跨 run 剧烈波动（r1/r2 round1 放 3/26=11%，无预算臂 round1 放 20/26=77%）→ "惩罚冗余"终止条件目前骑在 LLM 采样噪声上，非稳定机制。
方法：ego-browser 问两家独立网页 LLM（ChatGPT + Perplexity），同一问题轻改写，记录一致/分歧。

## 两家一致的核心结论（conf 高，2 源同向）
1. **原始 pass_rate 阈值应退役为主终止判据**。理由：pass_rate 混淆了三件事——提案质量、judge 松紧、真实收敛度；低 pass_rate 可能只是 judge 这轮抽紧了，不是"没有新因子了"。
2. **两层分离**：
   - Layer 1 稳定单个二值判断：多采样/自适应投票（2-of-3 或序贯投票：先 2 判，不一致加第 3，最多 N）。注意同模型多采样有相关误差，共识≠真理。
   - Layer 2 监控真实发现产出（discovery yield），不用原始 pass_rate：Y_t = 独立核验的新因子数 / 候选评估成本。
3. **序贯停止**：EWMA/CUSUM 平滑轮级噪声 + 最小产出阈值；要正式错误控制用 SPRT。先用 EWMA/CUSUM 起步。
4. **无 gold 参考时的收敛估计**：capture-recapture（两独立 run 的因子集重叠估未发现量，Chapman 估计式）——作诊断不作证书。
5. **关键概念区分（ChatGPT 强调）**：CONVERGED（边际价值低，统计停止）≠ COMPLETE（满足独立定义的覆盖规格）。状态机要分开报这两个状态，别让统计停止悄悄变成"完备"声明。

## 分歧点（记录，不平均）
- ChatGPT 更强调"分离两个问题：候选是否与现有节点语义不同 vs 候选是否对目标有贡献"（necessity 谓词混淆了这两者）。
- Perplexity 更强调"Bayesian 后验估计每轮真实接受率 + 池化 parent 变异"。
- 两者都同意：先跑对照实验定位不稳定性来自 judge 还是 proposer（同 26 候选×同 judge 重复 10 次 = judge 方差；不同候选批×固定 judge = 提案方差）。

## 对我的 setup 的可检验落点（T20 候选）
- 最便宜探针（先做这个，定位噪声源）：同 26 候选 + 同 judge prompt 重复判 10 次，算 pass_rate 方差 → 若方差大=judge 锅（加多采样投票）；若方差小=proposer 锅（提案分布问题，投票救不了）。
- 若 judge 锅：necessary 判断改 2-of-3 投票（成本×2~3），pass_rate 变稳后再谈终止阈值。
- 终止判据从"pass_rate<0.3 连续 2 轮"升级为"verified discovery yield 经 EWMA 平滑后连续低于最小有用产出"。
- 无预算臂跑完后的自然收敛节点数 + 覆盖数 = 这个机制的真实基线，再决定 T20 要不要做、做多深。

## 来源
- ChatGPT（ego-browser 已登录，2026-12-03）：方法表 12 种 + 三层架构 + CONVERGED/COMPLETE 区分。
- Perplexity（ego-browser 已登录，2026-12-03）：30 来源，Bayesian 后验 + 2-of-3 + capture-recapture 审计 + CUSUM/EWMA 仅作报警。
- 两家独立，结论方向一致（退役 pass_rate 阈值 + 稳定判断层 + 序贯产出监控），无方向性分歧。

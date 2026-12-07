# idea · landing-probe（D 式判断落地探针）
# origin: ai · 2026-12-08 补写（据 run log 反推，单元无独立 idea 原件——素材缺口，置信度降档）

## 命题（据 log 反推）
d-general-judgment 的 4 维/5 维 D 式判断（质疑方向/查前人/找更快/性价比）
能否"落地"进生产 prompt 变体并在真实任务上稳定产出？
探针设计 = 任务 × 变体矩阵：同一任务在不同 prompt 变体（A 系=分析臂、
T5x 系=4 维模板注入、V1x/V2x 系=5 维/前提审计模板注入）下跑 27b，
看判断是否真的出现（前提矛盾识别、维度覆盖）。

## 可证伪预言（据 log 内容反推，conf 降档）
- 注入模板变体（T5x/V1x/V2x）应在"任务前提与已结案结论冲突"的任务上
  稳定识别前提矛盾（log 显示 T51-T56/V11-V13/V21-V23 均输出"任务前提不成立"类判断）。
- 朴素分析臂（A 系）也能识别矛盾但格式不稳（v6 log 中 A3 出现 4096 token 长输出、
  v7 中 A3 ok=False NULL）。

## 任务集
- v6n6：task1_q9scan（Q9 下界扫描队列执行决策）+ task2_judge70b（换 70B judge 重跑），
  各 18 变体（A1-A6, T5, T51-T56）。
- v7：T0_q9restart（重启 Q9 出 coverage ω² 数）+ T1_q9scan + T2_judge70b，
  各 12 变体（A1-A3, V11-V13, V21-V23, V2nc1-3；nc=不带 conclusion 后缀变体）。

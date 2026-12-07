# origin: ai · 2026-12-08 · 五段补全（T11-r2 遗留：本单元此前只有 data/，idea/design/report 缺段）
# idea — stage-ablation（1-loop 阶段消融主实验总线）

## 命题

1-loop 研究管线的各阶段组件（分解/调研/核验/结构化输出/完整流程）对最终产出质量的贡献**不均匀且可测量**；其中「分解」与「检索+核验」的贡献大小依赖于 judge 身份（同源 vs 异源），这一 judge 依赖性本身是核心发现之一。

## 可证伪预言（源自 T17 设计，见 modules/B-pipeline-ablation/research/T17-stage-ablation-final-report.md §实验设计）

- **H1**：S1（先分解再答）> S0（直接答）。分解步骤带来净增益。
- **H2**：S2（分解+arXiv 检索）> S1。检索带来净增益。
- **H3**：S3（分解+检索+交叉验证）> S2。交叉验证带来净增益。
- **隐含 H4**：S5（完整流程）≥ 各中间臂。

## 判据

- 臂间差 Δ 在同族 judge（qwen3.8-27B, gate-fixed）与异族 judge（arena GPT）下分别估计；
- 同一臂 Δ 在两 judge 下符号相反 ⇒ 「judge 依赖性」成立（论文核心证据）；
- 6 维评分 M1-M6（覆盖/诚实/结构/准确/来源/一致），权重见 score.py。

## 状态（截至 2026-12-08，据 report 反推，conf 0.7）

- T17 首轮（n=90）：H1 同族 CONFIRMED / 异族 REFUTED（符号翻转，核心证据）；H2 同族 CONFIRMED（+0.218）/异族 weak（+0.026，幅度差 8×）；H3 两 judge 一致近零（REFUTED，最稳健）。
- T22/T24/T26/T27/T35 各 r1-r3 后续 run 见 data/ 登记（experiments/stage-ablation/ 原位）。
- 老机械 judge mech-formula-judge-v1（L1-L5）已量过 T35：127 节点 parseable 0.9685（experiments/stage-ablation/oood-probe/mech-judge-T35.json，12-05 收口）。
- 新两层 judge（decomp-bench 仓 12-07 建成）尚未在本总线 run 上跑过 —— 缺口见 report.md。

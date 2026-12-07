# origin: ai
# gradient-descent 单元 · idea（补写 2026-12-08，抽自 litsurvey/ 两份 survey 头部）

## 命题
prompt 优化的"真实世界迭代（Route A：在线估计）vs 解析先验+泛函梯度下降（Route B）"
**不是二选一**，而是"B 定函数空间 + A 估计梯度 + 控制器管非平稳"的三段式。
（来源：litsurvey/2026-11-13-d35-realworld-vs-analytic-optimization-survey.md 总判决，conf 0.80）

## 可证伪预言（survey 五条判决）
1. **Q1**：文献无"纯 A 优于纯 B"或反向的干净对照；2025-2026 强证据指向 B 供函数空间 + A 供在线估计。
   最强单点证据 GEPA（NL 反思+Pareto 前沿，比 GRPO 平均 +6% 最多 +20%，rollout 少至 1/35）。
   反证：出现干净的 A/B 头对头对照实验。
2. **Q2**：可引用的失败条件存在且能拼成判据（Besbes/Gur/Zeevi 2014 变差预算下界、
   Suk & Kpotufe 2022 显著漂移自适应率、MBPO 模型误差界）；但**没有任何定理覆盖
   "策略自己改变环境"的自指情形**——那一档只能靠监控（Drift(t)、error-triggered controller），
   不能靠先验保证。
3. **Q4**：minimax/DRO 只能形式化"对指定裁判族的最坏情况保证"，不能形式化"目标函数不被 hack"
   （敌手空间不紧不可枚举）→ 防 Goodhart 可行形态=多样性项（与主指标测量通道正交）+裁判轮换+小样本人审。
4. **Q3**：<20 trials 下 BO 增量主要来自先验质量而非采集函数 → 本仓库该做"结构先验+少量定向单因子探测"，
   不上 GP-BO。（conf 0.66，低）
5. **勘误**：F-旧 survey 有 3 处 arXiv ID 指向完全无关论文（astro-ph×2、DeFi×1），
   其自评"ID 已核 0.90"不成立 → 凡引用 F-旧 ID 必须先过勘误表。

## 置信度
命题 conf 0.75（arena 双轮 survey + 勘误交叉；Q3 低 conf 0.66；实验设计 S4 尚未执行）。

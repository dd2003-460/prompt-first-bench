# origin: ai
# gradient-descent 单元 · report（补写 2026-12-08，抽自 litsurvey/ 文件头部）

## 结论
1. **领域坐标（2022-2025 三步走）**：LLM 黑盒盲搜（OPRO/APE）→ 梯度类比/进化算子
   （ProTeGi/TextGrad/EvoPrompt/PromptBreeder）→ 结构化离散贝叶斯+反思式进化（DSPy-MIPROv2/GEPA）。
   关键空白：**没有任何主流工作把"prompt 改变→模型行为分布漂移→历史评估失效"当一等公民问题**——
   全部假设静态基准+固定评测协议。这正是 D35 非平稳性问题的空白点；Route B"每 K 轮重估结构"
   文献无直接先例，但 RL/bandit 非平稳理论（Besbes et al. 2014 variation budget）提供现成数学语言。
   → `litsurvey/2026-11-12-prior-art-prompt-optimization.md`（conf 0.78，覆盖 ~65%）
2. **D35 总判决：三段式而非二选一**（B 定函数空间+A 估梯度+控制器管非平稳），conf 0.80；
   F-旧 的一条 gap 判断被本轮文献直接推翻。
   → `litsurvey/2026-11-13-d35-realworld-vs-analytic-optimization-survey.md`（conf 0.80）
3. **勘误（高 conf 0.95）**：F-旧 3 处 arXiv ID 指向无关论文（astro-ph 宇宙学×2、DeFi×1），
   自评"ID 已核 0.90"不成立 → 引用 F-旧 ID 必须先过 §11 勘误表。→ 同文件（conf 0.95）
4. **流程合规**：D35 走 1-loop 01→02→02.5→04→04.5 全阶段，机检 verifier 21 项，
   检索日志 7 组查询 26 源，覆盖率 65%→80%。→ `litsurvey/T53-D35-RECEIPT.md`（conf 0.9，回执一手）

## 素材缺口
- **实验设计（S4）未执行**：survey 只到"该做什么实验"，无实验数据落盘，未编。
- F-旧 survey 的 conf 0.78 是其自评；本轮 D35 survey 对其做了部分推翻+勘误，
  两份文件的结论冲突处以 D35 版为准（2026-11-13 晚于 2026-11-12）。

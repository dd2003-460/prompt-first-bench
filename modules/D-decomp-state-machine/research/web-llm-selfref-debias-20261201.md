# 自指环去偏方法 · 网页 LLM 交叉验证回执（2026-12-01）

kind: ralph_web_llm_cross_check
topic: LLM 评测自指环（AI gold + AI answer + AI judge 同族闭环）的去偏方法与判官噪声处理
observed_at: 2026-12-01T18:35:00+08:00
successful_provider_ids: [chatgpt, gemini]

## 问题
1) 『AI 写 gold + AI 答题 + AI 判分』同族闭环涉及哪些已知偏差？
2) 判官噪声（实测 20pp）> 效应量时，测量学标准处理？
3) 去偏手段性价比排序：确定性判分 / 人工核验 gold / 换异族判官 / 增大 n？

## ChatGPT（condensed）
- 术语：LLM-as-a-Judge + Self-Preference Bias（Spiliopoulou et al. 2025 "Play Favorites"；Pombal et al. 2026 rubric-based self-preference）+ criterion contamination（gold 与 judge 均无独立于被测家族的参照系）
- 噪声>效应：先做 Judge Reliability Audit（test-retest），报告 ICC/κ/α，建人工锚定集；效应量 < 测量不确定性时不报确定性结论，先修仪器。temp=0 不代表可靠（All Verdicts are Not Equal, 2026）
- 排序：①确定性判分 ②人工核验 gold ③换异族判官 ④增大 n（只能降随机误差，消不掉系统偏差）
- 统计原则：判官重复评分次数 ≠ 独立实验样本（pseudoreplication），实验单位=独立题目/独立生成结果

## Gemini（condensed）
- 术语：Self-enhancement/self-preference bias（Zheng et al. 2023 MT-Bench；Wataoka et al. 2024）+ Circularity/self-referential bias（gold/答卷/判官同源无外部锚）+ position/verbosity bias
- 噪声>效应：分解误差源算信噪比（Hidden Measurement Error in LLM Pipelines, 2026）；多判官/多次采样聚合 σ²→σ²/k；IRT（Rasch/Graded Response）剥离判官偏差与题难度；人工锚定做测量误差校正
- 排序：①确定性判分（低温度+逐节点二元 Yes/No+证据摘录）②人工核验 gold（抽检关键节点/高分歧样本即可）③换异族判官 ④增大 n（O(1/n) 降方差，边际成本最高）

## 一致判定（两源一致 = high conf）
1. **排序一致**：确定性判分 > 人工核验 gold > 换异族判官 > 增大 n。
2. **与我独立结论互证**：我 2026-12-01 机制级结论"判官噪声>效应 → recall 轴本 harness 不可测，修仪器别加 n"与两源的测量学标准处理完全一致（先修仪器/不报确定性结论/判官重复≠独立样本）。
3. **对我最有操作性的两点**：
   - 逐节点二元 Yes/No + 强制证据摘录（而非自由打分）→ 直接压低 20pp 随机抖动，成本极低。我的官方 scorer 已是"逐节点语义匹配"但判官输出自由度高，可收紧为二元+证据。
   - 人工/外部核验 gold 只需抽检关键节点（landmark + 高分歧样本），不需全量——比我原计划的"arena 全 25 节点对抗核验"便宜。

## 对 Q3 项目的落地（give-to-worker）
- gold 外部核验降级为"抽检版"：只核验 3 个 landmark + r1 未命中的 5 个节点（共 8 节点），不全 25。
- scorer 收紧方向：judge prompt 强制每节点输出 {matched: 0/1, evidence: 原文摘录}，禁止自由发挥（二元化降噪）。
- 实验单位纪律：n 按独立生成结果算，判官重跑不算新样本（我的噪声带测量本身符合此纪律）。

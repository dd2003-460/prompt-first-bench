# AGI 预算论文 · 外部红队验证（2026-12-03）

# origin: ai
# 目的：13 页稿子（tasks/research-agi-budget/paper/paper.pdf）0 错、引用全解，卡在外部红队验证（12-03 战略拐点收口动作）。
# 方法：把论文承重 claim 摆给异族 web LLM 当审稿人挑最致命弱点。≥2 独立源（Gemini + ChatGPT），矛盾处记录。
# 通道：ego-browser（已登录），非无头浏览器。

## 论文一句话
"Compute Budget Is a Cost Knob, Not a Quality Knob, in Budget-Controlled Research Agents"
分解式研究 agent（claim-graph 展开，节点预算 50/100/150/300，每档 3 复现），4×V100 本地 27B vLLM，
冻结 gold 标准两轴打分：coverage（gold 单元覆盖比例）+ verifiable concreteness（公式级具体度）。
承重数字：coverage 0.38@50→0.67@300（每复现非单调）；同族判官截断对照 0.667→0.476（49,335→6,600 字符），
异族判官零截断效应（12/42→12/42）但 ≥32,000 字符仪器上限崩溃；run 间方差 σ≈2.7-4.3（0-42 分制）
> 判官间分歧（pooled QWK κ=0.365）> 预算档差异本身；边际收益在 300 节点档外塌缩 2.0-3.4×（跨 3 域）；
推荐 budget=300 为成本效率操作点。发布冻结可复现 benchmark。

## 源 1：Gemini（gemini.google.com/app，2026-12-03 13:3x CST）

### (a) Top 3 弱点（按威胁度排序）

**1. 判官失效伪装成 agent 饱和（仪器上限 + 盲区）**
威胁标题 claim 的原因："quality saturates" 结论依赖一条有记录的 32,000 字符上下文上限的异族判官管线，
而 300 节点输出（~49k 字符）系统性超出它；同族判官接近随机一致（κ=0.365）且有自我偏好偏差。
当异族判官从 49.3k 截到 6.6k 字符零下降（12/42→12/42），这不证明"额外算力不加质量"，
而是证明判官对 ~85% 文本失明或在超上限后丢注意力。**你在测尺子断裂，不是 agent 停滞。**

**2. 统计功效不足 + 架构-模型耦合未控**
威胁原因：每档 n=3 复现、σ≈2.7-4.3（42 分制）→ 95% CI 约 ±6-10 分，比相邻档整个 delta 还宽。
更糟：只测单一分解拓扑（无约束 claim-graph 展开）+ 单一 27B 本地模型，把 claim-graph 广度与 test-time
compute 混为一谈。claim-graph 展开在明显子 claim 耗尽后自然边际递减——这对"花在验证/剪枝/回溯/更强
基础模型上的算力"什么都没说。

**3. "边际效率塌缩" 与 "零质量增益" 混淆**
威胁原因：coverage 从 50→300 节点几乎翻倍（0.38→0.67，相对增益 +76%），直接打脸标题。
300 节点外边际收益/节点降 2.0-3.4× 是标准的凹形边际递减——恰恰是"对数/凹缩放的 quality knob"的定义，
不是纯 cost knob（cost knob 意味着质量平坦，ΔQ/ΔC≈0）。

### (b) 每个弱点的最便宜化解

- **修尺子**：对已保存的输出跑分层 map-reduce 判官（每个 gold 单元对 ≤8k 字符分窗打分，或对每个 gold 单元
  检索 top-k 相关段落），另对跨档分层抽 20 个输出人工审计校准判官召回。**零新 agent rollout。**
- **修推断与范围**：把现有 run 池化进 isotonic/单调回归或混合效应模型（对连续的实际 token/节点数），
  而非依赖 n=3 的逐档 ANOVA；并把标题/claim 从 "Research Agents" 显式收窄到
  "Unpruned Claim-Graph Expansion in Mid-Scale (27B) Agents"。
- **修框架**：丢掉二元 "Cost Knob, Not a Quality Knob" 二分。围绕边际递减 + 评估视野塌缩重构：
  展示经验 Pareto 前沿，指出边际成本超边际质量增益的确切拐点（N=300）。

### (c) 摘要中最不可辩护的一句
标题/论点句本身（"Compute Budget Is a Cost Knob, Not a Quality Knob"）。
coverage 从 0.38 跳到 0.67——巨大且无可否认的质量增益。自家 headline 指标涨 29 个百分点却称预算
"not a quality knob"，任何细心的审稿人都会 desk-reject 或批 "authors contradict their own Table 1"。

### (d) 判决
**按当前写法不成立（Unsupported as written）。** 诚实的 claim 更弱：
"In unconstrained claim-graph research agents powered by 27B models, quality scales concavely with node
budget up to a sharp efficiency knee (N≈300), beyond which stochastic run-to-run variance and judge
context-window limits dominate marginal gains."

## 源 2：ChatGPT（chatgpt.com，2026-12-03 13:4x CST）

### (a) Top 3 弱点（排序）

**1. 标题把观测到的 coverage 等同于研究质量**
机制：coverage 只是质量的一个维度；节点变多机械地制造更多匹配 gold 单元的机会。公式级具体度（concreteness）
被提及但没有报任何 budget 条件下的结果。因此实验无法建立"budget 不提升质量"。
最便宜化解：coverage 与 concreteness 分开按 4 档报告；测 concreteness 在给定 coverage 条件下是否随 budget 改善；
必要时把 claim 重构成维度特定的。

**2. 测量仪器对输出长度不变性不成立**
机制：同族判官有截断敏感性；异族判官有硬 32K 字符失效边界。budget 增加输出长度 → 测量误差与自变量相关，
可以制造、压制或扭曲 budget-质量关系。判官分歧（QWK 0.365）叠加恶化。
最便宜化解：长度匹配的盲重判（相同抽取规则 + 已验证的输入长度上限）+ 小随机样本上做确定性 gold 单元匹配审计。

**3. 方差证据摧毁 budget 效应解释**
机制：每档 n=3、σ≈2.7-4.3 → 预算档差异可能小于随机波动；非单调复现进一步削弱剂量-反应解释；
边际效率计算不足以确立 300 是统计可靠的最优点。
最便宜化解：每档加到 ≥10 独立 run + 报 CI 和效应量 + 边际增益估计做 bootstrap；否则显式把 300 标为临时工程启发式。

### (c) 最不可辩护的一句
"Compute budget is a cost knob that buys volume/coverage, not a quality knob."
比证据允许的更强。研究测的是有限的操作性代理指标，不是整体研究质量；更关键的是**没有建立质量上的零效应**。
"not a quality knob" 尤其不可辩护：**未证明有改善 ≠ 证明无改善**（absence of demonstrated improvement is not
evidence of absence of improvement）。

### (d) 判决
二元 claim 不成立。可辩护的表述：
"Under the tested agent, hardware, benchmark, and budget range, increasing node budget primarily increases
gold-standard coverage, with diminishing marginal coverage returns; evidence that it independently improves
formula-level concreteness or overall research quality remains inconclusive."
审稿人底线：这篇论文建立的是一条有用的 **cost–coverage 前沿**，不是 cost–quality 分离。这个区别是根本性的，不是装饰性的。

## 交叉判决（Gemini + ChatGPT，2 独立源）

**共识（两源独立命中，高置信）**：
1. **标题的二元 claim（cost knob NOT quality knob）两源都判不成立**——这是红队的核心共识，方向一致。
2. **测量仪器长度不变性破坏**：两源都把判官 32K 上限/截断敏感列为承重墙级弱点（Gemini 排第 1，ChatGPT 排第 2）。
   测量误差与自变量（budget→长度）相关 = 可以制造/压制/扭曲 budget-质量关系。
3. **n=3 功效不足**：两源都指出 σ≈2.7-4.3 下 CI 宽于档间 delta，300 不是统计可靠最优点。
4. **最不可辩护句 = 标题/论点句本身**：两源逐字选中同一句。

**分歧（记录，不平均）**：
- 弱点排序第 3 位不同：Gemini 强调"边际塌缩≠零质量增益"（concave scaling 恰是 quality knob 的定义）；
  ChatGPT 强调"coverage≠quality + 没报 concreteness 的 budget 条件结果"。实质同源（都在说 coverage 代理了 quality），
  但 Gemini 的攻击更锋利（直接引标题自相矛盾：coverage +29pp 还叫 not a quality knob）。
- 诚实 claim 表述侧重不同：Gemini 版强调"concave scaling + efficiency knee N≈300 + 方差/判官上限主导边际"；
  ChatGPT 版强调"primarily increases coverage, diminishing returns, quality inconclusive"。
  两者可合并：**budget 主要买 coverage（凹形递减，拐点≈300），对独立质量轴（concreteness/整体研究质量）证据 inconclusive**。

**对论文的可执行结论（待 D 裁是否采纳）**：
1. 标题必须改——两源一致判 desk-reject 风险。候选诚实标题方向：从"cost knob not quality knob"
   改为"budget 买 coverage 的凹形前沿 + 质量轴 inconclusive（受判官仪器上限限制）"。
2. 最便宜的加固（零新 rollout）：map-reduce/分窗判官重判已存输出 + 长度匹配盲重判 + 20 输出人工审计
   （Gemini 方案）/ 确定性 gold 单元匹配审计（ChatGPT 方案）——两者都可在现有数据上做。
3. concreteness 轴的 budget 条件结果必须补报（ChatGPT 指出的证据空洞）——检查现有数据是否已含，若有则补表，若无则是真缺口。
4. 300 操作点：保留但显式降级为"成本效率工程启发式（n=3 功效限制下）"，或补 bootstrap CI。

**conf**：2 独立源共识 = high（对"标题 claim 不成立"这一判决）；具体化解方案的可行性 = medium（未在本系统实测）。

## 红队输入偏差自查（Lead 落盘后核对论文正文）

红队是基于**摘要级信息**评判的（我给两源的输入只含 headline 数字，未给 §6 全文）。核对正文后发现：

- **ChatGPT 弱点 1 的部分指控不成立**：它说"concreteness 被提及但没报 budget 条件结果"——但 §6 L149 明确写了 "the quality axis (verifiable concreteness) does not rise with budget in any measurable way"，且 L137-140 给了长度免疫的条件深度（Spearman ρ=0.271 无趋势）+ leaf-by-leaf n₂ 轴无上升。论文正文**已经报了** concreteness 的 budget 条件结果（是零结果）。→ ChatGPT 这条攻击打在信息缺口上，不在论文上。
- **Gemini 弱点 1/3 部分已被 §6 "honest core" 小节预答**：L109-152 已承认 coverage 轴与长度纠缠、长度调整后 300 节点与 50 节点不可区分、coverage 只应读作上限。→ 论文自我披露比红队以为的深。
- **仍然成立的（未被正文预答）**：①标题/摘要的二元措辞仍比正文诚实核心强——正文说"质量轴零增益+覆盖轴是混淆上限"，标题却说"NOT a quality knob"，且摘要 coverage 0.38→0.67 的正面数字摆在"not a quality knob"旁边，自相矛盾观感真实存在（两源独立命中，不因信息偏差作废）；②n=3 功效/CI 问题正文未充分处理（§6 只说 CI including zero in Q7，未给档间 delta 的 CI 对比）；③map-reduce/分窗判官重判（化解 32K 上限）正文未做也未提。
- **净结论**：红队共识中"标题必须改"= 成立且最高优先（零成本，改措辞）；"仪器加固（分窗判官重判已存输出）"= 成立且零新 rollout；"concreteness 补报"= 不成立（已报，红队信息偏差）。

## T18 仪器效度发现（Lead 2026-12-03 核一手事实，supervisor 层）

per-node 重判脚本（q9-pernode-rescan.py）把 run 全文（口径=节点 claim+evidence 拼接，非 JSON dump）截到 30K 再喂判官。各档真实保留率（checkpoint meta 一手）：
- 50 档：full 12-16K，**retained=1.00，无截断**（3 run 全验证）
- 100 档：full 37K，retained=0.81（截 19%，r1 已验证）
- 150/300 档：[待测] 未跑到（脚本按 50→100→150→300 顺序）；claim+evidence 口径下预估截断率高于 100 档但远低于整 JSON dump 口径的估计

**修正说明**：本节初版用整 JSON dump 长度估"300 档截 90%"，口径错误（dump 含元数据，claim+evidence 拼接短得多），已按 checkpoint meta 真实值更正。

**判决解读（按已验证口径）**：
- 50 档判分零截断=该档数据干净
- 趋势仍在（50→300 升）→ 强证据（高预算档即使有截断仍升 = coverage 轴铁实）
- 趋势消失 → 需谨慎：100 档已截 19%，150/300 截断更深，需先核各档 retained_frac 再判"伪影 vs 截断偏倚"

**修复选项（若趋势消失且截断是主因，零新 rollout）**：
(a) 提高 TEXT_LIMIT 或分窗（claim+evidence 口径下多数 run 单窗可容）；
(b) 300 档 map-reduce：分窗判"claim 是否在任窗出现"再 OR 聚合。
当前 T18 先跑完，跑完核全档 retained_frac 再裁决。

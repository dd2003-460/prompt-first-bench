# Collision Check：candidate thesis novelty 分层判定

**日期**：2026-12-03
**目的**：收口成论文前，验证 candidate thesis 的 novelty 是否成立（collision-research skill 流程）。
**方法**：arXiv export API，5 个 query 组（judge+verbosity / judge+length bias / length+bias+eval / compute budget+agent / reward hacking+length），每组 top 8，screen by title + abstract。
**directive_source**：③ Lead 推导层（collision 结果是检索事实，thesis 重定位是推导，D 可纠正）。

## 分层 Verdict

| Layer | Claim | Verdict | conf | 依据 |
|---|---|---|---|---|
| L1 | "LLM judge 有长度/冗长偏倚"（通用发现） | 🔴 collision | 0.9 | 多篇 2024-2026 直接碰撞（见检索日志） |
| L2 | "budget-controlled research agent 中 compute budget=成本旋钮非质量旋钮 + 截断对照因果 + 长度免疫测量" | 🟡 combination gap | 0.65 | 检索表面无直接碰撞；最接近 3 篇机制不同；**全文 concept-level 深读待做** |

## L1 collision 证据（judge 长度偏倚 = 老生常谈）

| arXiv 标题 | 日期 | 碰撞点 |
|---|---|---|
| Explaining Length Bias in LLM-Based Preference Evaluations | 2024-07 | 直接讲 judge 偏好更长回答 |
| ODIN: Disentangled Reward Mitigates Hacking in RLHF | 2024-02 | reward hacking on response length |
| Mitigating the Bias of Large Language Model Evaluation | 2024-09 | judge bias mitigation |
| Penalizing Length: Systematic Bias in Quality Estimation Metrics | 2025-10 | length bias in QE metrics |
| Bias Fitting to Mitigate Length Bias of Reward Model in RLHF | 2025-05 | length bias mitigation |
| Two Ways to De-Bias an LLM-as-a-Judge | 2026-05 | "verbose answers" |
| Judging the Judges: Bias Mitigation Strategies | 2026-04 | systematic bias study |
| VoirDire: Counterfactual Calibration for LLM-as-a-Judge | 2026-10 | "shared biases toward verbosity, formatting, or fluency" |

**结论**：L1 不能作为 novelty 主张。"长度偏倚"在论文里只能作为**机制解释引用**上述文献，不能说"我们发现"。

## L2 gap 确认（concept-level 深读完成, 2026-12-03 下午）

**方法**：Lead 拉两篇最接近论文 arXiv HTML 全文落盘本地（sub 无网络），grep L2 distinctive terms + 读核心章节判机制。
- Stackelberg (2606.23026v1, 301KB/63KB txt)：resource governance as contextual Stackelberg game，controller 承诺 quality target + cost incentive，executor 在 context/prompting/tool 上分配资源。核心实验 = "repaired controller 减少 token 用量、无统计检测到的质量差异"。这是**资源分配优化**（game theory + policy learning），"budget 减少 cost 无 quality 差异"是 allocation 优化的副作用观察，**不是 causal measurement of "what does budget buy"**。
- autoresearch (2603.24647v5, 364KB/56KB txt)：经典 HPO 算法 vs LLM agent 在固定 compute budget 下调超参。domain = HPO，不是 research agent 研究质量测量。

**distinctive terms grep（两篇全文）**：cost knob / quality knob / volume / truncation / length-immune / coverage score / research agent / research quality **全部 0 hits**。Stackelberg 的 "budget" 25 次/"verbosity" 6 次是通用词非 L2 concept；autoresearch 的 "compute budget" 1 次 context 是 HPO。

**Verdict**：🟡 combination gap，**conf 0.65 → 0.8**。两篇最接近的全文确认"adjacent theme, different mechanism"（非 collision）。**conf 封顶 0.8 不能升"高"**：① arXiv blind spot（under-review 未上 arXiv 论文不可见）② 只深读 2 篇未做完整 citation graph trace ③ 无 OpenReview/ACL Anthology 交叉。投稿前需 rolling re-check + 这三项补齐。

**⚠️ 修正（2026-12-03 晚, D 追问"矛盾加深推理"后概念级重读）：上面判轻了 Stackelberg。**

概念级重读 Stackelberg 核心结论（全文 [3][23][35]）：
- 主研究问题（[23]）："does the selected repaired controller reduce real-API token cost ... **without detectable quality degradation**?"
- 主结论（[3][35]）："reduces mean token cost by 17.4% (p=0.022), while the measured quality difference is **not statistically significant** (p=0.44)"。

这是**和我 L2 同一命题的镜像**：我说"加 budget 不提质量"，它说"减 token 不掉质量"——对称命题，共同指向 **token 预算和质量解耦**。我上午判它"allocation 优化的副作用观察，非 causal measurement"是错的——token-quality 解耦就是它的**主实验结论**，不是副作用。

**方法论漏洞（登记）**：distinctive-term grep 漏了概念级碰撞。Stackelberg 不用我的词（"cost knob/quality knob/length-immune"），用"reduces token cost without detectable quality degradation"，但说同一件事。grep 0 hit ≠ 无碰撞。**collision check 必须概念级比对（命题/机制），不能只靠 distinctive-term grep。**

**L2 重判**：conf **0.8 → 0.6**。不是完全空白——已有镜像命题（Stackelberg 2026-06, LLM agent 资源治理域）。差异化仍在但变窄：
- domain：research agent（有 gold 标准的研究质量测量）vs LLM agent 资源治理（被动 shadow eval，无 gold）
- 测量：gold 标准 + 截断因果对照 + 长度免疫测量 vs 无 gold 的被动质量信号
- 机制解释：截断导致 coverage 轴失效（机制级）vs 无机制解释（只报 p 值）
- 但审稿人会问"Stackelberg 已证明 token 预算和质量解耦，你新在哪"→ 必须在 related work 明确区分并引用它。

**教训（登记）**：collision check 两层都做——① distinctive-term grep（快筛）② 概念级命题比对（对方不用我的词但说同一件事=真碰撞）。本次 ① 漏了 ②。

## L2 初步判断（abstract 层, 已被上方 concept-level 深读取代）

最接近的 3 篇（基于 abstract）：
- **A Stackelberg Framework for Resource-Aware LLM Agents** (2026-06)：有限预算下分配 context/verbosity/tool access —— 是 resource **allocation 优化**，不是"budget 买的是体量还是质量"的**测量发现**。机制不同。
- **mini-psych-agent** (2026-11)：test-time compute budget 如何改变 agent 行为 —— setting 是心理环境，不同。
- **Can LLMs Beat Classical HPO? autoresearch** (2026-03)：LLM 做 hyperparameter 优化 —— 问题不同（HPO vs 研究质量测量）。

**初步判断**：L2 大概率是 combination gap（没人把"budget 在 research agent 中的成本/质量分离"这个具体组合做出来），不是 timing gap（LLM judge + agent 领域都有成熟文献，gap 是组合不是时机）。**conf 封顶 0.65**：未做全文 concept-level 深读（distinctive terms grep），不能升到"高"。

## Thesis 重定位（L1 collision 驱动）

- ❌ **旧定位**（12-03 上午，判断-Lead）："发现并修复 coverage 评分轴长度-分数耦合伪影" —— novelty 基础（"发现长度偏倚"）被 L1 collision 证伪。
- ✅ **新定位**（12-03，collision 驱动）："在 budget-controlled research agents 中，我们因果证明（截断对照）compute budget 控制的是研究体量/覆盖（成本旋钮）而非研究质量（质量旋钮）。长度偏倚（引用 [Explaining Length Bias 2024; ODIN 2024; VoirDire 2026]）是使 coverage 评分轴失效的机制。我们给出长度免疫替代测量（cond_depth）+ 冻结可复现 benchmark。"
  - novelty 落在 L2（budget 成本/质量分离 in research agent），避开 L1 collision。
  - "长度偏倚"降为机制解释引用已有文献（诚实，不 over-claim）。
  - condition-specific finding（审稿人熟悉 verbosity bias，接受度高）。
  - 可复现贡献（benchmark）+ 机制解释（科学贡献）。

## 下一步（L2 确认）

L2 是新 thesis 的 novelty 命脉，需 concept-level 深读确认（conf 0.65 → 高/中）：
1. Lead 用 arXiv API 拉最接近 2 篇（Stackelberg + autoresearch）HTML 全文落盘本地（sub 无网络）。
2. 派 sub 读本地全文，grep distinctive terms（"cost knob"/"quality knob"/"coverage score"/"truncation control"/"length-immune"/"budget controls volume"），判断"adjacent theme, different mechanism"（非 collision）vs"same mechanism, different packaging"（collision）。
3. 按 verdict 最终定 thesis 措辞 + 投稿 track（MLSys / NeurIPS D&B）。

## 检索日志

5 query 组（arXiv export API，top 8/组，2026-12-03 执行）：
1. `all:"LLM-as-a-judge" AND all:"verbosity"` → 8 hits（L1 主力）
2. `all:"judge" AND all:"length bias" AND all:"LLM"` → 8 hits（L1 主力）
3. `all:"length" AND all:"bias" AND all:"LLM evaluation"` → 8 hits（L1 + ODIN）
4. `all:"compute budget" AND all:"LLM agent"` → 8 hits（L2 候选，无直接碰撞）
5. `all:"reward hacking" AND all:"length"` → 8 hits（L1 旁证）

**限制**：arXiv 检索表面是快照；under-review 未上 arXiv 的论文不可见（blind spot）。投稿前需 rolling re-check + OpenReview/ACL Anthology 交叉。

## 矛盾加深推理：thesis 撞墙的归因（2026-12-03 晚, D 追问"之前的矛盾加深推理呢"触发）

**D 12-02 准则（objfunc-signal-log line 2008）**："全对/全错/无区分"不是换题再试的信号，是要被归因的矛盾——它告诉你测量装置或假设哪里错了；**rework 的驱动是矛盾的归因，不是难度的递增**。

**违规自查**：今天 L1 collision（thesis novelty 基础被证伪）后，我的处理停在"重定位 thesis"——这正是准则禁止的换题再试（换 thesis = 难度递增），没做矛盾的归因。D 这一问戳中该违规。

**支柱全审计（不止查 headline，查 thesis 每个承重支柱）**：
| 支柱 | 查什么 | 结果 | 先例 |
|---|---|---|---|
| L1 judge 长度偏倚 | 是否已知 | 🔴 已知 | Explaining Length Bias 2024-07 |
| #17 同族判官 visibility bias | 是否已知 | 🔴 已知 | Self-Preference Bias in LLM-as-a-Judge 2024-10 / Play Favorites 2025-08 / Breaking the Mirror 2025-09 |
| cond_depth 长度免疫测量 | 是否已知 | 🔴 已知方法 | Length-Controlled AlpacaEval 2024-04（"Simple Way to Debias Automatic Evaluators"） |
| L2 budget=成本旋钮 in research agent | 是否已知 | 🟡 gap 但变窄 | 镜像命题已存在（Stackelberg 2026-06, token 预算-质量解耦）, 差异化=gold 标准+截断因果+机制解释 |

**归因（矛盾根源）**：thesis 的测量故事三个支柱（长度偏倚/同族偏倚/长度免疫测量）**全是 LLM judge 文献的已知组件**。错误 = 把"在 LLM judge 文献里已知"当成"在 research-agent 文献里未知"——类别错误。headline collision 只是冰山一角，我不该只查 headline 就收手。

**教训（登记）**：novelty check 必须审计 thesis 的**每个承重支柱**，不只 headline claim。headline 撞墙时，其余支柱大概率同型撞墙（本次 3/3 全撞）。

**thesis 最终定位（归因驱动, 取代所有前版）**：
- 贡献**不是**"发现测量伪影"（已知）也**不是**"提出长度免疫测量"（已知方法）。
- 贡献 = ①**domain-specific finding**：budget-controlled research agent 中 budget=成本旋钮非质量旋钮（L2, 唯一 gap）②**冻结 benchmark**（AGI 题面+gold+交叉验证, 可复现资产）③**把标准去偏方法（引 LC-APC 2024）应用到新域，暴露该域朴素 coverage 轴失效**（应用贡献, 机制全引用先例不声称发现）。
- 所有测量机制（长度偏倚/同族偏倚/长度控制）= **prior art 引用**，诚实不 over-claim。
- 可防御性：审稿人问"长度偏倚不是老生常谈吗"→ 答"是，我们引用它；我们的贡献是它在 research-agent budget 控制下的具体 finding + 可复现 benchmark"。
- 投稿定位：D&B track（finding + benchmark），不冲 method 贡献。

**剩余风险（诚实标注）**：L2 finding 本身是否够强，是论文生死线。它是负向 finding（budget 不买质量）+ benchmark，需异族判官+n 扩大（缺口 2）支撑稳健性。**且 L2 不是完全空白**（见上方修正：Stackelberg 镜像命题已存在），差异化靠 gold 标准+截断因果+机制解释撑，related work 必须明确区分并引用它。conf 0.6（概念级重读后下调，比上午"唯一 gap"的 0.8 更诚实）。

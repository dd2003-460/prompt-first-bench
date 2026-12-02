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

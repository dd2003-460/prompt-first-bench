# 文献核查：partial information harm 有无既定名称（ChatGPT, 2026-12-01, ego-browser 代查）

> origin: ai · Lead 代查（worker 无网络能力）。问题 = idea53 评分器 depth-gradient 发现的
> "部分 rate 信息在某些硬件上让估计变差"在文献里有没有名字/定理。

## 结论（ChatGPT + Perplexity 双源交叉, 2026-12-01, conf 高）

**两源一致**：
- ChatGPT：无精确既定名称；挂靠 Blackwell 序 + 负 VOI-of-procedure；不违反 Blackwell。
- Perplexity：有伞形术语 "negative/non-monotone value of information" + "information can hurt"；
  建议论文标签 = "regime-dependent negative value of information under a constrained,
  imputation-based estimator"；明确**不是** Blackwell 悖论（Blackwell 适用于可自由选择
  用不用信息的 agent，我们的是被迫使用 + impute-as-1 的受限估计器）。
- 共同机制归因：**imputation-induced bias / missing-data bias**（缺失值填 1 = 引入误导伪观测）。

**没有既定名称**：不存在叫 "curse of partial information" 的标准术语/定理精确描述该现象。
但有强理论框架可挂靠：

1. **Blackwell 序（1951/1953）**：最优决策者不会被更多信息伤害（可总是忽略之）。
   → 我们的现象**不违反** Blackwell：partial 估计器是被迫使用不完整信息的**受限规则**
   （缺失 rate 置 1），不是给定 partial 观测下的最优规则。Blackwell 保证的是
   "存在一个最优规则不差于 no-info"，不保证"这个特定规则不差于 no-info"。
   引用：Blackwell (1951) Proc. 2nd Berkeley Symp.; Blackwell (1953) Ann. Math. Stat.;
   Leshno & Spector (1992) 初等证明。

2. **VOI（信息价值）**：经典 VOI = R*(no-info) − R*(partial) ≥ 0（最优决策者下）。
   → 我们的负 acc 差**不是**负 VOI，是"特定信息使用程序的性能效应"。
   理论 claim 措辞必须区分 information availability vs information utilization。

3. **最贴近的概念**：misleading / harmful information utilization（误导性信息利用）——
   受限估计器 + 错误默认填补（impute missing rates as 1）→ 比不用信息更差。
   相关词：imputation bias、non-monotonic performance under restricted decision rules。

## 对 idea53 论文的含义

- depth-gradient 的硬件依赖非单调**不是新定理**，是 Blackwell/VOI 框架下的已知机制
  （受限规则 + 错误默认填补）在具体域（硬件瓶颈分类）的实例化。
- 论文措辞建议：claim 定为"partial-rate 估计器在硬件 spec 空间上呈现 regime-dependent
  性能（部分硬件劣于 no-info baseline）"，挂靠 Blackwell + 负 VOI-of-procedure，
  **不要**声称发现了新信息论现象。
- 新颖点实际在**应用层**：把该机制量化到硬件 bench 的过程评分（饱和点逐硬件定义、
  评分不能假设 deeper=higher），这在 GPU 选型 bench 语境下是新的。

## 待办

- [x] 第二源交叉（Perplexity 同问题）— 一致，conf 升"高"
- [x] 写进 idea53 论文 discussion 节 + 子步2 报告的"机制解释"节 → 见下方"给 worker 的指路"

## 给 worker 的指路（子步 2 报告"机制解释"节直接用）

你不需要自己查文献（无网络）。子步 2 报告里"解释为什么凸起只在 5090/T5000 出现"一节，
按以下框架写（已双源交叉, conf 高）：

1. **机制**：partial-rate 估计器是受限规则（缺失 rate 填 1 = imputation），不是
   给定 partial 观测下的最优规则。填充的 1 是误导伪观测 → imputation-induced bias。
2. **regime 依赖**：为什么只在 5090/T5000 凸起、4090/A100 单调降 = 取决于该硬件的
   真实 rate 分布下，"填 1"恰好把 argmax 推向错误组件的概率。5090/T5000 的 rate 谱
   使 impute-as-1 更易翻转 argmax（具体数值由你的 acc 探针给出）。
3. **理论挂靠**：label = "regime-dependent negative value of information under a
   constrained, imputation-based estimator"。**不是** Blackwell 悖论（Blackwell 管的是
   可自由忽略信息的 agent）。引用 Blackwell (1951/1953) + negative VOI。
4. **bench 含义**（最重要）：过程评分不能假设 deeper=higher，饱和点必须逐硬件定义。

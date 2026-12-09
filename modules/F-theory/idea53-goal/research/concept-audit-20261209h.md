# 概念审计 h 轮（2026-12-09）：复杂结构 / harness 实测收益 / 偏好相图 / Bayesian 区间

> 来源：AI Studio Gemini 4 Hydrogen（免费 + Google Search grounding）三问 + 两路 domain_search
> + arXiv 逐个验真（本轮 36 个新编号，全部 HTTP 200，标题对得上；无剔除）。
> 承接 `concept-audit-20261209g.md`。idea53 否决 / #57 转向 / #67 general 登记均不变。

---

## 0. 先把术语说人话（h 轮用户追问的三个词）

| 词 | 大白话 | 具体例子 |
|---|---|---|
| **split**（我上轮用的） | "一半成立、一半不成立"，不是数据库那个 split，也不是"拆开" | 我说"Gemini 判定 split"= bandit 那种简单情形**已经有人做**，但广义 VOI/POMDP 那部分**还空着** |
| **bandit**（多臂老虎机） | 面前 N 个拉杆，每个赢了给钱、给多少不知道；只能一边拉一边猜，目标是少拉几次多拿钱 | 选哪个广告 A/B 测、选哪个药先做临床、选哪个超参先试，都是 bandit |
| **IG**（Information Gain，信息增益） | 做完一次测量之后，"不确定性少了多少" | 验血前不知道是 32 种病里哪种（熵≈5 bit）；验完一项排除一半 → 熵掉 1 bit，这 1 bit 就是 IG |

**关键区分（后面反复用）**：IG 只数"信息少多少"；VoI/EVSI 数"这个信息能不能改变我的决定、改变了多少、扣掉成本还剩多少"。
信息多 ≠ 决策变。所以 IG 排序和 VoI 排序会分离——这正是 #67 的落点。

---

## 1. Q1：更复杂结构有人做吗？老文献是不是经典？harness/deepresearch 到底用没用、提升多少

### 1.1 复杂结构：有人做，而且大部分是**负面定理**（很重要，别撞）

| 结构 | 已知结果 | 来源 |
|---|---|---|
| 链 / HMM | 精确最优非近视规划**可解**（多项式） | Krause & Guestrin, JAIR 35 (2009)；`1207.1394` |
| polytree（哪怕推理本身容易） | VoI 优化 **NP^PP-完全**；光是**算**决策论 VoI 目标（条件熵）在朴素贝叶斯上就 **#P-完全** | 同上 |
| 一般图模型 | 有 (1−1/e−ε) 随机近似，且除非 P=NP 不可能更好 | `1207.1394` / UAI 2005 |
| 相关变量下的 adaptive submodularity | Golovin–Krause 原称 (1+ln Q) 界**有错**；2024 反例证明贪心比 ≥1.3(1+ln Q) | `2604.02611`（SODA 2027）给出相关性下的认证界 |
| read-once DNF / 线性阈值公式 | 朴素贪心 Q-value **证明失败**（任何次线性逼近都没有） | `1303.0726` Deshpande 等；`1310.3673` |
| 一般 read-once AND/OR + 相关层次系统 | 精确多项式最优序 / 常数因子保证**仍 open** | Ünlüyurt 2025 续综述 |
| **带环层次因子图** | **真空白**：没有最优测试序定理，只有 loopy BP / 高斯变分等无界启发式 | 本轮两路检索均未找到专文 |

一句话：**"能高效推理"≠"能高效规划观测"**。Krause–Guestrin 那篇（2005/2009）是领域经典，不是冷门；Mitten 1960 / Johnson 1960 也是经典。用户"引用比较老"的直觉对，但老的是奠基，不是没人接着做——2026 年照样有新定理（`2604.02611` SODA 2027）。

### 1.2 关键更正：主流 harness/deepresearch **没有**用形式化 VoI

这是用户问"为啥感觉没用到 harness 或 deepresearch 里面"的直接答案：**感觉是对的**。

- RL 系搜索 agent（R1-Searcher++ `2505.17005`、SAAS `2605.29796`、AutoSearch `2604.17337`、IG-Search `2604.15148`、SIGHT `2602.11551`）用的是 **reward shaping / rollout 对比**，不是决策论 VoI。
- 上下文工程系（WebWeaver `2509.13312`、WebResearcher `2509.13309`、EigentSearch-Q+ `2604.07927`）用的是**工件状态/工作记忆结构化**，不是 VoI。
- 唯一在 LLM 决策环里跑真 Bayes EVSI 的是 **DIVA `2610.32181`**（2026-10，AAAI-27 Workshop Oral），但测的是小诊断 check，不是开放网页研究。

### 1.3 对比"无机制 baseline"的实测提升（原文口径，别跨论文硬比）

| 系统 | 机制 | baseline | 实测提升 |
|---|---|---|---|
| VOI controller `2605.05701` | 每步给 SEARCH/DECOMPOSE/ANSWER 打 task-level VOI/单位预算分，双预算硬约束 | BAVT | 4 基准 F1 相对 **+5.7% / +11.8% / +14.7% / +18.4%**；推理时间 20.91s→15.23s（**−27.2%**）。消融：去掉"剩余预算惩罚"掉得最狠 |
| BATS `2511.17006` | Budget Tracker + 规划/验证双轨 | ReAct（同 100 次工具上限） | BrowseComp **24.6% vs 12.6%**（Gemini-2.5-Pro）；去掉验证模块掉到 15.4% |
| DIVA-U `2610.32181` | LLM 写小决策模型，按"决策改善−成本"给 check 定价，无 check 值得就停 | 20 个 LLM 直判 | 4 域真实环境 regret **低于所有基线**；给定 check 可靠性时把最佳基线 regret **砍 75%** |
| H2L-Bench（NeurIPS 2026） | 解析高斯后验 + 每美元期望 IG 排序 | greedy / Claude Opus 4.5 | easy 档 **88% vs 63%**；medium 54% vs 47%（"genuine tie"） |
| TCA `2603.30031` | MC rollout 估 ΔH，扣时空摩擦，`max U≤0` 停 | greedy ReAct | agent time 112.5→14.4（**−87%**），但准确率 99.38%→96.64% —— **是成本-精度权衡，不是纯提升** |
| Not Worth Another Token `2608.08389`（EMNLP 2026 Findings） | 边际价值剪枝 | 各剪枝策略互比 | 轻量启发式省 **最多 73% token**、质量几乎不降；**学习型价值模型没有一致优于最强启发式** |

**归因警告（必须写进 related work）**：上述收益里，相当一部分来自"有预算意识 + 会停 + 上下文别撑爆"，而不是 VoI 数学本身。`2608.08389` 直接反证"必须上复杂 VoI 引擎"；`2604.15148` 的 IG reward 只比 GiGPO 高 0.9，0.312→0.430 的大头来自 RL recipe。
还有一条硬证据：预注册研究（7 模型、90,000 episodes）显示模型 **97%–100%** 能识别检索结果无用，但停止决策几乎完全忽略这个判断；prompt 里写成本/预算都无效，**只有在 harness 代码层强制移除工具访问才改善**。→ 停止规则要写在执行框架里，不能指望模型内生。这正是我们之前记的 `max[EVSI−cost]≤0` 的落点。

### 1.4 对 #67 的影响

"事前统一近视失效判据"**不因这轮改判**，但叙事必须收窄成：给定结构类 C + 结构不变量 φ，证 C 内 φ⟺近视失败，C 外不承诺；并且 related work 必须显式排除 bandit / 纯停止 / 高斯特例 / 已列的 POMDP 上下界。
"带环因子图的近视失效判据"是这轮浮现的**更窄真空白**，但它属于工程近似+经验验证，不是干净定理题。

---

## 2. Q2：偏好参数 + 随机结构 → 目标函数相图 / 序参量，是不是统计物理相变

用户原话"不严谨的比喻，大概是随着参数或结构变化产生不同的相，例如口红我偏好色系和偏好耐用等的性价比完全不一样，产生分离相"。

**判定：直觉对，但要分两种"相"，混在一起就会被驳回。**

### 2.1 有限具体问题（比如从一个口红目录里挑）= 隐喻，不是相变

有限 LP/QP/离散选择里，线性标量化 `min_x Σ_k w_k f_k(x)` 把偏好权重空间切成多面体临界区（目标向量凸包的 normal fan）。跨过一个面，`x*(w)` 跳变——这叫**分段常数/分段仿射**，叫它"相图"只是比喻。没有配分函数、没有热力学极限、没有非解析性。

### 2.2 随机效用/约束系综 + N→∞ = 真相变，有严格序参量

**最贴近用户比喻的严格结果：Seoane–Solé 框架**
- `1310.6372` *A multiobjective optimization approach to statistical mechanics*；`1505.06937` *Phase transitions in Pareto optimal complex networks*（Phys. Rev. E 92, 2015）；`1509.04644` *Multiobjective Optimization and Phase Transitions*
- 标量化的 Pareto front **就是** Gibbs surface，权重 λ **就是**共轭场（λ₁=1, λ₂=−T, Ω=F=U−TS），线性标量化就是 Legendre–Fenchel 变换。
- **序参量 = Pareto front 的切线斜率 d**，临界权重 `λ* = −d*/(1−d*)`：
  - front 有**凹腔** → 只有两端点最优，跨 λ* 时任意序参量 θ(λ) **跳变** = **一级相变**（Maxwell 共切构造 / 相共存）；
  - front 有**尖角/斜率缺口** → 解在一段 λ 区间内被钉住，θ 连续但导数跳变 = **二级相变**；
  - front 是直线 → λ* 处无限简并，对应临界性（作者联系 Zipf）。
- 这直接回答"色系 vs 耐用性谁赢"：**赢家由 Pareto front 那条公切线的斜率决定**，不是由某个"偏好强度"标量单独决定。
- 边界：`2607.02803` 指出权重发散的奇点处 Pareto 分支会断，序参量在控制参数上甚至不连续——数值上病态。

### 2.3 其他领域的序参量**不是同一个东西**（别统一过度）

| 领域 | 控制参数 | 序参量 | 严格度 |
|---|---|---|---|
| 随机 k-SAT / CSP | 子句比 α=M/N（3-SAT αc≈4.267） | 局域磁化分布 P(m) / Parisi P(q), q(x) | 严格（N→∞） |
| Random Energy Model | β（βc=2ln2） | participation ratio Y=Σp_E²，凝聚相 E[Y]=1−βc/β | 严格可解；"熵一级、Y 二级"的错位说明"序参量"和"相变级数"不是一回事 |
| 自旋玻璃 SK | T | 交叠分布 P(q) / q(x)（**函数**，不是标量）；AT 线靠 replicon 本征值稳定性 | 严格 |
| 尖峰矩阵 BBP | θ（θc=√y） | 特征向量平方重叠 ‖û·v‖²，阈值处恰为 0 | 严格；张量 p≥3 有**算法阈值 < 统计阈值**的 hard phase |
| grokking / double descent | t、init α、weight decay、d/N | LLC(RLCT) λ、有效秩、权重范数、commutator defect | **多个候选，未证明等价** |

`2603.24746` *Grokking as a Falsifiable Finite-Size Transition* 用群阶 p 当广延变量、谱 head-tail 对比当序参量，做出 Binder 交叉、ΔAIC=16.8——这是把"相变比喻"做成可证伪命题的范本。反面也有：`Exploratory Replica-Overlap Probe`（2026-09）和 `Is Grokking a Computational Glass Relaxation?`（2025-11）报 null/negative。

**结论给用户**：想用相图语言，必须明确写出 (i) 系综是什么（随机效用从哪来）、(ii) N→∞ 的广延变量是什么、(iii) 序参量具体是哪个量、(iv) 非解析性在哪。四样缺一样，就退化成 normal fan 的比喻。
统一它们的不是"一个标量序参量"，是**自由能 / Gibbs surface** 这个类比结构。任何声称一个标量统一全场的说法，除非证明具体模型等价（如 BBP ↔ 纯 p-spin 临界温度），否则按比喻处理。

---

## 3. Q3：压缩 → Bayesian 估计 → 机械 judge "显然"吗？区间怎么给

用户推理链："LLM 不断学习信息和压缩、loss 涨跌 → taste 预测就是贝叶斯给当前信息最优估计 → 机械 judge 显然 → 理论离散所以没有区间，只能 MC?"

**逐环判定：两环对、两环不成立。**

### 3.1 对的两环

1. **LLM 训练 = 压缩**：严格成立。`2309.10668` *Language Modeling Is Compression*（ICLR 2024）：Chinchilla 70B 把 ImageNet patches 压到 43.4%（PNG 58.5%）、LibriSpeech 16.4%（FLAC 30.3%）。Shannon 编码 + 算术编码给出"下一步概率模型 ⟺ 无损压缩器"的精确对应。
2. **MDL ⟺ Bayes 后验收敛**：**条件成立**。Vitányi & Li（IEEE Trans. IT）证明在"individually random"的假设-样本对上，理想 MDL 与 Bayes 归纳以概率→1 选同一个假设；`1908.08484` Grünwald & Roos 给了 MDL 重述。Poland–Hutter 的离散 MDL 收敛速度界比 Bayes mixture **指数级更大**。

### 3.2 不成立的第一环：误设 + logical depth

- `math/0406221` Grünwald & Langford（COLT 2004）：模型**误设**时 Bayes 与 MDL 都会不一致——即使无限数据也不收敛到类内最优假设。开放科学理论必然误设，所以"LLM 是有界的、语料偏置的、误设的预测器，不是 Solomonoff 贝叶斯"。
- **致命点：Bennett logical depth（1988）**。原始压缩/Kolmogorov 复杂度**分不清最大随机和最大信息**：白噪声最不可压，循环串最好压。科学深度是"描述短、推导/验证长"——公理短、定理要花时间步长导出。cross-entropy 奖励的是**表面可预测性**，不是 logical depth、不是 taste。慢增长定律（slow growth law）说浅对象无法被快过程变成深对象——这才 formalize 了"novelty 不能廉价造出来"。
- 概念桥：novelty 分数可以当作 depth 的噪声代理。**但这只是概念桥，没有论文把 Bennett depth 实现成 LLM novelty 指标。**

### 3.3 不成立的第二环：judge "显然"

实证直接打脸：
- `2610.02022` Ai2 *Old Ideas, Novel Problems*：改几个 prompt 词，相同 idea 对的两两准确率 **93.5%→40.9%（低于随机）**（GPT-5.4），Opus 4.6 100.0%→72.7%；带 live arXiv 搜索的 agentic judge macro-F1 0.78，反低于简单 Opus 4.6 的 0.89，成本高 ~10×。
- `2609.11234` NovGauge：18 个 LLM、619 对论文，幻觉率 0%–39%；**72.5%** 非幻觉的正确判断引用了逻辑不匹配的证据；faithfulness 过滤后平均只剩 26% 原始 F1。
- `2608.25660` Think-Probe-Respond 记录"middle-ground bias"（默认打 3 分）。

### 3.4 分布区间：离散**不是**障碍；novelty 专属区间**确实还空**

**"离散所以只能 MC"是错的**——离散输出给区间有三条成熟路径：

| 路径 | 代表 | 做法 |
|---|---|---|
| Bayesian 后验（分类） | `2610.11116` BayesJudge（NeurIPS 2026） | Dirichlet/混淆矩阵 + SMC，输出 {A,Tie,B} 后验；后验熵与人类分歧 Spearman ρ=0.404 (p<1e−40)；LOHO 专家准确率 65.3% vs Bradley-Terry 46.3% |
| Conformal 区间（序数） | `2509.18658`（EMNLP 2025） | 取评分 token logits 做特征，序数边界调整保证区间连续，有限样本覆盖 `1−α ≤ P(y∈C(z)) ≤ 1−α+1/(n+1)`；`2609.06367` 扩到 9 judge 集成（~90% 目标覆盖） |
| 区间感知决策 | Bayes@N（ICLR） | 区间重叠就不宣布赢家，交给人工 |

MC 只是其中一条（ensemble variance），且**只测 judge 之间分歧，不测离真值多远**——所有 judge 共享同一失败模式时方差很小也很错。

**真正的障碍不是离散，是三个统计/认识论问题：**
1. **可交换性失败**：conformal 的覆盖保证要求校准集与测试集可交换。真新颖按定义相对过去 ICLR/NeurIPS 评审是 OOD；旧论文又有训练数据识别泄漏（2026-11 工作报 3–29% recognition）。
2. **prompt/rubric 不稳定摧毁校准**：`2610.02022` 的 >50 点翻转让任何校准似然或 conformal 分位数在模板外失效。
3. **观测似然误设**：`2609.11234` 的 39% 幻觉 / >70% 证据错配意味着不存在平稳无偏的 `P(y|θ_taste)`，后验暴露在 Grünwald–Langford 不一致下。

**公开空位（干净的）**：截至 2026-12，**没有**对 LLM-judge 的 novelty / 理论贡献 / research taste 打分发布**校准过的后验或置信区间**。所有主流 judge（AI Scientist、IdeaBench、ScholarEval `2510.16234`、RINoBench、AlphaIdeaBench、Think-Probe-Respond）只出点分数或排序。NovGauge 只报 3-seed 标准差（benchmark 用），不是单条 idea 的校准区间。
可做的组合（不需要新理论）：序数类别后验（Dirichlet）→ 报均值+可信区间+熵；同一分数上再套序数 conformal set → 报有限样本覆盖；区间重叠就 abstain；验证时用**覆盖率、平均集宽、集宽与真实误差的 Spearman 相关**（已有工作报 +0.576），不是 accuracy。
**警告**：marginal coverage 对单个 proposal 什么都没说；"我对这条 idea 有 85% 把握说它新颖"在两个框架下都不成立。校准要按 prompt family 分开做并如实报告。

---

## 4. 本轮净变化

- **新增覆盖**：复杂结构 VoI 的经典负面定理（polytree NP^PP-hard / #P-complete、相关下 adaptive submodularity 修正、read-once DNF 贪心失败）；harness 侧 VOI 机制在 2026 年已有 6 组带数字的机制-vs-baseline 实验；偏好权重 × 随机结构的相变序参量（Seoane–Solé λ*=−d*/(1−d*)）。
- **新增空白**：带环层次因子图的最优测试序定理；**校准不确定度的 novelty/taste scorer**（干净空位）。
- **新增反驳**："LLM 压缩 ⟹ 理论 judge 显然"——误设 + logical depth + 实证不稳定三重反驳；"离散所以只能 MC"——Bayes 分类后验与序数 conformal 已解决离散性。
- **修正**：`concept-audit-20261209g.md` 说的"理论品味 judge 客观化做不了"要收窄——品味**点分数**客观化仍不成立，但**带区间的估计 + 重叠弃权**是未做的干净空位，不是不可做。
- **idea53 否决 / #57 转向 / #67 登记**：均不变。

### 本轮验真编号（36 个，全 HTTP 200）
`1207.1394` `2604.02611` `1310.3673` `2505.17005` `2509.13312` `2509.13309` `2605.29796` `2604.17337` `2604.07927` `2604.15148` `2602.11551` `2603.24746` `2509.23144` `2309.10668` `1908.08484` `math/0406221` `2509.18658` `2609.06367` `2610.11116` `2410.11594` `2408.06292` `2510.16234` `2608.25660` `2609.11234` `2604.11543`（以上 25，Gemini 第三批）
`2605.05701` `2511.17006` `2610.32181` `2603.30031` `2608.08389` `2508.01957` `0906.3149` `1310.6372` `1505.06937` `1509.04644` `2607.02803`（以上 11，domain_search）

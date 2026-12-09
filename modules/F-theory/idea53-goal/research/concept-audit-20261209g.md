# 概念审计第八轮：claim 碰撞复核 / 乘积树正解 / 机械 judge 玩具模型与独立研究者（2026-12-09）

> 触发：用户三问——(1) 你确定这个 claim 没人做？(2) 纠正我上轮的理解：**乘积树 = 任务分解结构本身是乘积/AND 树，再在其上计算信息增益**；(3) 理论的机械 judge 到底有没有人做、能不能做玩具 model、民科会不会被鄙视。
> 工具：AI Studio Gemini 4 Hydrogen（免费，带 Google Search grounding）单批三问成功 + domain_search + 2 次 WebSearch + 11 个新编号逐个验真。
> **本轮最重要的事：我上轮把"乘积树"理解成"乘法目标函数/不可对数化乘积"，理解错了。按用户的正解，这是一片拥挤 literature，我上轮的"空白"声明作废。**

---

## 1. 问1：边界内完备的 claim 到底有没有人做

### 1.1 Gemini 判定（我要求它主动反驳）

> Verdict: Split — **ALREADY DONE** for greedy bandits, linear RL, and monotone optimal stopping; **STILL OPEN** for general VOI / information-gathering POMDPs.

原话限制条件：claim 只有在**明确排除纯开发型 bandit 与纯最优停止**、并把结构类钉在 belief-space / VOI 序贯信息采集上时，才站得住。

### 1.2 新增碰撞（上轮没有的）

| 文献 | 已做什么 |
|---|---|
| Saravanan & Salla (2026) *When Can Pure Exploitation Succeed in Linear RL?* RLC 2026 / RLJ Vol.7 | 把 sharp greedy 刻画（decoys / self-identifiability）推广到线性 RL——2503.04010 不是孤例 |
| Banks & Sundaram (1992) *A Class of Bandit Problems Yielding Myopically Optimal Strategies*, JAP 29:625–632 | 早期"哪类 bandit 上近视最优"的结构类刻画 |
| Chow–Robbins–Siegmund (1971) / Ferguson：monotone case | 纯停止问题里，停止集 A_k 单调吸收 ⇒ one-step lookahead 最优的干净结构判据 |
| Lovejoy (1987, OR) / Rieder (1991) / **Krishnamurthy & Pareek (2015) arXiv:1404.3328**（验真） | POMDP 近视策略上下界的**充分条件**（似然比/随机占优）；原文自陈 Lovejoy/Rieder 条件严到"几乎找不出非平凡例子" |
| Ahmad et al. (2009) IEEE-IT 55(9):4040–4050 | N≤3 正相关二状态 Markov 信道近视感知最优，**N=4 给反例**——结构类边界的教科书样本 |
| Radner & Stiglitz (1984) *A Nonconcavity in the Value of Information*；Chade–Schlee 2002 JET；De Lara–Gilotte 2007 JET；Frazier–Powell 2010 | VoI 非凹/零点非凹、局部平台——**近视为何失败的早期经济学理论** |
| Malings & Pozzi (2019) RESS 183:93–103 | VoI 次模性失效的实证 |

### 1.3 收窄后的空白（唯一还站得住的表述）

> **在广义 VOI / 信息采集 POMDP（带观测成本、多步行动-停止耦合）上，给出一个事前、充要（完备）的策略层判据，判定近视 VOI / 信息最大化策略何时成功何时失败，并证明在某个声明的结构类内无漏报。**

排除清单（必须写进 related work，否则被一句话驳回）：纯开发 bandit（2503.04010 / 线性 RL 版）、纯停止（monotone case）、高斯特例（1703.06367）、POMDP 充分条件界（Lovejoy 系）、可辨识性耗尽（2610.11253）、复杂度二分（1401.3474）、VoI 非凹（Radner–Stiglitz 系）。
**残余空间真实但拥挤**：不是荒地，是"零件全齐、缺统一件"。

---

## 2. 问2：乘积树的正解——我上轮理解错了，这领域很挤

### 2.1 先认错

用户说的"乘积树"= **父任务成功当且仅当所有子任务成功的 AND/串联/合取分解结构**（故障树 AND 门、串联系统、noisy-AND），**然后在这个结构上计算 IG/VoI 来决定先测/先做哪个子任务**。
我上轮当成"乘法目标函数/不可对数化的乘积"去查曲率与次模比（1703.02100 / 2004.14650 / 2207.03091）——**答偏了**。那批文献与本问不是一回事。

### 2.2 领域实况：1960 年就在做

| 层 | 文献 | 结论 |
|---|---|---|
| 最优测试序列（OR） | Mitten (1960) *An analytic solution to the least cost testing sequence problem*；S. M. Johnson (1956) RAND；Butterworth (1972) OR 20(2):335–343 | 独立串联（纯 AND）系统上按 cᵢ/(1−pᵢ) 非降序测试，**全局最优** |
| 信息论测试 | R. A. Johnson (1960) *An Information Theory Approach to Diagnosis* | 用 IG/成本比做测试排序（figure of merit），反复贪心 |
| AND/OR 图搜索 | **Pattipati & Alexandridis (1990)** IEEE TSMC 20(4):872–887 | Huffman/熵给 cost-to-go 下界 + AO* 求可证最优测试序列；注意它做的是**诊断决策树**，不是任务成功 AND 树 |
| 综述 | Ünlüyurt (2004) DAM 142:189–205；**Ünlüyurt (2025) follow-up review arXiv:2511.15742**（验真） | 序贯测试领域两代综述 |
| 概率 AND-OR 树 | **Greiner, Hayward, Jankowska, Molloy (2006)** Artificial Intelligence 170(1):19–58 | 直接研究概率 AND-OR 树上的 satisficing 策略与最小期望评估成本 |
| 随机布尔函数评估（SBFE） | **Deshpande, Hellerstein, Kletenik (2014/2016)** arXiv:1303.0726（验真）；Gkenosis et al. 2018/2022；Hellerstein et al. 2022 | 在**乘积分布**上最小化期望评估成本；把 read-once formula/CDNF 评估化归为随机次模集合覆盖；**证明朴素贪心 Q-value 在 read-once DNF 与线性阈值公式上失败** |
| 任务网络会失败 | De Reyck & Leus (2008) IIE Trans 40:367–384 *R&D-project scheduling when activities may fail* | 最接近"任务分解 + 活动可能失败"的语义 |
| VoI 重要度 | **Lin, Song, Pozzi arXiv:2106.04988**（验真，RESS 217:107944, 2022） | 串/并/串并联/一般二值网络上定义 global/local VoI 检查优先级；**直接碰撞** |
| 阈值 VoI 重要度 | Borgonovo & Cillo (2017) Risk Analysis 37(10):1828–1848 | 把故障树/PRA 重要度与阈值 VoI 连起来 |
| 因果分解 | Xiang 等 NIN-AND Tree (2012–2022) | 是 CPT 分解/推断，**不是**测试排序或 VoI |
| 次模性 | Malings & Pozzi (2019) RESS 183 | VoI 非次模 |

### 2.3 IG 在 AND 乘积树上不分解（直接回答技术子问题）

T=∏ᵢXᵢ、Xᵢ~Bern(pᵢ) 独立时：
- P(T=1)=∏ⱼpⱼ，H(T)=H(∏ⱼpⱼ)；
- 若 Xᵢ=0 则 T=0 确定，H(T|Xᵢ=0)=0；若 Xᵢ=1 则 H(T|Xᵢ=1)=H(∏_{j≠i}pⱼ)；
- 所以 **I(T;Xᵢ)=H(∏ⱼpⱼ) − pᵢ·H(∏_{j≠i}pⱼ)**。

熵对 ∏p 是非线性的 ⇒ **互信息不按乘法分解到树层**。这解释了为什么该领域全部走 DP / AND-OR 搜索 / 近似算法，而不是闭式拆分。

### 2.4 还剩下的窄缝（别当成大空白）

> 明确刻画**多层 AND 乘积树上，近视 Shannon IG 何时偏离最优 cost-to-failure（cᵢ/(1−pᵢ) 或 DP）以及何时偏离决策论 VoI**，并给出随树深、子节点相关性变化的失效区。

Gemini 原话警告：把"在 AND 树上算 VoI/IG"当新颖点，会立即撞 Lin–Song–Pozzi (2022)、Greiner et al. (2006)、Mitten (1960)。
**行动建议**：idea53 若走乘积树，叙事必须从"IG 树排序"改成"**IG 与 VoI/成本序在乘积结构上的分离判据**"，并把上述文献全列进 related work；否则审稿人一句话驳回。

---

## 3. 问3：机械 judge 玩具模型 + 独立研究者

### 3.1 有没有人做：有，而且很近

| 文献 | 显式目标函数 |
|---|---|
| **2609.28603**（验真）*Learning to Discover Interesting Mathematics* | intrinsic interestingness = **len(proof)/len(statement)**；extrinsic = 下游定理/证明在 Lean4/Mathlib 中的压缩；两者强相关，训 27B 模型预测证明难度 |
| **2511.14778**（验真）*Learning Interestingness in Automated Mathematical Theory Formation*, NeurIPS 2025 Spotlight | FERMAT：可复现的 Z3/符号 RL 环境，进化合成 interestingness 目标函数，开源 |
| 0812.4360（验真）Schmidhuber | compression progress 的导数 = interestingness |
| **2605.14831**（验真）*Interestingness as an Inductive Heuristic for Future Compression Progress*, ICLR 2026 Workshop | Kolmogorov / Algorithmic Statistics：证明期望未来进展对上次突破的新近度指数依赖 |
| Colton (2002) HR 系统；Puzis–Gao–Sutcliffe (2006) AGInT | 一阶逻辑后件的静态/动态过滤器与排序分 |
| Funk & Owen-Smith (2017) Management Science 63(3) | Disruption Index CDᵢ（引文拓扑） |
| Uzzi et al. (2013) Science 342:468–472 | 非典型期刊-参考文献重组的 z-score |

**注意**：我之前记的"先无损压缩 + 新信息/压缩率 Pareto + KL 裁决残差"设想，与 Schmidhuber 系和 2609.28603 的压缩进步/证明压缩目标**高度相邻**，不能当无人区。

### 3.2 还剩下的窄缝

> 小型、可复现、**非 LLM** 的形式化玩具模型，评分**概念层/问题表述层的品味**——例如结构统一、绕过障碍、跨问题实例的等价类塌缩——且**不化归**为 (a) len(proof)/len(statement) 句法压缩，或 (b) 回溯引文拓扑。

这是唯一还能称空白的地方，而且很小、很脆，必须写成玩具/有限域声明，不能写成 general theory。

### 3.3 民科会不会被鄙视：实践答案

**原则上可以，操作上更难**（Gemini 与我查到的 arXiv 政策一致）。

- 双盲会议（NeurIPS/ICML/ICLR 及主流 workshop）和期刊常规接受 "Independent Researcher" 署名，**前提是形式化证明或可复现代码**。
- 2026-01-21 起 arXiv 取消机构邮箱自动背书，需同 domain 资深作者个人背书（我们已有存档：`research/arxiv-endorsement-policy-20261122.md`）。冷启动找陌生人背书很难；**先走双盲 workshop 或 Zenodo DOI，同时与引用到的作者建立对话**是可行路径。
- **范围警告**（关键）：独立作者写"科学的品味"这类宽泛哲学散文，被质疑的强度远高于写**尖锐可证伪定理或小可复现 artifact**。玩具模型若明确声明"这是有限域玩具，不宣称 general theory"，反而降低敌意。
- 现代先例（全部验真）：David Smith（退休印刷技师）*An aperiodic monotile* arXiv:2303.10798；Aubrey de Grey *The chromatic number of the plane is at least 5* arXiv:1804.02385；Thomas Royen *Gaussian correlation conjecture* arXiv:1408.1028（起初因冷门期刊被埋没，2015 才被广泛注意）；Greg Egan（科幻作家）超排列下界；Marjorie Rice（1970s 五边形镶嵌）；Daniel Larsen（高中生，Carmichael 数）。
- **诚实结论**：会不会被鄙视取决于**写法**，不取决于身份。写成"我发现了统一理论"→ 会被鄙视且应该被鄙视；写成"在如下有限结构类上定义判据 φ，证明两条命题，附代码与反例"→ 没人关心你有没有机构。

---

## 4. 落盘与关系索引净变更

- 🟠 新增覆盖：乘积树 IG/VoI 测试排序（Mitten 1960 / Pattipati 1990 / Greiner 2006 / Deshpande 2016 / Lin–Song–Pozzi 2022 / Ünlüyurt 2025）；机械 judge 玩具目标（2609.28603 / 2511.14778 / 0812.4360 / 2605.14831）。
- ⛔ 作废：上轮"不可对数化乘积树的近视失效判据 = 空白"——**理解错误，撤回**，见 §2。
- 🟢 收窄：Q1 claim 仅在"广义 VOI/POMDP + 排除纯 bandit/停止"下成立；Q2 剩余窄缝 ="IG 与 VoI/成本序在多层 AND 树上的分离判据"；Q3 剩余窄缝 = 非压缩、非引文的概念层品味玩具模型。
- **idea53 否决 / #57 转向 / #67 登记不变**。但 #67 立论再收窄一层：乘积树方向若要做，必须避开已被占的"AND 树上算 IG/VoI"。

---

## 5. 验真与剔除

11 个新编号全部 HTTP 200 + 标题一致：2106.04988 / 2511.15742 / 1303.0726 / 2609.28603 / 2511.14778 / 0812.4360 / 2605.14831 / 2303.10798 / 1804.02385 / 1408.1028 / 1404.3328。关键 5 篇另读摘要原文。
引用精度修正：R. A. Johnson (1960) 信息论诊断与 S. M. Johnson (1956) RAND、Mitten (1960) 是三篇不同工作；Pattipati 1990 做的是诊断决策树，不是任务成功 AND 树。无剔除项。

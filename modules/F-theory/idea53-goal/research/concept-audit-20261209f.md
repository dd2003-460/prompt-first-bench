# 概念审计第七轮：边界内完备 / 乘积树 / 洞的必要性 / 理论 judge / 结构决定收敛 / 检索反例 / 公理内蕴（2026-12-09）

> 触发：用户七问（编号 1-7），核心是反驳我前几轮三个过强或过弱的判断：
> (a) "不完备 ⇒ 只能集邮 witness，不能证明边界内完备"；(b) "收敛需要充分完整信息"；(c) "检索未超计算成本所以检索总划算"。
> 并明确要求：①去问 Gemini（**AI Studio 的免费 4 Hydrogen**，不是 Gemini app）；②**每轮结束更新调研结论**。
>
> 工具实况（本轮更正）：**AI Studio Playground 免费提供 Gemini 4 Hydrogen + Grounding with Google Search**（账号 yinxianggao1@gmail.com，实测 14:19–14:23 两批问答均成功）。
> 前几轮记的"4 Hydrogen 付费锁 JP¥725/月"是 **Gemini app 的 Neon 升级弹窗**，与 AI Studio 的 4 Hydrogen 不是同一处——已更正用户记忆与日志。
> 本轮两批问答共 7 问全部拿到回答；59 个 arXiv 编号逐个 `arxiv.org/abs` HTTP 200 + 标题日期核对，2 个驳斥见 §9。
> 一手纪律：Gemini 只做线索，所有判定以 arXiv 摘要原文为准；二手/无编号的条目显式标注。

---

## 1. 问1：边界内完备——用户反驳成立，我前轮太悲观

### 1.1 用户说对了什么

我前轮写"只声称给定结构类上的分离与判据，绝不声称完备枚举"——方向对，但**把"开放世界不能无条件完备"错当成"边界内也不能完备"**。这是两个命题：
- 无条件完备（对所有可能结构无漏报）：不可能，NFL 条件性结论（前轮已证）。
- **给定显式结构类 C，证明判据 φ 在 C 内无漏报**：标准做法，有严格名称和大量范本。用户要的正是后者。

### 1.2 标准名称（Gemini 给、已核）

| 名称 | 含义 | 出处 |
|---|---|---|
| **class-relative completeness / soundness + completeness relative to C** | 判据在类 C 内"响且不漏" | 逻辑/验证通用术语（区别于 Cook 的 relative completeness，后者指"相对于断言有效性 oracle 完备"） |
| **exact dichotomy / sharp characterization** | 先定义结构类，再给出把类切成"贪心成功/失败"两半的充要条件 | 2503.04010（NeurIPS 2025） |
| **completeness threshold CT** | 有限界 CT：检查到 CT 即保证有限模型类内零漏报 | Clarke–Kroening–Ouaknine–Strichman, VMCAI 2004 / STTT 2005（无 arXiv，二手但标准） |

### 1.3 三个可直接当模板的范本（全部验真）

- **2503.04010** *Greedy Algorithm for Structured Bandits: A Sharp Characterization of Asymptotic Success / Failure*：
  先允许**任意有限 reward structure 类**，再证明"纯贪心渐近成功 ⟺ partial identifiability（自辨识性）"是**充要条件**；一旦成立，任何满足弱非退化条件的算法都成功。
  → 这就是用户说的"划定边界然后给出边界内的完备"，而且是在**近视/贪心**问题上，与本课题同构。
- **1703.06367** *Optimal and Myopic Information Acquisition*：固定 jointly Gaussian 信源类，刻画"大块观测 ⇒ 从第 1 期就近视最优；否则有限期后近视最优；信号强互补 ⇒ 失败"。
- **1401.3474** *Optimal Value of Information in Graphical Models*：固定图结构类，链/HMM 上 VOI 规划 poly 可解，polytree/Naive Bayes 上 #P-complete / NP^PP-hard——**按结构类给复杂度二分**。

### 1.4 边界非循环的硬要求（必须写进设计）

"边界内完备"只有在边界**独立可刻画**时才有意义。若把 C 定义成"我的判据成立的那批实例"，完备性是重言式、无信息量。
有效范式：C 由**问题本身的结构参数**定义（如 2503.04010 的有限 reward 类、1703.06367 的联合高斯、1401.3474 的图拓扑），φ 由另一个量定义（partial identifiability / 信号互补性 / 树宽），再证 C 内 φ ⟺ 失败。
→ 对 #67 general 框架的行动项：把"事前近视失效判据"改写成
  **"给定结构类 C（用结构参数独立定义），判据 φ（用结构不变量定义），证明 ∀I∈C: φ(I)=1 ⟺ 近视失败"**；
  并明确声明 C 之外不承诺。这比"集邮式 witness"严谨一个量级，也不违反 NFL（NFL 禁止的是跨所有结构的统一优势）。

---

## 2. 问2：乘积树/更多结构有没有讨论近视失败

### 2.1 结论：通用工具有，乘积树专论没有——且多数乘积可化成加性从而使空白消失

Gemini 答：部分通过**曲率 / 次模比 / Ising 耦合**覆盖；针对乘法/乘积分解的近视失败专论是开放问题。核后收紧如下。

| 编号 | 机制 | 对空白的影响 |
|---|---|---|
| 1703.02100 | 广义曲率 α + 次模比 γ，贪心界 (1/α)(1−e^{−γα})，明确含 Bayesian experimental design | 🟠通用比已覆盖"乘法导致非次模"的粗界 |
| 1904.10748 | adaptive submodularity ratio，给贪心策略在更宽类上近似保证 | 🟠同上 |
| 2004.14650 | local submodularity ratio，**显式分析 submodular × proportionally submodular 的乘积** | 🔴"乘积没有工具"是错的 |
| 2207.03091 | BP = submodular + supermodular 加性分解；原文指出**乘积/商分解缺同等可处理理论** | 🟢窄空白的直接证据 |
| 2307.11838 | 稀疏传感器目标映到 Ising/spin-glass，高阶数据诱导耦合 | ⚪相邻（物理工具，非乘积树判据） |
| 2610.19488 | VOI 的乘性增益（payoff ratio）用冲突图 fractional chromatic number 刻画 | ⚪相邻但相关：VOI 本身有乘性刻画 |
| 1905.11663 | myopic feedback 下 adaptive influence maximization 紧常数界 | ⚪反馈近视，非目标分解近视 |

### 2.2 关键分辨：可对数化的乘积不是空白

D-optimal design 的 det Σ 等 **log-submodular** 目标，取对数即恢复加性次模——这类"乘积树"没有独立理论价值，空白立刻消失。
真正剩下的窄空白是**不可取对数**的乘积：如 U=∏ᵢ(1+kᵢuᵢ) 且测试耦合，或多重秩/张量积结构。判据必须建立在这种结构上，否则会被 1703.02100/2004.14650 一句话覆盖。

---

## 3. 问3：非平凡不可收缩的洞——除撤稿外确有文章，且必要性有明确判据

### 3.1 "要非平凡不可收缩的洞"：对，但加上可判别条件

可缩复形 β 全 0，算同调没有判别力（前轮已记）。本轮补上**必要性判据**，用和 §1.4 相同的 witness 标准：
> 存在两实例 X,Y，使所有 pairwise/谱不变量相同，而 β_k(X)≠β_k(Y)。
> 满足此式 ⇒ 同调必要；不满足 ⇒ 同调是装饰。

### 3.2 必要且有效的证据（验真，按强度排）

| 编号 | 对象 | 效果/必要性 |
|---|---|---|
| **2402.07476** | 由 tensor-product local codes 构造高维 cubical chain complex（qLDPC） | **最强必要性**：非平凡同调类 + cycle/cocycle expansion 直接决定 logical qubits、code distance、local testability。摘要原文明确"turn geometric complex into chain complex relying on local codes as gadgets" |
| **2610.01305** | 共现数据的 clique vs Dowker 复形 | **最强判别 witness**：同一 1-skeleton 上 Dowker⊂clique，H₁ 包含诱导满射，kernel 由"从未共现的 phantom triangles"生成；实测 46–91% clique 三角形是 phantom，clique 投影抹掉 522–1970 个真 β₁ 环。即 pairwise 会**系统抹洞**，只有高阶共现保住 |
| 1608.05432 | 非对称权重矩阵（2-张量）→ Dowker 复形 | functorial Dowker 定理；对有向环不对称敏感，对称 Rips/特征值会丢 |
| 1502.06172 | 相关矩阵（2-张量）的 order complex Betti 曲线（PNAS 2015） | 对任意逐项单调非线性不变，特征值方法失效处仍work |
| 2407.04683 | 3D 体素张量上的 cubical homology | Betti-matching 作为可微训练损失，强制拓扑正确的分割 |
| 2609.14186 | 正交可分解对称张量的 sublevel/superlevel filtration | Alexander 对偶给出全维持续同调闭式——**与 landscape 线直接相接** |

### 3.3 装饰性/反方向（必须切割，别当同调必要性证据）

- 2406.05798 *Hidden Holes*：对 LLM 隐状态张量做 PH 纯描述性，无下游必要性证明。
- 2401.12007 *Tensor-view Topological GNN*：用张量分解处理 persistence image（**张量作用于同调**，方向相反）。
- 1101.4604 *Tensor complexes*：交换代数 free resolution 的 algebraic Betti，**不是稀疏支撑几何洞**——同名不同物。

### 3.4 剩下的真空白

k≥3 稀疏张量**零模式 → 同调作为 low-rank completion / identifiability 的必要条件或证书**：仍开放，正是撤稿 2409.09392 想做而失败的点。
注意 2409.09392 作者自撤原因是 "Error in Results. Need to re-run them"——**不是被证明这条路平凡/无意义**；但它声称 λ=Σcₖβₖ 且同伦等价张量特征值相同，属于把数值谱量与拓扑不变量硬连，结果出错。

---

## 4. 问4：理论 judge 到底能不能做——用户要求已执行，答案收紧

### 4.1 先回应用户的操作要求

是，我需要记：**AI Studio 的 Gemini 4 Hydrogen 免费**，本轮实测可用（两批 7 问全部回答，带 Google 搜索 grounding）。已写入用户记忆、日志与本文件抬头。
此前"付费锁"记的是 Gemini app 的 Neon 升级（同一页确有"解锁 Gemini 4 Neon 获享更高配额"按钮），**两处不是一回事**，我之前混了。

### 4.2 判断：无人类真值时，理论品味/novelty 的 judge 做不了；正确性在受限逻辑里可以完备

**负面证据（为什么品味 judge 做不了）**：

| 编号 | 发现 |
|---|---|
| 2606.12071 | RQ-Bench："novelty mirage"——LLM 判据把模型自己生成的研究问题评得高度新颖，领域专家却偏好作者锚定问题 |
| 2610.02022 | 六个 judge，微小 prompt 改动使 >50% 相同 idea 对翻判；成对准确率波动 >50 点，有时低于随机；检索与更大推理预算帮助很小 |
| 2512.22145 | 前沿开源 LLM 评审分与人类评审相关仅 ~0.15，系统性高估 3–5 分，且置信度一律 8–9/10 |
| 2509.09912 | 系统性抬高弱论文分数，且对 prompt injection 脆弱 |
| 2410.21819 / 2404.13076 | self-preference：偏好自己生成的、低困惑度输出；强度与自我识别能力线性相关 |
| （无 arXiv 编号，二手） | "A Judge Should Know What Changed": invariance S=0.945 但 construct sensitivity R=0.319——**内部一致却对实质改动不敏感**，这是最精确的一击，但无编号，仅作线索 |

**只能验证正确性、不能验证重要性**：2205.12615 autoformalization（Lean 4/Isabelle/Rocq 内核只核演绎有效性）、2606.24443（relaxed natural formal language，25.3% 竞赛数学自动形式化）、2609.37490 CPUNeSy（确定性执行把 L1-HARD 从 87.9% 提到 98.8%，source recheck 再滤掉约 25% 漏网错误但有覆盖代价）。内核无法判断概念重要性或非形式假设的语义保真。

**根本限制**：Gödel / Turing / Rice（任何足以表达 Robinson Q 的一致递归公理化系统，theoremhood 不可判定；证明生成程序的非平凡语义性质由 Rice 定理不可判定）；Chaitin 2001.10919、math/0408144（任何可靠形式系统 F 存在常数 c，使 F 不能证明任何 K(x)>c）、2606.12462（Chaitin 定理自动形式化）。

**正完备只在受限逻辑的 truth/satisfiability 上成立**：Tarski RCF、Presburger/LIA（2403.18995）、有界树宽 MSO（Courcelle，2312.14620）、有限变体等式理论（1709.05203）、描述逻辑 ALCNR；注意 SMT-LIB 的除零让 NRA 不可判。
→ 这与用户设想的关系：**"给定受限理论类的正确性完备判定"可做；"品味/novelty 的客观无人类真值判据"即使受限域仍是 open problem**，且已被 2603.14473 / SciTaste-Bench 2610.28653 / OpenNovelty 2601.01576 占住（见 IDEA-RELATION-INDEX §3）。

---

## 5. 问5：收敛 ≠ 充分完整信息——用户反驳成立，我前轮说过头

### 5.1 用户例子升级为一般原理

用户举"矩阵方程组有解 ⟺ 满秩"。正确一般化：**全局结构不变量可在拿到全部局部数值之前先验决定可解/收敛**。核实证据：

| 框架 | 先验不变量 | 出处 |
|---|---|---|
| 矩阵补全 | 全局秩 r + 奇异向量 incoherence μ 决定从 O(μnr log n) 个观测精确恢复 | **0805.4471**（Candès–Recht）/ **0903.1476**（Candès–Tao）；2311.14882 高秩 SOS |
| 结构可控性 | **只看零/非零模式**：有向图无不可达点、无 dilation（cactus 生成）⇒ generic controllable，不需精确数值 | Lin 1974 IEEE TAC；Liu & Barabási RMP 2016；2607.27852 强结构可控性 |
| 结构可辨识/可观 | Hermann–Krener 可观性秩条件可在**收集数据前**符号执行 | 2410.06984；2603.11387（parameter-state symmetries：可辨识组合 = 对称群通用不变量）；2507.19884（离散对称解释局部非全局可辨识） |
| 一致性/混合 | 通信图有生成树 ⇒ 渐近一致，收敛率由 λ₂（Fiedler 代数连通度）全局决定，与局部初值无关 | Olfati-Saber–Fax–Murray, Proc IEEE 2007；**限制**：2301.02151 证明深度去中心化学习中谱隙单独不足以预测收敛 |
| 分布式任务可解 | **协议复形的拓扑连通性**单独决定任务可解性（Asynchronous Computability Theorem） | 2509.13157 *Space-Time Trade-off in Bounded Iterated Memory* |

### 5.2 与前面两条线的接法

- 满秩 = 不可观零空间消失，正是前轮"部分识别硬边界"的同一件事换说法；所以 Q5 不是新方向，是**把部分识别/零空间接到收敛判定**。
- 2509.13157 是"拓扑决定可解性"的定理级例子——**补上了前轮记的待办空白"洞的统一计算"的一个具体落点**（协议复形连通性 = H₀ 层面的洞）。

### 5.3 边界（别再过头）

不是"结构不变量总能判定收敛"：2301.02151 给出谱隙失效的反例；2410.06984 指出代数/结构先验判定与有限样本带噪的实际可辨识性之间的桥仍开放。
正确说法：**在某些结构类上，全局不变量给出先验充要判定，无需完整局部信息；哪些类成立、判定量是什么，是分类问题。**

---

## 6. 问6：检索超过计算成本——反例确实存在，且有形式化阈值

用户说"目前存储路径还不够长让检索超过计算，但简单积分/略变体已有反例"——成立。核实：

| 编号 | 反例机制 | 数字 |
|---|---|---|
| **2205.14135** FlashAttention | 不读 HBM 里的 N×N score 矩阵，改在片上 SRAM 重算 | BERT-large 15%、GPT-2(seq 1K) 3×、attention 最高 7.6×、LRA 2.4× |
| **2609.32395** SMem | KV cache 把每 token 与整个前缀纠缠，改一个字下游全失效 | 去纠缠后比 suffix 重算快 8.5×@512 blocks、452×@4096 blocks |
| 2509.20534 | hash consing 的规范化开销，在重复子表达式少时 > 收益 | 有收益时也只在下游：3.2× Jacobian / 10× 编译 / 100× 数值评估 |
| 1106.0447 Selective Memoization (POPL 2003) | naive memo 让廉价函数变慢，须靠 modal dependence tracking 才 O(1) 开销 | — |
| **2602.19137** Derivation Depth as an Information Metric | 给出频率阈值 **f_c = Θ(ρ log(m+d))**（ρ 存储/计算比，m 前提基大小，d 推导深度）：低于阈值时**按需推导严格优于检索** | 摘要原文确认"queries accessed beyond a critical threshold become cheaper to cache than recompute" |
| 2511.19156 | 把 logical depth 与热力学功统一（Derivation Entropy） | — |
| 规则积分 RUBI vs Risch（二手） | RUBI 3400+ 模式规则，略变体出规则库即失败；混合积分器先走 Risch 再查表 | "SymbolicUtils 把 Julia 编译 14min→12s"来自 Gemini，未一手核，仅线索 |

### 结论修正

我前轮写"哪个便宜无普适定理"**方向对但过保守**。更准确是：
> 无跨场景普适定律；**有条件阈值**（2602.19137 的 f_c）和**明确反例类**（低频 / 简单 / 近变体 / 前缀纠缠）。
> 用户"路径还不够长"精确对应低查询频率区，此时 f < f_c，重算严格更优——反例成立且已被形式化。

---

## 7. 问7：公理内蕴、定理靠时间步长导出——用户三段都对，补两个限定

### 7.1 静态 Kolmogorov 层：是

公理 A + 固定证明枚举器，在无界 K 意义下包含所有可证定理，只差 O(1)/O(log n) 索引项，**不新增 Shannon/Kolmogorov 信息**。
1301.3392：随机加入 Chaitin 不可压缩公理**很少产生新定理**，但（除非 NP=PSPACE）可指数级缩短证明——"公理即最小描述"的定量版本。

### 7.2 计算/证明论层：时间步长正是核心量

- Bennett logical depth（1988）、0810.5663 effective complexity：深度 = 近最小程序的运行时间；公理 K 低，深定理深度天文数字，价值在**不可约计算历史**。
- **2602.19137**（与 Q6 同一篇）：推导深度可计算，K(q|⟨B⟩)=Θ(D_d(q|B)·log(|B|+D_d))——**这就是用户"消耗时间步长导出"的形式化**，且直接给出 Q6 的存储-计算阈值。
- 证明复杂性：2007.14835（Pudlák, reflection principles / Cook–Reckhow）、2601.22393；同一组可证真理，换证明规则会产生指数级证明长度分离。

### 7.3 认识论层：演绎悖论及其消解

Carnap–Bar-Hillel (1952) "scandal of deduction"：演绎结论不排除任何前提未排除的可能世界 ⇒ 零语义信息；Hintikka (1970) 分 depth/surface information；后续批评 Sequoiah-Grayson 2008、D'Agostino & Floridi 2009；2212.14463 justification logic。
**1108.1791**（Aaronson）：用计算复杂性消解——拒绝"逻辑全知"，发现不增加相对 A 的 K 信息，但增加**计算/程序信息**（解掉了不可行搜索）。

### 7.4 两个必须补的限定

1. 描述长度要把**枚举器/索引**算进去（否则 O(1) 项被忽略）。
2. **新公理是真新信息**：Chaitin 2001.10919 / math/0408144 / 2606.12462 说明真数学发现会引入原系统不可导出的新公理。所以"全部内蕴"只在**固定公理系统内**成立，跨系统不成立。
→ 最终表述：用户"知识需要编码；公理是最小复杂度描述；后续知识内蕴、靠时间步长导出"三段成立，限于固定系统；系统扩张本身才是真正的新信息。

---

## 8. 本轮对关系索引的净变更（已同步 IDEA-RELATION-INDEX.md）

- 🟠 新增覆盖：乘积树近视失败（1703.02100/2004.14650）；taste/novelty judge（2610.28653/2601.01576/2603.14473）；张量零模式→同调的二维共现特例（2610.01305/1608.05432/1502.06172）。
- 🟢 空白收紧："边界内完备"有范本（2503.04010/1703.06367），general VOI 版仍空但必须写成非循环结构类；乘积树空白限"不可对数化"；k≥3 零模式→同调仍空。
- ⛔ 新增反驳："收敛=充分完整信息"（0805.4471/2509.13157）；"检索总优于重算"（2205.14135/2602.19137）；"理论品味 judge 可客观化"（2606.12071/2610.02022）。
- 🟡 已成熟移入 §8：结构可控性/可辨识秩判定、共识谱隙、协议复形拓扑决定可解、推导深度阈值、autoformalization 正确性。

**idea53 否决 / #57 转向 / #67 登记均不因本轮改变**；本轮把 #67 立论的严谨度提高一档：从"给定结构类上的判据"升级为"给定非循环结构类 C + 结构不变量 φ，证 C 内 φ⟺近视失败"。

---

## 9. 引用剔除与错误记录

- **2503.05692**：Gemini 引作 "Proof complexity of positive branching programs"——实为 *Global dissipative solutions of the 3D Navier-Stokes and MHD equations*，**剔除**，证明复杂性用 2007.14835/1108.1791 替代。
- "A Judge Should Know What Changed"（无 arXiv 编号）：结论精确但无法一手核验，标注二手线索，不进硬证据表。
- 2409.09392 撤稿原因维持前轮核实：作者自陈 "Error in Results. Need to re-run them"，非抄袭非被证伪。
- 所有其余 57 个编号 HTTP 200 + 标题一致；关键 12 篇另读摘要原文核对机制（2503.04010 / 1703.06367 / 2610.01305 / 2402.07476 / 2602.19137 / 2410.06984 / 2603.11387 / 2207.03091 / 2610.02022 / 2606.12071 / 1502.06172 / 2609.32395）。

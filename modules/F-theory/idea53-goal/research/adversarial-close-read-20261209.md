# origin: ai
# 对抗精读：2607.25361 & 1812.04074 —— 审稿人攻击面分析
# 日期：2026-12-09 · 配套 novelty-check-aistudio-20261209.md（那是摘要级查新，本文升级到全文级）
# 取证方式：2607.25361 用 arXiv v2 PDF 全文 pdftotext（259KB，2966 行，§1–§9+附录全在手）；
#           DGP 用 arXiv HTML v2 全文（42KB，§1–§4 全在手）。
#           下面所有引号内文字均为逐字摘录（LaTeX 排版噪声已清理，不改一字）。

## 0. 受检 claim（idea57+#68 组合）

- **(a)** GPU 资源分配 TCO 中 t_i = f_i/r_i 结构在 log 空间仿射 → log-normal 不确定性下闭式 flip 阈值（高斯 CDF Φ 表达）。
- **(b)** 树组合目标函数的闭式可解性三级判据：tier1 log仿射 / tier2 log-sum-exp / tier3 min-max脊；且级别是**结构×参数化的联合属性**。
- **(c)** 小本地 LLM 推导此类闭式目标函数的 benchmark（机械数值 judge）。

---

## 1. 2607.25361（Zhou/Wang/Reps, "The Best of Times, the Worst of Times"）

### 1.1 方法核心

- **数学工具**：抽象解释（abstract interpretation）+ prefix–tail 代理分布。每个子树用一个 surrogate 总结："an exact short-horizon prefix plus a compact parametric tail fitted to preserve the queried moment"。prefix 精确计算（卷积/生存函数逐点运算/retry 解局部递推），尾部用几何分布（一阶矩）或最大熵（高阶矩）参数拟合。
- **处理的结构**：hierarchical cost expression —— 叶子是基础分布、内部节点是 5 个算子的树。算子全集（Definition 3.3 逐字）："sequential composition X + Y … barrier composition max(X₁,…,Xₘ) … race composition min(X₁,…,Xₘ) … probabilistic choice Mix_w(X₁,…,Xₘ) … and random repetition Repeat_N(X)"。**注意：算子集里没有除法、乘法、幂 —— log 仿射的基本原语根本不在他们的语言里。**
- **输出**：查询 Q(X)（主要是 E[X]）的误差有界区间："report, for the mean, the second moment, and the variance, an interval guaranteed to contain the true value"。双误差账：ε（shape error，Wasserstein-1 生存距离）+ δ（moment error），经逐算子 Lipschitz 变换器向上传播（Theorem 4.6 是统一 soundness 定理）。实现在工具 Dickens 里。
- **性质**：本质上是**数值估计**（always approximate，区间越缩越窄靠加大 H 或精确解子树），不是符号/闭式推导。

### 1.2 Scope 声明（逐字原句）

1. 摘要："a tree of independent subcomputations with nonnegative integer costs, combined not only by addition but also by max and min. We study how to compute the moments of such costs with sound error bounds."
2. §3 开头："The central semantic objects are nonnegative integer-valued cost distributions induced by cost expressions, and the analysis computes error-bounded summaries of those distributions."
3. Definition 3.1："Expressions contain no variables and are finite; §8 discusses unbounded generators." —— **树里没有变量，是纯求值，不是优化/决策。**
4. 独立性假设："Independence is a modeling assumption, built into the semantics (Definition 3.2): the analysis is sound for a system whose sibling costs are independent".
5. 应用领域（摘要+§7）：quantum repeater、RFID collision-resolution、fork–join deadline-miss。

### 1.3 局限性章节原句（§8 "Discussion and Extensions" 逐字）

1. "Operators without prefix completeness (property (PComplete)). Some operators have no finite-prefix transformer, such as the idle time |X − Y| of the faster of two branches that start together".
2. "Unbounded recursive generators. A generator with unbounded recursion defines a distributional fixed point X* = F*(X*), and the analysis would iterate the abstract transformer."
3. "Dependence and joint costs. If sibling costs share randomness, their summaries no longer determine max(X, Y) or X + Y, so the analysis would need joint summaries."

另（§9 Related Work，界定自身与相邻工作的边界）："Weighted automata and quantitative games handle max and min through global fixed points; in contrast, our prefix–tail abstract domain provides compositional transformers for them, with sound error bounds."

### 1.4 攻击面（审稿人可能怎么说）

**能成立的攻击**（弱）：
- "你们处理的不确定性树组合成本目标，Zhou et al. 已经给了 +/max/min 树上带误差界的组合式矩分析" —— 这句话本身**为真**，所以我们的 claim 绝不能写成"首个对 +/max/min 随机成本树做不确定性分析"。这是唯一的真实暴露面。

**不成立的攻击**（审稿人说"你的 X 已被覆盖"时会撞上）：
- "你的闭式 flip 阈值已被覆盖" → 撞墙：全文 grep 无 threshold/flip/decision 概念；他们只有 deadline-miss 概率查询（数值区间，"its upper bounds are 23–90 times tighter than Markov bounds"），没有 Φ 表达式，更没有"何时切换方案"的决策边界。
- "你的三级判据已被覆盖" → 撞墙：见 §1.6 专项核查。
- "你的 LLM benchmark 已被覆盖" → 撞墙：cs.PL 程序分析论文，无任何 LLM 成分。

### 1.5 区分点（具体数学差异，非措辞差异）

| 维度 | 2607.25361 | 我们 |
|---|---|---|
| 成本取值域 | 非负整数 N（"nonnegative integer-valued"） | 正实数（t_i = f_i/r_i 比值） |
| 基本算子 | +, max, min, Mix, Repeat_N —— **无除/乘/幂** | 含 monomial（乘/幂/比）→ log 仿射结构是其语言的盲区 |
| 树的角色 | 固定表达式纯求值（"contain no variables"），§6.2 只在树**形状**间搜索 | 参数化决策变量，flip 阈值 = 方案切换边界 |
| 输出 | 近似区间 K̂±δ（恒近似，精度靠 H↑ 收敛） | 闭式精确解（tier1 下 Φ 表达式，零近似误差） |
| 误差理论 | ε(shape)+δ(moment) Lipschitz 传播 | 不需要 —— 闭式即精确；我们做的是可解性判别而非误差控制 |
| 不确定性模型 | 任意离散分布（几何尾/最大熵尾拟合） | log-normal（连续），使 log 空间的线性代数成立 |

一句话数学区分：**他们是"任意离散分布树上的保守数值矩估计"，我们是"log-normal 扰动下 log 仿射结构的闭式可解性分级 + 决策阈值"。** 两者的输出类型（区间 vs 公式）不可互相还原：他们的区间永远不含"该树恰好闭式可解"这一谓词。

### 1.6 专项核查：+/max/min 树矩分析是否已隐含 tier2/tier3 分级？

**否。** 四条独立证据：

1. **均匀化处理，无类别分化**：他们的框架对所有算子施加同一种机制（prefix transformer + Lipschitz 系数），"The transformers of different operators differ only in their coefficients"。不存在"这类子树精确可解、那类只能近似"的分类谓词 —— 这正是我们 tier 判据的本体。
2. **"closed form"一词的用法**：全文出现的 closed-form 只指 surrogate 自身的封闭表达式，如 "Why geometric tails. Geometric tails have closed-form masses, survival values, and means" —— 是对近似量的封闭表达，不是对原问题的可解性断言。
3. **最接近的机制是计算性的而非结构性的**："Alternatively, solving a subproblem exactly and reusing it as a leaf eliminates its internal approximation error" —— 这是对单个子树的 refinement 策略（花算力换精度），不是对表达式**类**的结构性判据；且"恰好可解"由外部给定，不由树结构推出。
4. **整数域排除 log 仿射**：ratio/monomial 不是他们的原语，t_i = f_i/r_i 这类对象在他们的语法里甚至无法原生书写（只能用 Mix/Repeat 间接建模），tier1 的 log 仿射性在他们框架内无从谈起。

### 1.7 威胁等级：**中**（偏低端）

暴露面只在 framing 层（"树+max/min+不确定性+矩"这个大帽子），三个组件 (a)(b)(c) 无一被触及。只要 claim 措辞锚定在"闭式/分级/Φ/benchmark"而不是"树组合不确定性分析"，攻击即失效。

---

## 2. 1812.04074（Agrawal/Diamond/Boyd, "Disciplined Geometric Programming"）

### 2.1 方法核心

- **数学工具**：log-log 凸性（= 几何凸性）理论 + 组合规则 + 表达式树递归验证 + 规范化（canonicalization）降到 CVXPY 数值求解。
- **处理的结构**：确定性优化问题的目标/约束函数树。原子库 = 已知 log-log 曲率与单调性的函数；验证 = 沿表达式树递归检查每处组合是否满足 §2.2 组合规则（外层递增凸∘内层凸 / 外层递减凸∘内层凹 ⇒ 凸）。
- **输出**：布尔证书（"is DGP" / "not DGP"）+ 送数值求解器的规范化表示。§1.3 逐字："We close in §4 by describing an implementation of DGP as a reduction to disciplined convex programs in CVXPY 1.0."
- **性质**：**确定性**凸性认证，供数值 solver 用。

### 2.2 Scope 声明（逐字原句）

1. §1.1："A monomial is any real-valued function given by x↦c x₁^{a₁}x₂^{a₂}⋯xₙ^{aₙ}, where x=(x₁,x₂,…,xₙ) is a vector of positive real variables, the coefficient c is positive, and the exponents aᵢ are real; a posynomial function is any sum of monomial functions."
2. §1.2："A function is log-log affine if and only if it is a monomial; posynomials and generalized posynomials are log-log convex, but there are log-log convex functions that are not generalized posynomials."
3. §1.2："The set of LLCPs is a strict superset of GGPs. The hierarchy of LPs, GPs, GGPs, and LLCPs is shown in figure 1."
4. §3："While it is intractable to determine whether an arbitrary mathematical program is log-log convex, it is easy to check if a composition of atoms (functions with known log-log curvature and monotonicity) satisfies the composition rule given in §2.2."
5. §3："Clearly, every disciplined geometric program is an LLCP, but the converse is not true."
6. §3（叶子即确定性变量）："The recursion bottoms out at the leaves of each tree, which are variables or constants. Leaves are log-log affine provided that they are positive."

### 2.3 局限性原句

无专门 Limitations 节；最接近的三处（逐字）：

1. §3："This is not a limitation in practice because atom libraries are extensible (i.e., the class of DGP is parameterized by the atom library), and because invalid compositions of atoms can often be appropriately re-expressed." —— **这句很关键：DGP 承认"换个写法（re-express）可以把非法组合变合法"，即参数化维度客观存在，但他们把它当工程便利一笔带过，未上升为理论对象。**
2. §1.2："Many functions can be well-approximated by log-log convex functions … but the lack of a coherent modeling framework for LLCPs has hindered their use in practical applications. The point of this paper is to close that gap."
3. §1.1（输出性质）："Because GPs are reducible to convex programs, they can be solved efficiently and reliably using any algorithm for convex optimization, such as interior-point methods" —— 输出的终点是数值解，不是闭式解。

### 2.4 攻击面（审稿人可能怎么说）

**最强的一条（必须正面挡）**：
> "你们的 tier1/tier2/tier3 就是 DGP 的 monomial/posynomial/generalized-posynomial 层次换了名字：monomial=log仿射=tier1，posynomial=sum of monomials=log-sum-exp=tier2，GGP=max of posynomials≈tier3。结构分级本身无新意。"

**这条攻击对 (b) 的原生表述基本成立**（见 §2.6 同构核查）。DGP 的 §2.3 逐字材料：
- tier1 对应物："The product f(x₁,x₂)=x₁x₂ is log-log affine, since F(u)=log(e^{u₁}e^{u₂})=u₁+u₂ is affine." / "The ratio f(x₁,x₂)=x₁/x₂ is log-log affine (since it is a monomial)"
- tier2 对应物："The function f(x₁,x₂)=x₁+x₂ is log-log convex since F(u)=log(e^{u₁}+e^{u₂}) is convex."
- tier3 对应物："The function f(x)=max_i x_i is log-log convex, and the function f(x)=min_i x_i is log-log concave." / "the sum of the r largest elements in x is log-log convex, since it can be represented as max {x_(i₁)+x_(i₂)+⋯+x_(i_r) ∣ i₁<i₂<⋯<i_r}, which is the max of a finite number of log-log convex functions."
- 表达式树验证与我们"树组合"同形："Verifying whether an optimization problem is DGP involves representing the problem as a collection of mathematical expression trees (one for the objective and one for each constraint), and recursively verifying each expression tree."

**不成立的攻击**：
- "你的闭式 flip 阈值已被覆盖" → 撞墙：DGP 全文无随机变量传播。概率仅出现在原子库里作为**确定性函数**："the CCDF of a Gaussian x↦(1/√(2π))∫_x^∞ e^{−t²/2}dt is log-log concave on (0,∞)" —— 即 Φ̄ 作为参数 x 的确定性函数具有 log-log 凹性，仅此而已。没有分布、没有矩、没有 log-normal 扰动、没有 Φ 阈值推导。
- "你的 benchmark 已被覆盖" → 撞墙：2018 年优化建模论文，LLM 时代之前。

### 2.5 区分点（具体数学差异）

1. **谓词的取值域不同（最硬的区别）**：DGP 判的是"规范化后是否为凸程序"（⇒ 内点法可数值求解到任意精度）；我们判的是"是否存在闭式解析解"（⇒ 零数值误差的显式公式）。同一棵树可以在 DGP 意义上"可解"而在我们意义上"tier3 闭式不可解"——两个谓词**逻辑独立**，互不蕴含。例如 tier2 log-sum-exp 树：DGP 说"凸，送 CVXPY"，我们说"在 log-normal 下期望/阈值的闭式形态是 X"（Φ 表达或显式不可解），这是 DGP 框架根本不产生的命题。
2. **随机层缺席**：DGP 的树叶子是"variables or constants"（确定性正值）；我们的叶子携带 log-normal 分布，判据要在"结构 + 分布假设"联合下给出。DGP 的组合规则（§2.2）是纯函数曲率的，没有任何算子接受分布作输入。
3. **参数化维度**：DGP 的分级是**纯结构**的（原子+文法），re-expression 只是免责声明（§2.3 引文 1）；我们把"同一结构在不同参数化下降级/升级"做成一等公民（级别=结构×参数化联合属性）。数学上：DGP 的文法判定对变量替换不敏感（monomial 类在正变量线性替换下封闭），而我们的 flip 阈值位置随参数化改变 —— 这是 DGP 证书看不见的自由度。
4. **脊（ridge）现象**：tier3 的 min-max 脊描述的是**决策边界处的竞争/平局结构**（flip 阈值两侧方案互换）；DGP 的 max 原子只是光滑凸包络（max of posynomials），没有任何关于"哪一支胜出、边界在哪"的分析 —— 凸性认证天然抹掉支的选择。
5. **输出可用性**：DGP 的输出必须过数值 solver（"interior-point methods"）；tier1 的输出是直接代入的 Φ 公式。对"机械数值 judge"（claim c）而言，只有我们的输出是可精确 oracle 的。

### 2.6 专项核查：monomial/posynomial/GG 规则与 tier1/2/3 是否完全同构？

**结构骨架同构（YES，必须承认）；谓词语境不同构（NO，这是我们的立足点）。**

- 同构部分：DGP 的 LP⊂GP⊂GGP⊂LLCP 层次在 log 空间正好是：仿射（monomial）⊂ log-sum-exp（posynomial）⊂ max-of-log-sum-exp（GGP）⊂ 一般 log-log 凸。加上 min-of-log-log-concave 一侧，这就是我们 tier1/tier2/tier3 的确定性投影。**若 (b) 的表述停留在"我们提出了三级结构分级"，审稿人一句"DGP §1.2 已有"就能打死。**
- 不同构部分：(i) 判据的结论类型（数值可解证书 vs 闭式可解性）；(ii) 输入类型（确定性函数 vs 带 log-normal 扰动的随机量）；(iii) 参数化是否为一等维度（DGP：否，工程脚注；我们：是，联合属性）；(iv) 脊/决策边界分析（DGP：无）。

**增量够不够 standalone？** 够，但有条件。增量 = 不确定性传播（log-normal→Φ 闭式）+ 参数化维度 + 脊分析 + LLM benchmark + TCO 域实例化，五项 DGP 全无。**条件：(b) 不能再卖"新分级"，只能卖"DGP 层次的随机化锐化"（stochastic sharpening of the DGP hierarchy）**；(a) 和 (c) 升格为并列主贡献。这样 claim 的承重墙立在 DGP 够不到的地方，而 (b) 作为"站在巨人肩上"的桥接件反而加分（审稿人看到引用+精确区分会更放心）。

### 2.7 威胁等级：**高**（针对 (b) 的原生表述）/ 对组合 claim A+B+C 为中

DGP 是最危险的邻居：它拥有我们 tier 骨架的确定性内核，且是 Boyd 系经典（审稿人大概率熟悉）。**必须在引言/相关工作显式引用并逐条区分（上面 §2.5 五条即现成的区分清单），否则"你的分级是 DGP 改名"的攻击会在 R1 直接命中。**

---

## 3. 对我们 claim 的净影响

### 3.1 被削弱的部分

| 部分 | 削弱程度 | 原因 |
|---|---|---|
| (b) 作为"新颖三级分级" | **致命** | DGP §1.2+§2.3 已拥有同构骨架（monomial/posynomial/GG = log仿射/log-sum-exp/max-of-lse）。坚持"新分级"= 自杀 |
| "首个对树组合随机成本做不确定性分析" 这类 framing | **致命** | 2607.25361 已占位（+/max/min 树 + 不确定性 + 矩 + 误差界）。此说法不可再用 |
| (b) 中"级别是结构属性"的一半 | 中度 | DGP 证明了结构单边判定的极限（"converse is not true"）；我们只能主张"结构×参数化联合属性"，且要论证为何 DGP 的 re-expression 脚注不构成同等贡献 |

### 3.2 安然无恙的部分

- **(a) Φ 闭式 flip 阈值**：两篇均未触及。DGP 只有"CCDF of a Gaussian is log-log concave"这个原子事实（确定性函数视角），没有阈值推导；2607.25361 的 deadline-miss 查询是数值区间，无 Φ。(a) 是全 claim 中最硬的独占点。
- **(c) 小本地 LLM benchmark + 机械数值 judge**：两篇均无 LLM 成分（DGP 早于 LLM 时代十年）。且只有我们的闭式输出能做精确 oracle —— (c) 反过来依赖 (a) 的闭式性，这条链两篇都断不开。
- **(b) 的随机化增量**（不确定性传播下的可解性判定）：DGP 无随机层，2607.25361 无闭式层 —— 交集为空。

### 3.3 Claim 措辞修改建议（挡住这两篇的最小改动）

**改前（隐含）风格**：*"我们提出树组合目标函数的闭式可解性三级判据 tier1/tier2/tier3……"*

**改后（建议）**：
> Building on the log-log curvature hierarchy of disciplined geometric programming (Agrawal, Diamond & Boyd 2018) and error-bounded moment analysis of probabilistic cost trees (Zhou, Wang & Reps 2026), we show that under log-normal uncertainty this hierarchy sharpens into a **closed-form solvability stratification**: (a) log-affine (monomial) subtrees admit **exact Gaussian-CDF (Φ) flip thresholds** for resource-allocation decisions — a decision boundary neither deterministic convexity certification nor numerical moment estimation produces; (b) the stratification is a **joint attribute of tree structure and parametrization**, going beyond DGP's structure-only certificate, where re-expression is acknowledged but not theorized; (c) we release the **first benchmark for small local LLMs to derive such closed-form objectives**, scored by a mechanical numerical judge enabled by the exactness of (a).

三条写作铁律：
1. **绝不写**"first to analyze +/max/min trees under uncertainty"（2607.25361 一票否决）；只写 "first closed-form solvability stratification / first Φ flip threshold / first LLM benchmark" —— 每个 superlative 都锚在无争议的独占点上。
2. **引言第一段相关工作必须点名 DGP** 并用"convexity certificate for numerical solvers vs closed-form solvability under stochastic perturbation"一句话切开；点名 2607.25361 并用"uniform numerical moment estimation vs class-dependent exactness; integer costs without division operator vs real-valued monomial structure"切开。
3. 若审稿人仍问"tier 骨架不是 DGP 的吗"——答案是"Yes, and that's the point: our contribution is what happens to that hierarchy when leaves become log-normal"（骨架归属 DGP，随机化锐化是我们）。主动认领骨架 = 消除攻击的弹药。

### 3.4 遗留风险（本轮未能关闭）

- 2607.25361 的附录（Appendix A–D，约 1800 行）我只通读了正文引用的关键段落，未逐行审计 —— 若附录里有"某些树族恰好精确可解"的分类性讨论，§1.6 的结论 3 需要复查（当前证据下不影响结论：正文 §8 的 limitation 清单未提及此类分类）。conf 0.9。
- 我们的 tier2 在 log-normal 下的确切闭式形态（E[log-sum-exp of lognormals] 一般**无**闭式 —— 这恰是 tier2 与 tier1 的分界，也是 claim 内部要小心的地方：tier2 的"闭式可解"到底指什么必须在自己论文里定义清楚，否则会被 DGP 式攻击反噬："你的 tier2 也闭式不可解，凭什么叫闭式分级？"。此项属我方 claim 内部一致性，需在 02.5 交叉核验时重点自查。conf 0.85。

---

## 4. Lead 独立核验（2026-12-09，不信任 sub 单源）

对 sub 两个最关键的全称判断做了独立全文 grep（arXiv HTML 全文，随机性词表 21 词）：

- **DGP 1812.04074：随机性关键词共 9 处**（random 1 / probability 4 / distribution 1 / Gaussian 2 / random variable 1），全部在"log-log 凹密度"语境——把 Gaussian/Gibrat/Student-t 当**确定性原子**谈凸性身份（"the CCDF of a Gaussian is log-log concave"），无任何扰动传播/矩计算/不确定性建模。→ sub 的"DGP 无随机层"✅ 独立确认
- **2607.25361：随机性关键词 436 处**（probabilistic 65 / distribution 91 / moment 114 / variance 26），整篇是随机成本树矩估计。但算子变换器统一（"The transformers of different operators differ only in their coefficients"），无类别分化；整数域、算子集无 ÷/×/幂（Def 3.3 仅 +, max, min, Mix, Repeat_N），log 仿射结构在其语法里不可书写。→ sub 的"统一数值估计 vs 类别依赖精确性"✅ 独立确认

## 5. tier-2 内部隐患的修正（Lead 判断，sub 提出隐患，Lead 给出解法）

sub 标出的隐患是真的：**tier-2（lognormal 之和 / log-sum-exp）的期望无精确闭式**（经典 sum-of-lognormals 问题）。因此 (b) 不能表述为"三级都有闭式"。

修正为**精确性分级（hierarchy of exactness）**，承重墙从"新分级"挪到"随机化锐化"：

| Tier | 结构（选定坐标下） | 随机传播 | 精确性 | 我们的 MC 证据 |
|------|------|------|------|------|
| 1 | log-仿射（monomial 族） | 高斯闭包 | **精确闭式**（Φ） | σ=0.4: MC 0.299 vs 闭式 0.298 (diff<0.001) |
| 2 | log-sum-exp（posynomial 族） | 非高斯光滑 | **一阶 delta 近似**（bias 可量化） | σ=0.4: bias -0.024; σ=0.1: -0.0004 |
| 3 | min/max 脊 | 不可微 | **一阶失效**，仅 MC/高阶 | m=0.1: MC 0.365 vs 仿射拟合 0.240 (+0.126) |

Claim 措辞（挡住 DGP 的最终版）：
> "Under log-normal perturbation, the deterministic log-log convexity hierarchy of disciplined geometric programming [1812.04074] collapses into a **three-level hierarchy of exactness**: log-affine compositions admit exact Gaussian-closure closed forms; log-sum-exp compositions degrade to quantifiable first-order delta approximations; min/max ridges are non-differentiable and admit no first-order treatment. The level of a composition is a joint property of structure and parametrization."

DGP 打不掉这个 claim 的原因：它根本没有随机层（独立核验 9 处命中全为确定性原子身份），"hierarchy of exactness under stochastic perturbation" 这个谓词在它的世界里不存在。

## 6. 净影响与下一步（更新版）

- (a) Φ flip 阈值：**安然**，升格为并列主贡献之一（"first closed-form flip threshold under log-normal rate uncertainty"）
- (b)：**改写后存活**，弃"新分级"叙事，卖"DGP 层级的随机化锐化 = 精确性分级"，参数化联合属性保留（DGP 的 re-expression 仅是脚注级）
- (c) benchmark：**安然**，升格为并列主贡献之一
- 禁语清单：禁说 "first tree-composition uncertainty analysis"（2607.25361 一票否决）；禁说 "first closed-form at all three tiers"（tier-2 无精确闭式，自己打自己）
- 引言第一段点名两篇 + 各一句切割（见 §3.3 建议句）
- 遗留：2607.25361 附录 A–D 未逐行审计（conf 0.9）；arena 对抗核验一轮未跑

---

## Gemini 4 对抗讨论 + Lead 独立核验（2026-12-09，ego-browser AI Studio, gemini-4-hydrogen + Grounding）

### Gemini 判决：当前形式的 claim B（精确性阶梯）不可发表

三个数学指控（全部经 Lead 独立 MC 核验）：

1. **E[sum of lognormals] 有精确闭式**（线性性：Σexp(μᵢ+σᵢ²/2)）。无闭式的是 CDF/PDF 和 E[log ΣXᵢ]。
   → 我们的 tier2 "无精确闭式" 表述混淆了量。✅ 指控成立（数学常识，无需核验）
2. **tier3 (min/max) 不是 "MC only"**：独立 lognormal 的 P(max≤c)=ΠΦ((logc-μᵢ)/σᵢ) 精确闭式；E[max(X1,X2)] 有 Lien 1986 双变量正态闭式。
   → ✅ 成立。Lead MC 核验：product 公式 exact=0.60021 vs MC=0.60033（diff 0.00012, N=4e5）。
3. **tier1/tier2 边界非新**：stochastic GP 文献早有——Stark 1977（zero-degree SGP）、Ellner & Stark 1980（Δ=0 精确 lognormal 闭包 vs Δ>0 破坏）、Dupačová 2010。ML 侧 Braun & McAuliffe 2010（VI 的 expected log-sum-exp 瓶颈）。
   → ⚠️ 未独立核验期刊原文（arXiv API 限流），但 5 个 arXiv 引用 ID 全部验真（1403.4689/1507.03750/1309.3057/1501.02347/2310.01848 标题全对上，无幻觉 ID）。

### Lead 独立 MC 核验（seed=42）

- **二阶 delta 修正**：E[LSE(Z1,Z2)], σ=0.4：0 阶 bias=-0.0387，二阶修正后 +0.0013（MC=0.73183）。
  → Gemini 说的 "1 阶 delta 均值修正为零（其实是 0 阶/Jensen 下界），二阶消掉 O(σ²) Jensen gap" ✅ 成立。
  → 我们之前 MC 的 tier2 bias -0.024 正是这个 0 阶 Jensen 偏差，不是"一阶近似"。

### 判决与转向（Lead 采纳 Gemini 的 defense 框架）

**死掉的**：claim B 作为"新概率理论/精确性阶梯"——tier 排序 exact→asymptotic→MC-only 在独立项下数学上不成立（tier3 CDF 反而比 tier2 精确）。

**活着的（salvage 核心）**：
1. **Disciplined Stochastic GP 编译器视角**：AST 级分类 DGP 表达式树 → 路由到 exact（Φ 闭式）/ 二阶 Taylor-Schwartz-Yeh / saddlepoint / MC。类比 DGP 本身是编译器论文而非新凸分析。碎片化的概率 folklore（Fenton 1960, Schwartz-Yeh 1982, Lien 1986, Asmussen 2016, Braun-McAuliffe 2010）被统一成可自动验证的类型系统。
2. **LLM benchmark 反而更强**：边界识别（知道何时闭式存在/不存在）成为 ground truth 的一部分。小模型在 tier 边界的典型幻觉（log 穿 sum、min/max 折点上乱套 delta、伪造 tier2 闭式）是可机械判定的失败模式。
3. **(a) Φ flip 阈值**：lognormal ratio 的标准结果，作为应用 insight 保留，不作原创 claim。

**投稿定位**：ML benchmark / AI4Math / neuro-symbolic（NeurIPS D&B, ICLR, ICML）可投；OR 顶刊（Math.Prog./SIOPT/OR）不可投（无真正的优化结果）。

**待办**：
- [ ] 二阶 delta / Schwartz-Yeh 的 tier2 数值对比实验（我们现有 MC 基建直接跑）
- [ ] 把 benchmark 题集的 ground truth 按修正后的量纲重写（CDF / E[log f] / E[f] 分开标）
- [ ] Stark 1977 / Ellner-Stark 1980 原文精读（确认 Δ=0 闭包定理的精确表述，防"我们只是重新发现"）

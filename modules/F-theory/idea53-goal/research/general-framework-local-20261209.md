# 本地穷尽检索回执（general 框架方向 · 2026-12-09）

> origin: ai。信息门禁 Phase 1（decomp 任务表 §2 Phase 1）：判断本地资料对 5 组主题的覆盖度，
> 为 Phase 2 联网查新划定真空区。纯本地只读检索，未联网。
> 姊妹文件（同日平行流产出，本文件不覆盖它们）：
> - `general-framework-decomp-20261209.md`（任务书，含 8 子问题 Q1-Q8 + 本检索的关键词组定义）
> - `general-framework-survey-20261209.md`（联网最大规模调研落盘，含验真表）

## 检索范围
- 目录: `pfb/modules/`（含各模块 litsurvey/ + research/）、`pfb/experiments/`、`projects/`（含各项目 research/ + memory/）、`knowledgebase/`、全局 `memory/`、`pfb/litsurvey-index.md`（单文件）
- 排除: node_modules / .git / *.log / lock 文件 / dist / build
- 关键词组: A/B/C/D/E（逐字见 decomp §3；另跑补充单 token 扫描：roofline/微扰/VoI/EVPI/EIG/Hopfield/toy model/surrogate/expected information gain/expected value of perfect/停止准则/stopping criterion/持久同调/同调/空洞，共 8013 行命中，手工过滤 JSON run 产物与口语用法后归类）
- 检索时间: 2026-12-08T16:40Z（UTC）≈ 2026-12-09 00:40 CST
- 方法: ripgrep 大小写不敏感全量正则 + 逐文件上下文复读（关键命中文件全文或 ±2 行人工判读）

## 各组命中

### 组A（信息量组合→解析微扰展开）

| 文件 | 行号 | 命中关键词 | 上下文（±2行，摘） | 是否覆盖该主题 |
|---|---|---|---|---|
| pfb/modules/F-theory/idea53-goal/research/general-framework-survey-20261209.md | 1,50,62,96,123,232 | 微扰展开 | §Q3 正面回答"信息量能否变解析微扰展开判 roofline 贡献"：局部二阶+两动作+高斯/线性三条件下 IG 二阶展开=½dᵀFd（Fisher）、翻转概率=Φ(−\|Δ̂\|/√(gᵀΣg))、EVPI 局部=截断正态闭式，三者共享 gᵀF⁻¹g；roofline 是 min/max 不可微，脊点泰勒失效，需单侧导数/活跃约束归因 | ✅ 覆盖（今日联网调研落盘） |
| 同上 | 96-123 | 微扰展开 | §3 五套工具（Fisher/adjoint/Sobol/DGSM/roofline/VOI）=同一展开的不同读数；Fisher–Sobol 精确分解 2608.05374（2026-08）刚发 | ✅ 覆盖（最近邻 prior art 已点名） |
| pfb/modules/F-theory/idea53-goal/research/general-framework-decomp-20261209.md | 6,15,17,36,37,52,66,74,75,81 | 微扰展开 | D 原话 + δF=F₀+εF₁+… 假设 + Q1-Q8 分解 + 降级预案 | ✅（任务书本身） |
| pfb/modules/F-theory/idea53-goal/research/prior-work-voi-llm-20261208.md | 11,20,21,47-49 | （补充:VoI/停止） | DIVA 2610.32181/SAGE 2511.08798/REVOIR 2609.37588 逐篇核验（15 编号全 HTTP 200）；"停止规则/成本收益""独立真值""负控制"三卖点均被占；仅"加性树两个闭式"仅存 | ✅ 覆盖（12-08 查新落盘，含验真） |
| pfb/modules/F-theory/idea53-goal/data/idea53-study-note-20261125.md | 72,110 | 微扰展开 | "新稿增量 = 在同构上叠微扰展开得 I₂ 二阶闭式 conf 0.85"；related work 划界句（IB 相变=解层面 vs 我们=近似层面） | ⚠️ 部分（单信息量的展开实例，非"多信息量组合"） |
| knowledgebase/pfb-research/idea53-generalization-survey-20261125.md | 37,104,126,155 | 微扰展开, roofline | R2-roofline 查询 n=8："roofline 系无微扰/翻转语义"（经验层空白判定，conf 0.8）；R2-fisher-susceptibility 教科书级确认 | ⚠️ 部分（roofline↔信息论接口的空白判定，正是本方向的接缝点） |
| knowledgebase/pfb-research/idea53-phase-transition-followup-20261125.md | 81 | 微扰展开 | 划界句定稿："IB 压缩相变是全局极小的改变（解层面）；我们的 β→∞ 是微扰展开的失效（近似层面）" | ⚠️ 部分（划界策略可复用） |
| pfb/modules/F-theory/idea53-goal/manuscript-scoped/paper-zh-additive-tree.{md:195,tex:271} | 195/271 | 微扰展开 | 论文 related work 同款划界句 | ⚠️ 部分 |
| pfb/modules/F-theory/idea53-tree-score/research/（上述两文件的镜像副本） | 81/37 | 微扰展开 | 同上 | ⚠️ 部分（重复） |
| projects/AI-计算科学/D1-persona-align/identity/research-pitch.md | 11 | 微扰展开 | "判断写成可分解加性树，微扰展开得闭式翻转概率 P(flip)=Φ(−m/(α…" | ⚠️ 部分（flip 闭式=展开的一项实例） |
| projects/AI-计算科学/D1-persona-align/memory/objfunc-signal-log.md | 477,487,488,490 | 微扰展开 | D 自描述思考机制=微扰展开+适配度景观（隐喻层，非信息论工具） | ❌ 不覆盖（隐喻用法） |
| projects/AI-计算科学/D1-persona-align/memory/d-thinking-mechanism-first-principles-20261124.md:58；observer/persona-prompt.md:164 | 58/164 | 微扰展开 | 同上（思考机制版本线 v2） | ❌ 不覆盖 |

**组A 小结**：第三方"多信息量组合成单一解析微扰展开"的系统性本地档案 = 无；但今日 `general-framework-survey-20261209.md` §3 已给出该问题的联网答案（数学现成+Fisher-Sobol 2608.05374 刚发+roofline 接缝不可微），12-08 `prior-work-voi-llm` 已锁定 DIVA/SAGE/REVOIR 各自单量计算的 prior art。本地可用资产：idea53 自身 flip 闭式（P1/P3，αβσ≤0.4）= 该展开的一个已验证实例。

### 组B（解析形式拓展：统计/ODE/拓扑）

| 文件 | 行号 | 命中关键词 | 上下文（±2行，摘） | 是否覆盖该主题 |
|---|---|---|---|---|
| pfb/modules/F-theory/idea53-goal/research/general-framework-survey-20261209.md | 129-148 | 持久同调 | §4.1 统计/OED：Blackwell→Ginebra→Callahan&Catanach(AISTATS 2026) 公理化已做完，"进去做通用框架=排列组合"；§4.2 ODE/PDE：工具链成熟（AMICI/pyPESTO），PDE-EIG 双重难解 O(T^{-1/3})，LANO 180× 摊销，"贡献都是计算方法非新理论"；§4.3 拓扑：三种已实现形态 + 真空处="期望持久时间写成信息论效用"无成熟形式化，前置=持久图 Fisher 几何 | ✅ 覆盖（今日联网调研落盘，三域判定齐全） |
| projects/AI-计算科学/D1-academic-AI/researches/D1-2-Topological-Stability-Literature.md | 21,24,27,29,71,89 | persistent homology | 2507.19504《TDA and Topological Deep Learning Beyond Persistent Homology》综述：PH 高维抽象损失信息，spectral/sheaf-based 替代；β₁ 作 OOD 指标的合理性 | ⚠️ 部分（TDA 基础文献，非"拓扑+信息效用"交叉） |
| projects/AI-计算科学/D1-academic-AI/papers/D21-homology-geometric-intuition.md | 142,145,181,205,235 | 持久同调 | VR 过滤定义、持久同调群、稳定性协议 D21-C、"D21-5 证伪：持久同调无法区分结构信号与噪声"（负结果记录） | ⚠️ 部分（TDA 教学+一条证伪记录，可复用为风险警示） |
| projects/AI-计算科学/D1-academic-AI/researches/MultiChimera-CoupledDynamics.md / -Review.md / -M2-PhaseDiagram.md | 77,99,121,261,264 / 56-61,131,132,151 / 317 | persistent homology | 混沌同步区 TDA 测量管线（H₀/H₁、ripser 依赖、NO EXISTING CODE 判定、信息论备选） | ⚠️ 部分（TDA 工程管线经验，非本方向） |
| projects/AI-计算科学/D1-academic-AI/raw/d1-topological-representation-stability.md | 9,34 | 持久同调 | 猜想：表征点云 Betti 数 ↔ 泛化稳定性；开放问题：persistence length 是否比 β₁ 更有判别力 | ⚠️ 部分（未验证猜想，恰是本方向 Q6 的近亲问题） |
| projects/AI-计算科学/D1-academic-AI/raw/c1-operator-topology-combination.md | 24 | persistent homology | PH 集中不等式（Chazal 2009）关联 β₁ 与点云分布 | ⚠️ 部分 |
| projects/理论物理/D1-grav-waves/memory/4.2-category-theory/.../r01.md | 105,107,117,147 | persistent homology, 持久同调 | GW 数据 TDA 特征提取应用、barcode=层上同调不变量、"与范畴论深层联系未充分挖掘" | ❌ 不覆盖（引力波域应用） |
| knowledgebase/math/idea53-three-quantities-m3.md | 6,98 | 同调 | "超平面/同调那套降级到附录 A"；"后面有同调群吗→同调在此真空（单元胞可缩，非平凡拓扑在补集）ChatGPT+Gemini 双源" | ⚠️ 负结果可复用（树+联合分布设定下同调真空的已验判定） |
| projects/理论物理/cosmos-thesis-review/memory/宇宙学关联函数的解析研究-评审报告.md | （3 处） | 微扰 | 宇宙学微扰论（功率谱） | ❌ 不覆盖（同名异义） |
| projects/理论物理/D1-grav-waves/notes/00-beginner-guide.md 等 | （多处） | 微扰 | 引力波/后牛顿微扰 | ❌ 不覆盖（同名异义） |

**组B 小结**：TDA 基础知识/工具/应用案例本地充足（D1-academic-AI 一整套 + 引力波应用 + 一条 D21 证伪记录）；但"TDA/拓扑 × 信息效用/优化目标"交叉、"随机优化/ODE × 信息量解析展开"两个交叉点在本地无第三方系统档案——判定均来自今日 survey（联网产物）。统计/ODE 轴的"本地真空"成立（本地 roofline 命中全部是硬件性能 roofline，见组A 注）。

### 组C（人造结构 vs 神经网络对照）

| 文件 | 行号 | 命中关键词 | 上下文（±2行，摘） | 是否覆盖该主题 |
|---|---|---|---|---|
| pfb/modules/F-theory/idea53-goal/research/general-framework-survey-20261209.md | 179-204 | （组C 主题） | §5 三层证据：A 架构-数学（Cohen CP/HT 张量分解，只谈表达力）；B 特征/回路（跨架构 SAE MPPC≈0.68-0.69 vs Chughtai ICML 2023 2302.03025 弱普遍性成立强普遍性不成立，SAE 跨种子重叠≈30%）；C 比较单位在变（方向/SAE 原子=功能等价）；MDL-SAE 2410.11179 层级编码更低描述长度；判定"只能支持弱版本" | ✅ 覆盖（今日联网调研落盘，含验真） |
| knowledgebase/pfb-research/idea53-phase-transition-followup-20261125.md | 53,59,82,90 | Hopfield | Hopfield PNAS 1982（10.1073/pnas.79.8.2554）Crossref 已验：网络动力学沿能量下降、稳态=记忆=基态；EBM framing 三组件先例齐备但"判断分解树为载体"无先例 | ⚠️ 部分（EBM/Hopfield 先例锚点，可复用为对照设计的解读层） |
| projects/金融/D1-financial-market-analysis/loop-artifacts/stages/02/r1/research/stability-criteria.md | 90 | Hopfield network | arXiv:2407.17645 Nicolini et al. "Hopfield Networks for Asset Allocation"（2024-07） | ⚠️ 部分（Hopfield 现代应用一例，非 NN 对照） |
| pfb/modules/F-theory/idea53-goal/research/general-framework-decomp-20261209.md | 68 | 组C 关键词 | 任务书关键词定义行 | ✅（任务书本身） |
| pfb/modules/G-think-mechanism/autonomous-reliability/research/arxiv-2507.15903.html | 1591 | compositional generalization | arXiv 页面 HTML 转储中的一条参考文献 | ❌ 不覆盖（噪声） |
| projects/AI-计算科学/D1-academic-AI/chimera_lab/s12-arxiv-discovery-data.json | 1 | Hopfield network, compositional generalization | 检索主题清单 JSON | ❌ 不覆盖（元数据） |

**组C 小结**：本地第三方系统档案基本空白。仅有 3 个可复用锚点：①Hopfield 1982 基态先例（已 Crossref 验真）②EBM framing 判定（conf 0.7）③今日 survey §5 的弱/强普遍性二分 + MDL 层级编码结论（联网产物）。"toy model ↔ NN 重合层面"的本地一手素材：无。

### 组D（停止规则/信息量的组合与统一）

| 文件 | 行号 | 命中关键词 | 上下文（±2行，摘） | 是否覆盖该主题 |
|---|---|---|---|---|
| pfb/modules/F-theory/idea53-goal/research/general-framework-survey-20261209.md | 34-92 | （组D 主题） | §Q2"停止规则没有组合起来"=证实；§2.1 四家（DIVA/SAGEAgent/REVOIR/TCA 2603.30031）停止条件+成本模型对照表；统一不等式 停止⟺max_e[EVSI(e)−E[c(e)]]≤0 是 Howard 1966 教科书结论；TCA 自称统一但统一的是三类摩擦、且用熵减当 VoI 代理（理论弱点）；DIVA 消融 regret 0.83→5.03 实证；反面证据：停止边界必须外生于生成过程 | ✅ 覆盖（今日联网调研落盘，判定最完整的一组） |
| pfb/modules/F-theory/idea53-goal/research/prior-work-voi-llm-20261208.md | 47-49 | （补充:停止） | "停止规则/成本收益：DIVA、SAGE-Agent、REVOIR 被占" | ✅ 覆盖（12-08 验真落盘） |
| pfb/modules/F-theory/idea53-goal/research/general-framework-decomp-20261209.md | 69 | 组D 关键词 | 任务书关键词定义行 | ✅（任务书本身） |

**组D 小结**：覆盖最全的一组。"各家停止规则各算各的（无统一）"+ "数学统一=教科书 + 实证对账没人做过"两个判定均已本地落盘且有 arXiv 验真表背书。本地无其他独立的停止规则理论档案。

### 组E（general 任务结构/可解释性）

| 文件 | 行号 | 命中关键词 | 上下文（±2行，摘） | 是否覆盖该主题 |
|---|---|---|---|---|
| pfb/modules/F-theory/idea53-goal/research/general-framework-survey-20261209.md | 164-176,203 | （组E 主题） | §4.5 非标准任务结构表（T 最优/CO-BED/information gap/拓扑核/带洞矩阵期望 FIM/PIEVO）+ 真空处"各造各的准则无共同比较理论"；§5.3 可解释性真空三处（分层回路分解基准/MDL 层级编码大规模实证/与非可解释基线对比） | ✅ 覆盖（今日联网调研落盘） |
| pfb/modules/F-theory/idea53-goal/research/general-framework-decomp-20261209.md | 70 | 组E 关键词 | 任务书关键词定义行 | ✅（任务书本身） |
| pfb/modules/G-think-mechanism/autonomous-reliability/research/arxiv-2507.15903.html | 1591 | compositional generalization | 参考文献条目 | ❌ 不覆盖（噪声） |
| projects/AI-计算科学/D1-academic-AI/chimera_lab/s12-arxiv-discovery-data.json | 1 | compositional generalization | 主题清单 | ❌ 不覆盖（元数据） |

**组E 小结**：除今日 survey 外本地空白。"general 任务结构的统一形式化""可解释性框架"均无本地第三方档案。

## 附加发现（跨组）
1. **"roofline" 本地语义分裂**：全库 1300+ 处 roofline 命中几乎全部指硬件性能 roofline（knowledgebase/hardware/、T0 GPU oood-probe、budget-scan 系列）；信息论语义的"roofline 贡献"（D 的方向）在本地无任何文档把两者接起来——接缝点本身即本方向的创新缝隙（与 11-25 survey "R2-roofline 无微扰/翻转语义" 判定一致）。
2. **今日平行产出的权重**：组A/D/E 的"覆盖"主要来自同日 2 个文件（survey + prior-work-voi-llm），它们是联网调研落盘而非历史本地积累。含义：这两轴的 Phase 2 联网查新已基本完成，重跑=浪费；真空判定应以其为准。
3. **可复用负结果**：D21-5"持久同调无法区分结构信号与噪声"（证伪记录）+ idea53-m3"树设定下同调真空"（双源验）——Q6 拓扑轴的两个本地风险证据，Phase 2 应带上。

## 缺口判定
- 组A: **部分覆盖** — 本地无第三方"多信息量组合解析展开"档案；但今日 survey §3 已给出联网判定（数学现成、Fisher-Sobol 2608.05374 刚发、roofline 接缝不可微），12-08 prior-work 已锁单量 prior art。依据：上表 4 个 ✅ 行 + 11-25 两份划界材料。
- 组B: **部分覆盖** — TDA 基础/工具/应用本地充足（D1-academic-AI 全套）；"拓扑×信息效用""统计/ODE×信息量展开"两个交叉点本地真空（判定源自今日 survey §4.1-4.3，联网产物）。依据：D1-2/D21/MultiChimera 系列 + survey §4。
- 组C: **空白**（本地第三方系统档案意义上）— 仅 Hopfield 1982 先例锚点 + 今日 survey §5 联网结论。依据：全库仅 3 个实质命中，无 toy model↔NN 对照一手素材。
- 组D: **覆盖** — 四家停止规则对照 + "统一=教科书、实证对账无人做"判定均已落盘且带验真表。依据：survey §2 + prior-work-voi-llm §2/§3。
- 组E: **空白**（本地第三方系统档案意义上）— 仅今日 survey §4.5/§5.3 联网结论。依据：全库实质命中仅 2 处噪声。

## 结论
- **Phase 2 可跳过/降级的轴**：Q1+Q2（组A/D 交叉）与 Q3 roofline 接缝——今日 survey 已联网查新完毕且带验真表，本地已有判定，无需重派 arena；若要加固只需对 survey 中标 [待核验] 的二手细节（Callahan&Catanach EGIG 公理、Ghrist-Hiraoka 定理原文、LANO 180×）补一手核验。
- **Phase 2 必须联网查新的轴**：Q6 拓扑交叉（本地真空 + 有 2 条本地负结果需对照）、Q7-Q8 NN 对照/可解释性（本地近乎空白，survey §5 结论需独立第二源交叉——按红线 1 关键结论 ≥2 源）、Q4-Q5 统计/ODE 拓展（survey §4.1/4.2 判定"拥挤/计算方法为主"需 arena 复核其"排列组合"结论是否成立）。
- **本地可直接复用的资产**：①flip 闭式 P1/P3（αβσ≤0.4）= Q2 的已验证实例；②Hopfield 1982 + EBM framing（已 Crossref 验真）= Q7 对照设计的解读层；③D21-5 证伪 + m3 同调真空 = Q6 的风险证据；④11-25 两份划界句（IB 相变 vs 微扰失效）= 论文 related work 现成段落。
- **诚实边界**：本回执基于 ripgrep 全量关键词 + 手工判读；"覆盖/空白"判定针对"第三方系统性本地档案"，不含本日平行流产出的联网落盘（已单独标明）；补充 token 扫描的 8013 行命中中大量为 JSON run 产物/口语用法，已过滤，如需逐行审计可重跑（脚本逻辑：regex 全库 + 排除 node_modules/.git/log）。

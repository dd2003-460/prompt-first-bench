# general 解析框架方向 · Q7/Q8 联网查新回执（2026-12-09）

> 载体: Gemini（联网搜索，ego-browser）；19 篇 arXiv 全部 HTTP 200 验真
> 前置: general-framework-q456-arena-20261209.md

## 判定（Gemini 单源，conf 0.75；核心"统一闭环=没有"判断 conf 0.8）

| 子轴 | 被占程度 | 现状 |
|------|---------|------|
| Q7a 统计/随机结构 ↔ NN 动力学对照 | **较高** | 统计物理/平均场/RMT 与 NN 理论交叉深厚，但多偏理论推导，少"带统计结构的人造解析模型做端到端行为对照" |
| Q7b ODE/连续动力系统 ↔ NN 行为与可解释性 | **中等** | Neural ODE/DEIM/SINDy 已有，多用于动力学建模/诊断，少"人造 ODE 解析结构当通用 NN 可解释替身" |
| Q7c 拓扑空洞(TDA) ↔ NN 行为对照 | **中低**（分析工具多，解析替身少） | 持续同调/Betti/Zigzag 分析 NN 表征与训练轨迹的论文很多，但几乎没有"构造带拓扑空洞的解析优化/动力模型再与真实 NN 对照并作可解释替身" |
| **Q8 统一闭环（带拓扑/统计/ODE 解析模型→当真实 NN 可解释替身）** | **没有** | 文献中未见把三类结构整合进"人工解析模型↔同复杂度真实 NN 逐层对齐/分叉→趋同即替身"的成熟范式 |

## 命中文献验真表（19 篇全 HTTP 200）

### 理论极限对照（Q7 重合/分叉层）
| # | arXiv ID | 标题 | 占住什么 |
|---|----------|------|---------|
| 1 | 2403.14917 | Mean-field Analysis on Two-layer NN from Kernel Perspective | 两层网络平均场特征学习 vs 核/NTK 视角差异 |
| 2 | 2404.19719 | The lazy (NTK) and rich (μP) regimes: tutorial | 懒惰核极限 vs 特征学习(μP)的分叉 |
| 3 | 2412.18756 | Towards Statistical Understanding of NN: Beyond NTK | NTK 线性化近似的适用边界与失效条件 |
| 4 | 2605.17606 | The Neural Tangent Kernel for Classification | NTK 在分类非线性场景失效 |
| 5 | 2102.06740 | Appearance of RMT in Deep Learning | NN 损失景观 Hessian 谱 vs GOE 吻合与边界 |
| 6 | 2506.13139 | RMT for Deep Learning: Beyond Eigenvalues | 统一高维等价框架（线性/浅层/深层） |
| 7 | 2008.02217 | Hopfield Networks is All You Need | 连续 Hopfield 更新规则 ↔ Transformer 注意力 |
| 8 | 2406.07247 | Dynamical Mean-Field Theory of Self-Attention NN | 非平衡统计物理/动力学平均场刻画自注意力 |
| 9 | 2603.30002 | Tracking Equivalent Mechanistic Interpretations Across NN | 不同模型间"解释等价性"判定 |

### 可解释替身/代理（Q8 的工程侧）
| # | arXiv ID | 标题 | 占住什么 |
|---|----------|------|---------|
| 10 | 2608.21051 | NestyNet III: Symbolic Regression from Analytic Neural Surrogates | 解析神经代理→符号搜索蒸馏闭式表达式 |
| 11 | 2509.03547 | Feature-based + GNN + Symbolic Regression | 隐式特征解码为显式物理公式 |
| 12 | 2604.14240 | Interpretable Surrogate Modeling for Simulations: Survey | 可解释代理建模全景 + 非线性失真风险 |
| 13 | 2509.20615 | Latent Twins | 隐空间 ODE/PDE 潜算子替身 |

### 拓扑/ODE 分析 NN（Q7c/Q7b 的分析工具侧）
| # | arXiv ID | 标题 | 占住什么 |
|---|----------|------|---------|
| 14 | 2106.00012 | Persistent Homology Captures Generalization of NN | 持续同调图距离追踪训练演化与泛化 |
| 15 | 2312.05840 | TDA for NN Analysis: Comprehensive Survey | 持续同调/Mapper 在 NN 分析中的应用全景 |
| 16 | 2410.11042 | Persistent Topological Features in LLMs | Zigzag 持续同调刻画 LLM 跨层演化 |
| 17 | 2510.21852 | Interpretable Diagnostics for Neural ODEs via DEIM | DEIM 对 Neural ODE 流场做可解释诊断降阶 |
| 18 | 2607.15077 | Intro to Sparse Identification of Nonlinear Dynamics | SINDy/SINDy-RL 稀疏可解释动力学代理 |
| 19 | 2510.10308 | AI as a surrogate brain | 动力学先验+神经动力学模型构建替身 |

## Gemini 给出的两个可操作指标（记录，未验证）

> **对齐度（Alignment）**：解析模型与真实 NN 在输入-输出 / 中间表征几何拓扑（持续同调特征或局部曲率/谱）/ 动力学轨迹上何时一致。
> **分叉点（Divergence / Breakdown Threshold）**：在什么任务复杂度/数据分布/训练阶段，真实 NN 出现解析模型无法捕捉的涌现/压缩行为——分叉点之前=替身有效域，分叉点本身=NN 真实复杂性的探针。

**评估（Lead）**：这两个指标把"可解释替身"从口号变成可测量量——对齐度是连续量、分叉点是阈值，都可机械判。这是 Q8 能落地的关键。但"人造解析结构"具体长什么样（带什么拓扑/统计/ODE 结构）仍需我们设计，调研只确认了缝隙和度量工具。

## 待办

- [ ] Q4-Q6/Q7-Q8 第二源交叉（Perplexity）——Q1-Q3 已交叉，Q4-Q8 尚单源
- [ ] 本地检索回执（sub sa-0-e331111e）回来后交叉
- [ ] 总裁决：综合 Q1-Q8 判 novelty 全景 + 修订 idea53 立身点

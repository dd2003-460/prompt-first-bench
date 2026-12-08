# origin: ai
# sheaf 地基引用核验记录（2026-12-09）——本文件含两轮核验，第二轮推翻第一轮

## ⚠️ 勘误的勘误（12-09 深夜，IEICE 一手核验，推翻下方第一轮裁决）

第一轮"查无此文"的裁决**是错的**。"Ghrist-Hiraoka 定理"真实存在：

- **Robert Ghrist & Yasuaki Hiraoka, *Network Codings and Sheaf Cohomology*, NOLTA 2011**
  （IEICE 2011 International Symposium on Nonlinear Theory and Its Applications）, pp.266-269
- **DOI: 10.34385/proc.45.A4L-C3**
- **一手 URL（IEICE 摘要页，本轮直接访问核验）**：
  https://www.ieice.org/publications/proceedings/summary.php?iconf=NOLTA&session_num=A4L-C&number=A4L-C3&year=2011
- 摘要原文（IEICE 一手页）："The main theorem states that **0-th network coding sheaf cohomology is equivalent to information flows for the network coding**. This theorem is then applied to several practical problems in network codings such as maxflow bounds, global extendability, network robustness, and data merging; these applications all follow from exact sequences of sheaf cohomology."
- 旁证：Google Scholar 显示被引 18-20 次；JST 项目数据库、京都大学 Hiraoka 个人主页均收录此条目。

**错误成因**：第一轮只用 arXiv API 查（`au:Ghrist AND au:Hiraoka` → 0 篇），而该文只发表在 IEICE，不在 arXiv。**单库 0 命中 ≠ 不存在**。这违反了自己定的信息门禁（负面存在断言必须穷尽多源）——arXiv 是默认库但不是全集，会议论文集（尤其日本系 IEICE/JSIAM）大量不在 arXiv。

**教训（固化）**：负面存在断言（"X 不存在/查无此文"）的检索范围必须覆盖 ≥3 个独立库（arXiv + DBLP/Google Scholar + 出版社一手页），且会议论文必须查出版社官网，不能只查 arXiv。

Curry 1303.3255 仍是**有效的独立支撑文献**（cellular sheaf 可计算化 + van Kampen 定理），但与 Ghrist-Hiraoka 2011 是两条独立贡献，不是"正确出处"替换关系。

---

## 第一轮记录（12-09 白天，已被推翻，保留作教训档案）

调研中转述的"Ghrist-Hiraoka 定理"（0 阶 sheaf 上同调 ≅ 网络编码信息流）当时被判**查无此文**。

当时的证据（arXiv API，2026-12-09 白天查询）：
- `au:Ghrist AND au:Hiraoka` → 0 篇合著 ← **假阴性：该文不在 arXiv**
- Hiraoka 的传感网络工作是 Hiraoka & Kusano 2014（arXiv 1409.7483，覆盖判据，与 sheaf 无关）——这条仍然成立
- 当时认定的"正确出处" Curry 1303.3255（arXiv v1 2013-03-13, v2 2014-12-17, UPenn 博士论文, 导师 Ghrist）——**文献本身真实有效，但"替换 Ghrist-Hiraoka"的定位错误**

## 领域后续（12-09 白天 arXiv API 检索，此节未被推翻）

| arXiv | 年份 | 标题 | 与本方向关系 |
|---|---|---|---|
| 1312.6454 | 2013 | Curry-Ghrist, discrete Morse sheaf cohomology | 领域基础 |
| 1612.03522 | 2016 | Yegnesh-Curry, persistent sheaf cohomology + 网络编码 | H⁰/网络编码关联 |
| 1202.0275 | 2012 | Curry-Ghrist, Euler calculus | 领域基础 |
| 2204.13446 | 2022 | Russold, Persistent sheaf cohomology | 领域延续 |
| 2410.09590 | 2024 | Gillespie et al., Bayesian Sheaf Neural Networks | 学 sheaf 结构（变分），非 sheaf 截面信息量 |
| 2603.14831 | 2026 | Bosca & Ghrist, Neural Networks as Local-to-Global Computations | ReLU NN ↔ cellular sheaf，forward pass = 调和延拓（Node C 直接相关） |
| 2501.06197 | 2024 | Physics-informed Sheaf Model | 应用 |
| 2608.23571 | 2026 | Equivariant Cellular Sheaves, 分子电子结构 | 应用 |
| 2603.26858 | 2026 | Sheaf Spectral Embedding, scRNA-seq | 应用 |
| 2309.03773 | 2023 | Feature Propagation on KGs using Cellular Sheaves | 应用 |

## Gemini 4 Hydrogen（AI Studio）独立查新（12-09 深夜，D 指令"我怎么也不信"触发）

D 不信"信息论交叉仍是空白"，指定用 AI Studio 的 Gemini（4 Hydrogen）复核。Gemini 用 web search 跑了 30+ 组查询（arXiv/Scholar/ResearchGate/DBLP/Semantic Scholar），**结论与 arXiv 单源一致（空白成立）但大幅细化了边界**：

**空白成立的精确表述**：没有人把 sheaf 截面当随机变量、计算"测某些 cell 对其它 cell 截面/全局截面空间的信息量（EIG/VoI/MI）"。

**但相邻工作比我之前报告的密集得多**（此前 arXiv 单源漏掉了大部分，因为它们不在 arXiv 或关键词不同）：
- **Ghrist & Hiraoka 2011**（见上）：H⁰ ≅ 信息流——代数/线性代数，无概率 EIG
- **Baudot–Bennequin 2015 / Vigneaux 2020-21（Information Cohomology）**：把随机变量族建成环化点上的层，Shannon 熵/互信息作为 1-cocycle 出现——最接近的"层上信息论"，但底空间是可观测量格，不是胞腔复形上的截面
- **Abramsky–Brandenburger 2011 / Constantin 2015（contextuality）**：经验模型 = 测量情境 poset 上的概率分布 presheaf，用全局截面不存在性量 contextuality（含 relative entropy）——sheaf+信息论的成熟先例，但对象是量子 contextuality 不是 EIG/VoI
- **Kikuta–Takahashi 2019**：代数几何相干层导出范畴上的 categorical entropy——名字撞车，实质无关
- **Simplicial Gaussian Models（2510.12983, ICASSP 2026）/ Colored MRF（2512.03727, Asilomar 2025）**（Marinucci/Di Nino/Di Lorenzo/Barbarossa）：cochain 上的联合高斯 + Hodge 算子耦合——"最接近的概率近亲"，但限于常值 R 茎（标量 cochain），非一般 cellular sheaf
- **GP on Cellular Complexes（Alain et al. ICML 2024）/ Edge GP（Kerimov et al. 2024）**：cochain 上的高斯先验 + 基于后验方差的贪心 sensor placement——差一步就是 sheaf 截面上的 EIG，但用的是 Hodge/DEC cochain 不是 cellular sheaf
- **Gaussian Sheaf Neural Networks（2605.21435, 2026）**：顶点茎 = 高斯参数空间 (μ,Σ)，PSD 锥上的协方差 sheaf Laplacian——茎上是分布参数，不是随机截面
- **SheafAlign（Ghalkha et al. 2025/26）**：cellular sheaf + InfoNCE 最大化边投影对互信息下界——训练时的对比损失，不是测量设计的 EIG
- **Thomas & Chen 2601.10958 / Thomas-Saad-Strinati 2607.18115（2026）**：语义通信，log₂ dim H¹ 作最小经典通信率 / 概念层级上的"期望信息增益"泛函——sheaf+信息量，但对象是语义/概念结构
- **Hansen & Ghrist 2021（SIAM J. Appl. Math., discourse sheaf 意见动力学）/ Sheaf-theoretic Signal Processing（2608.01318）**：可观测性/可检测性（H⁰=0）、pinned cell 的调和延拓——"查询 cell 推断全局截面"的确定性/控制论对偶
- **Gemini 的关键洞察**：把 GMRF sensor placement 的精度矩阵换成 sheaf Laplacian L_F = δᵀδ，经典 GMRF 的 EIG（½logdet 互信息）就直接变成"高斯 cellular sheaf 截面上的 EIG"——**这一步没人显式写过，但所有积木都已存在**。

**对 #67 的含义**：
1. 空白断言从 conf 0.8 升到 ~0.85（双独立源：arXiv 单源 + Gemini 多源检索一致），但边界更清楚了——不是"没人碰 sheaf+信息"，而是"没人把 EIG/VoI 定义在一般 cellular sheaf 的随机截面上"
2. Node A 的形式化难度下降：GMRF→sheaf Laplacian 的替换路径给了现成的数学骨架（高斯-线性，EIG 有闭式）
3. 竞争窗口变紧：2025-2026 年该交叉地带明显升温（Gaussian Sheaf NN、Simplicial Gaussian Models、语义通信 sheaf 三连发），且 Ghrist 本实验室在做 NN↔sheaf（2603.14831）——如果解冻，速度是约束
4. **#67 状态不变**：⏸️D 叫停，必要性未过门。本节是资产保全与边界细化，不是解冻信号。

## 检索范围声明

- 第一轮：arXiv API（export.arxiv.org），2026-12-09 白天——**范围不足，导致假阴性**
- 第二轮：IEICE 官网一手页（直接访问）+ Google 搜索结果页（ego-browser，AI Studio 会话 spaceId 139）+ Gemini 4 Hydrogen 内置 web search（30+ 查询组，覆盖 arXiv/Scholar/ResearchGate/DBLP/Semantic Scholar）
- 未覆盖：期刊全文（SIAM/IEEE Trans 正文）、学位论文库全文、非英语文献

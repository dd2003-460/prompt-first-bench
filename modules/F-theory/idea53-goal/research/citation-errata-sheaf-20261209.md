# origin: ai
# sheaf 地基引用勘误 + 领域后续跟踪（2026-12-09，一手 arXiv API 核验）

## 勘误

调研中转述的"Ghrist-Hiraoka 定理"（0 阶 sheaf 上同调 ≅ 网络编码信息流）**查无此文**。

证据（arXiv API，2026-12-09 本轮查询）：
- `au:Ghrist AND au:Hiraoka` → **0 篇合著**。
- Hiraoka 的传感网络工作是 **Hiraoka & Kusano 2014**，覆盖判据扰动稳定性，与 sheaf 上同调无关。
  - https://arxiv.org/abs/1409.7483

正确出处：**Justin Curry 博士论文《Sheaves, Cosheaves and Applications》**
- https://arxiv.org/abs/1303.3255
- arXiv v1 提交 2013-03-13，v2 2014-12-17（arXiv API 时间戳，本轮核验）
- arXiv comment 字段原文："accepted as a doctoral thesis at the University of Pennsylvania"（导师 Ghrist）
- 内容：cellular (co)sheaves 的可计算化 + TDA/网络编码/传感网络应用；van Kampen 定理把层上同调与网络编码连接
- 勘误成因：转述把"Ghrist 学生的定理"记成了"Ghrist-Hiraoka"

## 为什么"这么早就出来了"

底层数学（层上同调、van Kampen 定理）是 1940-50 年代经典数学（Grothendieck/Weil 时代）。
Curry 的贡献不是发明定理，而是**可计算化**（cellular sheaves：有限向量空间+限制映射，挂在胞腔复形上）
+ 证明到网络编码/传感网络的桥。所以"定理老、工程接口新（2013）"——这是旧数学的工程打包，不是超前研究。
（注：此前记录写的"2016"应为 UPenn 答辩年，arXiv comment 未标年份，本轮未复核答辩年。）

## 后续有人做吗（2026-12-09 arXiv API 检索，带范围）

**领域活着，且在涨**（cellular sheaf 已成稳定 niche：TDA / GNN / 物理信息建模）：

| arXiv | 年份 | 标题 | 与本方向关系 |
|---|---|---|---|
| 1312.6454 | 2013 | Curry-Ghrist, discrete Morse sheaf cohomology | 本人后续 |
| 1612.03522 | 2016 | Yegnesh-Curry, persistent sheaf cohomology + 网络编码 | 本人后续，H⁰/网络编码关联 |
| 1202.0275 | 2012 | Curry-Ghrist, Euler calculus | 本人后续 |
| 2204.13446 | 2022 | Russold, Persistent sheaf cohomology | 领域延续 |
| 2410.09590 | 2024 | Gillespie et al., **Bayesian Sheaf Neural Networks** | **最接近 Node A 的竞品**：变分学习 sheaf 结构；学 sheaf，不算 sheaf 截面上的 EIG/VoI |
| 2603.14831 | 2026 | Bosca & **Ghrist**, Neural Networks as Local-to-Global Computations | Ghrist 本实验室 2026 新作：ReLU NN ↔ cellular sheaf 构造，forward pass = 调和延拓。**Node C（analytic↔NN）直接相关** |
| 2501.06197 | 2024 | Physics-informed Sheaf Model | 应用 |
| 2608.23571 | 2026 | Equivariant Cellular Sheaves, 分子电子结构 | 应用 |
| 2603.26858 | 2026 | Sheaf Spectral Embedding, scRNA-seq | 应用 |
| 2309.03773 | 2023 | Feature Propagation on KGs using Cellular Sheaves | 应用 |

**信息论交叉仍是空白**（本轮 arXiv API，2026-12-09）：
- `all:sheaf AND all:"optimal experiment design"` → **0 篇**
- `all:sheaf AND all:"sensor placement"` → **0 篇**
- `all:"cellular sheaf" AND all:"information"` → 15 篇，全部应用侧（GNN/嵌入/检索），无一在 sheaf 截面上定义 EIG/VoI/信息增益
- 最近邻 2410.09590 做的是"变分**学** sheaf"，不是"在 sheaf 截面上**算**信息量"——方向正交

结论：Node A 的具体缺口（sheaf 截面上的信息论量）与 12-09 Perplexity 44 源交叉核验（"appears open"）一致，
领域活跃度反而降低了"押死领域"的风险。#67 状态不变（⏸️D 叫停，必要性未过门）。

## 检索范围声明

- arXiv API（export.arxiv.org），2026-12-09 单日查询；未覆盖非 arXiv 期刊（SIAM J. Math. Data Sci. 等）与会议论文集
- Semantic Scholar API 本轮未成功调用（网络受限），引用数未核
- 负断言均带上述查询式，可复现

# idea53(#57) general 解析框架方向 · 分解（2026-12-09）

> goal: 承接 idea57-pivot，D 12-09 提出的更高 general 层方向
> D 原话（逐字）：
> "等等，但是前人的经验和结果貌似又不能放到新模型，所以这种排列组合永远可以做，但是taste很垃圾（因为不general?）
> 但是我注意到，他们的停止规则没有组合起来，他们计算的信息可以直接变成解析式子的微扰展开（以判断roofline贡献吗）
> 更进一步的，他们的解析形式我们可以拓展吗，例如带统计的，带微分方程的，可以构想一些奇怪的现实任务model（同时又是general的）
> 进一步拓展到拓扑方程（例如矩阵的并且中间有空洞的方程）
> 以及更奇怪的任务结构，然后对照同样复杂离谱的神经网络，看看他们在什么层面重合与分开
> 看看人造结构会不会和神经网络趋同，那样就变成可解释性神经网络了
> 给我上最大规模的调研和记录"

## 0. 核心洞察（D 的 general 假设）

前人（DIVA 2610.32181 / ReLoop 2602.15983 / MDA 2608.09696 / Falsification 2607.16646 / SAGE 2511.08798 / REVOIR 2609.37588）各自计算**单个**信息量（VoI / EIG / EVPI / 翻转率 / regret 降幅），但**没有把它们组合成统一的解析微扰展开**。

D 的假设：这些信息量是同一个微扰展开的不同项，组合起来得到一个 general 解析框架：
```
δF = F₀ + ε·F₁ + ε²·F₂ + …
其中 F_k 对应不同的信息量（VoI/EIG/EVPI/翻转率）
```

> ⚠️ **D 2026-12-09 指正（根基修正）**：上面是"单参数+欧氏+解析"的理想化特例。真实结构是**多变量 + 复杂流形 + 极端非凸**三层：层1 流形协变展开（多重指标 α + 协变导数 ∇，一阶=灵敏度/翻转率，二阶 ∇²F=Fisher=EIG）；层2 收敛域 ρ（非凸→ρ 小且不重叠，局部展开打不穿全局）；层3 sheaf 拼合障碍 H¹（局部一致但拼不成全局=D 说的"矩阵中间有空洞"）。核心结论：极端非凸会打穿 Taylor/协变层，只有 sheaf 拼合层鲁棒 → **sheaf 是框架地基，Taylor 只是光滑区域的影子**；且 sheaf-EIG（节点A）与解析↔NN 替身（节点C）焊接为同一数学结构的两面（NTK lazy/rich 分叉 = 流形展开收敛域边界）。完整推导 + 诚实边界见 `general-framework-manifold-deepening-20261209.md`。
这个框架能：
- (a) 判 roofline 贡献（哪个资源是瓶颈——连接 T0 GPU 分析）
- (b) 拓展到统计/ODE/拓扑域
- (c) 对照神经网络找重合层→可解释性

**与 12-09 pivot 的关系**：pivot 的"填 benchmark 格子"是经验层（taste 低，D 明确批评）；本方向是理论层（导出框架，taste 高）。本方向**取代** pivot 的 benchmark 立身点，pivot 的探针数据降为框架的验证案例。

## 1. 八个子问题（正交）

| # | 子问题 | 核心 | 依赖 |
|---|--------|------|------|
| Q1 | 统一性：有人把 VoI/EIG/EVPI/翻转率/regret 组合成单一解析式吗？ | novelty 核心 | 无 |
| Q2 | 微扰结构：存在 δF=F₀+εF₁+… 且每项=不同信息量的已知展开吗？ | 数学根基 | Q1 |
| Q3 | roofline 应用：这样的展开能识别瓶颈资源吗？ | 连接 T0 | Q2 |
| Q4 | 统计拓展：随机优化 + 微扰展开有解析框架吗？ | 拓展域1 | Q2 |
| Q5 | ODE 拓展：微分方程模型 + 微扰展开有解析框架吗？ | 拓展域2 | Q2 |
| Q6 | 拓扑拓展：拓扑结构（矩阵空洞/持久同调）+ 解析框架有吗？ | 拓展域3 | Q2 |
| Q7 | NN 对照：奇怪人造结构 vs 同等复杂 NN，在哪层重合/分开？ | 对照 | Q4-6 |
| Q8 | 可解释性：人造结构与 NN 趋同→可解释性 NN 成立吗？ | 终极 claim | Q7 |

**正交性自检**：Q1-Q2 是理论根基（统一性+微扰结构），Q3 是应用（roofline），Q4-Q6 是三个正交拓展域（统计/ODE/拓扑），Q7-Q8 是对照+可解释性。无重叠，Q2 是 Q3-Q6 的共同前置。

## 2. 调研计划（最大规模）

### Phase 1：本地穷尽检索（信息门禁）
- 5 组关键词 A-E（见下）
- 载体：sub sa-0-e331111e（在跑）
- 落盘：research/general-framework-local-20261209.md

### Phase 2：联网查新（每子轴）
- Q1+Q2：信息量统一解析微扰展开（arena + Gemini/Perplexity 交叉）
- Q3：roofline + 信息论微扰分析（arena）
- Q4-Q6：统计/ODE/拓扑优化的解析框架（arena，三轴并行）
- Q7-Q8：toy model vs NN 可解释性（arena + 网页 LLM）
- 载体：arena（主）+ ego-browser 网页 LLM（交叉）
- 落盘：research/general-framework-arena-20261209.md

### Phase 3：novelty 判定 + pivot 修订
- 综合 Phase 1+2 判 8 子问题各自的 novelty
- 修订 idea53 立身点（从 benchmark 格子→解析框架）
- 落盘：research/general-framework-verdict-20261209.md

## 3. 本地检索关键词组（Phase 1 用）

- 组A（信息量组合→解析微扰展开）：perturbation expansion / 微扰展开 / analytic expansion / information gain combination / VoI unified / expected information gain analytic / roofline information / roofline perturbation / roofline contribution
- 组B（解析形式拓展：统计/ODE/拓扑）：stochastic optimization analytic / 随机优化 解析 / ODE optimization model / 微分方程 优化 / topological optimization / 拓扑 优化 / persistent homology / 持久同调 / matrix hole / 矩阵 空洞 / topological data analysis optimization
- 组C（人造结构 vs NN 对照）：toy model neural network / Hopfield network / random matrix theory neural network / energy model neural network / interpretable neural network analytic / 可解释 神经网络 解析 / neural network interpretable surrogate / toy model interpretability
- 组D（停止规则/信息量的组合与统一）：stopping rule unified / 停止规则 组合 / decision value combination / EVPI unified framework / information value unified / VoI EIG combined
- 组E（general 任务结构/可解释性）：general task structure / compositional generalization / general framework optimization / 可解释性 框架 / interpretable framework / analytic surrogate

## 4. 风险与降级

- 若 Q1 发现"统一解析微扰展开"已被占（conf 反转）→ 核心 novelty 消失，降级为"roofline 应用"（Q3）或"NN 对照"（Q7-Q8）
- 若 Q2 数学根基不成立（信息量无法组合成单一微扰展开）→ 框架不成立，退回 benchmark 格子（pivot 原方向）
- 若 Q4-Q6 三个拓展域全被占 → "拓展"主张降级为"组合已有拓展"
- 若 Q7-Q8 对照无重合（人造结构与 NN 完全分开）→ 可解释性 claim 不成立，但"分开"本身是负结果（有价值）

## 5. 与既有资产的连接

- Additive Tree 闭式（P1 翻转率 + P3 级数，αβσ≤0.4）= Q2 的一个具体实例（翻转率是微扰展开的一项）
- T0 GPU roofline 分析 = Q3 的验证案例
- 探针 r1 数据（27b/35B-A3B 翻译 T0）= 框架的经验验证
- 2606.15577 综述 = Q1 的检索起点（它分了 Direct/Tool-Augmented/Tool-Creating 三范式，但没做信息量统一）

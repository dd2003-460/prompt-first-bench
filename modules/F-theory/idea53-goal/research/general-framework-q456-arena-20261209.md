# general 解析框架方向 · Q4/Q5/Q6 联网查新回执（2026-12-09）

> 载体: Gemini（联网搜索，ego-browser）；8 篇 arXiv 全部 HTTP 200 验真
> 前置: general-framework-q123-arena-20261209.md

## 三域判定（Gemini 单源，conf 0.7；待第二源交叉）

| 域 | 判定 | conf | 依据 |
|----|------|------|------|
| Q4 随机/统计优化 | **部分被占**（统一多阶 ε-展开未被占） | 0.7 | 协方差恒等式/信息几何/Fisher 信息已有扎实工作；但 VoI/EVPI/regret/翻转率打包成 δF=ΣεᵏFₖ 未见 |
| Q5 ODE/动力学 | **部分被占**（信息量×微扰×瓶颈定位未被占） | 0.7 | 伴随灵敏度/奇异微扰/平均场成熟；但信息量指标×多阶微扰×"哪个变量是瓶颈"仍偏零散 |
| Q6 拓扑结构 | **空白**（解析/信息论统一微扰方向） | 0.8 | 现有工作集中在持久同调损失的梯度优化/数值启发式 + 持久熵；无解析微扰框架，无 VoI/regret 结合先例 |

## 命中文献验真表（8 篇全 HTTP 200）

| # | arXiv ID | 标题 | 占住什么 | 与我们框架的关系 |
|---|----------|------|---------|-----------------|
| 1 | 2611.05227 | Regret Equals Integrated Covariance（Q1 已录） | 路径参数化 cₛ=E[c]+s(c−E[c])，Regret=−∫₀¹s⁻¹Cov(cₛ,π⋆(cₛ))ds | **框架的对照基座**：积分恒等式→我们做逐阶 ε-展开 |
| 2 | 2609.31107 | Bayesian Optimization with Fisher Information Geometry | 参数空间局部 KL 展开 + 拉回 Fisher 信息矩阵→信赖域/采集函数梯度界 | 信息量×局部展开的结合范例（未含 EVPI/翻转率/regret） |
| 3 | 2603.02417 | Mini-Batch Covariance, Diffusion Limits, Oracle Complexity in SGD | SGD 小批量噪声协方差×Fisher/Godambe 信息矩阵，扩散近似+Lyapunov 方程 | 统计极限层面，非多阶 VoI 展开 |
| 4 | 2107.08479 | Singular perturbation for mean field games of acceleration | MFG 加速度成本→0 的极限系统 + Euler-Lagrange 流收敛 | 动力学微扰范例（非信息瓶颈排序） |
| 5 | 2402.15141 | Adjoint method for neural ODE | Neural ODE 损失梯度的积分形式 + 离散伴随一致性 | 伴随方法范例（灵敏度精确性） |
| 6 | 2611.26095 | Approximate Adjoint Models for Hybrid Models | 长时域反向传播伴随灵敏度近似 + 计算/内存瓶颈 | 计算工程瓶颈，非信息论展开 |
| 7 | 2603.24613 | Persistence-based topological optimization: a survey | 持久同调特征作正则项/损失的梯度优化理论与算法综述 | Q6 域全景（数值方向，非解析） |
| 8 | 1605.02885 | Persistent Entropy | 香农熵形式的持久熵区分拓扑特征/噪声 | **拓扑×信息熵的唯一先例**（未进优化目标微扰） |

## Gemini 给出的框架设计建议（记录，未验证）

> "在 (1) 随机优化上可与 2611.05227 的路径积分协方差做对照，把'积分恒等式'转化为'小噪声/弱信息下的逐阶展开（**一阶对应翻转率/灵敏度，二阶对应曲率/协方差/EIG**）'；在 (2) 动力学上可借用伴随/微扰算子把'状态/控制变量的扰动敏感度'转译为'信息获取对轨迹目标的边际贡献'。"

**评估（Lead）**：这个阶映射方向合理但未经数学验证——一阶=灵敏度/翻转率、二阶=协方差/EIG 符合标准微扰展开的阶结构（一阶=线性响应，二阶=曲率/涨落），但需要自己推导确认。这是框架的核心数学工作，调研只确认了缝隙，不替我们推导。

## 待办

- [ ] Q4-Q6 第二源交叉（Perplexity，同 query 英文版）
- [ ] Q7-Q8（NN 对照/可解释性）查新
- [ ] 本地检索回执（sub sa-0-e331111e）回来后交叉
- [ ] 核心数学：自己推导 ε-展开的阶映射（一阶/二阶对应哪些信息量）——这是 novelty 的实质，不是调研能替代的

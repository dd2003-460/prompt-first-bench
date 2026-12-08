# general 解析框架方向 · Q1/Q2/Q3 联网查新回执（2026-12-09）

> goal: idea57 general 解析框架（承接 D 12-09 指令"最大规模调研和记录"）
> 载体: Gemini（中文 query）+ Perplexity（英文 query）双源交叉，ego-browser 已登录会话
> 前置: 分解文档 general-framework-decomp-20261209.md（8 子问题）

## 检索范围

- 源1: Gemini（gemini.google.com，联网搜索）— query 覆盖 Q1 统一性 + Q2 微扰结构 + Q3 roofline 应用
- 源2: Perplexity（perplexity.ai）— 同 query 英文轻改写
- 验真: 全部 arXiv ID 逐个 HTTP 200 + 标题匹配（12 篇）
- 检索时间: 2026-12-09

## 双源一致性判定

**核心结论（2 独立源一致 → conf 0.85）**：

| 子问题 | 判定 | conf | 依据 |
|--------|------|------|------|
| Q1 统一性（VoI/EIG/EVPI/flip/regret 单一解析式） | **未被占据** | 0.85 | 两源独立说"none/exact axis not taken"；Perplexity 明确"no result treats these as F0,F1,F2,... in a single ε-series" |
| Q2 微扰结构（δF=ΣεᵏFₖ 且每项=不同信息量） | **未被占据** | 0.85 | 同上；最接近的是 1212.2228（IPA 求 EIG 梯度=灵敏度分析，非"项=信息量"的层级展开） |
| Q3 roofline 信息论微扰展开判瓶颈 | **未被占据** | 0.9 | Gemini 明确"没有"；4 篇 roofline+扰动文献全验真，均为硬件/访存扰动非信息论展开 |

## 命中文献验真表（12 篇全部 HTTP 200）

### 相邻工作（已被占的部分——框架必须区分）

| # | arXiv ID | 标题 | 占住什么 | 与我们的区别 |
|---|----------|------|---------|-------------|
| 1 | 2611.05227 | Regret Equals Integrated Covariance: Exact Identities for VoI in Stochastic Optimization | **regret=EVPI 的精确协方差恒等式**（最接近的"统一"） | 只统一 regret/EVPI，不含 EIG/flip rate；是恒等式非微扰展开 |
| 2 | 2605.14019 | Regret Equals Covariance: A Closed-Form Characterization for Stochastic Optimization | 同上（协方差分解） | 同上 |
| 3 | 2408.06542 | VoI and Reward Specification in Active Inference and POMDPs | VoI/EVPI/epistemic value/regret bound 在序贯决策里的联系 | POMDP 域，非 roofline；无 ε-展开 |
| 4 | 2602.02843 | Act or Clarify? Sensitivity to Uncertainty and Cost in Communication | expected regret ≡ EVPI 的统一叙述 | 通信域 |
| 5 | 2607.06570 | VoI under Imprecise Probabilities | VoI 跨决策规则泛化（含 minimax regret） | 非渐近展开 |
| 6 | 1212.2228 | Gradient-based stochastic optimization in Bayesian experimental design | **IPA（无穷小扰动分析）求 EIG 梯度**——最接近"扰动+EIG" | 产出灵敏度/梯度，非"项=不同信息量"的层级 |
| 7 | 1506.00053 | Efficient Bayesian experimentation using EIG lower bound | EIG=期望后验 KL 的标准形式化 | 单指标设计准则 |
| 8 | 1710.03500 | Fast Bayesian experimental design: Laplace IS | EIG 高效计算 | 计算方法 |

### roofline+扰动（Q3 的"近邻但非本轴"证据）

| # | arXiv ID | 标题 | 为什么不是本轴 |
|---|----------|------|--------------|
| 9 | 2307.03276 | Analyzing Performance Portability of Tensor Decomposition | roofline 识别带宽瓶颈后的缓存/访存扰动实验（PPA），系统级非信息论 |
| 10 | 2610.19656 | Accelerating VLA Inference with Perturbation Informed Execution | 动作 chunk 加高斯扰动做局部敏感度 + roofline 算术强度，扰动对象是推理动作 |
| 11 | 2402.16363 | LLM Inference Unveiled: Survey and Roofline Model Insights | 经典 roofline 公式判 compute/memory-bound，无信息论 |
| 12 | 2608.15785 | RoofGS: Roofline-Guided End-to-End Acceleration of 3DGS | 同上 |

## 关键发现（对框架设计的约束）

1. **regret=EVPI 已被精确统一**（2611.05227/2605.14019）：我们的框架不能声称"统一 regret 和 EVPI"——这已被占。可声称的是**把 EIG/flip rate 也纳入同一 ε-展开**，且展开项有 roofline 物理意义。
2. **IPA 已有**（1212.2228）：不能用"用扰动分析求 EIG"当卖点——这是 2012 年就有的标准工具。可声称的是**展开的层级结构（F₀/F₁/F₂ 各对应哪个信息量）+ roofline 瓶颈判读**。
3. **roofline 侧完全空白**：没有任何工作用信息量展开判 compute-bound vs memory-bound——Q3 是最干净的缝隙（conf 0.9）。
4. **flip rate 是唯一没出现在任何相邻工作里的指标**：2611.05227/2605.14019 统一了 regret/EVPI，2408.06542 联系了 VoI/EVPI/regret，但**决策翻转率**（DIVA 2610.32181 的核心）从未被纳入这些恒等式——这是我们的差异化入口。

## 待办

- [ ] Q4-Q6（统计/ODE/拓扑拓展）联网查新——下一轮
- [ ] Q7-Q8（NN 对照/可解释性）联网查新——下一轮
- [ ] 本地检索回执（sub sa-0-e331111e）回来后交叉
- [ ] 读 2611.05227 正文：确认其协方差恒等式的适用条件（我们的展开是否在其框架内可推导）

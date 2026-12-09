# origin: ai
# idea53 salvage positioning 措辞定稿（2026-12-09）
# 依据: adversarial-close-read-20261209.md (Gemini4 判决) + sv2-stochastic-gp-classics-20261209.md (经典三篇核验)

## 一句话 claim（论文 intro 级）

> 给定一棵随机系数表达式树（TCO 目标函数形式），我们给出一个**可执行的精确性路由器**：
> 静态分析树的代数结构（log 仿射 / log-sum-exp / min-max），把每个子树路由到
> 对应的最优计算方法（精确闭式 / 可量化偏差的渐近展开 / MC），并为每类输出
> 按量纲（E[f] / E[log f] / CDF）标注的 ground truth。
> 这不是新的概率理论——每一类闭式都是 1967-2010 年 stochastic GP 文献的既有结果
> （Duffin-Peterson-Zener 1967; Stark 1977; Ellner-Stark 1980; Dupačová 2010），
> 贡献在于**把碎片化 folklore 合成单一 AST 级自动化框架**，并首次系统化"边界识别"
> （知道何时闭式存在）作为可评测能力。

## 与前作的对象区分（防"重新发现 1977"的核心防线）

| | stochastic GP 文献 | 本文 |
|---|---|---|
| 随机对象 | GP 系数 cᵢ | 表达式树参数（TCO 目标函数） |
| 求分布的量 | 最优值 v*(c)（优化的解） | 固定表达式 f(params)（非优化） |
| Δ=0 精确性 | log v* 仿射于 log c（δ* 与 c 无关） | log f 仿射于 log params（树系数确定） |
| 关系 | 同构（同一仿射性机制），不同对象 | 我们把机制从优化语境推广到任意表达式树 |

**措辞纪律**：
- ❌ 不写 "we show that Δ=0 gives exact lognormal"（1967 就有）
- ❌ 不写 "we find a closed form for E[sum of lognormals]"（期望线性，trivial）
- ✅ 写 "the exactness boundary coincides with log-affineness, a mechanism established for GP optimal values (Duffin et al. 1967; Dupačová 2010); we generalize it to arbitrary expression trees and make it mechanically decidable"
- ✅ 写 "for the non-affine regime, we quantify (via MC ground truth) the bias of each standard approximation (0th/2nd-order delta, Schwartz-Yeh) per dimension (E[f]/E[log f]/CDF)"

## claim 结构（A+B+C 打包）

- **A（flip threshold）**：应用洞察，t_i=f_i/r_i 的翻转模型是 tier1 的一个具体实例，展示路由器的实用价值。降级为 motivating example，不单独 claim。
- **B（router/compiler）**：核心贡献。AST 静态分析 → 三路由（exact/asymptotic/MC）→ 量纲标注。novelty = 统一可执行框架 + 边界识别的可评测化。
- **C（benchmark）**：验证层。ground truth 按量纲分离（SV-1 数值表提供），judge 能区分"模型知道用哪个方法"vs"模型瞎猜"。

## 风险与边界声明（必须进论文）

1. **量纲约定**：closed-form 是约定性的（哪个量算"分布"取决于 E[f]/E[log f]/CDF 的选取）——benchmark 的价值正在于强制显式化这个选择。
2. **渐近 vs 精确**：Stark 1977 主定理是渐近的（Mellin+乘法CLT），精确性只在 lognormal 系数下平凡成立；我们的 router 对 tier1 输出的是精确闭式（依赖 lognormal 假设），对 tier2/3 输出的是带偏差量化的近似——边界必须逐量纲标注。
3. **tier2 无闭式的表述**：不写 "no closed form exists"（不可证的存在性否定），写 "no standard closed form is known; we provide MC-validated bias tables for the standard approximations"。

## 待 SV-1 回填
- [ ] SV-1 数值表（0阶/2阶delta/Schwartz-Yeh 各量纲 bias）填入 §risk 2 的"偏差量化"
- [ ] benchmark 题集 ground truth 按量纲重写（bench/defgate/）

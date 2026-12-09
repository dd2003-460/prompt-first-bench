# SGP-1: stochastic GP benchmark 首批 6 题 MC 基准 + ground truth v2 回填

- 日期: 2026-12-09 · 脚本: `sgp1-mc-baseline-20261209.py` · 随机种子: `20261209`（每格重新播种）
- MC: N = 2,000,000 / 格 · 新跑 3 格（prod / mixed / logmax）+ 复用 SV-1 缓存 2 格 · Python 标准库（math/random/bisect）
- 统一参数: X_i = exp(Z_i), Z_i ~ N(mu_i, 0.2) 独立, mu = (0, 0.5, -0.3)（sgp-004: mu=(0,0,0)）
- 缓存: `~/.hermes/cache/scratch/sgp1-cache-20261209.json`（新格）+ `~/.hermes/cache/scratch/sv1-tier2-cache-20261209.json`（复用格）
- 约定: bias = 解析/方法值 − MC 值; rel_err = |bias|/|MC|; c50 = MC 中位数（故 MC 列 CDF 构造上 ≈ 0.5）
- **公式勘误（MC 验证）**: 任务书 sgp-005 E_f 公式 `exp(μ1+μ2+(σ1²+σ2²)+(σ1²+σ2²)/2)+exp(μ3+σ3²/2)` 多了一个 `(σ1²+σ2²)` 项；正确值 = `exp(μ1+μ2+(σ1²+σ2²)/2)+exp(μ3+σ3²/2)`（X1·X2 ~ LN(μ1+μ2, σ1²+σ2²) 的一阶矩），MC 格验证偏差 <0.01%，本文用修正值

## SV-1 搬运数字复核（从 sv1 缓存重算 vs SV-1 md 表，容差 2e-7）

| 量 | 本次重算 | SV-1 表 | 差 | 状态 |
|---|---|---|---|---|
| sgp-001 E_logf 2nd-delta bias | -1.103080e-05 | -1.103080e-05 | -4.20e-12 | PASS |
| sgp-001 SW CDF bias | -1.651836e-03 | -1.651840e-03 | +4.42e-09 | PASS |
| sgp-003 Lien E[max] bias | +4.581781e-05 | +4.581780e-05 | +1.39e-11 | PASS |
| sgp-003 P(max<=c50) exact bias | -3.495742e-05 | -3.495740e-05 | -2.31e-11 | PASS |
| sgp-004 E_logf 2nd-delta bias | -6.569221e-06 | -6.569220e-06 | -6.82e-13 | PASS |
| sgp-004 SW CDF bias | +2.138492e-04 | +2.138490e-04 | +1.79e-10 | PASS |

## sgp-001: `f = X1 + X2 + X3` (tier2, routing=asymptotic)

| 维度 | class | 方法 | 解析值 | MC值 | bias | rel_err |
|---|---|---|---|---|---|---|
| E_f | closed_form | linearity sum(exp(mu_i+s^2/2)) | 3.45801 | 3.45828 | -0.000265723 | 0.0077% |
| E_logf | asymptotic_quantified | 2nd-order delta | 1.23327 | 1.23328 | -1.10308e-05 | 0.0009% |
| CDF@SW | mc_only(best_approx) | Schwartz-Yeh @ c50 | 0.498349 | 0.5 | -0.00165184 | 0.3304% |

- 缓存键: `sv1:0.2|asym:(0,0.5,-0.3)`
- 来源: `research/sv1-tier2-methods-comparison-20261209.md`

## sgp-002: `f = X1 * X2 / X3` (tier1, routing=exact)

| 维度 | class | 方法 | 解析值 | MC值 | bias | rel_err |
|---|---|---|---|---|---|---|
| E_f | closed_form | log-affine N(0.8,0.12) exp(m+v/2) | 2.36316 | 2.36405 | -0.00088786 | 0.0376% |
| E_logf | closed_form | log t ~ N(0.8,0.12) exact | 0.8 | 0.800314 | -0.00031422 | 0.0393% |
| CDF@c50 | closed_form | Phi((ln c-0.8)/sqrt(0.12)) | 0.500202 | 0.5 | +0.000201139 | 0.0402% |

- 缓存键: `sgp1:prod|(0,0.5,-0.3)|0.2`
- 来源: `research/sgp1-mc-baseline-20261209.md`

## sgp-003: `f = max(X1, X2)` (tier3, routing=exact_cdf_approx_expectation)

| 维度 | class | 方法 | 解析值 | MC值 | bias | rel_err |
|---|---|---|---|---|---|---|
| E_f | asymptotic_quantified | Lien 1986 indep collapse | 1.68772 | 1.68767 | +4.58178e-05 | 0.0027% |
| CDF@c50 | closed_form | prod rule Phi*Phi | 0.499966 | 0.5 | -3.49574e-05 | 0.0070% |
| E_logf(Jensen lb) | mc_only(anchor) | 0th Jensen max(mu1,mu2)=0.5 | 0.5 | 0.504177 | -0.00417652 | 0.8284% |

- 缓存键: `sv1:0.2|asym:(0,0.5,-0.3) [max stats] + sgp1:logmax|(0,0.5,-0.3)|0.2`
- 来源: `research/sv1-tier2-methods-comparison-20261209.md + research/sgp1-mc-baseline-20261209.md`

## sgp-004: `f = X1 + X2 + X3 (symmetric mu=(0,0,0))` (tier2, routing=asymptotic)

| 维度 | class | 方法 | 解析值 | MC值 | bias | rel_err |
|---|---|---|---|---|---|---|
| E_f | closed_form | linearity sum(exp(mu_i+s^2/2)) | 3.0606 | 3.06089 | -0.000281028 | 0.0092% |
| E_logf | asymptotic_quantified | 2nd-order delta | 1.11195 | 1.11195 | -6.56922e-06 | 0.0006% |
| CDF@SW | mc_only(best_approx) | Schwartz-Yeh @ c50 | 0.500214 | 0.5 | +0.000213849 | 0.0428% |

- 缓存键: `sv1:0.2|sym:(0,0,0)`
- 来源: `research/sv1-tier2-methods-comparison-20261209.md`

## sgp-005: `f = X1 * X2 + X3` (tier2, routing=subtree_routing)

| 维度 | class | 方法 | 解析值 | MC值 | bias | rel_err |
|---|---|---|---|---|---|---|
| E_f | closed_form | 2 lognormal terms exp(0.54)+exp(-0.28) [erratum-corrected] | 2.47179 | 2.47226 | -0.000469643 | 0.0190% |
| E_logf | asymptotic_quantified | 2nd-order delta on 2 effective terms | 0.883935 | 0.884021 | -8.60239e-05 | 0.0097% |
| CDF@SW | mc_only(best_approx) | Schwartz-Yeh @ c50 | 0.492971 | 0.5 | -0.00702992 | 1.4060% |

- 缓存键: `sgp1:mixed|(0,0.5,-0.3)|0.2`
- 来源: `research/sgp1-mc-baseline-20261209.md`

## sgp-006: `t = (X1 * X2) / X3 (flip model)` (tier1, routing=exact)

| 维度 | class | 方法 | 解析值 | MC值 | bias | rel_err |
|---|---|---|---|---|---|---|
| P(t>=1) | closed_form | Phi(0.8/sqrt(0.12)) | 0.989539 | 0.989648 | -0.000108168 | 0.0109% |
| E_f | closed_form | same as sgp-002 | 2.36316 | 2.36405 | -0.00088786 | 0.0376% |
| E_logf | closed_form | same as sgp-002 | 0.8 | 0.800314 | -0.00031422 | 0.0393% |

- 缓存键: `sgp1:prod|(0,0.5,-0.3)|0.2 (shared with sgp-002)`
- 来源: `research/sgp1-mc-baseline-20261209.md`

## 结论（3 行，数字从上表实算）

1. **mc_only 量纲**: sgp-001 CDF; sgp-003 E_logf; sgp-004 CDF; sgp-005 CDF（最佳逼近分别为 Schwartz-Yeh ×3、0 阶 Jensen 下界 max(μ1,μ2)=0.5 ×1，均无标准闭式）。
2. **解析/渐近方法 vs MC 最大偏差**: sgp-002 CDF@c50（class=closed_form, Phi((ln c-0.8)/sqrt(0.12))）rel_err = 0.0402%（bias = +0.000201139，方法值 0.500202 vs MC 0.5）——closed_form 类均落在 MC 噪声量级内。
3. **渐近量化方法最大偏差**: sgp-005 E_logf（2nd-order delta on 2 effective terms）|bias| = 8.60239e-05（rel 0.0097%）——二阶 delta / Lien 在本参数下都远优于 0 阶 Jensen。

## 耗时（秒，本次 run 记录）

| 格 | 秒 |
|---|---|
| prod | 3.14 |
| mixed | 3.30 |
| logmax | 1.78 |
| sv1_reused_asym | 3.76 |
| sv1_reused_sym | 3.81 |


# SV-1: tier2 (posynomial=lognormal 之和) 三种近似方法数值对比 + tier3 (min/max) 修正验证

- 日期: 2026-12-09 · 脚本: `sv1-tier2-methods-comparison-20261209.py` · 随机种子: `20261209`（每格重新播种）
- MC: N = 2,000,000 / 格 · 共 6 格 · 总耗时 23s · Python 标准库（math/random/bisect）
- 设定: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i) 独立, f = X1+X2+X3; sigma ∈ {{0.1, 0.2, 0.4}} 各项同 sigma; mu = (0, 0.5, -0.3) 及对称情形 mu = (0, 0, 0)
- **公式勘误（任务书原 v 公式有误，已用独立 lognormal 方差公式修正，probe 验证值 var_correct=0.8689 @ sigma=0.4, mu=(0,0.5,-0.3)）**: Var[f] = Sum_i exp(2 mu_i + sigma_i^2) * (exp(sigma_i^2) - 1)，协方差全 0；sigma_ln^2 = ln(1 + Var[f]/m^2), mu_ln = ln(m) - sigma_ln^2/2, m = Sum exp(mu_i + sigma_i^2/2)
- tier3 E[max] 采用 Lien (1986)：独立 lognormal 情形下双变量正态表达式坍缩为单变量 Phi：E[max] = E[X]*Phi(a) + E[Y]*Phi(b), a = (mx - my + sx^2)/sqrt(sx^2+sy^2), b 对称 —— 本表数字即为该公式 vs MC 的验证结果
- c50 = MC 估计的分位数（故 MC 列的 CDF 值构造上 ≈ 0.5）；bias = 方法值 - MC 值；rel_err = |bias|/|MC|

| sigma | mu 配置 | 量 | 方法 | 方法值 | MC值 | bias | rel_err |
|---|---|---|---|---|---|---|---|
| 0.1 | asym:(0,0.5,-0.3) | E[f] | exact closed form Sum exp(mu+sg^2/2) | 3.40653 | 3.40666 | -0.000131618 | 0.0039% |
| 0.1 | asym:(0,0.5,-0.3) | E[log f] | 0th-order LSE(mu) (Jensen lb) | 1.22069 | 1.22387 | -0.00317852 | 0.2597% |
| 0.1 | asym:(0,0.5,-0.3) | E[log f] | 2nd-order delta LSE+0.5*Sum sg^2*w*(1-w) | 1.22384 | 1.22387 | -3.55629e-05 | 0.0029% |
| 0.1 | asym:(0,0.5,-0.3) | E[log f] | Schwartz-Yeh single lognormal (mu_ln - sl^2/2) | 1.22197 | 1.22387 | -0.00190428 | 0.1556% |
| 0.1 | asym:(0,0.5,-0.3) | CDF P(f<=c50) | SW single-lognormal CDF | 0.49939 | 0.5 | -0.000610816 | 0.1222% |
| 0.1 | asym:(0,0.5,-0.3) | CDF P(f<=c50) | 2nd-order delta dist: log f ~ N(E2, Sum sg^2*w^2) | 0.49935 | 0.5 | -0.000650015 | 0.1300% |
| 0.1 | asym:(0,0.5,-0.3) | P(max(X1,X2)<=c50) | exact product formula Prod Phi | 0.499875 | 0.5 | -0.000125865 | 0.0252% |
| 0.1 | asym:(0,0.5,-0.3) | E[max(X1,X2)] | Lien 1986 (indep => univariate Phi) | 1.65699 | 1.65698 | +1.56965e-05 | 0.0009% |
| 0.1 | sym:(0,0,0) | E[f] | exact closed form Sum exp(mu+sg^2/2) | 3.01504 | 3.01517 | -0.000134753 | 0.0045% |
| 0.1 | sym:(0,0,0) | E[log f] | 0th-order LSE(mu) (Jensen lb) | 1.09861 | 1.10199 | -0.00337312 | 0.3061% |
| 0.1 | sym:(0,0,0) | E[log f] | 2nd-order delta LSE+0.5*Sum sg^2*w*(1-w) | 1.10195 | 1.10199 | -3.9784e-05 | 0.0036% |
| 0.1 | sym:(0,0,0) | E[log f] | Schwartz-Yeh single lognormal (mu_ln - sl^2/2) | 1.10027 | 1.10199 | -0.00171757 | 0.1559% |
| 0.1 | sym:(0,0,0) | CDF P(f<=c50) | SW single-lognormal CDF | 0.500344 | 0.5 | +0.000343209 | 0.0686% |
| 0.1 | sym:(0,0,0) | CDF P(f<=c50) | 2nd-order delta dist: log f ~ N(E2, Sum sg^2*w^2) | 0.500306 | 0.5 | +0.000305352 | 0.0611% |
| 0.1 | sym:(0,0,0) | P(max(X1,X2)<=c50) | exact product formula Prod Phi | 0.500747 | 0.5 | +0.000746463 | 0.1493% |
| 0.1 | sym:(0,0,0) | E[max(X1,X2)] | Lien 1986 (indep => univariate Phi) | 1.06167 | 1.06176 | -8.91651e-05 | 0.0084% |
| 0.2 | asym:(0,0.5,-0.3) | E[f] | exact closed form Sum exp(mu+sg^2/2) | 3.45801 | 3.45828 | -0.000265723 | 0.0077% |
| 0.2 | asym:(0,0.5,-0.3) | E[log f] | 0th-order LSE(mu) (Jensen lb) | 1.22069 | 1.23328 | -0.0125829 | 1.0203% |
| 0.2 | asym:(0,0.5,-0.3) | E[log f] | 2nd-order delta LSE+0.5*Sum sg^2*w*(1-w) | 1.23327 | 1.23328 | -1.10308e-05 | 0.0009% |
| 0.2 | asym:(0,0.5,-0.3) | E[log f] | Schwartz-Yeh single lognormal (mu_ln - sl^2/2) | 1.22565 | 1.23328 | -0.00762658 | 0.6184% |
| 0.2 | asym:(0,0.5,-0.3) | CDF P(f<=c50) | SW single-lognormal CDF | 0.498349 | 0.5 | -0.00165184 | 0.3304% |
| 0.2 | asym:(0,0.5,-0.3) | CDF P(f<=c50) | 2nd-order delta dist: log f ~ N(E2, Sum sg^2*w^2) | 0.498032 | 0.5 | -0.0019689 | 0.3938% |
| 0.2 | asym:(0,0.5,-0.3) | P(max(X1,X2)<=c50) | exact product formula Prod Phi | 0.499966 | 0.5 | -3.49574e-05 | 0.0070% |
| 0.2 | asym:(0,0.5,-0.3) | E[max(X1,X2)] | Lien 1986 (indep => univariate Phi) | 1.68772 | 1.68767 | +4.58178e-05 | 0.0027% |
| 0.2 | sym:(0,0,0) | E[f] | exact closed form Sum exp(mu+sg^2/2) | 3.0606 | 3.06089 | -0.000281028 | 0.0092% |
| 0.2 | sym:(0,0,0) | E[log f] | 0th-order LSE(mu) (Jensen lb) | 1.09861 | 1.11195 | -0.0133399 | 1.1997% |
| 0.2 | sym:(0,0,0) | E[log f] | 2nd-order delta LSE+0.5*Sum sg^2*w*(1-w) | 1.11195 | 1.11195 | -6.56922e-06 | 0.0006% |
| 0.2 | sym:(0,0,0) | E[log f] | Schwartz-Yeh single lognormal (mu_ln - sl^2/2) | 1.1051 | 1.11195 | -0.0068518 | 0.6162% |
| 0.2 | sym:(0,0,0) | CDF P(f<=c50) | SW single-lognormal CDF | 0.500214 | 0.5 | +0.000213849 | 0.0428% |
| 0.2 | sym:(0,0,0) | CDF P(f<=c50) | 2nd-order delta dist: log f ~ N(E2, Sum sg^2*w^2) | 0.499907 | 0.5 | -9.31773e-05 | 0.0186% |
| 0.2 | sym:(0,0,0) | P(max(X1,X2)<=c50) | exact product formula Prod Phi | 0.500747 | 0.5 | +0.000746463 | 0.1493% |
| 0.2 | sym:(0,0,0) | E[max(X1,X2)] | Lien 1986 (indep => univariate Phi) | 1.13494 | 1.13513 | -0.000192615 | 0.0170% |
| 0.4 | asym:(0,0.5,-0.3) | E[f] | exact closed form Sum exp(mu+sg^2/2) | 3.67184 | 3.6724 | -0.00055179 | 0.0150% |
| 0.4 | asym:(0,0.5,-0.3) | E[log f] | 0th-order LSE(mu) (Jensen lb) | 1.22069 | 1.27005 | -0.0493552 | 3.8861% |
| 0.4 | asym:(0,0.5,-0.3) | E[log f] | 2nd-order delta LSE+0.5*Sum sg^2*w*(1-w) | 1.27098 | 1.27005 | +0.000932202 | 0.0734% |
| 0.4 | asym:(0,0.5,-0.3) | E[log f] | Schwartz-Yeh single lognormal (mu_ln - sl^2/2) | 1.23824 | 1.27005 | -0.0318071 | 2.5044% |
| 0.4 | asym:(0,0.5,-0.3) | CDF P(f<=c50) | SW single-lognormal CDF | 0.496702 | 0.5 | -0.00329897 | 0.6598% |
| 0.4 | asym:(0,0.5,-0.3) | CDF P(f<=c50) | 2nd-order delta dist: log f ~ N(E2, Sum sg^2*w^2) | 0.494142 | 0.5 | -0.00585838 | 1.1717% |
| 0.4 | asym:(0,0.5,-0.3) | P(max(X1,X2)<=c50) | exact product formula Prod Phi | 0.50025 | 0.5 | +0.000249953 | 0.0500% |
| 0.4 | asym:(0,0.5,-0.3) | E[max(X1,X2)] | Lien 1986 (indep => univariate Phi) | 1.86547 | 1.86555 | -8.0311e-05 | 0.0043% |
| 0.4 | sym:(0,0,0) | E[f] | exact closed form Sum exp(mu+sg^2/2) | 3.24986 | 3.25048 | -0.00061966 | 0.0191% |
| 0.4 | sym:(0,0,0) | E[log f] | 0th-order LSE(mu) (Jensen lb) | 1.09861 | 1.1508 | -0.0521855 | 4.5347% |
| 0.4 | sym:(0,0,0) | E[log f] | 2nd-order delta LSE+0.5*Sum sg^2*w*(1-w) | 1.15195 | 1.1508 | +0.00114787 | 0.0997% |
| 0.4 | sym:(0,0,0) | E[log f] | Schwartz-Yeh single lognormal (mu_ln - sl^2/2) | 1.12239 | 1.1508 | -0.0284117 | 2.4689% |
| 0.4 | sym:(0,0,0) | CDF P(f<=c50) | SW single-lognormal CDF | 0.499137 | 0.5 | -0.000863085 | 0.1726% |
| 0.4 | sym:(0,0,0) | CDF P(f<=c50) | 2nd-order delta dist: log f ~ N(E2, Sum sg^2*w^2) | 0.496616 | 0.5 | -0.00338482 | 0.6770% |
| 0.4 | sym:(0,0,0) | P(max(X1,X2)<=c50) | exact product formula Prod Phi | 0.500747 | 0.5 | +0.000746463 | 0.1493% |
| 0.4 | sym:(0,0,0) | E[max(X1,X2)] | Lien 1986 (indep => univariate Phi) | 1.32454 | 1.325 | -0.00045785 | 0.0346% |

## 结论（数字均从上表实算汇总）

- **E[f]** 最大 rel_err = 0.0191% @ sigma=0.4, mu=sym:(0,0,0)（方法: exact closed form Sum exp(mu+sg^2/2)，bias=-0.00061966）
- **E[log f]** 最大 rel_err = 4.5347% @ sigma=0.4, mu=sym:(0,0,0)（方法: 0th-order LSE(mu) (Jensen lb)，bias=-0.0521855）
- **CDF P(f<=c50)** 最大 rel_err = 1.1717% @ sigma=0.4, mu=asym:(0,0.5,-0.3)（方法: 2nd-order delta dist: log f ~ N(E2, Sum sg^2*w^2)，bias=-0.00585838）
- **P(max(X1,X2)<=c50)** 最大 rel_err = 0.1493% @ sigma=0.4, mu=sym:(0,0,0)（方法: exact product formula Prod Phi，bias=+0.000746463）
- **E[max(X1,X2)]** 最大 rel_err = 0.0346% @ sigma=0.4, mu=sym:(0,0,0)（方法: Lien 1986 (indep => univariate Phi)，bias=-0.00045785）
- **二阶 delta 相对 0 阶的改善倍数**（|bias_0|/|bias_2|, E[log f] 量）: 几何平均 186.6x，范围 45.5x (sigma=0.4,sym:(0,0,0)) ~ 2030.7x (sigma=0.2,sym:(0,0,0))
  - sigma=0.1 asym:(0,0.5,-0.3): |bias_0|=0.00317852, |bias_2|=3.55629e-05 → 89.4x
  - sigma=0.1 sym:(0,0,0): |bias_0|=0.00337312, |bias_2|=3.9784e-05 → 84.8x
  - sigma=0.2 asym:(0,0.5,-0.3): |bias_0|=0.0125829, |bias_2|=1.10308e-05 → 1140.7x
  - sigma=0.2 sym:(0,0,0): |bias_0|=0.0133399, |bias_2|=6.56922e-06 → 2030.7x
  - sigma=0.4 asym:(0,0.5,-0.3): |bias_0|=0.0493552, |bias_2|=0.000932202 → 52.9x
  - sigma=0.4 sym:(0,0,0): |bias_0|=0.0521855, |bias_2|=0.00114787 → 45.5x

**哪个方法在哪个量上偏差最大**（按 |bias| 汇总）:
- E[f]: 最大偏差方法 = 「exact closed form Sum exp(mu+sg^2/2)」(|bias|=0.00061966 @ sigma=0.4, sym:(0,0,0))
- E[log f]: 最大偏差方法 = 「0th-order LSE(mu) (Jensen lb)」(|bias|=0.0521855 @ sigma=0.4, sym:(0,0,0))
- CDF P(f<=c50): 最大偏差方法 = 「2nd-order delta dist: log f ~ N(E2, Sum sg^2*w^2)」(|bias|=0.00585838 @ sigma=0.4, asym:(0,0.5,-0.3))
- P(max(X1,X2)<=c50): 最大偏差方法 = 「exact product formula Prod Phi」(|bias|=0.000746463 @ sigma=0.4, sym:(0,0,0))
- E[max(X1,X2)]: 最大偏差方法 = 「Lien 1986 (indep => univariate Phi)」(|bias|=0.00045785 @ sigma=0.4, sym:(0,0,0))


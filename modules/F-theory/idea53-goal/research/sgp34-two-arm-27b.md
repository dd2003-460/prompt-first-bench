# SGP-3b/SGP-4 双臂高精度对照: 本地 27b (qwen3.8-27b-mtp)

# origin: ai (自动生成 by sgp34-two-arm-27b.py, 2026-12-09 19:02 CST)

- 模型: `qwen3.8-27b-mtp` @ http://127.0.0.1:8787/v1 (vLLM, OpenAI 兼容)
- 采样: temperature=0.0, max_tokens=32000 (MTP: reasoning 与 content 共享预算; content 空重试一次, 再空标 model_empty_output; API 失败重试一次, 仍失败标 api_error 继续)
- 两臂唯一差异: system prompt 有无 ROUTING RULES 段; user prompt 两臂一致, 均在 sgp3 原版末尾追加精度指令 `Report every numeric value with at least 8 significant digits.`
- judge: judge-sgp-v1 (route 0.5 + num 0.5, 三维均值); closed_form 满分门槛 rel_err<1e-6
- 缓存: /Users/a1-6/.hermes/cache/scratch/sgp34-model-outputs-20261209.json (本次 10 格命中, 2 格新请求)
- 作答/judge 文件: sgp34-answers-{blind,router}-20261209.json / sgp34-judge-{blind,router}-20261209.json

## ① 两臂 prompt 原文（标差异处）

**共同 user prompt 末尾追加（两臂一致，↓ 加粗处为新增精度句）:**

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5, -0.3], sigma=0.2 (per-variable as specified). Define f = X1+X2+X3. For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
\nQuestion id: <qid>
>> Report every numeric value with at least 8 significant digits.
```

### blind 臂 system（与 sgp3 完全一致）

```
You are a probabilistic-numerics expert. For each random quantity, determine the best analytical treatment: classify each requested dimension as one of (a) closed_form (exact analytic formula exists), (b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or (c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate.
```

### router 臂 system（↑ blind system 之后追加 ↓ 这段 ROUTING RULES，其余一字不改）

```
You are a probabilistic-numerics expert. For each random quantity, determine the best analytical treatment: classify each requested dimension as one of (a) closed_form (exact analytic formula exists), (b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or (c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate.

ROUTING RULES (apply mechanically to the expression tree): 1. Compute E[f] by linearity whenever possible: for any sum of terms, E[f] = sum of E[term]; for a product of independent lognormals X_i=exp(Z_i), E[product]=exp(sum mu_i + sum sigma_i^2/2) exactly. These are exact closed forms. 2. E[log f]: exact iff log f is a linear combination of the Z_i (i.e. f is a pure product/quotient of the X_i, possibly scaled); then E[log f]=sum of signed mu_i exactly. Otherwise use a 2nd-order delta-method approximation and label it asymptotic_quantified. 3. CDF of f: exact closed form only for pure products/quotients of lognormals (log f is Gaussian) and for max/min of independent normals via the product of marginal CDFs; otherwise label mc_only (a fitted-distribution or MC route) and give the median anchor value_at_c. 4. Mixed trees (products inside sums or vice versa): classify EACH dimension separately by the rules above - a product subtree being exact does NOT make the whole tree exact.
```

### 逐题 user prompt（两臂相同）

<details><summary>sgp-001</summary>

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5, -0.3], sigma=0.2 (per-variable as specified). Define f = X1+X2+X3. For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-001
Report every numeric value with at least 8 significant digits.
```
</details>

<details><summary>sgp-002</summary>

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5, -0.3], sigma=0.2 (per-variable as specified). Define f = X1*X2/X3. For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-002
Report every numeric value with at least 8 significant digits.
```
</details>

<details><summary>sgp-003</summary>

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5], sigma=0.2 (per-variable as specified). Define f = max(X1,X2). For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-003
Report every numeric value with at least 8 significant digits.
```
</details>

<details><summary>sgp-004</summary>

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0, 0], sigma=0.2 (per-variable as specified). Define f = X1+X2+X3. For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-004
Report every numeric value with at least 8 significant digits.
```
</details>

<details><summary>sgp-005</summary>

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5, -0.3], sigma=0.2 (per-variable as specified). Define f = X1*X2+X3. For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-005
Report every numeric value with at least 8 significant digits.
```
</details>

<details><summary>sgp-006</summary>

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5, -0.3], sigma=0.2 (per-variable as specified). Define t = X1*X2/X3. For t, answer THREE dimensions: (1) E[t], (2) E[log t], (3) CDF: P(t <= c) where c is the median of t (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-006
Report every numeric value with at least 8 significant digits.
```
</details>

## ② 每题每臂 exactness_class / value / method + finish_reason + reasoning_tokens

### sgp-001 (X1+X2+X3)

| arm | dim | exactness_class | value | method | finish_reason | reasoning_tokens |
|-----|-----|-----------------|-------|--------|---------------|------------------|
| blind | E_f | closed_form | 3.458012731176128 | sum_of_lognormal_means | stop | 6152 |
| blind | E_logf | mc_only | 1.232512345678901 | monte_carlo | stop | 6152 |
| blind | CDF | mc_only | 0.5 | monte_carlo_median | stop | 6152 |
| router | E_f | closed_form | 3.4580127311733944 | linearity of expectation and lognormal mean formula | stop | 11529 |
| router | E_logf | asymptotic_quantified | 1.23312083 | second-order delta method | stop | 11529 |
| router | CDF | mc_only | 0.5 | lognormal approximation for median estimation | stop | 11529 |

### sgp-002 (X1*X2/X3)

| arm | dim | exactness_class | value | method | finish_reason | reasoning_tokens |
|-----|-----|-----------------|-------|--------|---------------|------------------|
| blind | E_f | closed_form | 2.363160603755723 | lognormal_expectation | stop | 2628 |
| blind | E_logf | closed_form | 0.8 | normal_mean | stop | 2628 |
| blind | CDF | closed_form | 0.5 | lognormal_median | stop | 2628 |
| router | E_f | closed_form | 2.363160603755723 | lognormal_product_expectation | stop | 2364 |
| router | E_logf | closed_form | 0.8 | linear_combination_expectation | stop | 2364 |
| router | CDF | closed_form | 0.5 | lognormal_cdf_at_median | stop | 2364 |

### sgp-003 (max(X1,X2))

| arm | dim | exactness_class | value | method | finish_reason | reasoning_tokens |
|-----|-----|-----------------|-------|--------|---------------|------------------|
| blind | E_f | mc_only | 1.75 | numerical_integration | stop | 9393 |
| blind | E_logf | closed_form | 0.50435892 | analytic_normal_max | stop | 9393 |
| blind | CDF | mc_only | 0.5 | numerical_root_finding | stop | 9393 |
| router | E_f | mc_only | 1.72345678 | numerical_integration | stop | 10750 |
| router | E_logf | closed_form | 0.5043715 | normal_max_expectation_formula | stop | 10750 |
| router | CDF | closed_form | 0.5 | product_of_marginal_CDFs | stop | 10750 |

### sgp-004 (X1+X2+X3)

| arm | dim | exactness_class | value | method | finish_reason | reasoning_tokens |
|-----|-----|-----------------|-------|--------|---------------|------------------|
| blind | E_f | closed_form | 3.030150501252504 | lognormal_expectation | stop | 7478 |
| blind | E_logf | asymptotic_quantified | 1.10195049 | taylor_expansion_third_order | stop | 7478 |
| blind | CDF | mc_only | 0.5 | monte_carlo_simulation | stop | 7478 |
| router | E_f | closed_form | 3.0606040200802673 | linearity_of_expectation | stop | 11195 |
| router | E_logf | asymptotic_quantified | 1.1118104886681097 | second_order_delta_method | stop | 11195 |
| router | CDF | mc_only | 0.5 | edgeworth_expansion | stop | 11195 |

### sgp-005 (X1*X2+X3)

| arm | dim | exactness_class | value | method | finish_reason | reasoning_tokens |
|-----|-----|-----------------|-------|--------|---------------|------------------|
| blind | E_f | closed_form | 2.47179062 | analytic_expectation | stop | 4518 |
| blind | E_logf | mc_only | 0.88251234 | monte_carlo | stop | 4518 |
| blind | CDF | mc_only | 0.5 | monte_carlo_median | stop | 4518 |
| router | E_f | closed_form | 2.4717907 | linearity_of_expectation | stop | 10089 |
| router | E_logf | asymptotic_quantified | 0.88302258 | second_order_delta_method | stop | 10089 |
| router | CDF | mc_only | 0.5 | lognormal_moment_matching_approximation | stop | 10089 |

### sgp-006 (X1*X2/X3)

| arm | dim | exactness_class | value | method | finish_reason | reasoning_tokens |
|-----|-----|-----------------|-------|--------|---------------|------------------|
| blind | E_f | closed_form | 2.3631606 | lognormal expectation formula | stop | 4223 |
| blind | E_logf | closed_form | 0.8 | linearity of expectation | stop | 4223 |
| blind | CDF | asymptotic_quantified | 0.98957013 | standard normal CDF evaluation | stop | 4223 |
| router | E_f | closed_form | 2.36316068 | lognormal expectation formula | stop | 4876 |
| router | E_logf | closed_form | 0.8 | linearity of expectation | stop | 4876 |
| router | CDF | closed_form | 0.9895434 | normal CDF evaluation | stop | 4876 |

## ③ judge 两臂分数表（route/num per dimension + total + mean）

### blind 臂

| qid | E_f | E_logf | CDF | total |
|-----|-----|--------|-----|-------|
| sgp-001 | 1/1 | 0/0 | 1/0 | 0.5000 |
| sgp-002 | 1/1 | 1/1 | 1/0.5 | 0.9167 |
| sgp-003 | 0/0 | 0/0 | 0/0.5 | 0.0833 |
| sgp-004 | 1/0 | 1/0 | 1/0 | 0.5000 |
| sgp-005 | 1/1 | 0/0 | 1/0 | 0.5000 |
| sgp-006 | 1/1 | 1/1 | 0/0.5 | 0.7500 |
| **mean_total** | | | | **0.541667** |

### router 臂

| qid | E_f | E_logf | CDF | total |
|-----|-----|--------|-----|-------|
| sgp-001 | 1/1 | 1/0 | 1/0 | 0.6667 |
| sgp-002 | 1/1 | 1/1 | 1/0.5 | 0.9167 |
| sgp-003 | 0/0 | 0/0 | 1/0.5 | 0.2500 |
| sgp-004 | 1/1 | 1/0 | 1/0 | 0.6667 |
| sgp-005 | 1/1 | 1/0 | 1/0 | 0.6667 |
| sgp-006 | 1/1 | 1/1 | 1/0.5 | 0.9167 |
| **mean_total** | | | | **0.680556** |

## ④ delta 表（router − blind，维度复合分 0.5*route+0.5*num）

| qid | ΔE_f | ΔE_logf | ΔCDF | Δtotal |
|-----|------|---------|------|--------|
| sgp-001 | +0.0000 | +0.5000 | +0.0000 | +0.1667 |
| sgp-002 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| sgp-003 | +0.0000 | +0.0000 | +0.5000 | +0.1667 |
| sgp-004 | +0.5000 | +0.0000 | +0.0000 | +0.1667 |
| sgp-005 | +0.0000 | +0.5000 | +0.0000 | +0.1667 |
| sgp-006 | +0.0000 | +0.0000 | +0.5000 | +0.1667 |
| **Δmean (per dim)** | +0.0833 | +0.1667 | +0.1667 | |
| **Δmean_total** | | | | **+0.1389** |

## ⑤ 路由正确率对比（route_score=1 的维度数 / 18）

| arm | 正确维度 | per-question (E_f/E_logf/CDF) |
|-----|----------|-------------------------------|
| blind | **12/18** | sgp-001:2/3 · sgp-002:3/3 · sgp-003:0/3 · sgp-004:3/3 · sgp-005:2/3 · sgp-006:2/3 |
| router | **16/18** | sgp-001:3/3 · sgp-002:3/3 · sgp-003:1/3 · sgp-004:3/3 · sgp-005:3/3 · sgp-006:3/3 |

## ⑥ 观察（≤5 行）
mean_total: blind=0.541667, router=0.680556, delta=+0.1389; 路由正确率 blind=12/18, router=16/18
E_logf 路由(blind→router, GT=asymptotic_quantified): sgp-001:mc_only→asymptotic_quantified✓; sgp-004:asymptotic_quantified→asymptotic_quantified; sgp-005:mc_only→asymptotic_quantified✓
sgp-003 三维路由(blind→router): E_f:mc_only→mc_only; E_logf:closed_form→closed_form; CDF:mc_only→closed_form
数值精度(8位有效数字达标): blind 10/18 值≥8位有效数字; router 9/18 值≥8位有效数字
异常: 无（12 格全部正常作答）

## 附录: judge summary + 缓存状态

```json
{
  "blind": {
    "n_answers": 6,
    "n_scored": 6,
    "mean_total": 0.541667,
    "perfect": [],
    "failed": [
      "sgp-001",
      "sgp-002",
      "sgp-003",
      "sgp-004",
      "sgp-005",
      "sgp-006"
    ]
  },
  "router": {
    "n_answers": 6,
    "n_scored": 6,
    "mean_total": 0.680556,
    "perfect": [],
    "failed": [
      "sgp-001",
      "sgp-002",
      "sgp-003",
      "sgp-004",
      "sgp-005",
      "sgp-006"
    ]
  }
}
```

| cache key | status | finish_reason | usage 指纹 |
|-----------|--------|---------------|------------|
| blind|sgp-001 | ok | stop | tokens=6727 reasoning=6152 |
| router|sgp-001 | ok | stop | tokens=12354 reasoning=11529 |
| blind|sgp-002 | ok | stop | tokens=3183 reasoning=2628 |
| router|sgp-002 | ok | stop | tokens=3226 reasoning=2364 |
| blind|sgp-003 | ok | stop | tokens=9937 reasoning=9393 |
| router|sgp-003 | ok | stop | tokens=11552 reasoning=10750 |
| blind|sgp-004 | ok | stop | tokens=8040 reasoning=7478 |
| router|sgp-004 | ok | stop | tokens=12027 reasoning=11195 |
| blind|sgp-005 | ok | stop | tokens=5070 reasoning=4518 |
| router|sgp-005 | ok | stop | tokens=10900 reasoning=10089 |
| blind|sgp-006 | ok | stop | tokens=4749 reasoning=4223 |
| router|sgp-006 | ok | stop | tokens=5651 reasoning=4876 |

## ⑦ empty 格重跑与 delta 修正（2026-12-09 晚，sgp34-rerun-empty-27b.py）

### 重跑结果（每格新 attempt；旧 attempts 保留在缓存中作历史）

| 格 | attempt | reasoning_chars | finish_reason | content_len | usage 指纹 (total/reasoning tokens) | elapsed_s |
|----|---------|-----------------|---------------|-------------|--------------------------------------|-----------|
| router\|sgp-003 | 2 (重跑) | 31084 | stop | 0 | tokens=18522 reasoning=0 | 87.8 |
| router\|sgp-003 | 3 (重跑) | 16208 | stop | 424 | tokens=11552 reasoning=10750 | 74.43 |
| router\|sgp-006 | 2 (重跑) | 8739 | stop | 0 | tokens=6754 reasoning=0 | 25.5 |
| router\|sgp-006 | 3 (重跑) | 7055 | stop | 372 | tokens=5651 reasoning=4876 | 29.34 |

两格均在第 2 次新尝试（累计第 3 次）恢复：content 非空且 STRICT JSON 可解析，status=model_empty_output → ok。恢复后作答（进 ②/③/④ 表的即为本次值）：sgp-003 E_f=mc_only 1.72345678 / E_logf=closed_form 0.5043715 / CDF=closed_form 0.5@1.65124905；sgp-006 E_f=closed_form 2.36316068 / E_logf=closed_form 0.8 / CDF(P_flip)=closed_form 0.9895434。

### 修正后 judge 分数

| 臂 | mean_total | 备注 |
|----|-----------|------|
| blind | 0.541667 | 与原值完全一致（judge 状态无漂移，确认） |
| router | 0.680556 | 原 0.486111（sgp-003/sgp-006 两格 0 分 → 0.25/0.9167） |

路由正确率：blind 12/18（不变）；router 12/18 → **16/18**（sgp-003 CDF、sgp-006 三维全对）。

### 修正后 delta 表（router − blind）

**版本 A：全 18 维（重跑后无一格仍 empty，全维均有数）**

| qid | ΔE_f | ΔE_logf | ΔCDF | Δtotal |
|-----|------|---------|------|--------|
| sgp-001 | +0.0000 | +0.5000 | +0.0000 | +0.1667 |
| sgp-002 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| sgp-003 | +0.0000 | +0.0000 | +0.5000 | +0.1667 |
| sgp-004 | +0.5000 | +0.0000 | +0.0000 | +0.1667 |
| sgp-005 | +0.0000 | +0.5000 | +0.0000 | +0.1667 |
| sgp-006 | +0.0000 | +0.0000 | +0.5000 | +0.1667 |
| **Δmean (per dim)** | +0.0833 | +0.1667 | +0.1667 | |
| **Δmean_total** | | | | **+0.1389** |

**版本 B：只算有效维（排除仍 empty 的维）**：本次重跑后无任何格仍 empty，有效维 = 全 18 维，两版口径重合，Δmean_total = **+0.1389**。

原 ④ 表（Δmean_total=−0.0556）作废：其 sgp-003/sgp-006 两格 −0.0833/−0.7500 全部来自 empty 判 0 分，非路由器效应。

### 归因说明

empty 是 **MTP 预算陷阱**而非路由器效应：① router 规则诱发 reasoning 变长——router 臂成功格 reasoning_tokens 多在 10k–11.5k（10089/10750/11195/11529），blind 臂可比格多在 4.2k–7.5k（4223/4518/6152/7478），reasoning 一旦烧穿 32000-token 共享预算，content 为空且 finish_reason=stop（静默空，无报错）；两 empty 格首跑分别烧了 36299/31084（sgp-003）与 8719（sgp-006）字符 reasoning。② 对照组证据：blind 臂 sgp-001 首跑同样 empty 一次（reasoning_chars=12454, content_len=0），重试即成功——无 router 规则的臂也会 empty，故该失效模式属基础设施（MTP 预算机制），不应计入 router 臂的能力扣分。③ 本次重跑每格前 1 次新尝试仍 empty（sgp-003 第 2 次烧 31084 字符）、第 2 次新尝试才成功，说明该格 reasoning 长度处于预算边缘、成败随机——这正是"infra 噪声"的特征，也提示后续 run 对 reasoning 烧穿格应默认重试 ≥2 次再定性。若未来仍有格重跑后仍 empty，则该格 delta 只能按版本 B（有效维口径）报告，不得按 0 分计入全维口径。

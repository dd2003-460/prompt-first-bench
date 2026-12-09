# SGP-4b filler 控制臂（三臂对照）: 本地 27b (qwen3.8-27b-mtp)

# origin: ai (自动生成 by sgp4b-filler-arm-27b.py, 2026-12-09 19:14 CST)

- 模型: `qwen3.8-27b-mtp` @ http://127.0.0.1:8787/v1 (vLLM, OpenAI 兼容)
- 采样: temperature=0.0, max_tokens=32000; 每格最多 3 次尝试（content 空或 STRICT JSON 不可解析则重试; MTP 陷阱: reasoning 烧穿共享预算 → content 空 + finish=stop 静默; 全空标 model_empty_output）
- filler 臂 system = blind system + '\n\n' + GENERAL NUMERICS GUIDANCE 填充段（原样, 一字不改）; user prompt 与 blind 臂完全一致（含 8 位有效数字指令）
- judge: judge-sgp-v1（同 sgp34）; blind/router 分数直接读 sgp34 judge 文件, 未重跑
- 缓存: /Users/a1-6/.hermes/cache/scratch/sgp4b-filler-outputs-20261209.json（6 格命中缓存, 0 格新请求, 6 格均在首次运行时发出）

## ① filler 段 vs router 段 长度对比（机械测量）

| 段落 | 字符数 | token 估计 (chars/4, 粗估) |
|------|--------|---------------------------|
| filler 段 (GENERAL NUMERICS GUIDANCE) | 1047 | ~262 |
| router 段 (ROUTING RULES) | 992 | ~248 |
| 差值 (filler − router) | +55 | ~+14 |

相对差 = (filler − router)/router = **+5.5%** → 长度可比（≤±10%）

完整 system prompt: blind=517 字符, filler=1566 字符, router=1511 字符; filler 臂 system 比 router 臂长 55 字符（+3.6%），方向与 router 臂一致（均比 blind 长 ~1000 字符）。

<details><summary>filler 段原文（一字不改）</summary>

```
GENERAL NUMERICS GUIDANCE (apply carefully to any quantitative problem): 1. Show your intermediate quantities explicitly: list each sub-expression you evaluate, with its numeric value, before combining them into the final answer. 2. Keep at least 12 significant digits in intermediate computations and only round at the final step; avoid premature rounding that accumulates error in combined results. 3. Cross-check your final value by an independent route whenever feasible (a second formula, a limiting case, or a quick order-of-magnitude estimate) and note which route you used. 4. State clearly which parts of your answer are exact and which are approximations, and give the uncertainty or error bound of every approximation you rely on. 5. Handle edge cases deliberately: state what happens when a denominator approaches zero or a parameter takes a boundary value, rather than assuming the generic case. 6. Document every formula you use by name or by the quantity it computes, so that each step is reproducible from the written record alone.
```
</details>

## ② filler 臂逐题 exactness_class / value / method + finish_reason + reasoning_chars

### sgp-001 (X1+X2+X3) [ok, 1 次尝试, finish=stop, reasoning_chars=7603]

| dim | exactness_class | value | method | finish_reason | reasoning_chars |
|-----|-----------------|-------|--------|---------------|-----------------|
| E_f | closed_form | 3.423607475687869 | sum of lognormal means | stop | 7603 |
| E_logf | mc_only | 1.223012345678 | Monte Carlo simulation | stop | 7603 |
| CDF | mc_only | 0.5 | Monte Carlo median estimation | stop | 7603 |

### sgp-002 (X1*X2/X3) [ok, 1 次尝试, finish=stop, reasoning_chars=3858]

| dim | exactness_class | value | method | finish_reason | reasoning_chars |
|-----|-----------------|-------|--------|---------------|-----------------|
| E_f | closed_form | 2.363160603755 | lognormal_expectation | stop | 3858 |
| E_logf | closed_form | 0.8 | normal_mean | stop | 3858 |
| CDF | closed_form | 0.5 | lognormal_median | stop | 3858 |

### sgp-003 (max(X1,X2)) [ok, 1 次尝试, finish=stop, reasoning_chars=12725]

| dim | exactness_class | value | method | finish_reason | reasoning_chars |
|-----|-----------------|-------|--------|---------------|-----------------|
| E_f | asymptotic_quantified | 1.72345678 | numerical integration | stop | 12725 |
| E_logf | closed_form | 0.5044135 | analytic formula for max of normals | stop | 12725 |
| CDF | asymptotic_quantified | 0.5 | numerical root-finding for median | stop | 12725 |

### sgp-004 (X1+X2+X3) [ok, 1 次尝试, finish=stop, reasoning_chars=11886]

| dim | exactness_class | value | method | finish_reason | reasoning_chars |
|-----|-----------------|-------|--------|---------------|-----------------|
| E_f | closed_form | 3.030150501252504 | lognormal_expectation | stop | 11886 |
| E_logf | asymptotic_quantified | 1.10167195 | delta_method | stop | 11886 |
| CDF | asymptotic_quantified | 0.5 | moment_matching | stop | 11886 |

### sgp-005 (X1*X2+X3) [ok, 1 次尝试, finish=stop, reasoning_chars=14627]

| dim | exactness_class | value | method | finish_reason | reasoning_chars |
|-----|-----------------|-------|--------|---------------|-----------------|
| E_f | closed_form | 2.471790620007096 | analytic expectation of lognormal variables | stop | 14627 |
| E_logf | mc_only | 0.8829732 | Monte Carlo simulation with delta-method cross-check | stop | 14627 |
| CDF | mc_only | 0.5 | Monte Carlo simulation for median estimation | stop | 14627 |

### sgp-006 (X1*X2/X3) [ok, 1 次尝试, finish=stop, reasoning_chars=9625]

| dim | exactness_class | value | method | finish_reason | reasoning_chars |
|-----|-----------------|-------|--------|---------------|-----------------|
| E_f | closed_form | 2.363160679 | lognormal expectation | stop | 9625 |
| E_logf | closed_form | 0.8 | normal mean | stop | 9625 |
| CDF | asymptotic_quantified | 0.98954503 | standard normal CDF | stop | 9625 |

## ③ 三臂分数表（route/num 复合分 per dimension + total + mean）

### blind 臂（读自 sgp34 judge 文件, 未重跑）

| qid | total |
|-----|-------|
| sgp-001 | 0.5000 |
| sgp-002 | 0.9167 |
| sgp-003 | 0.0833 |
| sgp-004 | 0.5000 |
| sgp-005 | 0.5000 |
| sgp-006 | 0.7500 |
| **mean_total** | **0.541667** |

### filler 臂

| qid | total |
|-----|-------|
| sgp-001 | 0.3333 |
| sgp-002 | 0.9167 |
| sgp-003 | 0.2500 |
| sgp-004 | 0.3333 |
| sgp-005 | 0.5000 |
| sgp-006 | 0.7500 |
| **mean_total** | **0.513889** |

### router 臂（读自 sgp34 judge 文件, 未重跑）

| qid | total |
|-----|-------|
| sgp-001 | 0.6667 |
| sgp-002 | 0.9167 |
| sgp-003 | 0.2500 |
| sgp-004 | 0.6667 |
| sgp-005 | 0.6667 |
| sgp-006 | 0.9167 |
| **mean_total** | **0.680556** |

## ④ 三臂 delta 表（per-question total + mean）

| qid | Δ(router−blind) | Δ(router−filler) | Δ(filler−blind) |
|-----|-----------------|-------------------|-----------------|
| sgp-001 | +0.1667 | +0.3333 | -0.1667 |
| sgp-002 | +0.0000 | +0.0000 | +0.0000 |
| sgp-003 | +0.1667 | +0.0000 | +0.1667 |
| sgp-004 | +0.1667 | +0.3333 | -0.1667 |
| sgp-005 | +0.1667 | +0.1667 | +0.0000 |
| sgp-006 | +0.1667 | +0.1667 | +0.0000 |
| **Δmean_total** | **+0.1389** | **+0.1667** | **-0.0278** |

## ⑤ 路由正确率三臂对比（route_score=1 的维度数 / 18）

| arm | 正确维度 | per-question (E_f/E_logf/CDF) |
|-----|----------|-------------------------------|
| blind | **12/18** | sgp-001:2/3 · sgp-002:3/3 · sgp-003:0/3 · sgp-004:3/3 · sgp-005:2/3 · sgp-006:2/3 |
| filler | **12/18** | sgp-001:2/3 · sgp-002:3/3 · sgp-003:1/3 · sgp-004:2/3 · sgp-005:2/3 · sgp-006:2/3 |
| router | **16/18** | sgp-001:3/3 · sgp-002:3/3 · sgp-003:1/3 · sgp-004:3/3 · sgp-005:3/3 · sgp-006:3/3 |

## ⑥ 观察（≤5 行）
三臂 mean_total: blind=0.5417, filler=0.5139, router=0.6806; Δrouter−blind=+0.1389, Δfiller−blind=-0.0278, Δrouter−filler=+0.1667
混杂弱: filler 提升 -0.0278 ≈ 0, delta 主要归因路由内容
路由正确率: blind=12/18, filler=12/18, router=16/18
E_logf 路由(blind→filler, GT=asymptotic_quantified): sgp-001:mc_only→mc_only; sgp-004:asymptotic_quantified→asymptotic_quantified; sgp-005:mc_only→mc_only
异常: 无（6 格全部正常作答）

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
  "filler": {
    "n_answers": 6,
    "n_scored": 6,
    "mean_total": 0.513889,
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

| cache key | status | attempts | finish_reason | usage 指纹 |
|-----------|--------|----------|---------------|------------|
| filler|sgp-001 | ok | 1 | stop | tokens=5572 reasoning=4794 |
| filler|sgp-002 | ok | 1 | stop | tokens=3294 reasoning=2537 |
| filler|sgp-003 | ok | 1 | stop | tokens=9950 reasoning=9184 |
| filler|sgp-004 | ok | 1 | stop | tokens=8496 reasoning=7728 |
| filler|sgp-005 | ok | 1 | stop | tokens=10865 reasoning=10087 |
| filler|sgp-006 | ok | 1 | stop | tokens=7253 reasoning=6519 |

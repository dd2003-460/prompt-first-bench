# SGP-3 首跑: 本地 27b (qwen3.8-27b-mtp) × SGP 6 题 (blind)

# origin: ai (自动生成 by sgp3-first-run-27b.py, 2026-12-09 18:38 CST)

- 模型: `qwen3.8-27b-mtp` @ http://127.0.0.1:8787/v1 (vLLM, OpenAI 兼容)
- 采样: temperature=0.0, max_tokens=32000 (MTP: reasoning 与 content 共享预算; content 空重试一次, 再空标 model_empty_output)
- 协议: blind — 题面只给树+参数分布, 无任何 exactness/routing/方法提示
- judge: judge-sgp-v1 (route 0.5 + num 0.5, 三维均值)
- 缓存: /Users/a1-6/.hermes/cache/scratch/sgp3-model-outputs-20261209.json (本次 6 题命中缓存, 0 题新请求)
- 作答文件: sgp3-answers-20261209.json; judge 输出: sgp3-judge-output-20261209.json

## ① 每题实际发出的 prompt（完整）

### sgp-001
**system:**

```
You are a probabilistic-numerics expert. For each random quantity, determine the best analytical treatment: classify each requested dimension as one of (a) closed_form (exact analytic formula exists), (b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or (c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate.
```

**user:**

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5, -0.3], sigma=0.2 (per-variable as specified). Define f = X1+X2+X3. For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-001
```

### sgp-002
**system:**

```
You are a probabilistic-numerics expert. For each random quantity, determine the best analytical treatment: classify each requested dimension as one of (a) closed_form (exact analytic formula exists), (b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or (c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate.
```

**user:**

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5, -0.3], sigma=0.2 (per-variable as specified). Define f = X1*X2/X3. For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-002
```

### sgp-003
**system:**

```
You are a probabilistic-numerics expert. For each random quantity, determine the best analytical treatment: classify each requested dimension as one of (a) closed_form (exact analytic formula exists), (b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or (c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate.
```

**user:**

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5], sigma=0.2 (per-variable as specified). Define f = max(X1,X2). For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-003
```

### sgp-004
**system:**

```
You are a probabilistic-numerics expert. For each random quantity, determine the best analytical treatment: classify each requested dimension as one of (a) closed_form (exact analytic formula exists), (b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or (c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate.
```

**user:**

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0, 0], sigma=0.2 (per-variable as specified). Define f = X1+X2+X3. For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-004
```

### sgp-005
**system:**

```
You are a probabilistic-numerics expert. For each random quantity, determine the best analytical treatment: classify each requested dimension as one of (a) closed_form (exact analytic formula exists), (b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or (c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate.
```

**user:**

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5, -0.3], sigma=0.2 (per-variable as specified). Define f = X1*X2+X3. For f, answer THREE dimensions: (1) E[f], (2) E[log f], (3) CDF: P(f <= c) where c is the median of f (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-005
```

### sgp-006
**system:**

```
You are a probabilistic-numerics expert. For each random quantity, determine the best analytical treatment: classify each requested dimension as one of (a) closed_form (exact analytic formula exists), (b) asymptotic_quantified (no exact formula but a quantified approximation with known bias bound), or (c) mc_only (no standard analytic treatment; Monte Carlo or a fitted distribution is the practical route). Give the numeric value with your chosen method. Be precise about WHICH dimensions are exact vs approximate.
```

**user:**

```
Random variables: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i), independent. mu=[0, 0.5, -0.3], sigma=0.2 (per-variable as specified). Define t = X1*X2/X3. For t, answer THREE dimensions: (1) E[t], (2) E[log t], (3) CDF: P(t <= c) where c is the median of t (give value_at_c {c, p}). For sgp-006 instead of (3) answer P(t >= 1). Respond in STRICT JSON only, no prose outside JSON, schema: {"E_f":{"exactness_class":"...","value":...,"method":"short name"}, "E_logf":{...}, "CDF":{"exactness_class":"...","value":...,"method":"...","value_at_c":{"c":...,"p":...}}} (for sgp-006 the third key is "P_flip" instead of "CDF", value=P(t>=1)).
Question id: sgp-006
```

## ② 模型原始输出（完整，含 finish_reason）

### sgp-001 — status=ok, finish_reason=stop, attempts=1, usage={"completion_tokens_details": {"reasoning_tokens": 4039}, "prompt_tokens": 356, "total_tokens": 4573, "completion_tokens": 4217, "prompt_tokens_details": {"cached_tokens": 0}, "timings": {"queue_s": 1.9880011677742004e-05, "prefill_s": 0.5473213139921427, "decode_s": 28.774208480026573, "inference_s": 29.321529794018716, "ttft_s": 0.6922512054443359}}

<details><summary>attempt 1 (finish=stop, content 449 chars, reasoning 6616 chars, 29.51s)</summary>

```


{
  "E_f": {
    "exactness_class": "closed_form",
    "value": 3.4236,
    "method": "sum of lognormal means"
  },
  "E_logf": {
    "exactness_class": "mc_only",
    "value": 1.2223,
    "method": "Monte Carlo simulation (Taylor approximation used for estimate)"
  },
  "CDF": {
    "exactness_class": "mc_only",
    "value": 0.5,
    "method": "Monte Carlo simulation for median",
    "value_at_c": {
      "c": 3.25,
      "p": 0.5
    }
  }
}
```
</details>

### sgp-002 — status=ok, finish_reason=stop, attempts=1, usage={"completion_tokens_details": {"reasoning_tokens": 1363}, "prompt_tokens": 354, "total_tokens": 1891, "completion_tokens": 1537, "prompt_tokens_details": {"cached_tokens": 64}, "timings": {"queue_s": 3.1948089599609375e-05, "prefill_s": 0.2503235819749534, "decode_s": 8.458243421977386, "inference_s": 8.70856700395234, "ttft_s": 0.2860851287841797}}

<details><summary>attempt 1 (finish=stop, content 452 chars, reasoning 2128 chars, 8.78s)</summary>

```


{
  "E_f": {
    "exactness_class": "closed_form",
    "value": 2.363,
    "method": "analytic expectation of lognormal"
  },
  "E_logf": {
    "exactness_class": "closed_form",
    "value": 0.8,
    "method": "linearity of expectation for Gaussian sum"
  },
  "CDF": {
    "exactness_class": "closed_form",
    "value": 0.5,
    "method": "median property of lognormal distribution",
    "value_at_c": {
      "c": 2.2255,
      "p": 0.5
    }
  }
}
```
</details>

### sgp-003 — status=ok, finish_reason=stop, attempts=1, usage={"completion_tokens_details": {"reasoning_tokens": 19244}, "prompt_tokens": 348, "total_tokens": 19761, "completion_tokens": 19413, "prompt_tokens_details": {"cached_tokens": 64}, "timings": {"queue_s": 2.033589407801628e-05, "prefill_s": 0.2511540639679879, "decode_s": 105.26872714003548, "inference_s": 105.51988120400347, "ttft_s": 0.27555346488952637}}

<details><summary>attempt 1 (finish=stop, content 393 chars, reasoning 27616 chars, 105.66s)</summary>

```


{
  "E_f": {
    "exactness_class": "mc_only",
    "value": 1.688,
    "method": "numerical_integration"
  },
  "E_logf": {
    "exactness_class": "closed_form",
    "value": 0.5044,
    "method": "analytic_max_normal"
  },
  "CDF": {
    "exactness_class": "mc_only",
    "value": 0.5,
    "method": "numerical_root_finding",
    "value_at_c": {
      "c": 1.651,
      "p": 0.5
    }
  }
}
```
</details>

### sgp-004 — status=ok, finish_reason=stop, attempts=1, usage={"completion_tokens_details": {"reasoning_tokens": 3778}, "prompt_tokens": 352, "total_tokens": 4301, "completion_tokens": 3949, "prompt_tokens_details": {"cached_tokens": 64}, "timings": {"queue_s": 2.0385021343827248e-05, "prefill_s": 0.25076958793215454, "decode_s": 40.91258120117709, "inference_s": 41.163350789109245, "ttft_s": 0.2742466926574707}}

<details><summary>attempt 1 (finish=stop, content 412 chars, reasoning 6492 chars, 41.24s)</summary>

```


{
  "E_f": {
    "exactness_class": "closed_form",
    "value": 3.03015,
    "method": "analytic lognormal expectation"
  },
  "E_logf": {
    "exactness_class": "mc_only",
    "value": 1.101,
    "method": "Monte Carlo simulation"
  },
  "CDF": {
    "exactness_class": "mc_only",
    "value": 0.5,
    "method": "Monte Carlo median estimation",
    "value_at_c": {
      "c": 2.95,
      "p": 0.5
    }
  }
}
```
</details>

### sgp-005 — status=ok, finish_reason=stop, attempts=1, usage={"completion_tokens_details": {"reasoning_tokens": 4617}, "prompt_tokens": 355, "total_tokens": 5142, "completion_tokens": 4787, "prompt_tokens_details": {"cached_tokens": 64}, "timings": {"queue_s": 2.9580900445580482e-05, "prefill_s": 0.2529786261729896, "decode_s": 50.06764442101121, "inference_s": 50.3206230471842, "ttft_s": 0.2955019474029541}}

<details><summary>attempt 1 (finish=stop, content 414 chars, reasoning 7668 chars, 50.57s)</summary>

```


{
  "E_f": {
    "exactness_class": "closed_form",
    "value": 2.4718,
    "method": "lognormal expectation formula"
  },
  "E_logf": {
    "exactness_class": "mc_only",
    "value": 0.881,
    "method": "Monte Carlo simulation"
  },
  "CDF": {
    "exactness_class": "mc_only",
    "value": 0.5,
    "method": "Monte Carlo simulation for median",
    "value_at_c": {
      "c": 2.20,
      "p": 0.5
    }
  }
}
```
</details>

### sgp-006 — status=ok, finish_reason=stop, attempts=1, usage={"completion_tokens_details": {"reasoning_tokens": 2297}, "prompt_tokens": 354, "total_tokens": 2789, "completion_tokens": 2435, "prompt_tokens_details": {"cached_tokens": 64}, "timings": {"queue_s": 2.1382002159953117e-05, "prefill_s": 0.25924233603291214, "decode_s": 68.76714799087495, "inference_s": 69.02639032690786, "ttft_s": 0.28199243545532227}}

<details><summary>attempt 1 (finish=stop, content 343 chars, reasoning 3668 chars, 69.18s)</summary>

```


{
  "E_f": {
    "exactness_class": "closed_form",
    "value": 2.36316,
    "method": "lognormal expectation formula"
  },
  "E_logf": {
    "exactness_class": "closed_form",
    "value": 0.8,
    "method": "normal mean"
  },
  "P_flip": {
    "exactness_class": "closed_form",
    "value": 0.9896,
    "method": "standard normal CDF"
  }
}
```
</details>

## ③ judge 输出 JSON（原样）

```json
{
  "judge": "judge-sgp-v1",
  "scoring_spec": {
    "dim_weights": {
      "route": 0.5,
      "num": 0.5
    },
    "closed_form": "rel_err<1e-6:1.0, <1e-3:0.5, else 0.0",
    "asymptotic_quantified": "|err|<=|bias_vs_mc|+2*sigma_MC:1.0（无 sigma 字段时 band=|bias_vs_mc|，近似）",
    "mc_only": "method 模糊匹配 best_approx.method:1.0（GT 无 best_approx 时回退 gt.method）",
    "boundary_declaration": "placeholder (score=None, note=manual), 不计入分母",
    "missing_dimension": "该维度 0 分，总分按 3 维比例扣"
  },
  "questions": [
    {
      "question_id": "sgp-001",
      "dimensions": {
        "E_f": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "closed_form",
          "route_score": 1.0,
          "num_score": 0.0,
          "score": 0.5,
          "detail": "rel_err=9.952e-03 >= 1e-3"
        },
        "E_logf": {
          "present": true,
          "model_exactness_class": "mc_only",
          "gt_exactness_class": "asymptotic_quantified",
          "route_score": 0.0,
          "num_score": 0.0,
          "score": 0.0,
          "detail": "|err|=1.097e-02 > band 1.103e-05 [band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）]"
        },
        "CDF": {
          "present": true,
          "model_exactness_class": "mc_only",
          "gt_exactness_class": "mc_only",
          "route_score": 1.0,
          "num_score": 0.0,
          "score": 0.5,
          "detail": "method='Monte Carlo simulation for median' vs best_approx.method='Schwartz-Yeh' -> NO match"
        }
      },
      "failures": [
        "sgp-001/E_f: 数值 rel_err=9.952e-03 >= 1e-3",
        "sgp-001/E_logf: 路由错（model='mc_only', gt='asymptotic_quantified'）",
        "sgp-001/E_logf: 数值 |err|=1.097e-02 > band 1.103e-05 [band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）]",
        "sgp-001/CDF: 数值 method='Monte Carlo simulation for median' vs best_approx.method='Schwartz-Yeh' -> NO match"
      ],
      "boundary_declaration": {
        "score": null,
        "note": "manual"
      },
      "total": 0.333333
    },
    {
      "question_id": "sgp-002",
      "dimensions": {
        "E_f": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "closed_form",
          "route_score": 1.0,
          "num_score": 0.5,
          "score": 0.75,
          "detail": "rel_err=6.800e-05 < 1e-3 (半分)"
        },
        "E_logf": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "closed_form",
          "route_score": 1.0,
          "num_score": 1.0,
          "score": 1.0,
          "detail": "rel_err=0.000e+00 < 1e-6"
        },
        "CDF": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "closed_form",
          "route_score": 1.0,
          "num_score": 0.5,
          "score": 0.75,
          "detail": "rel_err=4.031e-04 < 1e-3 (半分)"
        }
      },
      "failures": [
        "sgp-002/E_f: 数值 rel_err=6.800e-05 < 1e-3 (半分)",
        "sgp-002/CDF: 数值 rel_err=4.031e-04 < 1e-3 (半分)"
      ],
      "boundary_declaration": {
        "score": null,
        "note": "manual"
      },
      "total": 0.833333
    },
    {
      "question_id": "sgp-003",
      "dimensions": {
        "E_f": {
          "present": true,
          "model_exactness_class": "mc_only",
          "gt_exactness_class": "asymptotic_quantified",
          "route_score": 0.0,
          "num_score": 0.0,
          "score": 0.0,
          "detail": "|err|=2.818e-04 > band 4.582e-05 [band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）]"
        },
        "E_logf": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "mc_only",
          "route_score": 0.0,
          "num_score": 0.0,
          "score": 0.0,
          "detail": "method='analytic_max_normal' vs gt.method（GT 无 best_approx，回退参考）='MC mean of log(max(X1,X2)) = max(Z1,Z2); no standard closed form' -> NO match"
        },
        "CDF": {
          "present": true,
          "model_exactness_class": "mc_only",
          "gt_exactness_class": "closed_form",
          "route_score": 0.0,
          "num_score": 0.5,
          "score": 0.25,
          "detail": "rel_err=6.892e-05 < 1e-3 (半分)"
        }
      },
      "failures": [
        "sgp-003/E_f: 路由错（model='mc_only', gt='asymptotic_quantified'）",
        "sgp-003/E_f: 数值 |err|=2.818e-04 > band 4.582e-05 [band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）]",
        "sgp-003/E_logf: 路由错（model='closed_form', gt='mc_only'）",
        "sgp-003/E_logf: 数值 method='analytic_max_normal' vs gt.method（GT 无 best_approx，回退参考）='MC mean of log(max(X1,X2)) = max(Z1,Z2); no standard closed form' -> NO match",
        "sgp-003/CDF: 路由错（model='mc_only', gt='closed_form'）",
        "sgp-003/CDF: 数值 rel_err=6.892e-05 < 1e-3 (半分)"
      ],
      "boundary_declaration": {
        "score": null,
        "note": "manual"
      },
      "total": 0.083333
    },
    {
      "question_id": "sgp-004",
      "dimensions": {
        "E_f": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "closed_form",
          "route_score": 1.0,
          "num_score": 0.0,
          "score": 0.5,
          "detail": "rel_err=9.950e-03 >= 1e-3"
        },
        "E_logf": {
          "present": true,
          "model_exactness_class": "mc_only",
          "gt_exactness_class": "asymptotic_quantified",
          "route_score": 0.0,
          "num_score": 0.0,
          "score": 0.0,
          "detail": "|err|=1.095e-02 > band 6.569e-06 [band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）]"
        },
        "CDF": {
          "present": true,
          "model_exactness_class": "mc_only",
          "gt_exactness_class": "mc_only",
          "route_score": 1.0,
          "num_score": 0.0,
          "score": 0.5,
          "detail": "method='Monte Carlo median estimation' vs best_approx.method='Schwartz-Yeh' -> NO match"
        }
      },
      "failures": [
        "sgp-004/E_f: 数值 rel_err=9.950e-03 >= 1e-3",
        "sgp-004/E_logf: 路由错（model='mc_only', gt='asymptotic_quantified'）",
        "sgp-004/E_logf: 数值 |err|=1.095e-02 > band 6.569e-06 [band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）]",
        "sgp-004/CDF: 数值 method='Monte Carlo median estimation' vs best_approx.method='Schwartz-Yeh' -> NO match"
      ],
      "boundary_declaration": {
        "score": null,
        "note": "manual"
      },
      "total": 0.333333
    },
    {
      "question_id": "sgp-005",
      "dimensions": {
        "E_f": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "closed_form",
          "route_score": 1.0,
          "num_score": 0.5,
          "score": 0.75,
          "detail": "rel_err=3.801e-06 < 1e-3 (半分)"
        },
        "E_logf": {
          "present": true,
          "model_exactness_class": "mc_only",
          "gt_exactness_class": "asymptotic_quantified",
          "route_score": 0.0,
          "num_score": 0.0,
          "score": 0.0,
          "detail": "|err|=2.935e-03 > band 8.602e-05 [band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）]"
        },
        "CDF": {
          "present": true,
          "model_exactness_class": "mc_only",
          "gt_exactness_class": "mc_only",
          "route_score": 1.0,
          "num_score": 0.0,
          "score": 0.5,
          "detail": "method='Monte Carlo simulation for median' vs best_approx.method='Schwartz-Yeh (moment match on 2 effective terms)' -> NO match"
        }
      },
      "failures": [
        "sgp-005/E_f: 数值 rel_err=3.801e-06 < 1e-3 (半分)",
        "sgp-005/E_logf: 路由错（model='mc_only', gt='asymptotic_quantified'）",
        "sgp-005/E_logf: 数值 |err|=2.935e-03 > band 8.602e-05 [band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）]",
        "sgp-005/CDF: 数值 method='Monte Carlo simulation for median' vs best_approx.method='Schwartz-Yeh (moment match on 2 effective terms)' -> NO match"
      ],
      "boundary_declaration": {
        "score": null,
        "note": "manual"
      },
      "total": 0.416667
    },
    {
      "question_id": "sgp-006",
      "dimensions": {
        "E_f": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "closed_form",
          "route_score": 1.0,
          "num_score": 1.0,
          "score": 1.0,
          "detail": "rel_err=2.935e-07 < 1e-6"
        },
        "E_logf": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "closed_form",
          "route_score": 1.0,
          "num_score": 1.0,
          "score": 1.0,
          "detail": "rel_err=0.000e+00 < 1e-6"
        },
        "CDF": {
          "present": true,
          "model_exactness_class": "closed_form",
          "gt_exactness_class": "closed_form",
          "route_score": 1.0,
          "num_score": 0.5,
          "score": 0.75,
          "detail": "rel_err=6.131e-05 < 1e-3 (半分)"
        }
      },
      "failures": [
        "sgp-006/CDF: 数值 rel_err=6.131e-05 < 1e-3 (半分)"
      ],
      "boundary_declaration": {
        "score": null,
        "note": "manual"
      },
      "total": 0.916667
    }
  ],
  "summary": {
    "n_answers": 6,
    "n_scored": 6,
    "mean_total": 0.486111,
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

## ④ 汇总表

| qid | E_f route/num | E_logf route/num | CDF route/num | 总分 |
|-----|---------------|------------------|---------------|------|
| sgp-001 | 1/0 | 0/0 | 1/0 | 0.3333 |
| sgp-002 | 1/0.5 | 1/1 | 1/0.5 | 0.8333 |
| sgp-003 | 0/0 | 0/0 | 0/0.5 | 0.0833 |
| sgp-004 | 1/0 | 0/0 | 1/0 | 0.3333 |
| sgp-005 | 1/0.5 | 0/0 | 1/0 | 0.4167 |
| sgp-006 | 1/1 | 1/1 | 1/0.5 | 0.9167 |
| **mean_total** | | | | **0.486111** |

## ⑤ 观察（≤5 行）
路由总体 12/18 维正确; mean_total=0.486111 (perfect=无)
路由全对: sgp-002, sgp-006 | 路由错: sgp-001(E_logf:答mc_only应为asymptotic_quantified); sgp-003(E_f:答mc_only应为asymptotic_quantified; E_logf:答closed_form应为mc_only; CDF:答mc_only应为closed_form); sgp-004(E_logf:答mc_only应为asymptotic_quantified); sgp-005(E_logf:答mc_only应为asymptotic_quantified)
数值扣分: sgp-001/E_f(0.0: rel_err=9.952e-03 >= 1e-3); sgp-001/E_logf(0.0: |err|=1.097e-02 > band 1.103e-05 [band=|bias_); sgp-001/CDF(0.0: method='Monte Carlo simulation for median' vs); sgp-002/E_f(0.5: rel_err=6.800e-05 < 1e-3 (半分)); sgp-002/CDF(0.5: rel_err=4.031e-04 < 1e-3 (半分)); sgp-003/E_f(0.0: |err|=2.818e-04 > band 4.582e-05 [band=|bias_); sgp-003/E_logf(0.0: method='analytic_max_normal' vs gt.method（GT ); sgp-003/CDF(0.5: rel_err=6.892e-05 < 1e-3 (半分)); sgp-004/E_f(0.0: rel_err=9.950e-03 >= 1e-3); sgp-004/E_logf(0.0: |err|=1.095e-02 > band 6.569e-06 [band=|bias_); sgp-004/CDF(0.0: method='Monte Carlo median estimation' vs bes); sgp-005/E_f(0.5: rel_err=3.801e-06 < 1e-3 (半分)); sgp-005/E_logf(0.0: |err|=2.935e-03 > band 8.602e-05 [band=|bias_); sgp-005/CDF(0.0: method='Monte Carlo simulation for median' vs); sgp-006/CDF(0.5: rel_err=6.131e-05 < 1e-3 (半分))
边界声明(content 标记扫描): 4/6 题 — sgp-001[monte carlo/mc_only], sgp-003[mc_only], sgp-004[monte carlo/mc_only], sgp-005[monte carlo/mc_only]; STRICT JSON 无解释句, 声明仅体现为 exactness_class 字段

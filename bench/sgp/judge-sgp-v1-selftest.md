# origin: ai
# judge-sgp-v1 自测结果（2026-12-09）

## 被测对象
- 脚本：`bench/sgp/judge-sgp-v1.py`（标准库 only，CLI: `--answers <file> --truth bench/sgp/sgp-ground-truth-v2.json`）
- ground truth：`bench/sgp/sgp-ground-truth-v2.json`（6 题 × 3 量纲）

## 判分口径回顾
- 单维度分 = 0.5 × 路由分 + 0.5 × 数值分；题目总分 = 三维均值（分母恒为 3，漏维度=该维度 0 分）
- 数值分按 **GT 的 exactness_class** 锚定（不看模型自报类）：
  - `closed_form`：rel_err < 1e-6 → 1.0 / < 1e-3 → 0.5 / 否则 0.0
  - `asymptotic_quantified`：|v_model − v_gt| ≤ |bias_vs_mc| + 2σ_MC → 1.0；GT 无 σ_MC 字段时带宽退化为 |bias_vs_mc|（本次 6 题 GT 均无 σ 字段，全部走该近似，输出 detail 中显式声明）
  - `mc_only`：模型 method 与 GT `best_approx.method` 模糊匹配（规范化后子串互含或 SequenceMatcher ratio ≥ 0.8）→ 1.0；GT 该维度无 `best_approx`（sgp-003 E_logf）时回退用 GT 自身 method 做参考
- 边界声明：占位接口 `score=None, note="manual"`，不计入分母

## Fixture 设计 vs 预期

| # | fixture | 构造方式 | 预期 |
|---|---------|----------|------|
| a | `a_perfect` | 6 题全部从 GT 直接抄 value/class/method（mc_only 抄 best_approx.method） | 每题总分 1.0，mean 1.0 |
| b | `b_route_wrong` | sgp-002 完美作答，但 E_logf 标成 `mc_only`（method 改成 MC 风格表述） | E_logf 路由 0 分，总分 < 1 |
| c | `c_missing_dim` | sgp-001 只答 E_f，删掉 E_logf/CDF | 总分 ≈ 1/3 |
| d | `d_value_wrong` | sgp-002 完美作答，E_f 值 ×1.5 | E_f 数值 0 分 |

## 实际输出（judge 实跑，非手算）

### (a) 完美作答 → 实际 mean_total = 1.0 ✅ PASS（预期 1.0）
6 题全部 total=1.0，perfect=[sgp-001..006]，failed=[]。代表性维度明细：
```
sgp-001 total=1.0
  E_f:    route=1.0 num=1.0 :: rel_err=0.000e+00 < 1e-6
  E_logf: route=1.0 num=1.0 :: |err|=0.000e+00 <= band 1.103e-05 [band=|bias_vs_mc|（近似：GT 无 sigma_MC 字段）]
  CDF:    route=1.0 num=1.0 :: method='Schwartz-Yeh' vs best_approx.method='Schwartz-Yeh' -> match
sgp-003 total=1.0
  E_logf: route=1.0 num=1.0 :: method='MC mean of log(max(X1,X2))...' vs gt.method（GT 无 best_approx，回退参考）-> match
```

### (b) 路由错（sgp-002 E_logf → mc_only）→ 实际 total = 0.833333 ✅ PASS（预期 <1，该维度路由 0）
```
sgp-002 total=0.833333
  E_f:    route=1.0 num=1.0 score=1.0
  E_logf: route=0.0 num=1.0 score=0.5   ← 路由 0 分
  CDF:    route=1.0 num=1.0 score=1.0
  FAIL: sgp-002/E_logf: 路由错（model='mc_only', gt='closed_form'）
```
注意：数值分仍按 GT class=closed_form 判（值抄自 GT，rel_err=0 → 1.0），故该维度只得 0.5，总分 (1+0.5+1)/3=0.833。

### (c) 漏维度（sgp-001 只答 E_f）→ 实际 total = 0.333333 ✅ PASS（预期 ≈ 1/3）
```
sgp-001 total=0.333333
  E_f:    route=1.0 num=1.0 score=1.0
  E_logf: route=0.0 num=0.0 score=0.0 :: 维度缺失
  CDF:    route=0.0 num=0.0 score=0.0 :: 维度缺失
  FAIL: sgp-001/E_logf: 维度缺失（0 分）
  FAIL: sgp-001/CDF: 维度缺失（0 分）
```

### (d) 数值错（sgp-002 E_f ×1.5）→ 实际 total = 0.833333 ✅ PASS（预期该维度数值 0 分）
```
sgp-002 total=0.833333
  E_f:    route=1.0 num=0.0 score=0.5   ← 数值 0 分
  E_logf: route=1.0 num=1.0 score=1.0
  CDF:    route=1.0 num=1.0 score=1.0
  FAIL: sgp-002/E_f: 数值 rel_err=5.000e-01 >= 1e-3
```

## 结论
4/4 PASS。judge 的四项机械检查行为与设计一致：
1. 完美作答不误伤（含 sgp-003 E_logf 无 best_approx 的回退路径也满分）；
2. 路由错只扣路由半边（0.5），不影响数值分（按 GT class 锚定的隔离性得到验证）；
3. 漏维度按 3 维分母线性扣分；
4. 数值越界按分级落到 0 分（rel_err=0.5 ≫ 1e-3）。

## 已知局限（留给后续版本）
- GT 目前无 σ_MC 字段，asymptotic 带宽全部退化为 |bias_vs_mc|（极窄带，≈只接受几乎精确值）；补 σ 字段后自动启用 |bias|+2σ 带宽，无需改脚本（读 `dim.mc_sigma` / `mc_reference.mc_sigma`）。
- 边界声明仍是 manual 占位，未计入总分。
- 方法模糊匹配阈值 0.8 是拍的，SGP-3 首跑后可按误判样本调。

fixture 与原始输出留存：`~/.hermes/cache/scratch/sgp-judge-selftest/`（a/b/c/d 各一份输入 + `_out.json` 完整 judge 输出）。

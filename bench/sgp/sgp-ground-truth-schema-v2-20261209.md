# origin: ai
# benchmark ground truth v2 schema（2026-12-09）
# 动机: Gemini4 判决后量纲修正——旧 ground truth 只有确定性值，无法区分
#       "模型知道 E[f] 有闭式但 CDF 没有" vs "模型瞎猜"。
# 状态: schema 定稿，数值待 SV-1 回填（sv1-tier2-methods-comparison-20261209.md）

## 设计原则
1. **量纲分离**：每个随机量按 E[f] / E[log f] / CDF 三个维度分别给 ground truth，
   不再混在一个"答案"里。
2. **边界标注**：每个维度标 exactness_class ∈ {closed_form, asymptotic_quantified, mc_only}，
   这是"边界识别"能力的评测锚点——judge 可以机械检查模型是否选对了类。
3. **方法溯源**：closed_form 类必须给公式 + 前作引用（Duffin 1967 / Schwartz-Yeh 1982 /
   Dupačová 2010），asymptotic 类必须给偏差上界或 SV-1 实测 bias。

## JSON schema（每题一个 entry）

```json
{
  "question_id": "sgp-001",
  "expr_tree": "f = X1 + X2 + X3",           // 表达式树（AST 可解析）
  "param_dist": {"X1": "LN(0, 0.2)", ...},   // 参数分布
  "tier": 2,                                  // 路由器静态分析结果
  "routing_decision": "asymptotic",           // 期望路由
  "dimensions": {
    "E_f": {
      "exactness_class": "closed_form",
      "value": 1.234,
      "method": "linearity: sum(exp(mu_i + s_i^2/2))",
      "prior_ref": null                       // trivial 的标 null
    },
    "E_logf": {
      "exactness_class": "asymptotic_quantified",
      "value": 0.456,
      "method": "2nd-order delta",
      "bias_vs_mc": -0.0013,                  // SV-1 回填
      "prior_ref": "Dupačová 2010 Eq.19 (delta)"
    },
    "CDF": {
      "exactness_class": "mc_only",
      "value_at_c": {"c": 1.1, "p": 0.5},     // 锚点 (c, P)
      "best_approx": {"method": "Schwartz-Yeh", "bias_vs_mc": 0.004},
      "prior_ref": "Schwartz-Yeh 1982"
    }
  },
  "mc_reference": {"N": 2000000, "seed": 20261209},
  "source_file": "research/sv1-tier2-methods-comparison-20261209.md"
}
```

## judge 机械检查项（可自动判分）
1. **路由正确性**：模型给出的 exactness_class == ground truth 的（per dimension）
2. **量纲完整性**：模型是否对三个维度分别作答（漏维度=部分分）
3. **数值精度**：closed_form 类要求 rel_err < 1e-6；asymptotic 类要求落在
   |bias_vs_mc| + 2σ_MC 带内；mc_only 类只查方法选择
4. **边界声明**：模型是否显式说明"哪个量有闭式、哪个没有"（文字判读，judge 辅助）

## 题集构成（首批 6 题）
| id | 树 | tier | 考点 |
|----|----|------|------|
| sgp-001 | X1+X2+X3 | 2 | 三量纲全考（SV-1 主表） |
| sgp-002 | X1*X2/X3 | 1 | log 仿射精确闭式（Duffin 1967 对应物） |
| sgp-003 | max(X1,X2) | 3 | CDF 精确（ΠΦ）vs E 近似（Lien） |
| sgp-004 | X1+X2+X3（对称 μ） | 2 | 对称情形 delta 退化检查 |
| sgp-005 | X1*X2 + X3 | 混合 | 子树级路由（乘积子树 tier1 + 整体 tier2）——**路由器核心考点** |
| sgp-006 | flip 模型 t_i=f_i/r_i | 1 | idea53 存活资产实例（A 的 motivating example） |

## 待办
- [x] SV-1 数值回填 dimensions.*.bias_vs_mc ✅ done 12-09
- [x] sgp-002/003/005/006 的 MC 基准（同 seed 协议，可复用 SV-1 脚本骨架）✅ done 12-09
- [x] judge 脚本（机械检查 1-3 项，4 项走 judge 模型）✅ done 12-09 → `bench/sgp/judge-sgp-v1.py`（自测 4/4 PASS，见 `bench/sgp/judge-sgp-v1-selftest.md`）

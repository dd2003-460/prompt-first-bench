# origin: ai
# judge-v2 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 权重公式 | w_k = k·ln(k+1)/Σ；K=3/K=4 两组 |
| 臂 | S0/S3/A3/A4，nat n=25-30 / soc n=30 |
| judge | qwen3.8-27b strict prompt，连续 [0,1] 逐点打分 |
| 校准件 | m4-anchor-examples（3 anchor）+ rubric-v2-hardening（软→硬转化） |

## 操作化
- 6 二元点（7 个离散总分）→ 22 深度层级（245 个可能总分）。
- 软维度判据必须可写成计数/匹配规则才算"硬"。

# origin: ai
# budget-scan 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 预算档 | 150 / 300 / 719（K7 扫描）+ 原批 vs 重跑批（cache 共享 vs 独立检索） |
| reps | 3/档/批 |
| 域 | gpu（K7 era, 11-22~24） |
| 指标 | metacog（gap/post 分解）/ ss 分段拟合 breakpoint / 停止机制分布 / judge cov |
| 稳健性臂 | thr∈{0.65,0.7,0.8} / 嵌入模型替换 / gold 扰动 10% |

## 操作化
- 模块根脚本族 analyze_q9_budget_curves.py / analyze_q9e_scan.py / build_q9_units.py / rescore_q6.py / q6_719_*.py / q7_*.py / q9_*.py（原位登记）；data/q6-budget-scan*/ 两批原始数据。

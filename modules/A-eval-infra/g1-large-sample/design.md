# origin: ai
# g1-large-sample 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 臂 | S0（基线，本轮）/ A3（量纲纪律）/ A4（few-shot 示范） |
| 域 | nat（多步定量推导）/ soc（行为经济叙事） |
| reps | 30/臂/域 |
| judge | v3 judge + anti-cache perturbation |
| 数据源 | runs-prod/S0-{nat,soc}-r*.json |

## 操作化
- 统计脚本可重跑；六臂数据落盘 runs-prod/（module 外，experiments 侧）。

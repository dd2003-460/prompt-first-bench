# origin: ai
# tpr17 设计 — 控制变量矩阵

| 臂 | 含义 |
|---|---|
| canonical | 标准续跑（381→719 窗口） |
| null-control | 空对照（同窗口无干预） |
| verify-off | 关闭验证环节 |

- 每臂 3 rep；数据源 = experiments/stage-ablation/checkpoints/archive/budget-719-r1*/sm-gpu-{r1,r2,r3}（r1=L1 33 节点 / r2=L2 132 / r3=L3 381，同 seed 同 gpu 题）。
- 指标：t5_impact / deltamin / preflight / smoke_matrix。

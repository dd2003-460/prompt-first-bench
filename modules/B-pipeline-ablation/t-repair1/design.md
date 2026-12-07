# origin: ai
# t-repair1 设计 — 控制变量矩阵

| 臂 | 含义 |
|---|---|
| baseline | 无修复，rework 节点原样 |
| fixA | 仅 Fix-A |
| fixB | 仅 Fix-B |
| fixAB | A+B 同时 |

- 域 Q6，每臂 3 reps；事件级 angle/directed 分计；指标 n_rework/n_fixed/repair_rate/ci95(bootstrap)/per_rep/spread。
- 已知统计缺陷（预先写明）：节点级 bootstrap 把 rep 当独立样本 → 低估不确定性；rep_spread 超池化 CI 宽度一半时 TOST/显著性读法降权，以 rep 级方向一致性为准。

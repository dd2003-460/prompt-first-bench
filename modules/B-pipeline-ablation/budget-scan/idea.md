# origin: ai
# 单元: budget-scan — K7 预算扫描 + metacog 预算曲线 + 停止机制诊断

## 命题
decomp 树的"预算-质量"关系存在可测的拐点（sweet spot）：预算过低欠分解、过高过度分解；metacog（自我认识）指标沿预算轴的曲线形状可刻画 breadth-without-depth 的代价。停止机制（budget-wall vs depth-wall）是 rep 间变量，不是固定属性。

## 可证伪预言
- P1: 预算-得分曲线存在内部最优（非单调）——某预算档 ss（sum of squares 分段拟合）显著优于两端（若无内部最优 → 预算越多越好/越少越好，曲线结论作废）。
- P2: "独立检索必撞深度墙"不成立——重跑批中停止机制 rep 间不一致（若重跑批全 budget-wall → 原批 depth-wall 是偶发）。
- P3: 峰值位置对阈值/嵌入模型/扰动稳健（thr 0.65-0.8 与换嵌入模型下峰不移位 ±一档）。

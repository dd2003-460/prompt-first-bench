# origin: ai
# salpha-objective 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 目标函数臂 | v13-v17 纯 S_α（β=0，无冗余惩罚）vs v18+ S_α+β 罚项（β=3.0 默认） |
| 审计树 | r2-clean (117 节点) / r12-final (303 节点) |
| prior-art 通道 | arena agent（T51，SNOWBALL 滚雪球） |
| E 块设计 | 自写目标函数进回路 + contribution 方差感知（设计方案 v1，未实现） |
| 关联代码 | s5_state_machine.py classify_edge(~L250) / l1_frontier(~L708) / ObjectiveConfig(~L98) |

## 操作化
- 审计=纯计算（S_α 分量分解）；icl-hack 实验=data 内 β=0 臂 run（qid=gpu-beta0）；E 块=设计文档（实现前需 smoke test 验证 EA1/EA2）。

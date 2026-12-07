# origin: ai
# idea2-resume 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 臂 | A=从头跑 / B=--resume 续拆（checkpoint sm-gpu-r2, 122 节点） |
| reps | 3/臂（串行，A 在前 B 在后） |
| 题 | gpu 选型题（Q6 家族） |
| 指标 | wall_s（stdout 时间戳独立复算 + run.log 对账）/ 前缀逐字段比对（12 字段）/ judge_v1 total / L1 check |
| 已知混杂 | 两臂节点规模不同（A 316-435 vs B 401-411）+ 串行负载漂移 → wall time 不能干净归因 |

## 操作化
- scratch/idea2_prefix_compare.py（前缀比对）；idea2_2x2.py（模块根）；judge_v1.judge_run + l1_check。

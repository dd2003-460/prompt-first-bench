# origin: ai
# s8-pilots 设计 — 控制变量矩阵

| 维度 | S8B | S8E |
|---|---|---|
| 臂 | 掩码重建 / persona 质询 | S8E（+research_hook）vs 无钩子 |
| 题 | nat 单节点 + soc 二级层 | Q1+Q4 |
| reps | 3 | 2 |
| 模型/judge | 27b @8787 temp=0；同族 27b（仅相对有效） | 同左，temp=0.1 生成 |
| 指标 | M1/M4 + 成本 | M1/M4 + wall_s/tokens |

## 操作化
- 代码 scripts/s8b_pilot.py（GOLD 段含要点清单）；S8E 用 s8e_pilot.py。
- 数据 runs-s8b/*.json + summary.json。

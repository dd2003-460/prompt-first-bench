# origin: ai
# q9-memory-axis 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 设计文档 | research/q9-memory-axis-design-20261124.md（2026-11-24） |
| 关联代码 | ../scripts/score_e3_dual_track.py（双轨打分，E3 侧） |
| 关联脚本（B 侧，跨 module） | ../../B-pipeline-ablation/research/q9_correctness_adapter.py / q9_hierarchical_judge.py / q9_mech_level_scan.py |

## 操作化
- 记忆轴先设计后实现；实现走 q9 适配器（B 侧脚本），打分走双轨脚本（E 侧）。

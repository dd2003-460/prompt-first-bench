# Q8 跨域收敛曲线（形状参照，链条完成后补 8-run 终点）
# origin: ai (2026-12-17 round 25)
# 用途: Q8 8-union 判分完成后，对照此曲线判断 ensemble 增益是否域无关。

| 协议 | 分数 | 备注 |
|---|---|---|
| Q8 单 run r1 | 21/42 = 0.5000 | pernode-q8-holdout-r1.json |
| Q8 3-run union | 0.667 | pernode-q8-3union.json |
| Q8 8-run union | 待判分 | 链条 Phase 2（pernode-q8-8union.json） |

## 对照 T0 曲线
| 协议 | T0 | Q8 |
|---|---|---|
| 单 run | ~0.63-0.65 | 0.5000 |
| 8-run union | 0.9643 | 待判分 |

## 预判（决策框架对照）
- Q8 单 run 比 T0 低 0.13（0.50 vs 0.63）→ Q8 域更难（42 节点 vs 56，且部署域更专）。
- 若 Q8 8-union ≥0.9 → ensemble 增益域无关坐实（决策框架第一档）。
- 若 Q8 8-union 落在 0.7-0.9 → 机制部分域无关，需归因差距节点（第二档）。
- 若 <0.7 → ensemble 增益域特化嫌疑，0.9643 的 general 声明降级（第三档）。
- **关键**：Q8 3-run 已从 0.50→0.667（+0.167），增益曲线与 T0 同形（单 run 低 → union 爬升）。8-run 能否到 0.9 取决于 Q8 域的"低频随机 miss"占比是否够高。

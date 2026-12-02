# R6 测量仪器噪声实证（2026-12-02 23:15, Lead 核查）

## 事实（来源: oood-probe/ 日志与 JSON, 本轮读盘）

| 记分 | run | covered/gold_total | 备注 |
|------|-----|-------------------|------|
| r6b-score.log (r1) | sm-q2-r6b-r1.json | 30/24 = 1.25 | 同 run 第一次判分 |
| r6b-score-r2.log | sm-q2-r6b-r1.json | 14/24 = 0.5833 | **同一 run 第二次判分, 16 节点摆动** |
| bare-r1 (A) | sm-q2-bare-r1.json | 18/24 = 0.75 | A 臂 rep 1 |
| bare-r2 (A) | sm-q2-bare-r2.json | 23/24 = 0.9583 | A 臂 rep 2, 5 节点摆动 |
| r6c (C) | sm-q2-r6c-r1.json | 19/24 = 0.7917 | 单 rep |

## 结论

1. **仪器噪声下限 ≥ ±5 节点 (±20pp)**（A 臂两 rep 实测）；同 run 双判分显示可达 ±16 节点（judge 输出不稳定 + scorer 无去重/封顶, 30>24 是 covered_nodes 重复列出的伪影, 已被 r2 覆盖）。
2. **预注册判据 Δ>±8pp 低于仪器噪声下限** → R6 三臂差异（B≈0.58 vs A≈0.75/0.96 vs C≈0.79）全部落在噪声带内, **判决 = 测量无效（indeterminate）**, 不是"检索无效"的负结果。
3. 设计缺陷: 8pp 阈值立项时未实测 judge 噪声（假设 <8pp）。C13-C16 校准集（待 D 审）正好治这个, 但 R6 暴露了更急的 scorer 层缺陷。

## 修正动作（待 sub 收口后执行）

- scorer 加固: covered_nodes 按 gold_id 去重 + min(n, gold_total) 封顶（确定性修复, 防 >1.0 伪影）。
- judge 多 pass 中位数（≥3 次判分取中位）再算臂间 Δ, 或等 C13-C16 校准集落地后用校准 judge。
- R6 判决在 decomposition.md 记为 indeterminate + 上述修正, 不记为负结果。

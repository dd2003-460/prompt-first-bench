# T0 主线任务表（2026-12-03 更新）

| 任务 | 状态 | 依赖 | 读行 | 写行 | commits | 载体 |
|------|------|------|------|------|---------|------|
| T19 rework 响应质量（role 机制角色字段） | ✅ DONE 4839af132 | — | prompts.py:474, s5_state_machine.py _rework_contradiction | 回执 t19-receipt-20261203.md | 4839af132 | sub-27b+Lead 核验 |
| 无预算臂（D 指令: 惩罚冗余非预算） | ✅ DONE 212 节点/31.6min | T19 | s5_state_machine.py J_precision/J_stop | sm-t0-r5e-conv-nobudget.json | 待提交 | Lead 后台进程 |
| T20 necessary 过滤器校准（候选） | ⏸ 等无预算臂 | 无预算臂结果 | s5_state_machine.py:1463-1524 | 待定 | — | 待定 |

## T19 判决（同尺 44 节点）
- r1@44=22/44, r2@44=27/44, net +5（11 改善/6 退化）
- 2/3 浅层 miss 翻 hit（N-2 MFU 机制、N-3.2.4 有效带宽系数）
- 置信度中：树形状混杂（54 vs 45 节点）+ 单对 run + judge 噪声地板 ~14%（两次独立重判 6 节点分歧，net 稳健）
- role 字段保留

## 无预算臂关键观察（round 1）
- r1/r2 跑：round 1 放 3 杀 23（pass_rate≈11%）
- 无预算臂：round 1 放 20（pass_rate 高得多）
- **结论：necessary 过滤器松紧在 run 间大幅波动 = 冗余惩罚目前靠 LLM 随机松紧走，非稳定机制**
- 待跑完看：自由递归收敛节点数 + gold 覆盖 + 终止原因（STOP vs 安全阀 500）

## 无预算臂深度分布（跑完后补）
- 212 节点 level 分布：L1=4, L2=20, L3=55, L4=133
- 对比 r1（54 节点）：L1=6, L2=31, L3=3, L4=14
- **关键：增量集中在 L4（14→133），L1 反而 6→4。r1 被 40 预算掐在浅层，无预算臂穿透后递归确实往下长了**
- 这是"能不能递归分解"的直接证据：能，且无预算时深层（L4）是主要增量
- 终止原因：max_depth=4（与 gold 树最大深度一致），非自然收敛；stop 时 gain 仍 0.881
- 待 goldcov judge 出覆盖数后收口（212 节点 vs 44 gold 的"低估 vs 膨胀"之争 = gap G-02）

## T20 立项条件（无预算臂出来后）
- 若无预算臂收敛节点数 >> 44 且覆盖显著高于 27/44 → 预算顶是主因，T20 降级
- 若覆盖仍卡在 ~27/44 → necessary 过滤误杀/分解方向性是主因，T20 升 top-1
- 探针：被 necessary 过滤器杀的候选落盘（加一行 logging）+ gold 对照

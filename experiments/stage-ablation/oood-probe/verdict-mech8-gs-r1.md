# Verdict: mech8-gs-r1 (sm-t0-mech8-gs-r1.json) — 2026-12-12

## 结论: ACCEPT (I∧V∧等式 全过; Q 层 0.673 = r4 水平)

## 运行事实
- arm=t0_mech8_gs, cfg={max_nodes:160, max_depth:6, use_general_stages:TRUE, mech8-maxnodes160}
- 第一个 general_stages=True 臂 (质疑/清洗/反思注入 + 跨阶段回退), 运行时 assert 守卫通过
- n_nodes=160, final_state=rework, wall=1150.5s (比 r5 的 2350.7s 快一倍), exit 0
- 层级分布 L1=4/L2=15/L3=43/L4=98

## V 层 (check_decomp_validity.py)
- V1-V6 全过 (160节点, L1-L4全覆盖, L1扇出4, verified 89/160=0.56, Jaccard 0.065)

## 等式层 (verify_numeric_claims.py)
- 含数值声明 56 节点 (r5=89), 显式等式 2 处 (r5=10)
- 闭合不一致 1 处 (r5=7): N100 4096*2*2=16384=16MB 但 claim 写 100MB
- 量级越界 3 处: N178-180 mem_gb=0.004 (KB 级值误标 GB, 轻微)
- **关键信号**: 内联计算病 (r4/r5 的分解-求解焊死) 从 7 处降到 1 处,
  数值声明节点 89→56 — 与 D 12-12 分解定义 (数字只在叶子, 中间纯符号) 方向一致

## Q 层 (score_per_node_judge.py, gold 指纹四臂一致, 可比)
- 覆盖 35/52 = 0.673

## 趋势 (同族 judge, 仅跨 rep 相对有效, 绝对值不对外宣称)
| 臂 | 配置 | 覆盖 | 闭合错 | 数值节点 |
|---|---|---|---|---|
| r1 | mech8 基线 | 0.596 | - | - |
| r4 | mech8 重复 | 0.673 | 7 | 89 |
| r5 | mech8 重复 | 0.635 | 7 | 89 |
| r6 | mech8+general_stages | 0.673 | 1 | 56 |

## 解读 (诚实边界)
- 覆盖率: r6=0.673 与 r4 持平, 未超过 — general_stages 对 gold 覆盖中性
- 但 r4/r5 波动幅度 0.635-0.673 (±0.04) 说明单 rep 噪声不小, 0.673 vs 0.673
  不构成"提升"也不构成"下降"的证据 (n=1/arm, 无 CI)
- 结构纪律: 内联计算 7→1 是 general_stages 的真实可辨信号 (方向符合 D 分解定义),
  但同样 n=1, 需 r6 第二 rep 确认
- 自指环声明: 89 verified 中 54 含数值无显式等式, 属自报标签

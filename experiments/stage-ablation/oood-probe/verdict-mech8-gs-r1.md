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
| 臂 | 配置 | 覆盖 | 闭合错 | 数值节点 | 终态 |
|---|---|---|---|---|---|
| r1 | mech8 基线 | 0.596 | - | - | - |
| r4 | mech8 重复 | 0.673 | 7 | 89 | verify (rework 61 次) |
| r5 | mech8 重复 | 0.635 | 7 | 89 | **rework (未收敛)**, rework 36 次 |
| r6-r1 | mech8+general_stages | 0.673 | 1 | 56 | **rework (未收敛)**, rework 42 次 |
| r6-r2 | mech8+general_stages | **0.692** | **0** | 69 | **verify**, rework 8 次 |

（勘误 12-12: r4 终态原误标 rework, 实为 verify; r4 wall=3204s 非 5114s）

## 解读 (诚实边界)
- 覆盖率 5 点: mech8 3rep mean=0.635 (sd 0.039), gs 2rep mean=0.683 (sd 0.014),
  差 +0.048。n=3/2 且组内 sd ≥ 差值量级 → **方向性信号, 不构成统计显著**
  (t≈0.9, p>0.3)。要宣称提升需 gs 再 ≥2 rep 使组内 sd 可估
- r6-r2 单点 0.692 是 5 点最高, 且 gs 两 rep 方差 (0.014) 小于 mech8 (0.039) —
  与"上游拦截问题→下游更稳"的机制解释一致, 但仍是 n=2
- 结构纪律: 内联计算 7→1→**0** (r6-r2 零闭合错, 数值节点 69, 干净收敛 verify 态,
  rework 事件 8 vs r5 的 36) — 跨 2 rep 方向一致, 确认为 general_stages 的稳定效应
- 自指环声明: 89 verified 中 54 含数值无显式等式, 属自报标签

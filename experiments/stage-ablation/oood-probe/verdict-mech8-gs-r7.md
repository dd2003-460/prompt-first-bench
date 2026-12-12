# Verdict: mech8-gs-r7 (sm-t0-mech8-gs-r7.json) — 2026-12-12

## 结论: 有效分解 (V 层全过); 核心信号 = closure gate rework 修复率 14% (vs 历史 angle rework ~6%)
## 但 5/6 闭合错是"公式形式本身错", closure gate 抓不住 → 正是 T37 树级闭合要消灭的模式

## 运行事实
- arm=t0_mech8_gs, cfg={max_nodes:160, max_depth:6, use_general_stages:TRUE,
  use_formula_gate:TRUE, use_closure_gate:TRUE, use_structure_gate:FALSE}
- **第一个带机械 hook 在环内的臂** (T26 公式存在性门禁 + T36 闭合等价门禁)
- n_nodes=160, final_state=verify, wall=2342.8s, exit 0
- 层级分布 L1=4/L2=18/L3=50/L4=88
- 注: r7 跑的是 --hooks (T36 节点级闭合), 不含 T37 树级闭合 (--structure)。
  T37 是本轮新增 (commit 164076923), 由 r8 (--hooks --structure) 验证。

## V 层 (check_decomp_validity.py)
- V1-V6 全过 (160节点, L1-L4全覆盖, L1扇出4, verified 95/160=0.59, Jaccard 0.059)

## 等式层 (verify_numeric_claims.py)
- 含数值声明 90 节点 | 显式等式 12 处 | 量级 flags 1 | **闭合不一致 6 处**
- 6 处闭合错全在 FLOPs/电力公式:
  N41 (Prefill FLOPs, 比 1.7e10) / N46 (电力修正, 比 0.00) / N108 (Attn FLOPs, 比 488)
  N121 (AI_total, 比 0.01) / N122 (FFN FLOPs, 比 1e17) / N123 (Attn FLOPs, 比 594)
- **关键**: 这 6 处是"公式形式本身写错"(系数错/漏因子/单位错), 不是"算值≠写值"。
  closure gate 的判据是"机械算出的值 vs claim 写值", 对"公式形式错"无能为力——
  因为公式错了, 算出来的值本来就不对, gate 只会 flag 但 LLM 重算还是错。

## rework 层 (r7 核心信号)
- rework_events 共 31: closure_rework 7 / t26_formula_rework 7 / 其他 17
- **closure_rework 修复率 1/7 = 14%** (N113 KV Cache 读取量修好)
- 对比历史: r5/r6 angle rework 修复率 ~6% (36/42 次全是换检索词重搜, 对算术错无效)
- **结论: 具体反馈(机械证据注入)把修复率从 ~6% 拉到 14%, 约 2 倍** (样本小 n=7, 方向对)
- 但 6/7 失败 = 公式形式错, LLM 拿到证据重算也救不了 (不知道正确公式该长什么样)
- t26_formula_rework 0/7: 公式存在性门禁抓到的 7 个"无公式"节点, rework 后仍无公式

## Q 层 (score_per_node_judge.py)
- [待补] r8 跑完后 8787 空闲时补 (避免与 r8 抢 LLM 拖慢 T37 验证实验)
- 预期口径: gold 指纹四臂一致, 覆盖分 35/52 量级 (r1=0.673)

## 趋势 (同族 judge, 仅跨 rep 相对有效)
| 臂 | 配置 | 闭合错 | 数值节点 | rework修复率 | 终态 |
|---|---|---|---|---|---|
| r1 | mech8 基线 | - | - | - | - |
| r4 | mech8 重复 | 7 | 89 | ~6% (angle) | verify |
| r5 | mech8 重复 | 7 | 89 | ~6% (angle) | rework 未收敛 |
| r6-r1 | +general_stages | 1 | 56 | ~6% (angle) | rework 未收敛 |
| **r7** | **+hooks (T26+T36)** | **6** | **90** | **14% (directed)** | **verify** |

## 对 T37 的指导
r7 数据完整支持 T37 方向:
1. 具体反馈有效 (14% vs 6%) → T37 树级闭合的 rework 也应带具体组装证据
2. 但 5/6 闭合错是公式形式错, 节点级 closure gate 治不了 → 必须从源头消灭
   (不让 LLM 写复杂公式, 只标 父=子A*子B, 机械层组装) = T37 树级闭合
3. r8 (--hooks --structure) 验证: 树级闭合能否把那 6 类 FLOPs/电力公式错从源头干掉

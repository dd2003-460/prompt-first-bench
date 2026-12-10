# OOD Probe 实验路线图（2026-12-01 整理）

# origin: ai

背景：oood-probe 目录积累 55 个脚本，口径各异，路线混乱。本文件是路线骨架，
详细盘点（孤儿脚本/废弃判定）由 sub 产出 script-inventory-20261201.md。

## 主路线（T0 判别性 autoresearch bench）

当前活跃，v5 已收口（10/10，判决见 v5-results-20261201.md）：

| 脚本 | 角色 |
|---|---|
| ruler/score_per_node_judge.py | 判分器（per-node LLM judge，当前尺子；语义层 31/52 节点） |
| ruler/mech_predicate_layer.py | 机械谓词层（零噪声，21/52 存在/数值/结构类节点，字段优先读 formula） |
| aggregate-t0-v4.py | 聚合器（版本感知 v4/v5，敏感性剔除） |
| run_t0_bare.py / run_t0_closure.py | 臂：bare / closure |
| r5a_rework_agent.py / r5c_rework_contradiction.py / r5e_rework_compute.py | 干预臂：后处理agent / 带宽矛盾 / 计算矛盾 |
| noisefloor-run.py | 噪声底估计 |
| inventory_prompts.py | prompt 清单 |

## OOD 电池（Q10-Q15 迁移，子项⑦）

| 脚本 | 角色 |
|---|---|
| run_q2_bare/closure.py, score_q2_bare/closure.py | Q2 双臂 |
| run_q17_bare.py, score_q17_bare.py | Q17 |
| run_k3_hw3.py, launch_k3.py, watch_k3.py | K3 硬件三臂 |
| run_s1_sm.py, run_v1_sm.py, run_oood_sm.py | S0/S1 气象域 |
| run_d4*.py, run_a2_d4.py, run_*_baseline.py | d4 系列 + 基线 |

## 遗留探针（历史实验，口径不一，多数已结案）

score_gold_coverage(+baseline).py, score_m3.py, score_p2(+param).py, score_k4a.py,
aggregate-n5-hitrates(-v2).py, idea53-scorer*.py(4), variance_probe.py,
m2a_variance_probe.py, trigger_probe_v2.py, granularity_probe.py,
o3-surprisal-weighted.py, extract_baseline_preinjection.py, d4*_excerpt.py(3),
audit_pass.py, s3_audits.py, smoke_v1.py, detach.py

## 规则

1. 新实验只允许引用「主路线」脚本；引用遗留脚本必须先读其口径定义。
2. 废弃判定标准：无对应输出文件 或 所属实验已结案且结论已落盘 → 移 archive/（不删）。
3. 判分器只有一个：score_per_node_judge.py。其他打分脚本不得用于跨 run 比较。

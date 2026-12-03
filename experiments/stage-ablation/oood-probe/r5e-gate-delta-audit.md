# R5E gate delta 节点盲审（2026-12-03）

# origin: ai

## 背景
r5e-gate-step3-score.json 判 `pass: false`（prod-seeded L4 4/6 < exp 6/6），但 step2 主判据（人工 5 概念）两臂均 5/5。
本审计回答：exp 有 prod 无的 9 个 gold 节点，到底是 prod 真遗漏还是 judge 措辞匹配噪声？
（方法=Gemini 交叉验证建议的 delta-node blind audit rubric；两臂全 claim 人工比对。）

## 数据源
- prod: sm-t0-r5e-prod-seeded-r1.json（55 节点）
- exp:  sm-t0-r5e-r1.json（55 节点）
- gold: pfb/bench/rubric-v3/ablation/gold-tree.md（37 节点）

## 逐节点判定

| gold 节点 | gold 主张 | 生产臂 | 实验臂 | 判定 |
|---|---|---|---|---|
| N-2 | 原始产出速率 λ_raw [task/h] | N2+N11 语义覆盖（有效任务成本口径/吞吐分母修正） | 无显式 task/h | 两臂均无显式，judge exp hit=语义拉伸 |
| N-3 | λ_raw split（=3600/t_task） | 同上 | 无显式 | 同上 |
| N-3.1 | prefill 时间 40.1% | N15 有 prefill/decode 计算量分解（0.09×64K vs 1×64K），无 40.1% 时间占比 | 无 40.1% | 部分覆盖，两臂均无时间占比 |
| N-3.1.3 | MFU | 无显式 MFU | 无显式 MFU | 两臂均无，judge exp hit=语义拉伸 |
| N-3.1.3.1 | SM 占用率 | **N12.1/N13.1/N14.1 明确有**（SM 活跃周期占比/SM Occupancy） | 有 | **judge 漏配 prod** |
| N-3.2 | decode 时间 59.9% | N15 有 decode 计算量，无 59.9% | 无 59.9% | 部分覆盖，两臂均无时间占比 |
| N-3.2.2 | 每流 KV 字节 | **N7 明确有**（单流 KV 峰值 2.048 GB） | 有 | **judge 漏配 prod** |
| N-3.2.4 | 有效带宽系数 η_bw | **N12.2/N14.2 语义有**（内存子系统有效带宽利用率） | 有 | **judge 漏配 prod** |
| N-3.2.4.2 | L2 命中率 | **N12.4/N14.5 明确有**（L2 Cache 命中率） | 有 | **judge 漏配 prod** |

## 结论
- 9 个 delta 中 **4 个 = judge 漏配生产臂**（prod 树里明确存在，judge 未匹配）
- **5 个 = 两臂均缺**（judge 给 exp 的 hit 是语义拉伸，非 exp 独有）
- **0 个 = prod 独有真遗漏**
- → gate FAIL 主因确认为同族 judge 措辞匹配方差（G08 直接证据）
- 附带：两臂共同缺口 = 显式时间占比（40.1/59.9%）、λ_raw 口径、显式 MFU——这是 agent 侧真缺口，与 judge 无关

## 对 gate 判据的推论
step3 的 `pass` 字段用同族 judge L4 计数判决，与 step2 主判据（人工 5 概念）自相矛盾。
gate 过/不过应以主判据 + delta 盲审为准，同族 judge 计数仅作诊断。

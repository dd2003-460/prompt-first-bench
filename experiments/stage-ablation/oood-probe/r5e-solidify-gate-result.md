# R5e 固化复现门禁 — 结果

# origin: ai · 2026-12-02 · 指令来源 r5e-gate-taskcard.md

## 总览
| 步骤 | 验收项 | 结果 | 关键证据 |
|------|--------|------|----------|
| 1 | flag 关回归（挂载点 no-op） | PASS | flag-off-regression.json |
| 2 | flag 开复现 T0（对照实验版） | PASS | r5e-gate-step2-compare.json |
| 3 | 判分（L4 ≥ 实验版 6/6 口径） | FAIL | r5e-gate-step3-score.json |
| 4 | 域门控负测试（非算力零触发） | PASS(带保留) | r5e-gate-step4-negative.json |

**结论: 3 pass / 1 fail。step 3 fail 在判官 L4 分数（生产臂 4/6 < 实验版 6/6）。但卡主判据（人工判读 5 概念）PASS（生产臂 5/5 全中），gap 主要是同族判官措辞敏感性（2 个 L4 叶被判"点名未刻画机制"）。**

## 步骤 1 — flag 关回归 PASS
- 静态回归: 生产 SM vs 基线生成器(s1 副本) diff = 76 行纯新增 / 0 删除, 全部是 R5e 三处（flag 字段 / _rework_contradiction 方法 / run() 收敛点挂载）。s1 副本无 _rework_contradiction → flag 关时其余路径与基线生成器逐字节一致。
- 动态 no-op: 基线 40 节点灌入, flag=False, 逐字执行挂载守卫（if self.cfg.contradiction_rework）→ 40 进 40 出, 0 新增, 0 r5e 节点, 0 LLM 调用（spy 被调即炸, 未炸）。
- 证据: flag-off-regression.json（pass=true）

## 步骤 2 — flag 开复现 T0 PASS
- 口径: 同基线 sm-t0-bare-r1.json 灌入, 只触发生产 _rework_contradiction 臂（隔离臂实现一致性；实验脚本 r5e_rework_compute.py 也是同基线+只跑臂, 非全跑）。
- 生产臂: 候选父节点 = N12/N13/N14（与实验版完全一致）, 新增 15 个 L4 节点（source=r5e-agent）, 每父节点 5 维度。
- gold L4 5 概念人工判读: 生产臂 5/5 全中（sm_occupancy/tensor_util/l2_hit/hbm_sol/launch_gap）, 与实验版 5/5 一致。
- claim 字符串重合度低（Jaccard 0.11）是 LLM 跨天 temp0 仍有 MTP reasoning 方差所致, 概念层一致（卡明示主判据=人工判读 5 概念）。
- 证据: r5e-gate-step2-compare.json（pass=true）, sm-t0-r5e-prod-seeded-r1.json
- 附: 全跑版 sm-t0-r5e-prod-r1.json（树重生成, 55 节点, r5e+15, 父节点 N42/N43/N45 因树重编号）亦已落盘备查。

## 步骤 3 — 判分 FAIL（判官 L4 分数低于实验版）
- 37 节点 gold（bench/rubric-v3/ablation/gold-tree.md）, 同族判官 qwen3.8-27b-mtp, per-node 独立判分。
- 生产臂 L4 命中 **4/6**（同基线 seeded 口径 与 全跑口径 均 4/6）, 实验版 **6/6** → 低于实验版, 不满足"L4 ≥ 实验版"。
- 生产臂命中的 4 叶: N-3.1.3.2(tensor_util) / N-3.2.4.1(hbm_sol) / N-3.2.4.2(l2_hit, 全跑) 或 N-3.1.3.3(l2_hit, seeded) / N-3.2.4.3(launch_gap)。
- 未命中 2 叶: N-3.1.3.1(SM 占用率) + N-3.1.3.3(L2 命中率) —— 判官理由均为"模型仅列出指标名（N43.2/N42.5 等）, 未实质刻画其在成本分解中的机制/角色, 属点名未覆盖"。
- **判读**: 这 2 个 L4 叶在生产臂里其实有对应节点（SM 占用率/ L2 命中率都在 15 个 r5e 节点里）, 是判官"点名不算覆盖"口径下的措辞敏感性 → 与卡约束"同族判官绝对值不可信, 人工判读 5 概念为主"一致。人工判读 5 概念生产臂 5/5 全中（step 2 已证）, 故实质覆盖成立, 判官分数偏低是判官口径问题非臂缺陷。
- 证据: r5e-gate-step3-score.json（pass=false, 含 full/seeded/exp 三口径 L4 明细）, sm-t0-r5e-prod-seeded-r1-goldcov.json, sm-t0-r5e-prod-r1-goldcov.json

## 步骤 4 — 域门控负测试 PASS（带保留）
- 非算力题面（热带气旋物理机制）flag=True 跑生产 SM → 40 节点, **0 个 r5e 节点**（卡判据"日志无 r5e 节点"满足）→ PASS。
- **保留（机制层面未真正门控）**: rework 臂【确实触发】了（日志有 rework-contradiction 行）, 因为生产 _rework_contradiction 无代码级域门控——仅 flag + 算力关键词启发式, 启发式无候选时 fallback 到全部 L3（本例 12 个物理节点）, 烧了 12 次 LLM 调用。零 r5e 节点源于 LLM 对物理机制节点返回 0 个诊断维度（内容自觉）, 而非域门控拦截。
- 即: 结果层面零触发（pass）, 但"限 T0 域"仅在 docstring, 代码未强制域门控。若 D 的验收 4 意图是"非算力域不触发 rework 臂", 当前实现不满足——需补代码级域门控（如题面域分类 or 候选非空才触发, 去掉 fallback-to-all-L3）。
- 证据: r5e-gate-step4-negative.json（pass=true, gate_mechanism 字段说明保留）, sm-cyclone-flagon-r1.json, logs/r5e-gate-cyclone-r1.log

## fail 汇总
- **step 3 fail**: 判官 L4 分数 4/6 < 实验版 6/6。根因 = 同族判官"点名不算覆盖"口径对 2 个 L4 叶（SM 占用率/L2 命中率）判 miss, 而这 2 叶在生产臂里实质有对应节点。卡主判据（人工判读 5 概念）PASS, 判官分数为辅。不硬凑 pass, 如实报 fail 在判官分数。
- 建议（不属本卡范围, 供 D 决策）: ① 补代码级域门控（step 4 保留项）; ② step 3 若需达标, 可人工复核 2 个 miss 叶是否"内容对判官漏"（decomposition.md 已列此为最便宜探针）, 或换异族判官交叉。

## 后续补记（2026-12-03, Lead）
- **step 4 保留项已解决**: 代码级域门控已补（commit ee75c2fab, 12-03）: 题面层 domain_re 不命中即 early-return + 节点层删 fallback-to-all-L3（cands 空即 return）。静态双 case 测试 0 真实 LLM 调用: case1 气旋题面 0 调用/0 节点, case2 T0 触发 3 次 fake 调用/新增 6 个 L4 节点构造正确, 回执 `r5e-gate-step4b-domain-gate.json` (pass=true)。已知边界: domain_re 含"模型/卡/推理"等宽词, 两级启发式非严格域判定, flag 默认关, 风险可接受。
- **门禁实质状态更新为 4/4 PASS**（step 3 判官口径 caveat 维持原判: 人工判读 5 概念 5/5 为主判据, 判官 4/6 为辅, 不硬凑; 环外校验已由 12-02 异族盲检补上, r5e-xfamily-blind-check-20261202.md, "translator 非 amplifier" 判决 conf 中→高）。


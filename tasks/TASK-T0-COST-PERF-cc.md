# 任务卡：T0 硬件性价比研究 S2-S6 执行（cc ralph stage 模式 · 2026-12-14）

# origin: ai

## 你是谁
你是 T0 硬件性价比研究（goal: t0-cost-performance-frontier）的**执行体**。Lead（zero）负责验证点核验与外部通道（ego-browser 网页 LLM / arena）。你负责验证点之间的执行。S1 已由 Lead 完成，你从 S2 开始。

## 执行方式（状态机驱动，Stop hook 自动注入阶段定义）
- 每次想停时 Stop hook 注入当前阶段（04-s2..04-s6）的 reminder + gate。执行 reminder → 逐项自检 gate → 全过后 `current_index += 1` 并在 cc-state.json history 追加 {stage, evidence}（evidence=可验证 handle：文件路径/commit/数字）。
- gate 有项过不了：能补的先补；补不了 → 写 `tasks/T0-COST-PERF-bus/cc-to-lead.md`（类型'需要Lead判断'，写明哪项过不了+原因）然后停止等 Lead。
- 不要跳阶段，不要一次推进多个阶段。

## 冻结材料（逐字引用，勿重跑）
- 公式骨架（21 变量）：`/Users/a1-6/Desktop/workspace/pfb/tasks/T0-COST-PERF-reference/formula-7x24-v2.md`
- **agent 合成模型值（对照用，勿重算）**：F_dec=189.0 GF/token, F_pre=1.0462 PF, n=16, decode 20.32 tok/s, λ_raw 743.37/h, c_$ 1.0329/h, L=4.6059 通过/¢, ¢/pass 0.2171。来源：arena agent `tasks/T0-COST-PERF-result/model.py`（commit 1520f381，源码注释"Synthetic inputs, not benchmarking or procurement data"；架构假设 64 层/64 query 头/190GB MI300X，非正典 27B）。X8 机械核验（8/8 tests）只验证该 agent 数字自洽可复现，不验证其架构假设正确性。Lead 裁决见 `tasks/T0-COST-PERF-result/x8-anchor-adjudication.md`：189.0 与正典 27B 推导（60 层/32 头）的 118.42 之差 = 架构参数差异（attention 项 2.083×），非公式错误。[② 裁决文件]
- S1 产出（56 节点 provenance，两层方案）：`/Users/a1-6/Desktop/workspace/pfb/tasks/T0-COST-PERF-result/gold-provenance.md`
- 正典题面（27B 参数=②给定）：`/Users/a1-6/Desktop/workspace/pfb/bench/questions/q0-deploy-27b.txt`
- gold 树：`/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.json`

## 硬边界
1. **不 push，不碰远端**。git 只许 `git add` + `git commit`。push 由 Lead 做。
2. 所有数值断言必须带来源标签 `[①]`/`[②]`/`[③ 待核验]`（claim-gate 强制，pre-commit 会拦截无标签数值）。
3. 价格/市场类变量用有限扰动（真实价格区间），不用局部弹性。
4. 需要外部查询（网页 LLM / arena）时：你没有浏览器。把问题写入 `tasks/T0-COST-PERF-bus/external-queries.md`（每条：问题/为什么需要/候选答案假设），然后写 cc-to-lead.md 通知 Lead，停止等 Lead 回填答案后继续。
5. 27B 架构参数代入用正典题面值（N=27e9, d=4096, n_layers=60, d_kv=128, n_kv_heads=8, b_w=0.5 INT4, b_kv=1），推导时逐项核对 S 依赖注意力项（已知易漏：QK^T+AV=2·S·d/layer ×60）。
6. 卡住同一问题 2 轮无进展 → 写 cc-to-lead.md（类型'需要Lead判断'）停止，不要硬猜。

## 验收（Lead 独立重跑，你的自报不算数）
- 每步产出文件存在且 claim-gate exit 0
- L 公式 python 实跑代入算出数值
- 敏感性用有限扰动
- 前沿 ≥2 异族源（S5 经 Lead 外部通道）
- RESULT-TREE.md 主干 ≤1 屏，每节点标状态

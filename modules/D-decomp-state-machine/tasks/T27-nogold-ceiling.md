# T27 无 gold 架构的 gold 复现上限测量与瓶颈干预

> origin: ai · 2026-12-25 · D 指令："那按照没有gold的呢设计的最先进的架构能建模到哪，能复现gold多少节点，可以让你定这些验收标准设置goal吗"
> 立项依据：T26 CLOSED（可控性证明）+ realtask-purellm n=3 基线（12-25）+ S86（无 gold 自指环可被 Goodhart hack）+ S87（结构项机械判据无 gold 仍有真值）

## 为什么立这个 goal（病根）

T26 证明了分解系统的深度和覆盖**可控**（两个旋钮单调有效 + 正交）。但 T26 的覆盖旋钮用了 gold 反馈（G4 driver），是 Scenario A（gold-matched evaluation）。D 问的是 Scenario B：**无 gold 的真实调研任务**，架构能建模到哪、能复现 gold 多少。

realtask-purellm n=3 给出了第一个数据点（12-25）：
- 稳定复现率（3/3 rep 都覆盖）= **7/52 = 13%**
- 最佳单 rep（r3，160 节点）= 28/52 = 54%
- 并集（至少 1 次）= 32/52 = 62%
- 从未覆盖 20/52，**17 个在 d3-d4**（微架构机制层：MFU、GEMM/非GEMM 拆、gather stride、L2 驻留、batch 交叉点）

两个正交轴决定上限：
1. **展开量轴**（随机 44↔160）：fanout 激进度，由哪堵墙先撞决定（深度墙 max_depth=6 vs 预算墙 max_nodes=160）
2. **机制深度轴**（d3-d4 盲区）：gate 参数化知识极限（S86 unknown-unknown——gate 只能想到它能想到的例外，d3-d4 微架构机制超出参数化知识）

本 goal = 测量上限 + 归因瓶颈 + 对瓶颈轴做单变量干预验证。

## 五字段

【目标】测量无 gold 纯 LLM loop 架构对 canonical gold 的**稳定复现上限**，归因瓶颈轴（展开量 vs 机制深度），并对瓶颈轴做**单变量干预**验证能否提升稳定复现率。完成后给出"无 gold 架构能建模到哪"的定量答案。

【阶段】D-decomp-state-machine 模块。T26 CLOSED，本 goal = T27。完成后端点明确：**不再加新干预臂**；跨题泛化（q0 之外的题）入 IDEA-INDEX 排队。

【SOP 索引】pfb 六阶段（本 goal 实验为主：03 行动分解 → 04 执行验证 → 04.5 反方复核）；实验产物走 skill `experiment-result-contract`；判分锁 judge 版本 + gold 哈希（三哈希）。

【验收标准】（全部机器可查；n≥3；judge=同族 27b temp0；gold=bench/gold/tree.json @011367e12 52 节点）

| 项 | 判据 | 基线（已有数据） |
|---|---|---|
| A1 稳定复现率基线 | n=3 rep，3/3 都覆盖的 gold 节点数 / 52（同族 judge temp0，批次判分，每批 14 节点） | **7/52 = 13%**（realtask-purellm r1/r2/r3，12-25） |
| A2 瓶颈归因 | 从未覆盖节点的深度分布 vs gold 总深度分布，Fisher 精确检验 p<0.05 = 深度相关盲区（非随机） | 20/52 从未覆盖，17/20 在 d3-d4（gold 总 37/52 在 d3-d4）→ 待正式检验 |
| A3 干预有效性 | recon→gate 单变量干预（gate prompt 注入 _recon_cache 检索弹药）：n=3 rep 稳定复现率 ≥ 基线 + 5pp（7/52 → ≥10/52） | 基线 7/52 |
| A4 硬门禁 | 所有干预轮 LEAK-SCAN CLEAN；gold/judge 哈希与锁定值一致；recon 注入不引入 gold 内容（题面效度检查） | T26 门禁复用 |
| A5 交付 | 上限矩阵表（轴×干预×rep）+ 瓶颈归因（Fisher 检验 p 值）+ 干预效果（Δ稳定复现率）+ 上限估计（"无 gold 架构稳定复现上限 ≈ X%"）落盘 | — |

【失败降级】
- A3 干预不提升复现率（Δ<5pp）→ 结论"瓶颈在 gate 参数化知识极限（S86 unknown-unknown），recon 弹药不足以突破 d3-d4 盲区，无 gold 架构稳定复现上限 ≈ 13%"（有效结论，goal 仍完成）
- A2 Fisher 检验 p≥0.05（盲区非深度相关）→ 重新归因（可能是 fanout 随机性主导），A3 干预目标改为展开量轴（balanced frontier）
- 模型服务挂了 → 等恢复续跑，不重跑已完成 rep

## 干预设计（A3 单变量）

**变量**：gate prompt 是否注入 `_recon_cache`（检索弹药）
- 基线臂（已有）：gate prompt = parent claim + child claims only（纯参数化知识）
- 干预臂（新建）：gate prompt = parent claim + child claims + `_recon_cache`（检索弹药）

**实现**：
1. `layer_gate.tpl` 加 `@@recon_block@@` 占位符（默认空串 = 行为不变）
2. `prompts.py` fallback 同步（S82）
3. `s5_mixins.py::_layer_gate_verdict` 传入 `self._recon_cache`（L1 已填好，gate 时刻可得）
4. 新 runner `run_realtask_recongated.py`：与 `run_realtask_purellm.py` 仅差 recon→gate 一处

**单变量纪律**：只改 gate 信息源，不改 gate 判据（正交性/完备性/实质性门槛全部不动）、不改 fanout、不改深度墙/预算墙、不改 verify。

**为什么选 recon→gate**：
- 直接针对瓶颈轴（d3-d4 盲区 = gate 想不到微架构机制 → 给它检索弹药让它能想到）
- 仍是"无 gold"（recon ≠ gold，检索结果是外部知识但不是固定参照物）
- 实现成本低（模板占位符 + 一个字段传入，~20 行）
- 不引入新 LLM 调用（recon 已在 L1 跑过，gate 只消费缓存）

## 成本估算

- 新组件：recon→gate 接线（~20 行）
- 实验：3 rep × ~106 min ≈ 5.5 h（本地 27B，零成本）
- 判分：3 rep × 4 批 = 12 次 judge 调用 ≈ 5 min
- 总计：< 1 天，零外部依赖

## 执行记录

（待填）

## 端点声明

A1-A5 全判完 = goal 完成。完成后不新增干预臂/题。后续方向（跨题泛化、gate+recon 联合优化、MDL 停止规则）入 IDEA-INDEX 排队。

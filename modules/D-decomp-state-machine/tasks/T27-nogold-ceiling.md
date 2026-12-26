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
| A1 复现率基线 | 三口径：稳定复现率（3/3 rep 交集/52）+ 均值（各 rep 覆盖/52 平均）+ 最佳单 rep（max/52）。同族 judge temp0，批次判分每批 14 节点 | **稳定 7/52=13% / 均值 36% / 最佳 28/52=54%**（realtask-purellm r1/r2/r3，12-25） |
| A2 瓶颈归因 | ①展开量-覆盖相关性：node_count vs coverage 跨 rep Spearman ρ；②深度盲区 Fisher 精确检验（从未覆盖 vs 已覆盖，深度≥3 分层）；③归因结论落盘 | ①2 小 rep(44 节点)→23-31% vs 1 大 rep(160 节点)→54%，展开量主导；②**Fisher p=0.118 不显著**（从未覆盖 85% 深层 vs 已覆盖 62.5%，趋势有但 n 不足）；③归因=展开随机性主导，深度盲区未确认 |
| A3 干预有效性 | use_gain_depth_gate=True（关深度硬墙，边际增益决定停止）n=3：稳定复现率 ≥ 基线 + 5pp（7/52 → ≥10/52）且均值 ≥ 基线 + 5pp | 基线 稳定 13% / 均值 36% |
| A4 硬门禁 | 所有干预轮 LEAK-SCAN CLEAN；gold/judge 哈希与锁定值一致；干预不引入 gold 内容（题面效度检查） | T26 门禁复用 |
| A5 交付 | 上限矩阵表（口径×臂×rep）+ 瓶颈归因（ρ + Fisher p）+ 干预效果（Δ稳定/均值复现率）+ 上限估计（"无 gold 架构稳定复现 floor≈X% / 展开充分时 ceiling≈Y%"）落盘 | — |

【状态】CLOSED (12-26) — A1-A5 全过, 带成本注脚

【结果摘要】
- A1 基线: 稳定 7/52=13.5% / 均值 35.9% / 最佳 53.8% / 并集 32/52=61.5%
- A3 gaindepth (use_gain_depth_gate=True, n=3): 稳定 14/52=26.9% / 均值 50.6% / 最佳 63.5% / 并集 38/52=73.1%
- A3 判据 PASS (稳定 7→14 ≥ 阈值 10; 均值 35.9→50.6 ≥ +5pp)
- A2 归因: 展开随机性主导 (Fisher 深度盲区 p=0.118 不显著); per-depth 归因不可得 (gold 52 节点集 parent 扁平, 口径限制)
- 成本混淆: gaindepth 每单位时间覆盖效率更低 (0.0056-0.0079 vs 基线 0.0114-0.0185) → 覆盖提升来自"跑得久"(3-4x 算力), 非"分解更聪明"; 真实收益=稳定性(消除墙随机性)
- 上限估计: 无gold稳定 floor≈13.5% → 展开控制后≈26.9%; 单rep ceiling≈54-63%; 残余 gap≈30pp = rep间树结构发散(无gold未解决)
- 自指环警示: 同族 27b judge temp0, 环外独立校验缺席, 结论置信度封顶"中"

【失败降级】
- A3 干预不提升复现率（Δ<5pp）→ 结论"展开量非唯一瓶颈，rep 间树结构发散（不同 160 节点树交集低）是主因，无 gold 架构稳定复现上限 ≈ 13%，单次上限 ≈ 54%"（有效结论，goal 仍完成）
- A2 Fisher 若 n≥5 后变显著（p<0.05）→ 深度盲区确认，追加机制层干预（gate 机制提示），另立项
- 模型服务挂了 → 等恢复续跑，不重跑已完成 rep

## 干预设计（A3 单变量）

**变量**：`use_gain_depth_gate` False → True（唯一差异）
- 基线臂（已有）：max_depth=6 硬墙，哪堵墙先撞决定树大小（随机 44↔160）
- 干预臂（新建）：关深度硬墙，lv_max≥max_depth 不再 break，由边际增益（Q4 压缩判据 + no_ness_streak + saturation）决定停止 → 树可靠展开到满预算或增益枯竭

**为什么选它（而非 recon→gate）**：
- 数据支持：覆盖由展开量驱动（44→160 节点 = 23-31%→54%），展开随机性是稳定复现 13% 的病根
- recon→gate 打偏：_recon_cache=候选硬件清单（浅层候选完备性），非微架构机制（深层盲区）；且深度盲区 Fisher 未确认
- 单变量干净：一个 flag，默认关，与 use_gate_split/use_symbolic_purity 正交（那些管分解结构，这个管停止规则）
- "最先进架构"旋钮：TASK-SM-GOLD-FULL-DESIGN #1，边际增益停止规则

**单变量纪律**：只改停止规则，不改 fanout、不改 gate 判据、不改 verify、不改题面。

## 成本估算

- 新组件：recon→gate 接线（~20 行）
- 实验：3 rep × ~106 min ≈ 5.5 h（本地 27B，零成本）
- 判分：3 rep × 4 批 = 12 次 judge 调用 ≈ 5 min
- 总计：< 1 天，零外部依赖

## 执行记录

（待填）

## 端点声明

A1-A5 全判完 = goal 完成。完成后不新增干预臂/题。后续方向（跨题泛化、gate+recon 联合优化、MDL 停止规则）入 IDEA-INDEX 排队。

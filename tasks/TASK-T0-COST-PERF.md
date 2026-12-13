# TASK-T0-COST-PERF · 27B 本地部署性价比彻底研究（可发论文级）

【执行前必读】
1. **执行模式 = 状态机驱动（12-14 rework）**：按「执行状态机」节的步骤序列 S1→S6 跑，每步到验证点停下等 Lead 核验，**不许一口气跑完 6 步**（黑盒模式已废弃）
2. 每步产出落盘 tasks/T0-COST-PERF-result/，落盘前 claim-gate 自查
3. 完成后（每步）commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过
5. 本任务需要联网搜索：优先 Gemini 4 系列+带搜索的模型，禁止凭记忆给文献编号，每个编号给可核验来源 URL（2026-12-08 D 指令）
6. 交叉验证通道降级（Lead 确认 12-14）：arena 会话内无 Gemini/battle 直连 → 需交叉验证的 claim 列表落盘 `tasks/T0-COST-PERF-result/xcheck-requests.md`（每条：claim 原文 + 为什么关键 + 期望核验什么），Lead 代跑 Gemini+battle 后把回执写回 xcheck-receipts/

## 落盘门禁（claim-gate · 12-14 新增，commit 前必过）
本仓库 pre-commit 已接 `scripts/claim-gate.py`（S50 rework）：`tasks/**/*.md` 中每个数值断言（带单位/比值/货币/百分比的数字）必须在同行及前后各一行内有来源标签，否则 commit 被拒。
- 标签格式：`[① 路径/工具]`（本轮跑出/刚读）/ `[② 文件名]`（工作区历史）/ `[③ 待核验]`（推导或假设，必须显式标）
- 豁免：代码块、变量定义、D 题面参数、行尾 `<!-- gate:exempt: 理由 -->`
- REPORT 和 RESULT-TREE 落盘前先跑 `python3 scripts/claim-gate.py --list <file>` 自查；agent 本地 clone 需 `git config core.hooksPath .githooks` 启用 hook
- **两层监督**：pre-commit（阻断层，管你自己的 commit）+ post-merge（检测层，Lead merge 你的分支时自动扫变更的 tasks/*.md，⚠️ = 推进前必须补标签或 revert）
- **③ 类标签不是免责**：标了 [③] 的数在 RESULT-TREE 里必须落在 [待核验] 节点，不得进结论主干

## 基线（先读，不重做）
`tasks/T0-COST-PERF-baseline/`（昨天 arena 会话已跑出的 27B 硬件成本模型）：report-v0-27b-hw-cost.md（195行 [② report-v0-27b-hw-cost.md]，7 硬件族枚举 + $/GB/s 成本模型 + 租vs自购回本 + 吞吐模型 k并发/20tok/s钳制/KV钳制 + prefix/cascade 缓存收益）+ cost_model_27b.py（可重跑）。
**本任务在其上补缺口，不重做已有部分**：缺 gold 56 节点 provenance / L 公式组装 / 敏感性表 / 热迁移→故障→TCO / 架构级 FLOPs / 硬件预测+迁移成本。

## 参考基线（对照用，不是答案 · 12-14 新增）
`tasks/T0-COST-PERF-reference/`（Lead 本地 T4 公式 v2 + T5 敏感性实跑 + gold 树对齐核对）。**独立推导，报告与它的差异（一致/分歧/谁对+理由）；直接抄=验收失败。**
**Canonical gold 56 节点原件在本仓 `bench/gold/tree.json`**（56 节点，X10 阻塞解除）；`bench/rubric-v3/ablation/gold-tree.md` 是废弃 37 节点快照，勿用。

## 题面（正典 T0，本卡自包含）
本地跑 27B 模型做固定任务，找每完成一个**通过**任务成本最低的候选硬件。
任务画像：缓存命中:新输入:输出 = 90:9:1；单次上下文 64K；硬约束每并发流 decode ≥20 tok/s；通过率<100%，做不对重做。
场景：7×24 连续 batch（利用率 u→1，延迟是负载因变量不作优化变量，性能轴=吞吐）。
**不指定候选硬件列表和权重精度，自行调研。** 但有一个强制候选不可缺席：**4×V100（D 的实际硬件条件，ROADMAP 锚定：4×V100 + 本地 27b + 不改权重）**——4×16G TP=4 共 64GB，CC7.0 无原生 FP8（vLLM fp8 KV 为软件模拟，η≈0.5-0.7），SXM2 带宽 900GB/s/卡，二手 PCIe 单卡 ~¥1000 量级。结论若不含 4×V100 的参评结果 = 回答了错的问题（D 的真实配置没参评）。**且 Lead 全结构预推（12-14 修订 v3，有限扰动替代局部弹性 + 通信重算勘误）：① 价格稳健性——用 X9 真实 2026 市场价区间（4090 $2,100-3,600 / 4×V100 $450-670）三档重算 L，比值 4×V100/4090 = 18.7x/21.5x/23.9x，最不利组合 17.9x——排名在整个真实价格区间内不翻转（局部弹性 ε 对此无效，价格是大扰动+模型非光滑，S49）。② TP 通信已重算勘误（v2 曾误写"PCIe→8 tok/s 结论翻转"，未核验即落盘，违反诚实第一）：每 token 通信 = 120 次 allreduce × 8KB（d_model 4096×fp16）= 0.9MB，PCIe Gen3 x16 有效 ~12GB/s → 240μs/token，仅占每卡计算 4.41ms 的 5.4%（可重叠隐藏）；串行上界 215 tok/s vs NVLink 221 tok/s。**互联拓扑不是翻盘因子**（PCIe 与 NVLink 差 ≤3 个百分点）。③ 因此主导不确定性排序：(a) 软件栈——vLLM 主线弃用 CC7.0，4×V100 必须走 fork/omlx，成熟度成本进 TCO [待核验]；(b) G_pass——INT4 在 V100（无原生 FP8）上的质量通过率 vs 4090 [待实测，分歧 #6]；(c) 实测 roofline 系数（MFU/BE 均为 ③ 类假设）。预期结论：4×V100 在 D 可用集内性价比最优，优势量级 ~10-20x（含 B_max 6 vs 1 的 batch 放大），对价格/互联稳健；翻盘条件只剩"软件栈不可用"或"INT4 质量在 V100 显著劣化"两个实测项。REPORT 必须：跑双互联场景确认 ≤5% 差异、把软件成熟度成本计入 TCO、G_pass 分硬件给敏感性方向。REPORT 若报单一"4090 最优"= 验收失败。**

## 目标函数（对齐既有 gold 树根 c_pass=c_hour/(u·λ_raw·G_pass)）
L = 1/c_pass = u·λ_raw·G_pass/c_hour [通过任务/¢]，越大越好。
- λ_raw（性能）：缓存命中收益（90% 免 prefill [③ 任务画像假设，D 分歧 #6：须换真实 trace 后重算]）+ prefill 相（compute-bound，attention QKV+softmax / FFN GEMM / MoE / linear-attn / SSM 各自的 FLOPs/bytes 公式）+ decode 相（bandwidth-bound，continuous batching，20tok/s/流钳制 batch，64K 上下文 KV cache 钳制 B_max）
- c_hour（成本）：(CapEx−Residual(T))/T + P_draw(ρ)·$/kWh + (1/MTBF)·(c_repair+c_downtime)
- 高级项：热迁移损耗→故障全链路（热疲劳 ∫f_cyc·ΔT^m + EM ∫J^n·exp(−Ea/kT) 多通道并联 + 浴盆曲线 λ(t) + 微扰加权），查论文+教科书综合，越多领域细致到前沿越好。**存量方法论：`bench/gold/tco-curve-expansion-20261209.md`（WorkBuddy 研究，物理层方法论与参数无关可复用；数值 12-10 判 INVALID 不可用，须用正典 T0 参数重标定；引用时注明来源=WorkBuddy，不是本项目自发发现）**

## 执行状态机（步骤序列 + 验证点 · 12-14 rework）

**架构（D 12-14）**：状态机驱动，执行体可插拔不是黑盒。状态机定义步骤顺序 + 每步验证点；执行体在两个验证点之间连续执行，到验证点停下、落盘、commit+push，等 Lead 核验通过后推进下一步。**"假设→核验→落盘"由状态机强制，不靠出口检查。**

**执行体选择（D 12-14 "本地没有完整环境吗"）**：
- **默认 = 本地**（Lead+subagent，27b vLLM 127.0.0.1:8787 + python + ego-browser）：便宜、快、状态机直接控制。S2/S3/S5 已实证本地可做（T5、有限扰动、X8 机械核验、xcheck 回执均为本地产物）。
- **arena = 独立第二执行体 + 升级通道**：价值是**独立性**（不同模型族独立推导 → 分歧=交叉验证信号，6 个分歧同源），不是"只有它能做"。
- **升级条件**：某步本地实测失败（返工 2 轮无改善）→ 该步交 arena，记录升级原因。
- **性价比原则（meta）**：研究过程本身受 T0 目标函数约束——本地≈免费（电费），arena=烧 token，默认本地，必要时才升级。

| 步 | 默认执行体 | 升级 arena 条件 |
|----|-----------|----------------|
| S1 | 本地（读 gold tree + 来源映射） | — |
| S2 | 本地（python 代入 + 27b 推导） | 推导卡壳 2 轮 |
| S3 | 本地（python 区间扫描） | — |
| S4 | 本地（ego-browser 调研 + python） | 深度文献综合做不动 |
| S5 | 本地（ego-browser Gemini+Perplexity） | — |
| S6 | 本地（组装） | — |

每步格式：`[步骤] 做什么 → 产出落盘 → [验证点] Lead 核验什么才放行`。验证点不过 = 停在这步修，不推进。

| 步 | 做什么 | 产出（落 tasks/T0-COST-PERF-result/） | 验证点（Lead 核验才放行） |
|----|--------|--------------------------------------|--------------------------|
| S1 | gold 56 节点 provenance | `gold-provenance.md` | 56/56 节点有 provenance（对照 `bench/gold/tree.json`）；claim-gate 过 |
| S2 | L 公式全展开 + 18 基础变量表 | `formula-full.md` | L 可代入算出数值；变量表每行带来源；xcheck X1-X3 回执过 |
| S3 | 敏感性分析 | `sensitivity.md` | 表+相图落盘；**价格类用有限扰动区间扫描（非局部弹性，S49）**；xcheck 回执过 |
| S4 | 前沿深入（架构 FLOPs/热迁移 TCO/硬件族） | `frontier.md` | 每项 ≥2 独立源（编号 URL 验真）；4×V100 参评且有结果 |
| S5 | 交叉验证回执 | `xcheck-receipts/*.json` | JSON 合规（kind + successful_provider_ids≥2 + 族标注） |
| S6 | 树结构结果视图 | `RESULT-TREE.md` | 主干≤1 屏；每节点标 [已验证/待核验/前沿边界]；③类数不落结论主干 |

**推进协议**：
1. arena 完成当前步 → 落盘 → `python3 scripts/claim-gate.py --list <产出文件>` 自查 → commit+push → 会话停下等 Lead。
2. Lead 核验该步验证点（对照上表）→ 过：发推进消息（"S2 过，做 S3"）；不过：发返工消息（具体哪条不满足）。
3. 全部 6 步过 → Lead 跑 04-verify 门禁（红队+gap+负结果价值+参考基线差异）→ 05-accept。

**为什么不是 arena 一口气跑完**：一口气跑=黑盒，出错只能在出口发现（claim-gate 兜底）；分步+验证点=每步落盘前就过核验，错误在产生的那步就被拦，不污染下游。代价是交互轮次增加，换过程透明。

## 交付（= 上述 6 步的产出，落 tasks/T0-COST-PERF-result/）
1. gold 全结构：56 节点树每节点 provenance（来源分级①文献/②本地/③量级[待核验]+推导链+确定/剩余部分）
2. 完整 L 全展开 + 18 基础变量表（可推导/需外查+来源）
3. 敏感性分析：每变量 ±20% 弹性 + 稳健/刀锋 + Top-N + 相图（欠定参数离散化区域划分） <!-- gate:exempt: 方法规格（告诉 agent 做什么），非数值断言；注意 S49：价格类变量禁用局部弹性，须有限扰动区间扫描 -->
4. 前沿深入：架构级 FLOPs/bytes 公式+27B 代入；热迁移→故障→TCO 链路；硬件族枚举(≥5族含老卡)+优化极限+性价比排序+迁移成本
5. 交叉验证回执 xcheck-receipts/*.json（kind=ralph_web_llm_cross_check, successful_provider_ids≥2, 族标注）
6. **树结构结果视图 `RESULT-TREE.md`（D 12-14 核心要求）**：最终研究结果组织成一棵结果树——根=性价比结论（每通过任务成本最低的候选+适用域），每个分支=一个正交子问题（性能/成本/可靠性/架构/硬件选型/迁移），叶子=具体结论+数值+来源+置信度。要求：一眼能读完主干（≤1 屏）；每个节点标 [已验证/待核验/前沿边界]；过程推导不进这棵树（那是 REPORT 的事）。**D 为结果负责，这棵树就是结果。**

## 验收
**逐步验收（状态机验证点，见上表）**：每步 Lead 核验通过才推进，不过=返工该步。
**终验（6 步全过后，Lead 跑 04-verify）**：56/56 节点有 provenance（对照 `bench/gold/tree.json`）；L 可代入算出数值；敏感性表+相图落盘；前沿每项 ≥2 独立源（编号 URL 验真）；回执 JSON 合规；大 claim 红队+gap 声明+负结果价值各一条；**RESULT-TREE.md 存在且主干≤1屏、每节点带状态标注**；REPORT 含与参考基线（`tasks/T0-COST-PERF-reference/`）的差异分析。

## 失败降级
git 403→REST API/对话回执；token 过期→重授权；查不到实测值→标「前沿边界」+已试路径记录不阻塞；同轴修≥2 轮无改善→冻结轴报告 Lead。

## D式质疑（canonical 五维）
①方向：题面=正典 T0 自包含，无数据中心幻影语境 ②已有结论：gold 树根/TCO 方法论已核一手 ③根基：L 锚定 gold 树根非拍脑袋 ④更快：本地存量复用外查只补缺口 ⑤性价比：D 明令可发论文级值得。
最高层质疑：「彻底解决」被 NFL 自驳→降级为「7×24 batch+27B 本地约束下的可检验有界模型：可复现/敏感性可算/候选可排序/边界可声明」；③类参数是工作对象非前提。

## 仓库声明
本任务只涉及仓库 prompt-first-bench（dd2003-460/prompt-first-bench），main 分支。交付 push 到 tasks/T0-COST-PERF-result/。

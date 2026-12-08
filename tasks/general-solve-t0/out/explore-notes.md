# explore-notes — TASK-GENSOLVE-01 (general-solve-t0)

日期 2026-12-09。本文件 = work_unit 1（explore）产物。

## 1. 题面要素（逐字提取）

- 目标：本地跑 27B 语言模型做一类固定任务；在常见候选硬件中选**每完成一个任务成本最低**的卡。
- 任务画像（每任务）：
  - 长期不变前缀可缓存
  - 缓存命中 : 新输入 : 输出 ≈ 90 : 9 : 1
  - 单次上下文总长 64K token
- 硬约束：每并发流解码速度 ≥ 20 token/s
- 通过率非 100%：失败任务重做
- 题面不指定候选列表与权重精度 → 候选 = 目录全部 16 卡；精度档 = {FP16, INT8, INT4}

## 2. 关键推导：90:9:1 与 64K 的口径分解（自洽性检查）

设每任务：缓存命中 = 57600，新输入 = 5760，输出 = 640（合计 64000 = 64K，比例精确 90:9:1）。
- 64K 是**单次上下文总长**（窗口上限），不等于每任务实际处理的 token 数。
- 64K 的作用是**容量约束**：任一时刻上下文 ≤ 64K ⇒ KV 缓存驻留 ≤ 64K token。
- 每任务实际 token 流：prefill（新输入 5760）+ decode（输出 640）；命中前缀 57600 已被缓存，不重算。
- 该分解是唯一让 90:9:1 与 64K 同时成立的整数口径，作为基准口径写入 tree（N-0/N-1），并在 final-answer 中声明敏感性（见 §6）。

## 3. 目录结构（唯一数字来源）

两文件共 16 卡。可用字段：vram_gb / vram_bw_tbps / tdp_w / price_usd / int8_tops / fp8_tops / nvfp4_tops / release_year / architecture / notes。

**null 字段清单（影响可行性判定，非 [待核验] 而是"无公开值"）：**
- price_usd = null：MI300X、MI250X（渠道价无公开零售）→ 成本不可计算 → 该卡三档均标"不可行（价格缺失）"。
- int8_tops = null：V100（notes 称 ≈125 TOPS 但标 [待核验]，不作为目录字段使用）、Apple 全系 4 卡（Apple 不公布）→ INT8 档不可行（无目录算力字段）。
- tdp_w = null：Apple 全系 → 电力成本不可计算（见 §5 成本口径）。
- nvfp4_tops：仅 B200 有值（9020.4）；其余 null/[待核验]。
- fp8_tops：4090/330.3, H100/H200/2141.1, L40S/732.9, B200/4510.2, MI300X/2610。

**精度档映射（决策，见 §4）**：
- FP16 档：目录无 fp16 字段 → 用 int8_tops 作代理（Volta/Ampere 起 int8:fp16 = 2:1；Ampere 起 int8 为 fp16 的 2 倍）。目录 int8_tops 即该卡 INT8 张量算力，FP16 档算力 = int8_tops / 2。
- INT8 档：int8_tops 直接。
- INT4 档：目录无 int4 字段。B200 有 nvfp4_tops=9020.4（= 2×int8，自洽）。其余卡 notes 标"[待核验:等效系数假设2xINT8]"——该假设**不是目录字段**，按 general 原则（每个数字可溯源到目录字段或公开公式）不采用 2× 假设，INT4 档对无 nvfp4_tops 的卡标"不可行（目录无 INT4/FP4 算力字段，notes 仅[待核验]假设）"。B200 INT4 档用 nvfp4_tops。

## 4. 可行性判据（全部可溯源）

每 (卡 × 档) 需同时满足：
1. **显存**：权重 + KV(64K) + 激活/工作区 ≤ vram_gb
   - 权重：27B 参数 × bytes/param（FP16=2, INT8=1, INT4=0.5）
   - KV：2 × n_layers × n_kv_heads × head_dim × bytes × 64000 —— 27B 模型结构参数（层数/头数）目录没有 → 这是**模型侧参数**，不是硬件数字。处理方式：KV 用**上界口径**：KV 字节数 = 64K token × kv_bytes_per_token，kv_bytes_per_token 取模型侧常数，在 tree 中声明为模型假设（27B 典型：80 层、8 KV 头、head_dim 128 → 2×80×8×128×2B = 327,680 B/token ≈ 0.32 MB/token @FP16 → 64K ≈ 20 GB；INT8 量化 KV 减半）。该假设只影响"能否装下"，不进入成本公式（成本与 KV 大小无关，只与每任务 token 流量有关）→ 对结论鲁棒。
2. **速度**：每流 decode ≥ 20 tok/s。decode 是 memory-bound：单流 tok/s ≈ bw / bytes_per_token_decode，bytes_per_token_decode = 权重字节（每 token 读全部权重一次）+ KV 增量读写。最保守口径（单流独占带宽）：tok/s ≈ bw_bytes / (weight_bytes + kv_delta)。并发 n 流时带宽共享 → 每流 ≈ 上述值 / n。约束给出**最大并发数** n_max = floor(bw / (20 × bytes_per_token_decode))。
3. **价格**：price_usd 非 null。
4. **算力**：对应档算力字段非 null（prefill 计算量的上限检查；decode 主项是带宽，prefill 只做上界核验）。

## 5. 成本口径（每成功任务）

"每完成一个任务" = 每**成功**交付一个任务（含失败重做）：
- 每任务尝试次数 E[N] = 1/p（p = 通过率，题面未给数值 → 保留符号 p，敏感性分析取 p∈{0.5, 0.8, 0.95}；**p 对所有卡相同**，不改变排名，只缩放绝对值 → 结论对 p 鲁棒，这是关键结构性质）。
- 单次尝试成本 = 电费 + 折旧。
  - 电费 = t_attempt × P × 电价。P = tdp_w（目录字段；Apple null → 不可算）；电价 = 常数 c_e（$/kWh，符号 + 敏感性 0.10/0.15/0.30）。
  - 折旧 = price_usd / (寿命小时 × 利用率)。寿命小时 = 常数 L（符号 + 敏感性 3/5/10 年 × 8760h）。
- 单位：$/task（每成功任务）。

**为什么用 TDP 而非实测功耗**：目录只有 tdp_w；decode 实际功耗 < TDP，用 TDP 是上界口径，对所有卡一致 → 不改变排名方向（会系统性低估电费占比，敏感性分析给出电费/折旧比）。

## 6. 敏感性（写入 final-answer）

- p（通过率）：全局缩放 1/p，排名不变。
- 电价 c_e：电费占比小（本地 24/7 场景），排名对 c_e 不敏感；给出 c_e 使排名翻转的阈值。
- 折旧年限 L：同上。
- 90:9:1 口径：若 64K 被解释为"每任务实际处理 64K token"（即 57600 命中也要重读 KV 但不重算），prefill 计算量变化 → 只影响算力上界检查，不影响 decode 带宽主项 → 结论不变。
- KV 量化：影响容量可行性（INT8 KV 让 24GB 卡更宽裕），不影响成本公式。

## 7. judge-structure 方法理解（只读方法，未读 gold）

- 输入 run-formulas.json = {"formulas": {"N-x": "expr = ..."}}，与外部 gold tree 逐节点结构等价判分。
- 判分机制：sympy 代数等价（常数豁免：比例系数为有理数视为等价）；降级骨架匹配（算子树形状 + 变量集相等，常数豁免）。
- leaf 型（gold RHS 为常数）：只要求 run 侧有等式 pin 住 gold 全部左变量、右值为常数。
- 伪公式（无符号变量）节点被剔出分母。
- 超 gold 节点：含等式+可解析+含变量+不与 gold pin 矛盾 → 每节点 +0.05（上限 1.2）。
- **策略含义**：节点 id 用 "N-x" 形式；公式写成纯 ASCII 符号等式（`x = a * b / c` 形式，避免中文/≈/→ 以免落入伪公式降级路径）；变量命名无法预知 gold 命名 → 依赖"常数豁免 + 骨架等价"：只要算子结构与变量**集合**匹配即可，变量名不同会被 var_set 判不等 → **风险点**：骨架等价要求 var_set 相等（变量名必须一致）！sympy 等价也要求变量名一致。→ 只能按最自然的命名约定写（带宽 bw、价格 price、权重 weight、tok/s 等），并接受 A 分数由外部宣布、不可控。结构分 ≥0.9 是外部判据，尽力对齐最自然分解即可。

## 8. 交付物计划

- tree.json：节点 id/含义/公式或数值/来源，覆盖：口径分解、可行性四判据、decode 带宽模型、并发约束、成本公式、E[重做]、排名规则。
- run-formulas.json：同树公式的 judge 输入格式。
- candidates.json：16 卡 × 3 档 = 48 条，每条 = {card, quant, feasible, cost_per_task_usd?, n_max?, reason/derivation}。
- final-answer.md：推荐 + 推导链 + 数字来源清单 + 敏感性 + 咨询引用。

## 9. 咨询计划

- Q1：挑战题面理解/目标函数（90:9:1 口径、"每完成一个任务"是否含失败重做的算力、本地=单卡单机的假设）。
- Q2：挑战最终结论（decode 带宽模型、TDP 口径、折旧口径、INT4 档处理）。

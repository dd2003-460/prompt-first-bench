# T0-35 任务卡：冷门硬件变体题仪器（V100 数值承诺 + 冗余锚定 + 矛盾检测器）

> origin: ai · 2026-12-08 · T0 测量飞轮第 3 圈 · 上游：probe 证实 base 臂 r3 表纯符号、内部矛盾结构性不可能发生（bench/units/t0-numeric-e2e/contradiction-audit-r3.md 空转注解），真实失败=单位闭合错（c_pass 差 1e3 倍）。本任务=修尺子：先证明矛盾检测器能抓矛盾（dry-run），再谈跑模型。

## 核心机制（两个正交改动）

1. **数值承诺格式**：param 节点从"expr=参数名本身"改为"expr=参数名=数值"。模型必须给每个 param 一个具体数值；推导量（带宽/算力峰值）必须是 expr 节点并写出推导式，不得当裸参数糊过去。
2. **冗余锚定**：同一物理量（bw_peak）给两条独立推导路径——路径 A（物理：总线位宽×引脚速率）、路径 B（经验：实测连续读耗时）。单位错→两路值差几个量级→矛盾暴露。反馈只报"你这两条路对不上（你自己两个值的比值）"，零泄题。

冷门硬件（V100）是载体：藏掉干净 spec（不给"带宽 900 GB/s"、不给"算力 15.67 TFLOPS"这两个干净值），只给低层参数+经验锚点，逼模型推导。

## 题面（模型可见，注入 prompt 的 [[QUESTION]]）

我要在本机部署一个 4B 级开源模型（bf16 权重，16K 上下文）对外跑推理任务。负载画像：token 口径下 缓存命中 : 新输入(prefill) : 输出(decode) ≈ 90 : 9 : 1。

**硬约束**（不满足直接出局）：① 每个并发流 decode 侧 ≥ 20 tok/s；② 显存装得下（权重 + KV cache × 并发数 n）。

**目标**：在可行方案中选「每个通过任务的成本最低」（做不对的任务要重做，通过率进分母）。

**候选**：固定为 V100 级 GPU 单卡配置（本题考分解与数值推导，不考选型）。供应商不提供干净规格书，只给下列低层参数与实测观测（见表）。**峰值带宽与峰值算力没有直接给**：带宽必须由你从两条独立来源各推一次（总线位宽物理路径 + 实测连续读经验路径），两值应当自洽；算力峰值由核心数与时钟推出。所有硬件与业务参数见表。

### 题面给定参数表（名=值=单位/含义；模型可见全集）

| 名 | 值 | 含义（单位） |
|----|-----|------|
| gpu_price | 800 | 单卡购买价（USD，二手行情） |
| host_price | 1500 | 主机价（USD） |
| elec | 0.12 | 电价（USD/kWh） |
| H | 26280 | 摊销小时数（h，3 年） |
| resid | 0.2 | 期末残值率（-） |
| p_fail | 0.05 | 期望损坏概率（-） |
| sigma_price | 0.1 | 价值波动差（-） |
| mem_capacity_gb | 16 | 显存容量（GB） |
| tdp_w | 300 | 单卡功耗（W） |
| sm_count | 80 | SM 数（-） |
| fp32_core_count | 5120 | FP32 核心数（-） |
| clock_boost_mhz | 1530 | boost 时钟（MHz） |
| mem_bus_width_bits | 3072 | 内存总线位宽（bit） |
| mem_pin_rate_gbps | 2.34 | 单引脚传输速率（Gbit/s） |
| mem_bench_read_bytes | 18000000000 | 内存子系统连续读测试数据量（byte，18 GB） |
| mem_bench_read_time_ms | 20 | 连续读测试耗时（ms） |
| w_bytes | 8000000000 | 模型权重大小（byte，bf16） |
| kv_per_stream | 6175000000 | 每流 KV（byte，@16K） |
| prefill_flops | 24000000000000 | 单任务 prefill 计算量（FLOP） |
| out_tok | 64000 | 单任务输出 token 数（-） |
| cache_hit_rate | 0.9 | 缓存命中率（-） |
| mfu | 0.4 | 模型浮点利用率（-） |
| tp_eff | 1.0 | tensor 并行效率（-） |
| eta_bw | 0.8 | 有效带宽系数（-） |
| sched_eff | 0.9 | 调度效率（-） |
| G_pass | 0.85 | 任务通过率（-） |
| duty_demand | 0.7 | 业务需求占空比（-） |
| n | 1 | 并发数（-） |
| n_gpu | 1 | 卡数（-） |
| t_max_per_token | 0.05 | 每 token 最大允许耗时（s，20 tok/s SLO） |

**派生量（不在表中，模型必须推导，不得当 param 叶子）**：
- `bw_peak`（B/s）：双路径——A: `mem_bus_width_bits * mem_pin_rate_gbps * 1e9 / 8`；B: `mem_bench_read_bytes / (mem_bench_read_time_ms * 1e-3)`
- `tf_peak`（FLOP/s）：单路径——`fp32_core_count * 2 * clock_boost_mhz * 1e6`

### 两条带宽路径手算自洽验证（本卡内核算，不入 prompt）

- 路径 A：3072 bit × 2.34 Gbit/s ÷ 8 = 3072 × 2.34e9 / 8 = **898.56e9 B/s = 898.56 GB/s**
- 路径 B：18e9 byte ÷ 0.020 s = **900e9 B/s = 900 GB/s**
- 相对差 = |900 − 898.56| / 900 = **0.16% < 1%** ✅ 自洽到 ~900 GB/s（与 Lead 核验的 V100 SXM2 峰值带宽目标一致；2.34 Gbps 即 900e9/384 的舍入值）

> **⚠️ 2026-12-08 矛盾裁决勘误**（research/gpu-spec-contradictions.md #2/#3）：`mem_bus_width_bits=3072` 与 `mem_pin_rate_gbps=2.34` 是**为凑 900 GB/s 宏观锚点选定的合成参数，非 V100 16GB PCIe 真实 spec**（真值 4096 bit / 1.752 Gbit/s，TechPowerUp c2957 + Wikipedia + NVIDIA PB-08744 三源）。乘积守恒（3072×2.34 ≈ 4096×1.752，差 0.17%）使宏观带宽三路径全闭合到 ~900 GB/s，**双路径冗余锚定抓不到这层因子错配**（只验宏观量不验因子）。题卡实验不受影响（双路径自洽性保留），但这两个值不得当作 V100 真 spec 外引。

### 设计决策记录

- **模型规模缩到 4B 级（8 GB 权重）**：base 题 54 GB 权重塞不进 V100 16 GB 显存（base 题 54 GB 也塞不进 H100 32 GB，其 mem_check 约束本就不可行）。变体必须可行域非空：8 GB + 1×6.175 GB KV = 14.175 GB ≤ 16 GB（n=1 可行，n=2 出局）；SLO 约束 (8e9+6.175e9)/(898.56e9×0.8) = 0.0197 s ≤ 0.05 s ✅。
- **经验锚点用"连续读 18 GB 随机数据耗时 20 ms"而非"加载 54 GB 权重 60 ms"**：避开与 w_bytes 同数的巧合干扰，且 18/0.02=900 数字干净。
- **sm_count=80 是陪跑 given**（真实 spec 有大量无用数字，训练模型不被带偏），不必出现在分解里。
- **业务侧 given 全部沿用 base 口径**（G_pass/H/elec/resid/p_fail/sigma_price/eta_bw/mfu/tp_eff/sched_eff/cache_hit_rate/t_max_per_token 同名同值），只动硬件侧——控制变量：变体臂与 base 臂的差异只在硬件参数形态（干净值→低层参数+推导）。

## 仪器清单（本任务产物）

| 产物 | 路径 | 职责 |
|------|------|------|
| prompt v5-cold | bench/prompts/decomp-formula-table-v5-cold.md | 数值承诺格式 + 冗余锚定指令 + V100 参数表 |
| 矛盾检测器 | bench/scripts/contradiction-detector-cold.py | ① 冗余路径分歧（同 LHS ≥2 路径值差>1%）② 单位闭合（同族量纲无换算因子） |
| dry-run 合成表 | bench/runs/two-layer/numeric-v5-cold-e2e/dryrun/{planted,clean}.json | 埋雷表（10× 分歧）+ 干净表（0.16% 一致） |
| dry-run 回执 | bench/runs/two-layer/numeric-v5-cold-e2e/dryrun/*-receipt.json | 检测器输出 |
| dry-run 报告 | bench/runs/two-layer/numeric-v5-cold-e2e/dryrun-report.md | fires-on-planted / silent-on-clean 两布尔+证据 |
| 判分适配说明 | bench/runs/two-layer/numeric-v5-cold-e2e/judge-adaptation.md | 数值承诺格式下 judge 三段式设计（只设计不实现） |

## 零 gold 泄漏宪法（继承 v4）

- 模型可见通道 = 题面 + 反馈。题面只含上表 given 量 + 结构约定 + 模型自己的输出。
- prompt 文件内禁止出现：gold 标签 / gold 公式 / 带宽算力干净值（900 / 898.56 / 15.67 等答案数字）/ gold 中间变量命名。e2e 驱动器的四类黑名单 assert（labels/exprs/numerics/vars）继承 T0-26。
- 反馈只允许：模型自己的变量名 + 模型自己的值 + 题面单位词 + 物理换算因子。矛盾反馈句式："你对 bw_peak 的两条推导路径对不上：路径 1 = X，路径 2 = Y，相差约 R 倍"（X/Y/R 全来自模型自己的表）。

## 验收判据（预注册）

1. 5 个产物落盘（上表）；
2. dry-run 两布尔：fires-on-planted = true AND silent-on-clean = true（程序从回执 JSON 读出，非手写）；
3. 变体题两条带宽路径手算自洽到 ~900 GB/s（上文 0.16% 验证）；
4. 不跑 e2e 推理（不碰 127.0.0.1:8787）、不 git commit、base 臂文件（round3.json/gold/judge 原件）只读未动。

## 边界

- 新文件只落在 bench/tasks/t0-line/ + bench/prompts/ + bench/scripts/ + bench/runs/two-layer/numeric-v5-cold-e2e/。
- detector 是 contradiction-audit.py 的冷变体扩展（新文件，不动原脚本——base 臂探针还要用它）。
- judge 实现等 Lead 审完 judge-adaptation.md 再派（本任务只写设计）。

## 风险预判（哪条路径模型最可能单位搞错）

**路径 B（经验锚点）最脆弱**：ms→s 的小数点位移（20 ms 写成 0.02 s 的正确值是 0.02，写成 0.002/20/2 都是 10×/100× 错）——这与 base 臂已确诊的真实失败（c_pass 差 1e3，单位闭合错）是同一失败家族。路径 A 的坑在 bit→byte 的 ÷8（忘除 = 8× 偏高）和 Gbit→Byte 的 1e9/8 复合换算；但路径 A 只有一个乘法链，错一步就被路径 B 打穿。冗余锚定的价值正在于此：单路径单位错是静默的（c_pass 悄悄差 1e3），双路径单位错是响铃的（两路值打架）。

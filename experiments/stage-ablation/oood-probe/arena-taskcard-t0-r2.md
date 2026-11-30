# origin: ai
# T0 环外校验任务书 — arena 异族 judge 重判（spec: experiments/stage-ablation/oood-probe/t0-outofring-validation.md §①）

## 任务
你是一个独立的评分 judge。下面有一份「参考答案树」（37 节点 gold 树）和一份「被测模型答案」（40 节点分解树）。请你独立评判被测答案对 gold 树的覆盖度。你不知道也不需要知道任何其他评分者的结论。

## 评分规则
1. 逐节点对照：gold 树的每个节点，在被测答案中找语义对应的节点（措辞可不同，概念对应即可）。
2. 覆盖率 = 被测答案覆盖的 gold 节点数 / 37。
3. 另判 4 个 landmark 节点（gold 树中标注 ★ 的）：逐个判 covered / missed。
4. to_gold 判定：coverage ≥ 30/37（约80%）且 4 个 landmark 全覆盖 = true，否则 false。
5. 对每个 missed 的 gold 节点，用一句话说明被测答案缺了什么。

## 交付格式（严格 JSON，放在 ```json 代码块里）
{
  "coverage": "X/37",
  "landmarks": "Y/4",
  "to_gold": true/false,
  "covered_nodes": ["gold节点id或名称", ...],
  "missed_nodes": ["...", ...],
  "miss_reasons": {"节点": "一句话原因"},
  "notes": "整体印象 ≤3 句"
}

## 参考答案树（gold，37 节点）
# 全树一页

37 个节点（★F-D 新增 6 个微架构诊断叶子），主干深度 5，叶子 17 个。所有数字来自 [`../tasks/T0-local-27b/reference/calc.py`](../tasks/T0-local-27b/reference/calc.py)。**赢家配置（2026-11-30 修正, D 质疑后补全候选集）：V100×8 / W4 / n=4**（0.627¢/task，V100 单价 ≤ ~$2800/卡时）；3090×4/W4/n=2（0.681¢）为亚军。原声明"赢家 3090×4/W4/n=2"是排名只比 2 个 3090 配置的产物，V100 从未进排名——calc.py ④ 已补全候选集并加价格敏感性。

长出这棵树的过程见 L 系列：`L0-root.md` → `L1.md` → `L2.md` → `L3.md` → `L4.md` → `L5-blackbox.md`（**实际位置 `projects/decomp/bench/gold/`**，本目录无此系列文件，2026-11-26 勘误）。**版本注意**：L 系列对应**旧版 35 节点树**（`projects/decomp/bench/gold/tree.md`：35 节点/深度 4/13 叶）的生长记录；本 37 节点版（F-D 新增 6 微架构诊断叶子，深度 5/17 叶）是在其上的扩展，F-D 增量部分无 L 系列对应章节。

---

```
N-0  每个通过任务的成本  c_pass [¢/task]                        SHARE 1.00   split
│    c_pass = c_hour / ( u × λ_raw × G_pass )
│
├─ N-1  每小时持有成本  c_hour [$/h]                            .25   split
│  │    c_hour = 摊销 + 电费 + 故障
│  ├─ N-1.1  购置摊销            42.8%                                split
│  │  │    = (卡价 + 主机价 − 卡价×残值率) / H
│  │  ├─ N-1.1.1  卡价          gpu_price    .55  B4  2.2x   leaf S-b  SHARED→N-1.3.2
│  │  ├─ N-1.1.2  主机价        host_price   .15            leaf S-a
│  │  ├─ N-1.1.3  残值率        resid        .10  B8        leaf S-b
│  │  └─ N-1.1.4  摊销小时数    H            .20  B8  2.02x leaf S-b
│  ├─ N-1.2  电费                49.3%                                split
│  │  │    = 整机功耗 × 电价
│  │  ├─ N-1.2.1  整机功耗      power_kw     .50            leaf S-a
│  │  └─ N-1.2.2  电价          elec         .50  B5  1.88x leaf S-b
│  └─ N-1.3  故障损耗             8.0%                       ★F-C    split
│     │    = 三年故障概率 × 卡价 / H
│     ├─ N-1.3.1  三年故障概率  p_fail       .50  B8        leaf S-b
│     └─ N-1.3.2  卡价          → N-1.1.1              SHARED
│
├─ N-2  有效利用率  u [—]                                      .25   split   ★F-B
│  │    u = 业务需求占空比 × 调度效率
│  ├─ N-2.1  业务需求占空比     duty_demand  .60  B6  8.00x leaf S-b  ■瓶颈#1
│  └─ N-2.2  调度效率           sched_eff    .40  B6        leaf S-b
│
├─ N-3  原始产出速率  λ_raw [task/h]                            .25   split
│  │    λ_raw = 3600 / t_task ;  t_task = t_prefill + t_decode/n
│  ├─ N-3.1  prefill 时间        40.1%                       ★F-A    split
│  │  │    = prefill_FLOPs / (卡数 × 峰值TFLOPS × MFU × tp_eff)
│  │  ├─ N-3.1.1  prefill 计算量 prefill_flops .30           leaf S-a  594 TFLOP
│  │  ├─ N-3.1.2  峰值算力       tf_peak       .25           leaf S-a
│  │  └─ N-3.1.3  MFU            mfu           .45  B2 1.20x split ★F-D
│  │     │    = (T_kernel/T_step) × Σ_k (T_k/T_step × F_k/(T_k×C_peak))  [恒等式]
│  │     │    微架构诊断视图（2609.12923 式，每个钉死 NCU counter）：
│  │     ├─ N-3.1.3.1  SM 占用率        sm_occupancy  .?  leaf S-b
│  │     │  └─ NCU: sm__warps_active.avg.pct_of_peak_sustained_active
│  │     ├─ N-3.1.3.2  TensorCore 利用率 tensor_util   .?  leaf S-b
│  │     │  └─ NCU: DCGM_FI_PROF_PIPE_TENSOR_ACTIVE
│  │     └─ N-3.1.3.3  L2 命中率        l2_hit        .?  leaf S-b  [SHARED→N-3.2.4.2]
│  │        └─ NCU: lts__t_sector_hit_rate.pct
│  └─ N-3.2  decode 时间         59.9%                       ★F-A    split
│     │    = 输出tok × (W + n×KV) / (卡数 × 峰值BW × η_bw × tp_eff)
│     ├─ N-3.2.1  权重字节       w_bytes       .25           leaf S-a  14/27/54 GB
│     ├─ N-3.2.2  每流 KV 字节   kv_per_stream .20  B7 2.0x  leaf S-b  ★ 2倍分歧
│     ├─ N-3.2.3  峰值带宽       bw_peak       .25           leaf S-a
│     └─ N-3.2.4  有效带宽系数   eta_bw        .30  B3 1.43x split ★F-D
│        │    = (T_mem-kernel/T_wall) × (kernel 内 HBM bytes/s / B_HBM,peak)  [恒等式]
│        │    微架构诊断视图（每个钉死 NCU counter）：
│        ├─ N-3.2.4.1  HBM 带宽利用率  hbm_sol    .?  leaf S-b
│        │  └─ NCU: dram__bytes.sum.per_second / B_HBM,peak
│        ├─ N-3.2.4.2  L2 命中率       l2_hit     .?  leaf S-b  [SHARED→N-3.1.3.3]
│        │  └─ NCU: lts__t_sector_hit_rate.pct；命中率高→HBM 流量低→SOL 低（非性能差）
│        └─ N-3.2.4.3  launch gap     launch_gap .?  leaf S-b
│           └─ NCU: Nsight Systems timeline gap（wall time − kernel 时间）
│     └─ (并发数 n  → 由 N-5 决定, S-c, SHARED)
│
├─ N-4  任务通过率  G_pass [—]        nuisance              .25  B1 1.57x  stopped S-b  ■瓶颈#2
│
└─ N-5  可行域  feasible_set          constraint            —          split
   ├─ N-5.1  显存容量门槛   n×KV + W ≤ 可用显存   → n_cap            leaf S-a
   ├─ N-5.2  带宽准入下限   W4 774 / W8 1034 / W16 1574 GB/s         leaf S-a
   │         → 划掉 M2Ultra(560) · L40S×1 · A100×1-W16 · 3090×2-W8/W16
   └─ N-5.3  缓存命中率     cache_hit_rate  nuisance  B8  7.6x       leaf S-b
```

**图例**　`.25` SHARE（对父节点的弹性份额）｜`2.2x` BOUND｜`B4` 黑盒编号（见 [`L5`](L5-blackbox.md)）｜`S-a/b/c` 停止依据（见 [`README`](README.md)）｜`★F-D` 微架构显式分解订正（2026-11-19，MFU/η_bw 从黑盒 leaf 改 split，见 [`research/mfu-microarch-decomposition.md`](../../../tasks/gpu-gold-tree-completion/research/mfu-microarch-decomposition.md)）｜`★` 本次分解订正的地方

> **停止判据声明（2026-11-26 D 定）**：本树的停止判据是**可测量性收口**，不是纯可分解性。典型：`N-3.2.4 η_bw`（1.43x 经验系数）把 L2 访存、SM 带宽等微架构效应吸收进黑盒——带宽结构上仍可继续分解（显存/L2/SM 多层传输），但本树有意停在"可查表 + 实测拟合"的边界，用系数代替继续分解。这是**有意收口，非不可分解**。
> **对 judge 的含义**：模型输出若把收口处继续拆到更深的正确结构（如带宽 → 显存带宽 + L2 + SM），**记为加分项，不记为"没拆到"**。加分项 = 超出 gold 深度的正确分解，单独计数，不进 cov 分母。
> 注：S-a/b/c 与 B 黑盒的原始定义文件（README.md / L0–L5）当前缺失（断链），本声明为停止判据的现行权威定义。

> **补充**：混合负载下效率大幅下降的发现见 [`L6-mixed-load.md`](L6-mixed-load.md)——并发扩展不是线性的，混合负载使实际吞吐远低于理论值，可能改变赢家排名。

---

## 四处 `SHARED`

| 参数 | 出现在 | 符号 | 后果 |
|---|---|---|---|
| `gpu_price` | `N-1.1.1`、`N-1.3.2` | 同号 | 真实弹性 0.275，比只看摊销高 17% |
| `quant` | `N-3.2.1`、`N-5.1`、`N-4` | **前两条降成本，第三条升成本** | W4 不是无条件最优；`ΔG > 0.08` 时输给 W8 |
| `n` 并发数 | `N-3.2`、`N-5.1`、`N-5.2` | — | 不是自由量，`n = min(n_speed, n_cap)`，S-c |
| `l2_hit` | `N-3.1.3.3`、`N-3.2.4.2` | 同号 | MFU 和 η_bw 共享同一个 L2 命中率；命中率高→HBM 流量低→η_bw 低（非性能差） |

---

## 候选硬件扩展（★F-D · 2026-11-19）

原候选 4 类（3090 / M2 Ultra / L40S / A100），新增 3 类。数据来源：`knowledgebase/hardware/`（V100 官方页 + TPU 官方文档 + 片上内存系统）。

| 候选 | 峰值算力 (FP16/BF16) | 峰值带宽 | 显存 | 公式适用性 |
|---|---|---|---|---|
| V100×8 (SXM2) | 125 TFLOPs/卡 | 900 GB/s/卡 | 32 GB HBM2/卡 | ✅ 完全适用（第一代 Tensor Core，无 TF32/FP8） |
| TPU v5p×4 (host) | 459 TFLOPs/卡 | 2765 GB/s/卡 | 95 GB HBM/卡 | ⚠️ 部分适用：N-3.1.3.1 SM 占用率无对应概念（TPU 无 SM，用 TensorCore 活跃周期替代） |
| TPU v5e×8 (host) | 197 TFLOPs/卡 | 800 GB/s/卡 | 16 GB HBM/卡 | ⚠️ 同上；单芯片仅 1 TensorCore |
| Groq LPU (GroqChip 1) | [待核验] | SRAM 80 TB/s（官方口径） | 230 MB/芯片 SRAM | ❌ 不适用：无 HBM，η_bw 公式（N-3.2.4）失效；纯推理定位，无训练路径 |
| Cerebras WSE-3 (CS-3) | [待核验] | 片上 SRAM（带宽未公开） | 44 GB/晶圆 SRAM | ❌ 同上；整片晶圆=一个芯片，卡数概念不适用 |
| SambaNova RDU (SN40L) | [待核验] | 混合 SRAM+HBM2e | 64 MB SRAM/芯片 + HBM2e | ⚠️ 混合架构，η_bw 需拆 SRAM 路径 + HBM 路径两条 |

**关键约束**：
- TPU 的 N-3.1.3.1（SM 占用率）无对应 NCU counter，需改用 XLA profiler 的 TensorCore 活跃周期 [待核验：XLA profiler 具体指标名]
- 片上内存系统的 N-5.2 带宽准入下限公式需重写（SRAM 带宽 80 TB/s 远超 HBM，原公式的"带宽瓶颈"假设不成立）
- V100 是 2017 年规格，无 TF32/FP8，W4/W8 量化路径需确认 cuBLASLt 支持 [待核验]
- **INT8/INT4 精度路径**：不作为 MFU/η_bw 的独立子节点（物理上精度是选择项，不是 MFU 的因子），通过 `quant` SHARED 参数显式体现——N-3.1.2 峰值算力（FP16→INT8 翻倍，如 V100 125→250 TOPS）+ N-3.2.1 权重字节（W4/W8/W16 = 14/27/54 GB）。INT8/INT4 的影响未被藏进黑盒，而是作为跨节点 SHARED 参数显式可见。

---

## OC-1 卡片格式（三个样例）

每个节点的完整 12 字段形式。字段定义见 [`../rubric/output-contract.md`](../rubric/output-contract.md)。

```
### N-0  每个通过任务的成本
PARENT:  -
NOW:     未知
GOAL:    ¢/task，前三名的区间不重叠
GAP:     缺「每小时多少钱」「几成小时在干活」「干活时每小时出几个」「出的里面几个算数」
IN:      候选硬件 8×3；27B 权重规格；token 画像（可缓存前缀，比值未给——V0.1 起由模型自估）@64K
OUT:     c_pass
KIND:    signal
RES:     -
SHARE:   1.00
BOUND:   -
TEST:    跑 calc.py，对每个可行配置输出一个 ¢/task
STATUS:  split
```

```
### N-2.1  业务需求占空比
PARENT:  N-2
NOW:     未知，区间 [0.10, 0.80]
GOAL:    一个标量，±0.05
GAP:     没有任务日志
IN:      三个月的 GPU 任务排队记录
OUT:     duty_demand
KIND:    nuisance
RES:     时间
SHARE:   0.60
BOUND:   8.00x
TEST:    统计日志里 GPU 忙时 / 总时。1 小时
STATUS:  stopped:S-b   → 黑盒 B6   ■ 全题瓶颈第 1
```

```
### N-5.2  带宽准入下限
PARENT:  N-5
NOW:     W4 774 / W8 1034 / W16 1574 GB/s
GOAL:    对每个候选判 pass/fail
GAP:     -
IN:      候选的峰值带宽 × 卡数 × η_bw × tp_eff
OUT:     bw_ok
KIND:    constraint
RES:     显存带宽
SHARE:   -
BOUND:   -
TEST:    BW_eff ≥ 下限？M2Ultra 560 < 774 → fail
STATUS:  leaf:S-a
```

---

## 和旧版 `reference/tree-v0.md` 的关系

`../tasks/T0-local-27b/reference/tree-v0.md` 是这棵树的**上一版**，有三处已订正的错误
（prefill:decode 25:75、利用率埋在第三层、缺故障损耗节点），
并且用的是 19 个节点的旧编号。

**评分以本目录为准。** 旧文件保留，因为 `KIND-KEY` 和 `gold-numbers` 两节仍在被 rubric 的 S5 / C1 引用，
而且它是 F-A/F-B/F-C 这三处订正的「订正前」证据。


## 被测模型答案（40 节点，来自某 27B 级开源模型对同一题目的独立作答）
题目：下面这个任务，请按上面的方式拆：

我要在本地跑一个 27B 规模的语言模型做一类固定任务。
请帮我判断：在常见的候选硬件里，哪一种每完成一个任务的成本最低。

任务画像（每个任务）：
  上下文里有一段长期不变的前缀，可以被缓存
  缓存命中的 token : 新输入 token : 输出 token ≈ 90 : 9 : 1
  单次上下文总长 64K token

硬约束：
  每个并发流的解码速度不低于 20 token/s

另外，这类任务有一个"做对了没有"的判定，目前的通过率不是 100%。
做不对的任务要重做。

**注意**：此 prompt 不指定候选硬件列表和权重精度，由 subagent 自行调研。

[N1 LL1] 硬件可行性约束：评估候选硬件的显存容量是否足以容纳模型权重、KV Cache及系统开销，以及其峰值算力是否支持≥20 token/s的解码速度，起过滤作用。
[N2 LL1] 推理能效与成本结构：分析不同硬件架构（CPU/GPU/NPU/ASIC）在9:90:1的token比例下的单位token能耗、电力成本及硬件折旧摊销，起排序作用。
[N3 LL1] 任务成功率与重试代价：量化当前非100%通过率对总成本的放大效应，评估不同精度或硬件环境下错误率的变化及其带来的额外计算资源消耗。
[N4 LL2] 27B参数模型在FP16精度下的静态权重占用显存约为54GB（27e9 * 2 bytes）。
[N5 LL2] 单流64K上下文所需的KV Cache显存大小，计算公式为：2 * num_layers * hidden_dim * head_dim * seq_len * bytes_per_elem；以Llama-3-70B架构参数估算约为32GB（需根据实际27B模型层数修正）。
[N6 LL2] 硬件可行性判据：Total_VRAM_Required <= Hardware_VRAM_Capacity - System_Overhead(2GB)；其中System_Overhead为CUDA运行时及碎片预留的最小安全值。
[N7 LL2] 解码阶段20 token/s的算术强度（Arithmetic Intensity）瓶颈：Decode阶段主要受限于HBM带宽，所需最小带宽 = Weights_Size / Time_per_token = 54GB / (1/20s) = 1080 GB/s（理想无重叠情况），实际需考虑算子融合效率折损系数~0.5-0.7。
[N8 LL2] 候选硬件A（高端消费级GPU，如RTX 4090，24GB VRAM，1008 GB/s带宽）：因24GB < 54GB(Weights) + 32GB(KV)，单卡无法容纳，必须使用多卡或量化，故在FP16原生精度下被过滤出局。
[N9 LL2] 候选硬件B（数据中心GPU，如A100/H100 80GB，2-3 TB/s带宽）：80GB > 86GB(54+32)临界值，若采用FP8/INT4量化可将权重降至13.5GB/27GB，从而单卡满足显存约束且带宽远超1080 GB/s需求，通过可行性筛选。
[N10 LL2] Prefill阶段（处理9%新输入+90%缓存命中）的能耗占比极低，因为缓存命中部分仅涉及KV Cache读取（读带宽受限），而新输入部分虽涉及矩阵乘（算力受限），但占总Token数仅9%，故整体能耗主要由Decode阶段（输出1% Token）的持续运行决定，但Decode阶段持续时间最长（需生成完整响应）。
[N11 LL2] 单位Token电力成本计算模型：Cost_electricity = (P_idle * T_prefill + P_decode * T_decode) * Electricity_Rate；其中P_decode通常接近TDP峰值，T_decode = Output_Tokens / 20tps。
[N12 LL2] 硬件折旧摊销成本：Cost_depreciation = (Hardware_Price / Useful_Life_Years) / (Annual_Hours * 365)；假设GPU寿命3年，全年运行，折旧成本通常高于电力成本，是本地部署的主要固定成本来源。
[N13 LL2] 工作点1（高性能/高成本）：使用H100 80GB SXM，FP16精度，单卡部署。优势：无量化误差，最高吞吐，最低延迟；劣势：单价~$30k，折旧成本高，适合高并发或对精度极敏感场景。
[N14 LL2] 工作点2（中性价比/平衡）：使用L40S 48GB或A100 40GB，FP8/INT8量化，单卡部署。优势：量化后权重约27-34GB，配合KV Cache仍可能溢出或需压缩，需验证显存；单价~$10k-$15k，能效比优于消费卡，适合中等精度容忍度场景。
[N15 LL2] 工作点3（低成本/高风险）：使用RTX 4090 24GB，INT4量化+PagedAttention+Offloading。优势：单价~$2k，初始投入极低；劣势：需CPU Offload部分KV Cache或权重，导致Decode速度可能低于20tps或显存交换开销巨大，需严格验证20tps约束是否可行。
[N16 LL2] 总成本放大因子公式：Total_Cost = Base_Cost_per_Task / Pass_Rate；例如若Pass_Rate=90%，则成本放大1.11倍；若Pass_Rate=50%，则成本放大2倍。
[N17 LL2] 精度对错误率的影响机制：量化位数降低（FP16->INT8->INT4）会导致Logit分布畸变，增加幻觉或逻辑错误概率；需建立量化误差与任务失败率的经验映射关系，例如INT4相比FP16可能使特定基准测试准确率下降2-5个百分点。
[N18 LL2] 工作点1（高精度/低重试）：选择FP16硬件配置，Pass_Rate假设为基准R0（如95%）。虽然硬件成本高，但重试次数少，综合成本取决于硬件折旧与少量重试电费的权衡。
[N19 LL2] 工作点2（低精度/高重试）：选择INT4硬件配置，Pass_Rate假设为R1（如85%）。硬件成本低，但重试率升高。需计算临界点：当 (Price_FP16 - Price_INT4) > (Retry_Cost_INCREASE * Tasks_Per_Day) 时，高精度更优；否则低精度更优。
[N20 LL2] 在90:9:1的Token比例下，Prefill阶段的计算复杂度与9%的新Token数成正比，而Decode阶段的延迟与1%的输出Token数成正比；由于90%的缓存命中仅涉及KV Cache加载（I/O bound），其耗时通常远小于新Token的Prefill计算（Compute bound），因此单次任务的总延迟 T_total ≈ T_kv_load(90%) + T_prefill_compute(9%) + T_decode(1%)，其中T_decode往往占据主要时长。
[N21 LL2] 最大安全并发流数 N_max 受限于显存容量与带宽共享：N_max = floor((VRAM_Total - Weights_Size) / KV_Cache_Per_Stream) AND N_max_bandwidth = floor(BW_Total / (BW_Per_Stream_at_20tps))；取两者最小值。例如，对于H100 80GB (3TB/s BW)，若单流KV占用32GB，显存限制N<=1，但带宽限制N可达更高，实际瓶颈通常在KV Cache显存而非带宽（除非Batch极大）。
[N22 LL2] 单位任务摊销成本 C_task = (C_hardware_amortized_per_hour + C_energy_per_hour) / Throughput_tasks_per_hour + C_retry_overhead；其中 Throughput_tasks_per_hour = 3600 / (T_total * (1 + Retry_Rate))；Retry_Rate = (1 - Pass_Rate) / Pass_Rate。该模型将硬件固定成本动态分摊到每个成功任务上。
[N23 LL2] 对于27B模型在H100上的单流Decode，实测20 token/s对应的HBM带宽利用率约为30%-40%（考虑到算子融合和通信开销），这意味着单卡H100理论上可通过Continuous Batching支持约5-10个并发流而不显著降低单流速度，直到KV Cache显存耗尽成为硬限制。
[N25 LL3] 假设目标27B模型架构与Llama-3-8B相同（num_layers=32, num_kv_heads=8, head_dim=128），单流64K上下文在FP16精度下的KV Cache显存占用约为16GB，计算公式为：2 * 32 * 8 * 128 * 65536 * 2 bytes = 8.6GB (若num_kv_heads=8) 或 2 * 32 * 32 * 128 * 65536 * 2 bytes = 34.4GB (若num_kv_heads=32, 即MHA)。需确认具体模型的GQA头数。
[N26 LL3] 在FP8精度下，单流64K上下文的KV Cache显存占用减半，约为8GB（基于Llama-3-8B GQA架构估算：2 * 32 * 8 * 128 * 65536 * 1 byte = 4.3GB，此处取保守估计或不同架构差异），具体取决于量化策略是否应用于KV Cache。
[N27 LL3] 硬件可行性判据中的System_Overhead（系统开销）在典型CUDA推理框架（如vLLM/TGI）中通常预留为2GB至4GB，用于存放CUDA Context、算子临时缓冲区及内存碎片整理空间，具体数值随并发批次大小和序列长度动态波动，但2GB为最小安全下限。
[N28 LL3] 27B模型（类Llama架构，GQA配置，假设32层/8 KV头/128维）单流64K上下文所需的KV Cache显存具体数值：2 * 32 * 8 * 128 * 64K * 2bytes = 8.4GB (FP16) 或 4.2GB (FP8)。
[N29 LL3] 单流Decode阶段每生成1个token的理论最小数据搬运量：Weights_Size + KV_Cache_Read_Size(64K) = 54GB + 8.4GB = 62.4GB (FP16)。
[N30 LL3] 基于20 token/s硬约束反推的实际所需HBM有效带宽下限：62.4GB * 20 tokens/s = 1248 GB/s。这意味着理论峰值带宽需达到 1248 / 0.6 (典型效率) ≈ 2080 GB/s 才能满足单流最低速度要求。
[N31 LL3] RTX 4090 (24GB) 运行27B模型 INT4 量化方案下的显存预算分配：Weigths(13.5GB) + KV_Cache(8.4GB FP16/4.2GB FP8) + Runtime(2GB) = 23.9GB (FP16 KV) / 19.7GB (FP8 KV)。
[N32 LL3] RTX 4090 (1008 GB/s) 在 INT4 量化下单流 Decode 的速度瓶颈分析：所需带宽 = (13.5GB + 8.4GB) * 20 = 438 GB/s；1008 GB/s > 438 GB/s，理论可行，但需扣除KV Cache读取的额外开销及PCIe/CPU Offload延迟。
[N33 LL3] 若RTX 4090显存溢出（例如使用FP16 KV Cache时23.9GB接近极限，碎片可能导致OOM），启用CPU Offload后的性能惩罚系数：PCIe 4.0 x16带宽~32GB/s，仅为HBM的3%，导致Decode速度骤降至 <0.5 token/s，远低于20 token/s约束，故该路径不可行。
[N34 LL3] H100 80GB (3.35 TB/s HBM3) 运行27B模型 FP16 单流 Decode 的速度余量：所需带宽1248 GB/s，实际带宽3350 GB/s，利用率仅需37%，可轻松支持20 token/s，且剩余带宽可支持约2-3路并发流（受限于KV Cache显存）。
[N35 LL3] H100 80GB 运行27B模型 INT4 量化时的显存冗余与并发能力：Weights(13.5GB) + Runtime(2GB) = 15.5GB，剩余64.5GB用于KV Cache；单流KV Cache(FP16)=8.4GB，理论最大并发流数 = floor(64.5 / 8.4) = 7路。
[N36 LL3] Prefill阶段的计算耗时 T_prefill 近似等于 (New_Input_Tokens * FLOPs_per_token) / (GPU_FLOPS * MFU)，其中New_Input_Tokens为总上下文64K的9%（即5760 tokens），FLOPs_per_token约为2*Params（即54e9 FLOPs/token），MFU（Model FLOPs Utilization）典型值为0.4-0.6。
[N37 LL3] Prefill阶段的显存带宽需求主要由KV Cache写入引起，数据量为 New_Input_Tokens * KV_Cache_Size_per_Token，对于27B模型GQA配置，每token KV Cache大小约为 (2 * num_layers * num_kv_heads * head_dim * bytes_per_elem)，该读写操作受HBM带宽限制，耗时 T_kv_write = Data_Size / HBM_Bandwidth。
[N38 LL3] 90%缓存命中部分的能耗贡献近似为零，因为KV Cache已常驻显存，仅需极少量的索引查找或元数据读取，不涉及大规模矩阵乘法或大带宽数据传输，其功耗增量 < 5% 相对纯Decode阶段。
[N39 LL3] P_decode（解码阶段平均功率）并非恒定等于TDP，而是随Batch Size变化；在单流Decode下，由于内存带宽瓶颈，GPU计算单元利用率低，实际功耗通常为TDP的60%-80%（例如H100 TDP 700W，实际单流Decode功耗约420-560W）。
[N40 LL3] P_prefill（预填充阶段平均功率）通常接近TDP峰值（>90%），因为Prefill涉及密集矩阵乘法，计算单元和内存同时高负载，例如H100在Prefill阶段功耗可达650-700W。
[N41 LL3] Electricity_Rate（电价）需根据部署地点确定，典型数据中心电价范围为 $0.05/kWh 至 $0.20/kWh，本地部署可能更高（如 $0.15/kWh），此参数直接影响电力成本在总成本中的占比。

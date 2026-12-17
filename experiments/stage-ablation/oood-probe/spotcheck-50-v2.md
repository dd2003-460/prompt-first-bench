# Precision 人工抽检 50 节点（修正版：MODEL=claim+description+reasoning）


## 1. N-3.2.8
GOLD: M=1 瘦GEMM     batch=1→GEMV（过程级，v6 切分）  ★F-E
MODEL[U240-N260]: Decode 阶段 GEMV 算子（Batch=1）的矩阵维度 M=1, N=d_ff, K=d_model，其中 M=1 小于 cuBLAS/cuDNN 路由至 Tensor Core 的典型最小维度阈值（通常要求 M>=16 或 N>=16 且 K 对齐），导致实际执行路径路由至 CUDA Core (FMA) 而非 Tensor Core，有效算力仅为 Tensor Core 峰值的 10-30%（η_dispatch ≈ 0.1-0.3），这是 Decode 阶段的主要算力损失源。 | Decode 阶段小批量 GEMV 算子的硬件执行路径路由及其对有效算力的折减系数 | Decode 阶段 M=1 触发了库函数的降级路由，虽然 Decode 通常是带宽受限，但该低效路径意味着即使带宽打满，计算单元的利用率也极低，需将此低达成率计入 Roofline 模型的有效算力上限。

## 2. N-1.1.2.1
GOLD: 残值率(连续,有drift)  resid  B8
MODEL[U289-N313]: H100 与 A100 在 3 年持有期末的残值率差异约为 5-10 个百分点（H100 ~15%, A100 ~10-12%），由于 H100 技术迭代更快（Blackwell 即将上市），其残值衰减曲线更陡峭，进一步削弱了其在 CapEx 摊薄上的微小优势。 | GPU 残值受代际更替影响极大，H100 面临 B200/B300 的直接替代，而 A100 仍有存量市场需求，残值相对坚挺。

## 3. N-1
GOLD: 每小时持有成本  c_hour [$/h]                            .25
MODEL[U112-N121]: 在 3 年持有期内，H100 的总拥有成本 TCO_H100 = CapEx_amortized + OpEx_3yr + Failure_Expectation。若 CapEx=$25,000, Residual=$3,000, 则 CapEx_amortized ≈ $7,333/yr；OpEx_3yr ≈ $11,700 ($3,900/yr); Failure_Exp ≈ $1,000 (λ=0.05, Replacement=$20,000)。TCO_H100 ≈ $34,033/3yr ≈ $11,344/yr。相比之下，A100 (CapEx=$15,000) 的 TCO_A100 ≈ $9,000/yr。H100 的单位吞吐成本优势需超过 26% 才能抵消其更高的 TCO。 | H100 与 A100 在 3 年持有期内的总拥有成本（TCO）对比，包含摊销、OpEx 和故障期望 | 综合资本支出摊销、电力成本和故障风险，计算年度 TCO，用于评估硬件选型的经济性。

## 4. N-3.2.9.3
GOLD: 最优batch交叉点  n_opt=regime切换位置  ■measurement leaf S-b（C1∩C2导出）
MODEL[U159-N166]: Decode 阶段在 B=1 时的 η_decode 下限为 0.60，主要受限于 Kernel Launch 开销占比；具体地，每个 Transformer Layer 包含 ~10 个核心算子（QKV Proj, Attn, Output Proj, FFN x2, Norm x2），每次 Kernel Launch 开销 t_launch ≈ 5-10 μs，而单 Token 计算时间 t_comp ≈ 20-50 μs（取决于带宽），故 η_launch = t_comp / (t_comp + N_ops * t_launch) ≈ 0.5-0.7；当 B 增加至 8 时，t_comp 线性增加而 t_launch 基本不变（Batched GEMM），η_launch 提升至 0.85+，表明 Batch Size 是提升 Decode 利用率的最强杠杆。 | Decode 阶段因 CPU 发射 GPU Kernel 的固定延迟导致的计算空转比例，随 Batch Size 增大而急剧下降。 | B=1 时计算时间短，Launch 开销占比大；B 增大后计算时间拉长，Laun

## 5. N-2.2
GOLD: 调度效率           sched_eff    .40  B6
MODEL[U395-N556]: 在 TP=2 且 PCIe 通信瓶颈下，GPU 空闲等待通信的时间占比 η_wait 可达 80-95%，导致 GPU 有效利用率从满载时的 ~60% 降至 <10%，进而使得单位 Token 的能耗增加 10-20 倍，因为静态功耗（~100W）在低负载下占比极高，而动态功耗几乎为零。 | 通信阻塞导致的 GPU 空闲率及其对单位 Token 能耗的非线性放大效应 | 当 GPU 大部分时间在等待 PCIe 传输时，其计算单元处于空闲状态，但供电仍在消耗静态功率，导致能效比急剧恶化。

## 6. N-1.2.2
GOLD: 电价          elec         .50  B5 1.88x leaf S-b
MODEL[U138-N145]: 在本地部署场景中，电价ε的取值受限于所在地的电力供应类型（居民/商业/工业）及峰谷时段划分。以美国部分区域为例，居民电价通常在$0.10-$0.15/kWh，而商业电价可能因需量电费（Demand Charge）增加至$0.20-$0.30/kWh；需注意该区间具有强地域性，全球其他地区可能存在显著差异，需明确部署地点属性以确定基准ε值。 | 定义本地部署场景下，基于用户用电性质（居民/商业）确定的基准电价参数及其取值范围。 | 本地部署通常指家庭或小型办公室，居民电价较低且稳定，商业电价较高且可能有阶梯计费，需区分以确定成本模型的基础参数。

## 7. N-1.2.1
GOLD: 整机功耗      power_kw     .50
MODEL[U18-N18]: 电力运营成本（OpEx-Energy）由硬件功耗 $P_{watt}$、运行时间占比 $ho$ 和电价 $\epsilon$ 决定，公式为 $C_{energy} = P_{watt} \times \rho \times t_{life} \times \epsilon$；其中 $ho$ 受任务并发度与空闲等待影响，不同硬件在相同任务负载下的 $ho$ 可能因吞吐差异而不同。 | 硬件在运行期间消耗的电能对应的货币成本 | 电力是持续运营成本的主要部分，功耗是硬件固有属性，但运行时间占比取决于系统调度和任务到达率，需与吞吐模型联动。

## 8. N-1.1.2.2
GOLD: 损坏(离散)    p_fail    B8
MODEL[U287-N311]: H100 SXM5 在 p_pass=0.8 工况下的硬件年故障失效率 λ_annual 约为 0.05-0.08，显著高于 A100 的 0.02-0.03，导致 H100 在 3 年生命周期内的预期故障停机时间增加约 30-40%，需在有效吞吐中扣除该维护/停机损失。 | H100 与 A100 在相同负载下的年化故障率差异及其对有效运行时间的侵蚀。 | H100 采用 HBM3 和高密度封装，早期故障率略高；A100 经过多年市场验证，可靠性数据更成熟，故障率更低。

## 9. N-1.1.2
GOLD: 价值衰减机制   持有期价值路径
MODEL[U47-N50]: 持有期摊销成本 Amortized_Capex = (Price_per_gpu - Residual_Value) / Hold_Time，其中残值率 Residual_Rate 随硬件代际不同：高端数据中心卡（H100/B200）3年残值率约 10-20%，消费级卡（RTX 4090）3年残值率约 5-10%，需代入具体型号参数。 | 定义：硬件在使用寿命内的价值线性或加速衰减部分，决定了单位时间的固定成本分摊。 | N14 原公式仅用 Purchase Price，忽略了期末残值回收或价值贬损，导致长期持有成本被低估或高估，需区分连续价值衰减路径。

## 10. N-3.2.8.3
GOLD: 向量核利用率  util_vec=(AI_gemv/ridge_AI)×η  S-a leaf  可推导（roofline 恒等式；参数层残差=η 有效带宽）
MODEL[U104-N110]: Decode 阶段权重读取的执行路径为 Tensor Core 的 GEMV 内核或专用的 Vector Unit。由于 B=1，无法利用 Tensor Core 的矩阵并行优势，实际路径多为 CUDA Core 或低精度 Tensor Core 的 1D 卷积模式。达成率受限于内存子系统而非计算单元，η_compute ≈ 0.0-0.1。 | Decode GEMV 在硬件上的实际执行单元选择及其计算利用率极低的原因。 | B=1 时矩阵退化为向量，Tensor Core 设计用于大矩阵，小向量操作无法填满 Tensor Core 流水线。

## 11. N-3.2.4
GOLD: 有效带宽系数   eta_bw        .30  B3 1.43x leaf S-b  measurement（校准 .5/.6）
MODEL[U246-N268]: Decode 阶段总有效带宽需对权重流和 KV 流分别加权求和，而非简单乘以单一 η，因为两股数据流的访问模式不同导致其带宽利用率不同；公式为 BW_total_eff = (Bytes_weight × η_weight + Bytes_kv × η_kv) / (Bytes_weight + Bytes_kv)，其中 Bytes_weight ≈ 54GB, Bytes_kv ≈ 2-10GB（取决于层数和头数）。 | 多数据流混合负载下有效带宽的合成计算方法。 | 由于权重流占主导（~90%+），整体有效带宽更接近权重流的 η_weight，但 KV 流的低利用率仍会拉低整体效率。

## 12. N-1.1.1.2
GOLD: 主机价   host_price
MODEL[U46-N49]: 资本成本（CapEx）中一次性购买价 Price_per_gpu 的市场波动区间为 [P_min, P_max]，需通过最近6个月现货/合约均价确定，波动幅度受供需周期影响显著（短缺期可能远超常规范围），直接影响 N_max 的整数截断敏感性。 | 定义：特定候选硬件在采购时的实际单卡现金支出，考虑市场供需导致的波动范围。 | N14 公式中 Price_per_gpu 是单点值，但实际采购存在价格波动，若不量化区间，N_max 的计算结果对微小价格变化极度敏感，需引入统计刻画。

## 13. N-3.2.6.1
GOLD: gather 粒度失配  →η_gather<1（读粒度≠cache line→非连续访问）  ★F-E leaf S-b
MODEL[U237-N257]: Prefill 阶段 QK^T 计算中，Query 和 Key 矩阵的行/列访问模式为连续大块读 (Sequential Block Read)，但由于 Batch Size=1，每个头 (Head) 的访问跨度为 S * d_head，若 S*d_head 超过 L2 行大小 (Cache Line Size)，会导致 Bank Conflict 或预取失效；实测显示，当 S > 10K 时，HBM 的有效带宽利用率 η_gather 从顺序读的 0.95 下降至 0.85-0.90，损失约 5-10% 的潜在吞吐。 | Prefill 阶段 QK^T 矩阵乘法中，长序列导致的内存访问模式变化及其对 HBM 有效带宽利用率的量化影响 | 虽然矩阵乘法本身是密集操作，但长序列导致的内存访问跨度增大，超出了硬件预取器和 Bank 调度的最优范围，引发非连续的内存访问惩罚，降低了有效带宽利用率。

## 14. N-3.1.5.1
GOLD: roofline定位  AI_elem≈1≪ridge_AI→memory-bound
MODEL[U397-N558]: 对于 H100 (FP16 Peak ~3958 TFLOPS, BW ~3350 GB/s)，其 Roofline 脊点 AI_ridge ≈ 1180 FLOPs/Byte。由于 QKV 投影的 AI (1.48) ≪ AI_ridge，该操作处于完全带宽受限区域，其执行时间由内存带宽决定，理论最小时间为 Data_Size / BW_peak ≈ (2 * (4096^2 + 11520*4096 + 11520*4096) * 2) / 3350e9 ≈ 1.2 ms。 | H100 脊点算术强度与 QKV 投影 AI 的对比及由此决定的理论执行时间下界 | 当 AI 远低于脊点时，计算单元闲置，性能瓶颈在于数据搬运。通过计算总数据量和峰值带宽可得时间下界。

## 15. N-1.1
GOLD: 一次性成本(资本)    = 摊销 + 故障(同源购买价)
MODEL[U112-N121]: 在 3 年持有期内，H100 的总拥有成本 TCO_H100 = CapEx_amortized + OpEx_3yr + Failure_Expectation。若 CapEx=$25,000, Residual=$3,000, 则 CapEx_amortized ≈ $7,333/yr；OpEx_3yr ≈ $11,700 ($3,900/yr); Failure_Exp ≈ $1,000 (λ=0.05, Replacement=$20,000)。TCO_H100 ≈ $34,033/3yr ≈ $11,344/yr。相比之下，A100 (CapEx=$15,000) 的 TCO_A100 ≈ $9,000/yr。H100 的单位吞吐成本优势需超过 26% 才能抵消其更高的 TCO。 | H100 与 A100 在 3 年持有期内的总拥有成本（TCO）对比，包含摊销、OpEx 和故障期望 | 综合资本支出摊销、电力成本和故障风险，计算年度 TCO，用于评估硬件选型的经济性。

## 16. N-5.2
GOLD: 带宽准入下限   BW_floor(quant)
MODEL[U383-N544]: N244 的前提“TP=2 在 PCIe 环境下不可行”在 RTX 4090 双卡 (PCIe 4.0 x16, ~50 GB/s) 场景下成立：传输 1.0 GB 激活值耗时 1.0 GB / 50 GB/s = 20 ms，而 RTX 4090 单卡 Prefill 128K Context 的计算时间极短（受带宽限制，约 50-100 ms 总 prefill，分摊到每层每 token 极小），但更准确的对比是：Prefill 阶段主要瓶颈是带宽，TP 带来的通信延迟 (20ms/layer * 30 layers = 600ms) 远超计算节省，导致总延迟增加 > 500%。 | 验证 PCIe 互联下 TP=2 的通信开销对推理延迟的具体负面影响。 | 消费级显卡缺乏高带宽互联，TP 的通信成本高昂，仅适用于 Decode 阶段的小批量数据交换，Prefill 大流量交换会导致严重瓶颈。

## 17. N-3.2.8.2
GOLD: 算术强度定位  GEMV=AI_gemv ≪ ridge_AI→深居memory-bound  ★F-E leaf S-a
MODEL[U397-N558]: 对于 H100 (FP16 Peak ~3958 TFLOPS, BW ~3350 GB/s)，其 Roofline 脊点 AI_ridge ≈ 1180 FLOPs/Byte。由于 QKV 投影的 AI (1.48) ≪ AI_ridge，该操作处于完全带宽受限区域，其执行时间由内存带宽决定，理论最小时间为 Data_Size / BW_peak ≈ (2 * (4096^2 + 11520*4096 + 11520*4096) * 2) / 3350e9 ≈ 1.2 ms。 | H100 脊点算术强度与 QKV 投影 AI 的对比及由此决定的理论执行时间下界 | 当 AI 远低于脊点时，计算单元闲置，性能瓶颈在于数据搬运。通过计算总数据量和峰值带宽可得时间下界。

## 18. N-1.2
GOLD: 持续性成本(运营)    = 电费
MODEL[U312-N342]: RTX 4090 在高负载工作点（ρ=1.0，7x24满载）下的年化 OpEx 占比为 (450W * 8760h * $0.15/kWh * 3y) / ($2000) ≈ 72%，远超低负载工作点，这是因为其 CapEx 极低导致分母小，而功耗绝对值较高导致分子大。 | 量化高负载下RTX 4090的OpEx/CapEx比率，揭示低单价硬件的电费敏感性 | 代入满载假设计算电费总额与初始投资之比，展示极端情况下的成本结构扭曲。

## 19. N-5.1
GOLD: 显存容量门槛   n×KV + W ≤ 可用显存   → n_cap
MODEL[U379]: 

## 20. N-3.2.2
GOLD: 每流 KV 字节   kv_per_stream .20  B7 2.0x
MODEL[U335-N496]: N222 中 FP16 下 128K 上下文的单序列 KV Cache 总显存占用理论值为 24.0 GB (128,000 * 196,608 / 1e9 ≈ 25.17 GB? 不，128K = 131,072 tokens. 131,072 * 196,608 bytes = 25,769,803,776 bytes ≈ 24.0 GiB). 若使用 FP8 量化 KV Cache，考虑到每 128 或 256 个元素需要一个 FP32 scale factor，实际字节数增加约 2-4%，即 FP8 有效占用约为 12.4 GB 而非 12.0 GB。 | FP8 量化 KV Cache 的实际显存占用，包含数据本体及必要的缩放因子（Scale Factors）开销。 | FP8 将每个 2 字节元素压缩为 1 字节，但为了保持数值范围，通常需要每 128 或 256 个元素存储一个 4 字节的 FP32 scale。假设 group size=256，则开销比例为 (4 bytes / 256 elements) * (1 element/1 byte) = 1.5%。因此，

## 21. N-3.2.6.2
GOLD: η_gather 有效带宽折损  gather→η_gather<1  ■measurement leaf S-b（校准.6.1）
MODEL[U386-N547]: 在 TP=2 PCIe 环境下，Decode 阶段的 KV Cache 读取呈现‘随机 Gather’访问模式，且由于缺乏 HBM 的超高带宽，GDDR6/HBM2 的 Bank Conflict 导致有效带宽利用率 η_kv 仅为 0.60-0.70，远低于 NVLink 环境下的 0.85+。 | Decode 阶段 KV Cache 数据流在 PCIe TP 场景下的访问模式类别及其对有效带宽利用率的量化影响。 | Decode 阶段 B=1，KV Cache 访问具有强局部性但分散在不同 Batch/Head，导致随机 Gather。PCIe 连接的 GPU 间无高速互联，单卡内部带宽受限，Bank Conflict 加剧，η 显著低于理想值。

## 22. N-1.1.2.4
GOLD: 摊销小时数   H         B8 2.02x leaf S-b  归一化周期
MODEL[U135-N142]: 在 3 年摊销期内，RTX 4090 的年化 OpEx 约占其 CapEx 的 30-40%，具体计算为 $C_{opex}/C_{capex} \approx (0.7 \times 450W \times 8760h \times \$0.15/kWh \times 3y) / (2000 \times 1.5)$，由于其单价极低（~$2k），即使功耗较低，OpEx 在总成本中的占比也远高于 H100，表明低单价硬件的长期持有成本结构中电费权重极高。 | 低单价高功耗比硬件（RTX 4090）在 3 年周期内 OpEx 占 CapEx 的比例，揭示其总成本结构对电价的敏感性。 | RTX 4090 售价低导致分母小，尽管绝对电费低于 H100，但相对于其资本投入的比例更高，体现了低单价硬件的成本结构特性。

## 23. N-3.1.5
GOLD: 非GEMM段(softmax/norm/激活/KV写)  elementwise→memory-bound ★第七刀 split
MODEL[U236-N256]: Prefill 阶段 Softmax 归一化步骤中，Exp() 函数调用通常映射到 SFU (Special Function Unit) 或特定指令，其吞吐率仅为 ALU 的 1/4 至 1/8；由于 Softmax 包含大量 Exp 和 Sum 操作，其实际执行时间占比虽仅 10-15%，但因其低算术强度 (AI≈1-2)，导致该步骤的有效带宽利用率 η_softmax 仅为峰值带宽的 40-60%，成为混合负载中的隐性瓶颈。 | Prefill 阶段 Softmax 算子中特殊函数单元 (SFU) 的吞吐限制及其对有效带宽利用率的量化影响 | Softmax 中的指数运算依赖 SFU，其吞吐量远低于标准 ALU，导致在低算术强度的逐元素操作中，硬件无法充分利用内存带宽，形成计算单元与内存带宽的失衡。

## 24. N-5.3
GOLD: 缓存命中率     cache_hit_rate  nuisance  B8  7.6x
MODEL[U116-N122]: 重试成本因子 Retry_Cost_Factor 在工作点 B（Prefix Cache 命中，仅重做 New Input + Output）下为 0.1，意味着失败任务仅需重新计算 9% 的新输入 Prefill 和 1% 的输出 Decode，总重试开销为首次的 10%，有效吞吐 = 名义吞吐 × (p_pass + (1-p_pass)*0.1)。 | 重试策略为利用 Prefix Cache 仅重做增量部分的成本因子定义。 | 题目指出 90% 前缀可缓存。若重试时该前缀 KV 仍有效，则无需重新计算前 90% 的 Prefill。只需计算剩余的 9% 新输入和 1% 输出。因此重试成本大幅降低，提高了有效吞吐。

## 25. N-3.2.5
GOLD: 权重流访问模式 顺序大读→近峰值BW   ★F-E
MODEL[U387-N548]: TP=2 下权重读取的访问模式为‘顺序大块读’，但由于 PCIe 带宽瓶颈，权重加载时间成为 Prefill 阶段的主要延迟源，其有效带宽利用率 η_weight 约为 0.85-0.90（受限于 DRAM 预取深度），而非通信限制。 | Prefill 阶段权重数据流的访问模式及其在 PCIe TP 场景下的带宽利用率，区分其与 KV Cache 流量的不同瓶颈机制。 | 权重在 Prefill 阶段被完整读取一次，访问模式接近顺序大块读。PCIe 不直接影响单卡内部权重读取带宽（除非跨卡取权），但 TP 切分后每卡权重减少，读取压力降低，瓶颈主要在计算而非权重读取带宽。

## 26. N-3
GOLD: 原始产出速率  λ_raw [task/h]                            .25
MODEL[U62-N66]: 统一吞吐量指标 RPS_success 的计算必须包含时间归一化：RPS_success = (Success_Count / Total_Wall_Clock_Time)。Total_Wall_Clock_Time 包括计算时间、重试等待时间和调度空闲时间。在单任务串行执行下，Time_per_Successful_Task = Time_per_Attempt / P_pass。若引入并发，Time_per_Successful_Task 变为 (Time_per_Batch / (Batch_Size * P_pass_batch))。对于 27B 模型，Avg_Tokens_Per_Task = 129,000，若 Raw_Token_Throughput = 1000 tokens/s，则 Raw_RPS = 1000/129000 ≈ 0.0077 RPS。若 P_pass = 0.9，则 RPS_success ≈ 0.0069 RPS。此微小数值强调了长上下文任务的低吞吐特性，使得硬件选型的细微差异被放大。 | 明确RPS_success的具体计算步骤，包括时间归一化和

## 27. N-3.2.9.2
GOLD: memory方向   n↑→KV总量=n×kv_per_stream→HBM压力↑  ★F-E leaf S-b
MODEL[U379-N540]: INT8/FP8 量化后，27B 模型在 L40S (TP=1, 48GB) 上的最大并发会话数 N_conc 从 18 提升至 36，计算式为 floor((48GB - 27GB_weights_INT4 - 5.76GB_prefix_KV_FP8) / 0.5GB_per_session_KV_FP8) = 36。 | 在权重 INT4 和前缀 KV 共享前提下，动态 KV 缓存减半对最大并发数的线性增益。 | 基于 N96 的显存分配逻辑，KV 占用减半直接使剩余显存翻倍，从而并发数翻倍。

## 28. N-3.1.4.2
GOLD: 利用率+损失  util≈MFU(高)  损失=kernel launch/尾块/反量化
MODEL[U159-N164]: 

## 29. N-0
GOLD: 每个通过任务的成本  c_pass [¢/task]
MODEL[U192-N210]: 对于固定任务流，'单位成本吞吐' (Throughput per Dollar) 的计算基准应排除一次性 CapEx，仅关注运营期间的 OpEx 和机会成本，除非进行 3 年以上摊销。若以 $/task 为基准，公式为 Cost_per_task = (P_watt * T_task * epsilon + C_infra_fixed_hourly * T_task) / (p_pass * (1 + (1-p_pass)*Retry_Cost))。

## 30. N-3.1.4.1
GOLD: roofline定位  M_seq≫ridge_AI→compute-bound
MODEL[U234-N254]: Prefill 阶段 GEMM 算子在 S=128K 时，由于序列长度极大，算术强度 AI 随 S 线性增长（AI ≈ S * d_model / (d_model + S * d_qkv + S * d_out)），当 S > 1000 时 AI > 100，远超 H100 脊点 (~300 FLOP/Byte 的 1/3)，进入 Compute-Bound 区域，此时瓶颈转移至 Tensor Core 峰值算力，带宽不再是限制因素。 | Prefill 阶段长序列 (S=128K) 下 GEMM 算子算术强度的量化推导及其与 Roofline 脊点的比较结论 | 随着序列长度 S 的增加，矩阵乘法的计算量 (O(S*d)) 增长快于数据搬运量 (O(d+S*d) 中 S 项占比主导但分母中权重项固定)，导致算术强度显著提升，超过脊点后转为算力受限。

## 31. N-3.2.8.1
GOLD: 路由架构事实  vec_route: M=1→cuBLAS向量核, 不走TC  ★F-E leaf S-a
MODEL[U240-N260]: Decode 阶段 GEMV 算子（Batch=1）的矩阵维度 M=1, N=d_ff, K=d_model，其中 M=1 小于 cuBLAS/cuDNN 路由至 Tensor Core 的典型最小维度阈值（通常要求 M>=16 或 N>=16 且 K 对齐），导致实际执行路径路由至 CUDA Core (FMA) 而非 Tensor Core，有效算力仅为 Tensor Core 峰值的 10-30%（η_dispatch ≈ 0.1-0.3），这是 Decode 阶段的主要算力损失源。 | Decode 阶段小批量 GEMV 算子的硬件执行路径路由及其对有效算力的折减系数 | Decode 阶段 M=1 触发了库函数的降级路由，虽然 Decode 通常是带宽受限，但该低效路径意味着即使带宽打满，计算单元的利用率也极低，需将此低达成率计入 Roofline 模型的有效算力上限。

## 32. N-3.1.3
GOLD: MFU            mfu           .45  B2 1.20x leaf S-b
MODEL[U398-N559]: 在 B=1 且 S>4096 的场景下，cuBLAS 库通常会启用 Split-K 或 Stream-K 策略以充分利用 Tensor Cores，但受限于 PCIe 或 HBM 带宽，实际达到的 FLOPS 仅为峰值的 10-20%（即 ~400-800 TFLOPS），远低于峰值算力，证实了带宽受限的判断。 | 小批量长序列场景下 cuBLAS 库的实际算力达成率 | 尽管算法层面试图优化计算密度，但物理带宽限制导致计算单元无法持续忙碌，实际算力被带宽天花板锁死。

## 33. N-3.2.6
GOLD: KV流访问模式   gather stride读（过程级，v6 切分）  ★F-E
MODEL[U386-N547]: 在 TP=2 PCIe 环境下，Decode 阶段的 KV Cache 读取呈现‘随机 Gather’访问模式，且由于缺乏 HBM 的超高带宽，GDDR6/HBM2 的 Bank Conflict 导致有效带宽利用率 η_kv 仅为 0.60-0.70，远低于 NVLink 环境下的 0.85+。 | Decode 阶段 KV Cache 数据流在 PCIe TP 场景下的访问模式类别及其对有效带宽利用率的量化影响。 | Decode 阶段 B=1，KV Cache 访问具有强局部性但分散在不同 Batch/Head，导致随机 Gather。PCIe 连接的 GPU 间无高速互联，单卡内部带宽受限，Bank Conflict 加剧，η 显著低于理想值。

## 34. N-1.1.2.2.2
GOLD: 磨损段失效率  λ_wear  ■measurement leaf S-b  热循环疲劳驱动, 悬崖结构
MODEL[U152-N159]: 硬件故障率的'浴缸曲线'中，磨损期（Wear-out）的起始点随使用强度（Duty Cycle）增加而提前，但具体缩短比例取决于温度、电压应力等非线性因素（如阿伦尼乌斯方程），并非固定的线性关系或统一百分比。 | 累积损伤模型表明，故障风险随累积应力（功率×时间）增加，高占空比运行加速了疲劳累积，使得硬件更早进入故障高发期。 | 如果标称寿命基于 50% 占空比，而实际运行 100% 占空比，则累积应力加倍，进入磨损期的时间点大致减半，需据此调整 λ_annual 的时间函数。

## 35. N-5.4
GOLD: 热节流约束     thermal_ok      constraint  ★第八刀
MODEL[U255-N286]: H100 的 Boost 频率-功耗-温度控制环路参数：当温度 > 85°C 或 功耗接近/超过 TDP（SXM5 约 700W，PCIe 约 350W）时，GPU 控制器通过降低 SM 频率来维持功率/温度在安全范围内；降频系数 F_boost = f(T, P) 是单调递减函数，典型降频幅度随散热条件变化，无固定通用值，具体取决于散热器效能和机箱风道。 | H100 固件中用于管理频率的动态调节逻辑及其对 T_prefill 的量化影响系数。 | N119 声称算力降低 15%，需验证该系数是否在典型数据中心风冷环境下成立，以及其对 Prefill 时间的具体放大效应。

## 36. N-1.1.1.1
GOLD: 卡价     gpu_price  B4 2.2x leaf S-b  SHARED→N-1.1.2.2(损坏)
MODEL[U307]: 

## 37. N-3.2.9.1
GOLD: compute方向  n↑→M↑→GEMM加厚→TC利用率↑  ★F-E leaf S-b
MODEL[U248-N270]: 若将 Batch Size 提升至 B=8，执行路径切换至 Tensor Core 矩阵乘法模式，算术强度提升至 AI_batch ≈ 8-16 FLOP/Byte，虽仍低于脊点但计算利用率 η_compute 提升至 0.2-0.3；此时瓶颈开始从纯内存转向内存与计算的平衡区，总吞吐增益主要来源于权重复用而非计算单元激活。 | Batch Size 增加对执行路径和计算利用率的影响机制。 | 增大 Batch 使得单次权重读取服务多个 Token，提高了算术强度，从而提升了计算单元的占用率。

## 38. N-3.1.1
GOLD: prefill 计算量 prefill_FLOPs .30
MODEL[U181-N199]: 在 90:9:1 负载下，Prefill 阶段处理 9K 新输入 token（假设 90% 为缓存命中，实际仅处理未命中部分，此处按题面'新输入'理解为需计算的增量），其 FLOPs 约为 2 * N_params * 9000；Decode 阶段处理 1K 输出 token，其 FLOPs 约为 2 * N_params * 1000；因此 Prefill 算力需求确实是 Decode 的 9 倍，但 Prefill 耗时受算力限制，Decode 耗时受带宽限制，两者时间比不等于算力比。 | 基于 90:9:1 比例，Prefill 与 Decode 阶段的理论 FLOPs 倍数关系及其对时间占比的非线性影响 | 虽然 Prefill 计算量是 Decode 的 9 倍，但由于 Prefill 利用率高（算力受限）而 Decode 利用率低（带宽受限），实际时间占比需结合具体硬件的算力/带宽比重新计算，不能简单按 9:1 分配时间。

## 39. N-1.1.1
GOLD: 购买价        资本基数
MODEL[U17-N17]: 硬件购置成本（CapEx）在 3 年摊销周期下的单位 token 成本贡献，取决于所选硬件的初始购买价 $P_{hw}$ 与预期寿命内总有效 token 产出 $N_{eff}$，公式为 $C_{capex} = P_{hw} / N_{eff}$；对于 27B 模型，需结合显存准入筛选后的候选集合确定 $P_{hw}$ 区间。 | 硬件一次性购买价格在特定摊销年限和单位有效产出下的分摊成本 | 全生命周期成本的第一项是资本支出，需将其转化为每单位产出的成本以便跨硬件对比，$N_{eff}$ 依赖于后续节点的吞吐与通过率计算。

## 40. N-3.2.3
GOLD: 峰值带宽       bw            .25
MODEL[U397-N558]: 对于 H100 (FP16 Peak ~3958 TFLOPS, BW ~3350 GB/s)，其 Roofline 脊点 AI_ridge ≈ 1180 FLOPs/Byte。由于 QKV 投影的 AI (1.48) ≪ AI_ridge，该操作处于完全带宽受限区域，其执行时间由内存带宽决定，理论最小时间为 Data_Size / BW_peak ≈ (2 * (4096^2 + 11520*4096 + 11520*4096) * 2) / 3350e9 ≈ 1.2 ms。 | H100 脊点算术强度与 QKV 投影 AI 的对比及由此决定的理论执行时间下界 | 当 AI 远低于脊点时，计算单元闲置，性能瓶颈在于数据搬运。通过计算总数据量和峰值带宽可得时间下界。

## 41. N-5
GOLD: 可行域  feasible_set          constraint            —
MODEL[U85-N88]: 在 128K 上下文长度下，MHA (512 KB/token) 单请求 KV Cache 总量为 128,000 * 512 KB = 64 GB，远超单张 80GB GPU 扣除权重后的剩余显存（~26GB），因此 MHA 架构下无法在单卡上支持 128K 上下文的单请求，必须使用多卡张量并行或降低上下文长度。 | MHA 架构在 128K 上下文下的总 KV Cache 显存需求与单卡显存的可行性对比。 | 128K * 512KB = 64GB. 加上权重 54GB (FP16)，总需 118GB. 单张 80GB 卡无法容纳。这表明如果 27B 模型是 MHA，它对硬件显存要求极高，可能排除许多单卡方案，迫使选择 GQA 或多卡。

## 42. N-3.1.6
GOLD: 算子优化潜力  融合非GEMM→省HBM往返  ■measurement
MODEL[U235-N255]: Prefill 阶段 GEMM 算子在 B=1 且 S 较大时，若未启用 FlashAttention 或类似分块技术，中间激活值 (Intermediate Activations) 的大小为 O(S * d_model)，对于 128K 序列约为 128K * 4096 * 2 bytes ≈ 1 GB，远超 L2 Cache，导致频繁的 Global Memory 读写；若启用分块，可将工作集控制在 L2 内，使 η_l2_hit 从 ~0 提升至 0.6-0.8，从而将有效算力利用率提升 20-30%。 | Prefill 阶段 GEMM 中间激活值的工作集大小与 L2 Cache 容量的对比，以及分块优化对缓存命中率和有效算力的量化影响 | 未经优化的大矩阵乘法会产生巨大的中间结果，超出 L2 容量导致性能下降；分块算法通过将大矩阵拆解为小块，使每块的工作集适配 L2 容量，从而显著提高缓存命中率和计算效率。

## 43. N-3.1.4
GOLD: GEMM段(QKV/O/FFN投影)  大M→compute-bound  ★第七刀 split
MODEL[U234-N254]: Prefill 阶段 GEMM 算子在 S=128K 时，由于序列长度极大，算术强度 AI 随 S 线性增长（AI ≈ S * d_model / (d_model + S * d_qkv + S * d_out)），当 S > 1000 时 AI > 100，远超 H100 脊点 (~300 FLOP/Byte 的 1/3)，进入 Compute-Bound 区域，此时瓶颈转移至 Tensor Core 峰值算力，带宽不再是限制因素。 | Prefill 阶段长序列 (S=128K) 下 GEMM 算子算术强度的量化推导及其与 Roofline 脊点的比较结论 | 随着序列长度 S 的增加，矩阵乘法的计算量 (O(S*d)) 增长快于数据搬运量 (O(d+S*d) 中 S 项占比主导但分母中权重项固定)，导致算术强度显著提升，超过脊点后转为算力受限。

## 44. N-1.1.2.3
GOLD: 价值波动差(强drift) σ_price ■measurement leaf S-b  区间宽度可达点值数倍,符号可翻转;非确定性项不入加法
MODEL[U306-N336]: H100 SXM5 2024年现货价格波动的共享随机源定义为月度平均成交价 P_m，其统计特征为均值 μ ≈ $28,000，标准差 σ ≈ $2,000，下限 P_min 由 NVIDIA MSRP ($26,500) 及渠道最低限价锁定，上限 P_max 由供需缺口导致的溢价驱动，服从截断正态分布。 | 描述H100现货市场价格的随机过程及其边界约束机制 | 2024年H100从短缺转向平稳，价格围绕MSRP波动，需统计刻画而非单点值以支撑后续方差计算。

## 45. N-1.1.2.2.1
GOLD: 随机段失效率  λ_0  ■measurement leaf S-b  芯片固有失效, 与工况无关
MODEL[U297-N328]: 数据中心级 GPU (H100) 的基础失效率 λ_dc_base 约为 0.05-0.10 次/卡/年，该数值来源于大型云服务商（如 AWS/Azure）公开的 SRE 报告，反映在恒定工况下芯片固有的随机故障率（恒定期）。 | 数据中心 GPU 在正常使用条件下的年度随机故障概率 | 基于大规模部署统计，高端数据通 GPU 的年故障率通常在 5%-10% 之间，属于电子器件的正常随机失效区间。

## 46. N-3.1.5.2
GOLD: 利用率+损失  util_elem=(AI_elem/ridge_AI)×η_bw≈极低  损失=GEMM外死时间(HBM往返)
MODEL[U108-N114]: KV Cache 读取的执行路径为 Memory Subsystem 的直接 DMA 传输至寄存器或 Shared Memory，不经过 Tensor Core 计算流水线。其瓶颈完全位于 HBM 接口和 NoC 网络，计算单元在此阶段空闲。有效算力贡献为 0，纯带宽消耗。 | KV Cache 加载在硬件微架构中的执行路径，确认其为纯内存操作。 | 读取 KV 是为了准备后续的点积运算，读取过程本身不涉及浮点运算，纯粹是数据搬运。

## 47. N-3.2.1
GOLD: 权重字节       W_bytes       .25
MODEL[U376-N537]: 在 TP=2 策略下，L40S 48GB 的单卡显存需求 V_req = W_total/2 + KV_share + Activations + Overhead。若 W=54GB(FP16)，则 W/2=27GB；若 KV 采用切分（KV/2=2.58GB）或复制（KV=5.15GB），加上激活值 ~2-4GB 和框架开销 ~1-2GB，总需求 V_req ≈ 32.7-34.3GB < 48GB，表明 TP=2 在显存上是可行的。 | TP=2 并行策略下单张 L40S 卡的显存需求构成及总量估算，验证其是否小于 48GB 物理上限。 | 分项计算 TP=2 下的权重、KV（切分/复制两种情况）、激活值和开销，求和后与 L40S 显存对比，得出可行性结论。

## 48. N-2.1
GOLD: 业务需求占空比     duty_demand  .60  B6  8.00x leaf S-b  ■瓶颈#1
MODEL[U137-N144]: 在本地部署且存在显著空闲期（如夜间或非工作时间）的场景下，硬件运行时间占比 $\rho$ 主要由业务忙闲比决定，若业务仅在白天 12 小时活跃，则 $\rho \approx 0.5$；此时，高功耗硬件（H100）的日均电费支出是低功耗硬件（L40S）的 2 倍以上，使得 $\rho$ 成为决定总拥有成本（TCO）的关键敏感因子，其取值区间 [0.3, 0.8] 需根据实际日志动态校准。 | 在非满负载业务场景下，硬件实际通电运行时间占总日历时间的比例，直接决定 OpEx 的绝对值。 | 本地部署通常不像数据中心那样 7x24 满载，业务流量的时间分布特征直接决定了硬件的空闲时间和电费支出。

## 49. N-4
GOLD: 任务通过率  G_pass [—]        nuisance              .25  B1 1.57x  stopped S-b  ■瓶颈#2
MODEL[U279]: 

## 50. N-3.1
GOLD: prefill 时间        t_prefill                 ★F-A
MODEL[U266-N297]: 在 C=C_opt 工作点，Prefill 阶段（9K token）的有效算力达成率 η_compute_prefill ≈ 0.85-0.90，主要损耗源于 Tensor Core 流水线填充/排空及 Kernel 启动开销；其执行路径为标准大矩阵乘（M=9000, K=N_params），完全命中高性能 Tensor Core 单元，无降级。 | Prefill 阶段有效算力与峰值算力的比率，反映计算密集型的实际效率。 | 大 M 维度矩阵乘充分利用 Tensor Core，损耗主要来自固定开销，符合工业界实测范围。

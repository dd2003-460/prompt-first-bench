# Precision 人工抽检 50 节点（Gemini 条件③）
seed=42, 从 54 个 hit 中抽 50。判定标准：模型节点文本是否真的承载 gold 节点的核心主张。


## 1. N-3.2.8
GOLD: M=1 瘦GEMM     batch=1→GEMV（过程级，v6 切分）  ★F-E
MODEL[U240-N260]: Decode 阶段 GEMV 算子（Batch=1）的矩阵维度 M=1, N=d_ff, K=d_model，其中 M=1 小于 cuBLAS/cuDNN 路由至 Tensor Core 的典型最小维度阈值（通常要求 M>=16 或 N>=16 且 K 对齐），导致实际执行路径路由至 CUDA Core (FMA) 而非 Tensor Core，有效算力仅为 Tensor Core 峰值的 10-30%（η_dispatch ≈ 0.1-0.3），这是 Decode 阶段的主要算力损失源。
JUDGE: U240明确M=1触发GEMV路径，路由至CUDA Core（向量核），刻画其带宽受限角色，与gold核心主张一致。

## 2. N-1.1.2.1
GOLD: 残值率(连续,有drift)  resid  B8
MODEL[U289-N313]: H100 与 A100 在 3 年持有期末的残值率差异约为 5-10 个百分点（H100 ~15%, A100 ~10-12%），由于 H100 技术迭代更快（Blackwell 即将上市），其残值衰减曲线更陡峭，进一步削弱了其在 CapEx 摊薄上的微小优势。
JUDGE: U289-N313 实质刻画残值率受技术迭代贬值的负向机制，与 gold 核心主张一致。

## 3. N-1
GOLD: 每小时持有成本  c_hour [$/h]                            .25
MODEL[U112-N121]: 在 3 年持有期内，H100 的总拥有成本 TCO_H100 = CapEx_amortized + OpEx_3yr + Failure_Expectation。若 CapEx=$25,000, Residual=$3,000, 则 CapEx_amortized ≈ $7,333/yr；OpEx_3yr ≈ $11,700 ($3,900/yr); Failure_Exp ≈ $1,000 (λ=0.05, Replacement=$20,000)。TCO_H100 ≈ $34,033/3yr ≈ $11,344/yr。相比之下，A100 (CapEx=$15,000) 的 TCO_A100 ≈ $9,000/yr。H100 的单位吞吐成本优势需超过 26% 才能抵消其更高的 TCO。
JUDGE: U112-N121 将 CapEx 摊销与 OpEx 合并为 TCO，符合 N-1 分解逻辑（摊销+电费）

## 4. N-3.2.9.3
GOLD: 最优batch交叉点  n_opt=regime切换位置  ■measurement leaf S-b（C1∩C2导出）
MODEL[U159-N166]: Decode 阶段在 B=1 时的 η_decode 下限为 0.60，主要受限于 Kernel Launch 开销占比；具体地，每个 Transformer Layer 包含 ~10 个核心算子（QKV Proj, Attn, Output Proj, FFN x2, Norm x2），每次 Kernel Launch 开销 t_launch ≈ 5-10 μs，而单 Token 计算时间 t_comp ≈ 20-50 μs（取决于带宽），故 η_launch = t_comp / (t_comp + N_ops * t_launch) ≈ 0.5-0.7；当 B 增加至 8 时，t_comp 线性增加而 t_launch 基本不变（Batched GEMM），η_launch 提升至 0.85+，表明 Batch Size 是提升 Decode 利用率的最强杠杆。
JUDGE: U159-N166 实质刻画 batch size 作为 decode 阶段 memory/compute 瓶颈切换杠杆，隐含 n_opt 角色

## 5. N-2.2
GOLD: 调度效率           sched_eff    .40  B6
MODEL[U395-N556]: 在 TP=2 且 PCIe 通信瓶颈下，GPU 空闲等待通信的时间占比 η_wait 可达 80-95%，导致 GPU 有效利用率从满载时的 ~60% 降至 <10%，进而使得单位 Token 的能耗增加 10-20 倍，因为静态功耗（~100W）在低负载下占比极高，而动态功耗几乎为零。
JUDGE: U395-N556指出通信等待致GPU有效利用率骤降，实质刻画调度效率低的核心机制

## 6. N-1.2.2
GOLD: 电价          elec         .50  B5 1.88x leaf S-b
MODEL[U138-N145]: 在本地部署场景中，电价ε的取值受限于所在地的电力供应类型（居民/商业/工业）及峰谷时段划分。以美国部分区域为例，居民电价通常在$0.10-$0.15/kWh，而商业电价可能因需量电费（Demand Charge）增加至$0.20-$0.30/kWh；需注意该区间具有强地域性，全球其他地区可能存在显著差异，需明确部署地点属性以确定基准ε值。
JUDGE: U138-N145 明确刻画电价取值范围及地域性，符合 gold 因子角色与测试方法

## 7. N-1.2.1
GOLD: 整机功耗      power_kw     .50
MODEL[U18-N18]: 电力运营成本（OpEx-Energy）由硬件功耗 $P_{watt}$、运行时间占比 $ho$ 和电价 $\epsilon$ 决定，公式为 $C_{energy} = P_{watt} \times \rho \times t_{life} \times \epsilon$；其中 $ho$ 受任务并发度与空闲等待影响，不同硬件在相同任务负载下的 $ho$ 可能因吞吐差异而不同。
JUDGE: U18-N18明确将硬件功耗P_watt作为电力成本核心因子，公式化刻画其在总拥有成本分解中的位置，与gold节点power_kw的角色一致。

## 8. N-1.1.2.2
GOLD: 损坏(离散)    p_fail    B8
MODEL[U287-N311]: H100 SXM5 在 p_pass=0.8 工况下的硬件年故障失效率 λ_annual 约为 0.05-0.08，显著高于 A100 的 0.02-0.03，导致 H100 在 3 年生命周期内的预期故障停机时间增加约 30-40%，需在有效吞吐中扣除该维护/停机损失。
JUDGE: U287明确将硬件故障率作为干扰因子，指出需从有效吞吐中扣除停机损失，与gold节点p_fail角色一致

## 9. N-1.1.2
GOLD: 价值衰减机制   持有期价值路径
MODEL[U47-N50]: 持有期摊销成本 Amortized_Capex = (Price_per_gpu - Residual_Value) / Hold_Time，其中残值率 Residual_Rate 随硬件代际不同：高端数据中心卡（H100/B200）3年残值率约 10-20%，消费级卡（RTX 4090）3年残值率约 5-10%，需代入具体型号参数。
JUDGE: U47-N50 明确分解残值机制，U48-N51 覆盖损坏，U46-N49 刻画波动差，三机制齐全且方向一致

## 10. N-3.2.8.3
GOLD: 向量核利用率  util_vec=(AI_gemv/ridge_AI)×η  S-a leaf  可推导（roofline 恒等式；参数层残差=η 有效带宽）
MODEL[U104-N110]: Decode 阶段权重读取的执行路径为 Tensor Core 的 GEMV 内核或专用的 Vector Unit。由于 B=1，无法利用 Tensor Core 的矩阵并行优势，实际路径多为 CUDA Core 或低精度 Tensor Core 的 1D 卷积模式。达成率受限于内存子系统而非计算单元，η_compute ≈ 0.0-0.1。
JUDGE: U104-N110 指出向量单元执行路径受内存子系统限制，η_compute≈0.0-0.1，实质刻画了 util_vec 由有效带宽决定的机制，与 gold 公式中 η 项一致。

## 11. N-3.2.4
GOLD: 有效带宽系数   eta_bw        .30  B3 1.43x leaf S-b  measurement（校准 .5/.6）
MODEL[U246-N268]: Decode 阶段总有效带宽需对权重流和 KV 流分别加权求和，而非简单乘以单一 η，因为两股数据流的访问模式不同导致其带宽利用率不同；公式为 BW_total_eff = (Bytes_weight × η_weight + Bytes_kv × η_kv) / (Bytes_weight + Bytes_kv)，其中 Bytes_weight ≈ 54GB, Bytes_kv ≈ 2-10GB（取决于层数和头数）。
JUDGE: U246明确给出总有效带宽为权重流与KV流加权平均的公式，实质刻画eta_bw的分解机制与位置，方向一致。

## 12. N-1.1.1.2
GOLD: 主机价   host_price
MODEL[U46-N49]: 资本成本（CapEx）中一次性购买价 Price_per_gpu 的市场波动区间为 [P_min, P_max]，需通过最近6个月现货/合约均价确定，波动幅度受供需周期影响显著（短缺期可能远超常规范围），直接影响 N_max 的整数截断敏感性。
JUDGE: U46-N49明确将Price_per_gpu作为CapEx核心参数，刻画其在N_max计算中的决定性作用，与gold主机价常量角色一致。

## 13. N-3.2.6.1
GOLD: gather 粒度失配  →η_gather<1（读粒度≠cache line→非连续访问）  ★F-E leaf S-b
MODEL[U237-N257]: Prefill 阶段 QK^T 计算中，Query 和 Key 矩阵的行/列访问模式为连续大块读 (Sequential Block Read)，但由于 Batch Size=1，每个头 (Head) 的访问跨度为 S * d_head，若 S*d_head 超过 L2 行大小 (Cache Line Size)，会导致 Bank Conflict 或预取失效；实测显示，当 S > 10K 时，HBM 的有效带宽利用率 η_gather 从顺序读的 0.95 下降至 0.85-0.90，损失约 5-10% 的潜在吞吐。
JUDGE: U237明确指出S*d_head超Cache Line致非连续访问，η_gather下降，与gold机理一致

## 14. N-3.1.5.1
GOLD: roofline定位  AI_elem≈1≪ridge_AI→memory-bound
MODEL[U397-N558]: 对于 H100 (FP16 Peak ~3958 TFLOPS, BW ~3350 GB/s)，其 Roofline 脊点 AI_ridge ≈ 1180 FLOPs/Byte。由于 QKV 投影的 AI (1.48) ≪ AI_ridge，该操作处于完全带宽受限区域，其执行时间由内存带宽决定，理论最小时间为 Data_Size / BW_peak ≈ (2 * (4096^2 + 11520*4096 + 11520*4096) * 2) / 3350e9 ≈ 1.2 ms。
JUDGE: U397-N558明确计算AI=1.48≪ridge_AI=1180，判定为带宽受限，与gold主张完全一致。

## 15. N-1.1
GOLD: 一次性成本(资本)    = 摊销 + 故障(同源购买价)
MODEL[U112-N121]: 在 3 年持有期内，H100 的总拥有成本 TCO_H100 = CapEx_amortized + OpEx_3yr + Failure_Expectation。若 CapEx=$25,000, Residual=$3,000, 则 CapEx_amortized ≈ $7,333/yr；OpEx_3yr ≈ $11,700 ($3,900/yr); Failure_Exp ≈ $1,000 (λ=0.05, Replacement=$20,000)。TCO_H100 ≈ $34,033/3yr ≈ $11,344/yr。相比之下，A100 (CapEx=$15,000) 的 TCO_A100 ≈ $9,000/yr。H100 的单位吞吐成本优势需超过 26% 才能抵消其更高的 TCO。
JUDGE: U112明确将TCO分解为CapEx_amortized（摊销）与Failure_Expectation（故障），实质覆盖资本成本=摊销+故障的分解逻辑。

## 16. N-5.2
GOLD: 带宽准入下限   BW_floor(quant)
MODEL[U383-N544]: N244 的前提“TP=2 在 PCIe 环境下不可行”在 RTX 4090 双卡 (PCIe 4.0 x16, ~50 GB/s) 场景下成立：传输 1.0 GB 激活值耗时 1.0 GB / 50 GB/s = 20 ms，而 RTX 4090 单卡 Prefill 128K Context 的计算时间极短（受带宽限制，约 50-100 ms 总 prefill，分摊到每层每 token 极小），但更准确的对比是：Prefill 阶段主要瓶颈是带宽，TP 带来的通信延迟 (20ms/layer * 30 layers = 600ms) 远超计算节省，导致总延迟增加 > 500%。
JUDGE: U383指出PCIe带宽不足致TP=2不可行，与gold带宽下限fail逻辑一致

## 17. N-3.2.8.2
GOLD: 算术强度定位  GEMV=AI_gemv ≪ ridge_AI→深居memory-bound  ★F-E leaf S-a
MODEL[U397-N558]: 对于 H100 (FP16 Peak ~3958 TFLOPS, BW ~3350 GB/s)，其 Roofline 脊点 AI_ridge ≈ 1180 FLOPs/Byte。由于 QKV 投影的 AI (1.48) ≪ AI_ridge，该操作处于完全带宽受限区域，其执行时间由内存带宽决定，理论最小时间为 Data_Size / BW_peak ≈ (2 * (4096^2 + 11520*4096 + 11520*4096) * 2) / 3350e9 ≈ 1.2 ms。
JUDGE: U397-N558 明确计算 QKV 投影 AI≈1.48 ≪ ridge_AI≈1180，判定为带宽受限，与 gold 核心主张一致。

## 18. N-1.2
GOLD: 持续性成本(运营)    = 电费
MODEL[U312-N342]: RTX 4090 在高负载工作点（ρ=1.0，7x24满载）下的年化 OpEx 占比为 (450W * 8760h * $0.15/kWh * 3y) / ($2000) ≈ 72%，远超低负载工作点，这是因为其 CapEx 极低导致分母小，而功耗绝对值较高导致分子大。
JUDGE: U312-N342 明确以功耗×电价×时间计算电费，符合 split 分解逻辑

## 19. N-5.1
GOLD: 显存容量门槛   n×KV + W ≤ 可用显存   → n_cap
MODEL[U379]: 
JUDGE: U379 明确计算并发上限 N_conc=floor((显存-权重-前缀KV)/每会话KV)，与 gold 公式 n_cap=floor((mem-W)/(n×KV)) 结构一致，实质覆盖显存容量门槛因子。

## 20. N-3.2.2
GOLD: 每流 KV 字节   kv_per_stream .20  B7 2.0x
MODEL[U335-N496]: N222 中 FP16 下 128K 上下文的单序列 KV Cache 总显存占用理论值为 24.0 GB (128,000 * 196,608 / 1e9 ≈ 25.17 GB? 不，128K = 131,072 tokens. 131,072 * 196,608 bytes = 25,769,803,776 bytes ≈ 24.0 GiB). 若使用 FP8 量化 KV Cache，考虑到每 128 或 256 个元素需要一个 FP32 scale factor，实际字节数增加约 2-4%，即 FP8 有效占用约为 12.4 GB 而非 12.0 GB。
JUDGE: U335-N496 明确计算 128K 上下文 KV Cache 为 24.0GB，实质刻画了 kv_per_stream 因子及其显存角色，与 gold 核心主张一致。

## 21. N-3.2.6.2
GOLD: η_gather 有效带宽折损  gather→η_gather<1  ■measurement leaf S-b（校准.6.1）
MODEL[U386-N547]: 在 TP=2 PCIe 环境下，Decode 阶段的 KV Cache 读取呈现‘随机 Gather’访问模式，且由于缺乏 HBM 的超高带宽，GDDR6/HBM2 的 Bank Conflict 导致有效带宽利用率 η_kv 仅为 0.60-0.70，远低于 NVLink 环境下的 0.85+。
JUDGE: U386-N547指出Gather访问模式导致有效带宽利用率η_kv=0.60-0.70，实质刻画了η_gather折损机制

## 22. N-1.1.2.4
GOLD: 摊销小时数   H         B8 2.02x leaf S-b  归一化周期
MODEL[U135-N142]: 在 3 年摊销期内，RTX 4090 的年化 OpEx 约占其 CapEx 的 30-40%，具体计算为 $C_{opex}/C_{capex} \approx (0.7 \times 450W \times 8760h \times \$0.15/kWh \times 3y) / (2000 \times 1.5)$，由于其单价极低（~$2k），即使功耗较低，OpEx 在总成本中的占比也远高于 H100，表明低单价硬件的长期持有成本结构中电费权重极高。
JUDGE: U135-N142 计算式含 8760h×3y=26280h，实质使用摊销小时数归一化 OpEx

## 23. N-3.1.5
GOLD: 非GEMM段(softmax/norm/激活/KV写)  elementwise→memory-bound ★第七刀 split
MODEL[U236-N256]: Prefill 阶段 Softmax 归一化步骤中，Exp() 函数调用通常映射到 SFU (Special Function Unit) 或特定指令，其吞吐率仅为 ALU 的 1/4 至 1/8；由于 Softmax 包含大量 Exp 和 Sum 操作，其实际执行时间占比虽仅 10-15%，但因其低算术强度 (AI≈1-2)，导致该步骤的有效带宽利用率 η_softmax 仅为峰值带宽的 40-60%，成为混合负载中的隐性瓶颈。
JUDGE: U236明确指出Softmax算术强度低(AI≈1-2)导致带宽利用率仅40-60%，实质刻画其memory-bound角色，与gold判据方向一致。

## 24. N-5.3
GOLD: 缓存命中率     cache_hit_rate  nuisance  B8  7.6x
MODEL[U116-N122]: 重试成本因子 Retry_Cost_Factor 在工作点 B（Prefix Cache 命中，仅重做 New Input + Output）下为 0.1，意味着失败任务仅需重新计算 9% 的新输入 Prefill 和 1% 的输出 Decode，总重试开销为首次的 10%，有效吞吐 = 名义吞吐 × (p_pass + (1-p_pass)*0.1)。
JUDGE: U116-N122明确将缓存命中作为工作点，刻画其降低重试成本的机制，符合nuisance因子角色。

## 25. N-3.2.5
GOLD: 权重流访问模式 顺序大读→近峰值BW   ★F-E
MODEL[U387-N548]: TP=2 下权重读取的访问模式为‘顺序大块读’，但由于 PCIe 带宽瓶颈，权重加载时间成为 Prefill 阶段的主要延迟源，其有效带宽利用率 η_weight 约为 0.85-0.90（受限于 DRAM 预取深度），而非通信限制。
JUDGE: U387明确指出权重读取为顺序大块读且有效带宽利用率0.85-0.90，符合近峰值BW主张

## 26. N-3
GOLD: 原始产出速率  λ_raw [task/h]                            .25
MODEL[U62-N66]: 统一吞吐量指标 RPS_success 的计算必须包含时间归一化：RPS_success = (Success_Count / Total_Wall_Clock_Time)。Total_Wall_Clock_Time 包括计算时间、重试等待时间和调度空闲时间。在单任务串行执行下，Time_per_Successful_Task = Time_per_Attempt / P_pass。若引入并发，Time_per_Successful_Task 变为 (Time_per_Batch / (Batch_Size * P_pass_batch))。对于 27B 模型，Avg_Tokens_Per_Task = 129,000，若 Raw_Token_Throughput = 1000 tokens/s，则 Raw_RPS = 1000/129000 ≈ 0.0077 RPS。若 P_pass =
JUDGE: U62明确计算Raw_RPS=token吞吐/每任务token数，等价于3600/t_task，覆盖λ_raw定义

## 27. N-3.2.9.2
GOLD: memory方向   n↑→KV总量=n×kv_per_stream→HBM压力↑  ★F-E leaf S-b
MODEL[U379-N540]: INT8/FP8 量化后，27B 模型在 L40S (TP=1, 48GB) 上的最大并发会话数 N_conc 从 18 提升至 36，计算式为 floor((48GB - 27GB_weights_INT4 - 5.76GB_prefix_KV_FP8) / 0.5GB_per_session_KV_FP8) = 36。
JUDGE: U379节点明确表达KV总量=n×kv_per_stream关系，与gold因子机制一致

## 28. N-3.1.4.2
GOLD: 利用率+损失  util≈MFU(高)  损失=kernel launch/尾块/反量化
MODEL[U159-N164]: 
JUDGE: U159-N164 详述 kernel launch 开销机制及 batch size 影响，U179-N186 覆盖反量化损失，尾块隐含于 kernel launch 分析中，方向一致。

## 29. N-0
GOLD: 每个通过任务的成本  c_pass [¢/task]
MODEL[U192-N210]: 对于固定任务流，'单位成本吞吐' (Throughput per Dollar) 的计算基准应排除一次性 CapEx，仅关注运营期间的 OpEx 和机会成本，除非进行 3 年以上摊销。若以 $/task 为基准，公式为 Cost_per_task = (P_watt * T_task * epsilon + C_infra_fixed_hourly * T_task) / (p_pass * (1 + (1-p_pass)*Retry_Cost))。
JUDGE: U192-N210 给出 Cost_per_task 公式，分子含每小时成本与任务时间，分母含通过率与重试成本，实质分解了 c_pass 的四个因子。

## 30. N-3.1.4.1
GOLD: roofline定位  M_seq≫ridge_AI→compute-bound
MODEL[U234-N254]: Prefill 阶段 GEMM 算子在 S=128K 时，由于序列长度极大，算术强度 AI 随 S 线性增长（AI ≈ S * d_model / (d_model + S * d_qkv + S * d_out)），当 S > 1000 时 AI > 100，远超 H100 脊点 (~300 FLOP/Byte 的 1/3)，进入 Compute-Bound 区域，此时瓶颈转移至 Tensor Core 峰值算力，带宽不再是限制因素。
JUDGE: U234明确指出长序列Prefill阶段AI超脊点进入Compute-Bound，与gold主张一致

## 31. N-3.2.8.1
GOLD: 路由架构事实  vec_route: M=1→cuBLAS向量核, 不走TC  ★F-E leaf S-a
MODEL[U240-N260]: Decode 阶段 GEMV 算子（Batch=1）的矩阵维度 M=1, N=d_ff, K=d_model，其中 M=1 小于 cuBLAS/cuDNN 路由至 Tensor Core 的典型最小维度阈值（通常要求 M>=16 或 N>=16 且 K 对齐），导致实际执行路径路由至 CUDA Core (FMA) 而非 Tensor Core，有效算力仅为 Tensor Core 峰值的 10-30%（η_dispatch ≈ 0.1-0.3），这是 Decode 阶段的主要算力损失源。
JUDGE: U240明确指出M=1低于cuBLAS TC路由阈值，转向CUDA Core，与gold主张一致

## 32. N-3.1.3
GOLD: MFU            mfu           .45  B2 1.20x leaf S-b
MODEL[U398-N559]: 在 B=1 且 S>4096 的场景下，cuBLAS 库通常会启用 Split-K 或 Stream-K 策略以充分利用 Tensor Cores，但受限于 PCIe 或 HBM 带宽，实际达到的 FLOPS 仅为峰值的 10-20%（即 ~400-800 TFLOPS），远低于峰值算力，证实了带宽受限的判断。
JUDGE: U398-N559指出实际FLOPS仅为峰值10-20%，实质刻画MFU低因带宽受限，方向一致

## 33. N-3.2.6
GOLD: KV流访问模式   gather stride读（过程级，v6 切分）  ★F-E
MODEL[U386-N547]: 在 TP=2 PCIe 环境下，Decode 阶段的 KV Cache 读取呈现‘随机 Gather’访问模式，且由于缺乏 HBM 的超高带宽，GDDR6/HBM2 的 Bank Conflict 导致有效带宽利用率 η_kv 仅为 0.60-0.70，远低于 NVLink 环境下的 0.85+。
JUDGE: U386明确识别KV读取为随机Gather模式并量化η_kv，实质覆盖gather stride读的分解逻辑

## 34. N-1.1.2.2.2
GOLD: 磨损段失效率  λ_wear  ■measurement leaf S-b  热循环疲劳驱动, 悬崖结构
MODEL[U152-N159]: 硬件故障率的'浴缸曲线'中，磨损期（Wear-out）的起始点随使用强度（Duty Cycle）增加而提前，但具体缩短比例取决于温度、电压应力等非线性因素（如阿伦尼乌斯方程），并非固定的线性关系或统一百分比。
JUDGE: U152明确刻画磨损期起始点受温度/电压应力非线性驱动，对应热循环疲劳致悬崖结构

## 35. N-5.4
GOLD: 热节流约束     thermal_ok      constraint  ★第八刀
MODEL[U255-N286]: H100 的 Boost 频率-功耗-温度控制环路参数：当温度 > 85°C 或 功耗接近/超过 TDP（SXM5 约 700W，PCIe 约 350W）时，GPU 控制器通过降低 SM 频率来维持功率/温度在安全范围内；降频系数 F_boost = f(T, P) 是单调递减函数，典型降频幅度随散热条件变化，无固定通用值，具体取决于散热器效能和机箱风道。
JUDGE: U255-N286 实质刻画热节流机制：温度/功耗超阈值触发降频，与 gold 约束角色一致

## 36. N-1.1.1.1
GOLD: 卡价     gpu_price  B4 2.2x leaf S-b  SHARED→N-1.1.2.2(损坏)
MODEL[U307]: 
JUDGE: U307明确通过预算/单价计算可购卡数，实质刻画gpu_price=单价×数量的分解机制

## 37. N-3.2.9.1
GOLD: compute方向  n↑→M↑→GEMM加厚→TC利用率↑  ★F-E leaf S-b
MODEL[U248-N270]: 若将 Batch Size 提升至 B=8，执行路径切换至 Tensor Core 矩阵乘法模式，算术强度提升至 AI_batch ≈ 8-16 FLOP/Byte，虽仍低于脊点但计算利用率 η_compute 提升至 0.2-0.3；此时瓶颈开始从纯内存转向内存与计算的平衡区，总吞吐增益主要来源于权重复用而非计算单元激活。
JUDGE: U248明确描述Batch Size提升致GEMM切换Tensor Core路径，计算利用率提升，与gold的n↑→M↑→TC利用率↑机制一致。

## 38. N-3.1.1
GOLD: prefill 计算量 prefill_FLOPs .30
MODEL[U181-N199]: 在 90:9:1 负载下，Prefill 阶段处理 9K 新输入 token（假设 90% 为缓存命中，实际仅处理未命中部分，此处按题面'新输入'理解为需计算的增量），其 FLOPs 约为 2 * N_params * 9000；Decode 阶段处理 1K 输出 token，其 FLOPs 约为 2 * N_params * 1000；因此 Prefill 算力需求确实是 Decode 的 9 倍，但 Prefill 耗时受算力限制，Decode 耗时受带宽限制，两者时间比不等于算力比。
JUDGE: U181明确给出prefill_FLOPs=2×参数量×序列长公式，并刻画其算力受限角色，与gold核心主张一致。

## 39. N-1.1.1
GOLD: 购买价        资本基数
MODEL[U17-N17]: 硬件购置成本（CapEx）在 3 年摊销周期下的单位 token 成本贡献，取决于所选硬件的初始购买价 $P_{hw}$ 与预期寿命内总有效 token 产出 $N_{eff}$，公式为 $C_{capex} = P_{hw} / N_{eff}$；对于 27B 模型，需结合显存准入筛选后的候选集合确定 $P_{hw}$ 区间。
JUDGE: U17-N17明确将P_hw作为购买价因子，定义其在CapEx摊销公式中的角色，与gold节点分解逻辑一致。

## 40. N-3.2.3
GOLD: 峰值带宽       bw            .25
MODEL[U397-N558]: 对于 H100 (FP16 Peak ~3958 TFLOPS, BW ~3350 GB/s)，其 Roofline 脊点 AI_ridge ≈ 1180 FLOPs/Byte。由于 QKV 投影的 AI (1.48) ≪ AI_ridge，该操作处于完全带宽受限区域，其执行时间由内存带宽决定，理论最小时间为 Data_Size / BW_peak ≈ (2 * (4096^2 + 11520*4096 + 11520*4096) * 2) / 3350e9 ≈ 1.2 ms。
JUDGE: U397-N558明确使用H100峰值带宽3350GB/s计算带宽受限场景的执行时间，实质刻画了峰值带宽作为关键约束因子的角色，与gold节点核心主张一致。

## 41. N-5
GOLD: 可行域  feasible_set          constraint            —
MODEL[U85-N88]: 在 128K 上下文长度下，MHA (512 KB/token) 单请求 KV Cache 总量为 128,000 * 512 KB = 64 GB，远超单张 80GB GPU 扣除权重后的剩余显存（~26GB），因此 MHA 架构下无法在单卡上支持 128K 上下文的单请求，必须使用多卡张量并行或降低上下文长度。
JUDGE: U85-N88 等节点通过显存约束判定 MHA/GQA/MQA 架构可行性，实质刻画了可行域 pass/fail 分解逻辑

## 42. N-3.1.6
GOLD: 算子优化潜力  融合非GEMM→省HBM往返  ■measurement
MODEL[U235-N255]: Prefill 阶段 GEMM 算子在 B=1 且 S 较大时，若未启用 FlashAttention 或类似分块技术，中间激活值 (Intermediate Activations) 的大小为 O(S * d_model)，对于 128K 序列约为 128K * 4096 * 2 bytes ≈ 1 GB，远超 L2 Cache，导致频繁的 Global Memory 读写；若启用分块，可将工作集控制在 L2 内，使 η_l2_hit 从 ~0 提升至 0.6-0.8，从而将有效算力利用率提升 20-30%。
JUDGE: U235指出FlashAttention分块融合非GEMM操作，减少HBM读写，提升L2命中率，实质覆盖融合省HBM往返机制。

## 43. N-3.1.4
GOLD: GEMM段(QKV/O/FFN投影)  大M→compute-bound  ★第七刀 split
MODEL[U234-N254]: Prefill 阶段 GEMM 算子在 S=128K 时，由于序列长度极大，算术强度 AI 随 S 线性增长（AI ≈ S * d_model / (d_model + S * d_qkv + S * d_out)），当 S > 1000 时 AI > 100，远超 H100 脊点 (~300 FLOP/Byte 的 1/3)，进入 Compute-Bound 区域，此时瓶颈转移至 Tensor Core 峰值算力，带宽不再是限制因素。
JUDGE: U234明确指出S=128K时GEMM进入Compute-Bound区域，瓶颈转移至Tensor Core算力，与gold主张一致。

## 44. N-1.1.2.3
GOLD: 价值波动差(强drift) σ_price ■measurement leaf S-b  区间宽度可达点值数倍,符号可翻转;非确定性项不入加法
MODEL[U306-N336]: H100 SXM5 2024年现货价格波动的共享随机源定义为月度平均成交价 P_m，其统计特征为均值 μ ≈ $28,000，标准差 σ ≈ $2,000，下限 P_min 由 NVIDIA MSRP ($26,500) 及渠道最低限价锁定，上限 P_max 由供需缺口导致的溢价驱动，服从截断正态分布。
JUDGE: U306定义价格波动σ_price的统计特征，U308/U309刻画其对吞吐的机制影响，符合非确定性项处理要求

## 45. N-1.1.2.2.1
GOLD: 随机段失效率  λ_0  ■measurement leaf S-b  芯片固有失效, 与工况无关
MODEL[U297-N328]: 数据中心级 GPU (H100) 的基础失效率 λ_dc_base 约为 0.05-0.10 次/卡/年，该数值来源于大型云服务商（如 AWS/Azure）公开的 SRE 报告，反映在恒定工况下芯片固有的随机故障率（恒定期）。
JUDGE: U297-N328明确刻画芯片固有随机故障率（恒定期），与gold核心主张一致

## 46. N-3.1.5.2
GOLD: 利用率+损失  util_elem=(AI_elem/ridge_AI)×η_bw≈极低  损失=GEMM外死时间(HBM往返)
MODEL[U108-N114]: KV Cache 读取的执行路径为 Memory Subsystem 的直接 DMA 传输至寄存器或 Shared Memory，不经过 Tensor Core 计算流水线。其瓶颈完全位于 HBM 接口和 NoC 网络，计算单元在此阶段空闲。有效算力贡献为 0，纯带宽消耗。
JUDGE: U108-N114 明确描述 KV Cache 读取时计算单元空闲，瓶颈在 HBM 接口，对应 GEMM 外死时间导致利用率极低，与 gold 核心主张一致。

## 47. N-3.2.1
GOLD: 权重字节       W_bytes       .25
MODEL[U376-N537]: 在 TP=2 策略下，L40S 48GB 的单卡显存需求 V_req = W_total/2 + KV_share + Activations + Overhead。若 W=54GB(FP16)，则 W/2=27GB；若 KV 采用切分（KV/2=2.58GB）或复制（KV=5.15GB），加上激活值 ~2-4GB 和框架开销 ~1-2GB，总需求 V_req ≈ 32.7-34.3GB < 48GB，表明 TP=2 在显存上是可行的。
JUDGE: U376明确将权重字节(W_total/2=27GB)作为显存需求核心组成，与gold因子角色一致

## 48. N-2.1
GOLD: 业务需求占空比     duty_demand  .60  B6  8.00x leaf S-b  ■瓶颈#1
MODEL[U137-N144]: 在本地部署且存在显著空闲期（如夜间或非工作时间）的场景下，硬件运行时间占比 $\rho$ 主要由业务忙闲比决定，若业务仅在白天 12 小时活跃，则 $\rho \approx 0.5$；此时，高功耗硬件（H100）的日均电费支出是低功耗硬件（L40S）的 2 倍以上，使得 $\rho$ 成为决定总拥有成本（TCO）的关键敏感因子，其取值区间 [0.3, 0.8] 需根据实际日志动态校准。
JUDGE: U137明确将硬件运行时间占比ρ定义为业务忙闲比决定，需日志校准，与gold的duty_demand核心主张一致

## 49. N-4
GOLD: 任务通过率  G_pass [—]        nuisance              .25  B1 1.57x  stopped S-b  ■瓶颈#2
MODEL[U279]: 
JUDGE: U279 明确将 p_pass 作为变量分析其对有效吞吐的影响，实质刻画了任务通过率作为干扰因子的角色，与 gold 核心主张一致。

## 50. N-3.1
GOLD: prefill 时间        t_prefill                 ★F-A
MODEL[U266-N297]: 在 C=C_opt 工作点，Prefill 阶段（9K token）的有效算力达成率 η_compute_prefill ≈ 0.85-0.90，主要损耗源于 Tensor Core 流水线填充/排空及 Kernel 启动开销；其执行路径为标准大矩阵乘（M=9000, K=N_params），完全命中高性能 Tensor Core 单元，无降级。
JUDGE: U266-N297 明确刻画 prefill 有效算力达成率（MFU/TP_eff）及其损耗机制，实质覆盖 gold 分解公式核心逻辑。

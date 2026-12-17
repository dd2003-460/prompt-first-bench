# 人工标注抽样表（100 对）— T0 判官效度标定

背景：T0 0.9286 是同族 27B 自动判官的 per-node recall，从未有人工标定。本表分层抽样 100 对供人工判"模型节点是否**实质刻画**该 gold 节点"。

标注规则：每行填 human=Y/N（是否实质覆盖）+ 一句理由（可选）。完成后把本文件路径告诉 AI，AI 算 P/R/κ。

分层：H1-H52 = 判官判 hit 的 52 对（查假阳性）；M1-M4 = 判官判 miss 的 4 对（查假阴性）；R1-R44 = 随机抽的 44 个未匹配模型节点（查判官漏判）。

| 编号 | 判官 | gold 节点 | gold 定义 | 模型节点 | 模型节点 claim | 判官理由 | human Y/N | 人工理由 |
|---|---|---|---|---|---|---|---|---|
| H1 | hit | N-0 | 每个通过任务的成本  c_pass [¢/task]                        SHARE 1.00 | P1149 | 方案A（A100/H100）与方案B（4x 4090）的Goodput/美元对比公式：Goodput_A = (Throughput_A * P_success | P1149明确给出Goodput/美元公式，分解CapEx、OpEx、吞吐量及成功率，与gold的c_pass分解逻辑一 | | |
| H2 | hit | N-1 | 每小时持有成本  c_hour [$/h]                            .25   split | P810 | 在利用率 U=0.3 场景下，H100 的总拥有成本 (TCO) 中 Opex 占比计算：年电费 = 0.3 * 0.7kW * 8760h * $0.1/kW | P810明确分解持有成本为CapEx摊销与电费，符合N-1的split逻辑 | | |
| H3 | hit | N-1.1 | ? | N292 | RTX 4090 的离散故障路径每小时预期成本 E[Cost_fault]/hr 为故障率与单次成本的乘积，即 0.05 * $1,550 / 8760 ≈ $ | N292明确将故障成本叠加至折旧，构成总持有成本，符合同源购买价分解逻辑 | | |
| H4 | hit | N-1.1.1 | ? | N15 | 折旧成本 C_dep(t) = (P_buy - P_salvage) / L_life_years * (t_hours / (L_life_years *  | N15明确将购买价(P_buy)纳入折旧公式，实质刻画其作为资本基数在成本分解中的角色，与gold节点核心主张一致。 | | |
| H5 | hit | N-1.1.1.1 | ? | P1215 | 在$20k预算下，4x RTX 4090方案的TCO分母中CapEx部分约为$12,000（假设单卡$3,000），而电力成本（保守估计）可能超过CapEx本身 | P1215明确以单卡价×数量计算CapEx，实质刻画GPU价格在TCO中的核心角色 | | |
| H6 | hit | N-1.1.1.2 | ? | P1202 | 在长期持有(3年)场景下，H200的年折旧成本为Price_H200/3，H100为Price_H100/3；由于H200吞吐高1.8倍，其年成功任务数(Goo | P1202明确以Price_H200/Price_H100计算折旧，实质刻画主机价在TCO中的角色，方向一致。 | | |
| H7 | hit | N-1.1.2 | ? | N292 | RTX 4090 的离散故障路径每小时预期成本 E[Cost_fault]/hr 为故障率与单次成本的乘积，即 0.05 * $1,550 / 8760 ≈ $ | N292将故障成本叠加至总持有成本，结合N287残值与N294价格波动，完整覆盖三机制分解 | | |
| H8 | hit | N-1.1.2.1 | ? | P937 | H100 80GB SXM在2025年面临Blackwell B200替代压力，其二手市场价格预计将在12个月内下跌15%-20%，导致其3年持有期的期末残值从 | P937明确刻画期末残值因技术替代贬值，与gold核心主张一致 | | |
| H9 | hit | N-1.1.2.2 | ? | P799 | 在数据中心 H100 SXM 集群中，前 6 个月婴儿期故障率 AFR_infant 的统计分布服从 Weibull 分布，形状参数 β ≈ 0.8 (<1)， | P799 实质刻画了 p_fail 的故障率模型（Weibull 分布）及其对成本分解的影响，与 gold 节点核心主张 | | |
| H10 | hit | N-1.1.2.2.1 | ? | P956 | 高端GPU（如H100/A100）的年均故障率（AFR）在3-5%区间内并非均匀分布，而是呈现‘浴盆曲线’特征：前6个月因早期失效（Infant Mortali | P956 描述浴盆曲线稳定期失效率，对应随机段固有失效，与工况无关 | | |
| H11 | hit | N-1.1.2.4 | ? | P1214 | 在24/7满载假设下，4x RTX 4090集群的年电力成本$15,768是基于恒定1800W峰值功耗计算的；若考虑LLM推理中Prefill阶段（高算力）与D | P1214基于24/7假设计算年电力成本，隐含使用小时数（8760h/年）作为摊销周期，与gold因子H=26280h（ | | |
| H12 | hit | N-1.2 | ? | P1147 | 方案B（4x RTX 4090）的OpEx（电力）成本估算：单卡TDP 450W，4卡总功率1800W，假设24/7运行，年电费约为 $1800W * 0.1$ | P1147明确将OpEx定义为电力成本并计算年电费，实质覆盖'运营成本=电费'分解逻辑 | | |
| H13 | hit | N-1.2.1 | ? | P1214 | 在24/7满载假设下，4x RTX 4090集群的年电力成本$15,768是基于恒定1800W峰值功耗计算的；若考虑LLM推理中Prefill阶段（高算力）与D | P1214讨论多卡集群平均功耗及电力成本占比，实质刻画整机功耗在TCO中的角色 | | |
| H14 | hit | N-1.2.2 | ? | P453 | 在即时购买视角下，H100的总拥有成本（TCO）中，电费占比随持有时间增加而线性增长；若电价为$0.10/kWh，H100（700W）年电费约$613，3年电费 | P453明确分析电价($0.10/kWh)对TCO的影响，指出电费占比6%且长期持有下H100单位成本仍低，实质刻画了电 | | |
| H15 | hit | N-2.1 | ? | P640 | 在固定任务流场景下，若平均利用率U=0.3（忙闲比30%），H100的实际Opex = 0.3 * 700W * C_elec，而CapEx摊销成本保持不变。此 | P640 明确将利用率 U=0.3 作为关键变量，分析其对 Opex/CapEx 比例及硬件经济性的影响，实质刻画了业务 | | |
| H16 | hit | N-2.2 | ? | P493 | 在 N > N_switch 的区域，Decode 阶段的总吞吐受限于 KV Cache 带宽，此时增加并发数的边际收益递减；最佳并发数 N_opt 位于 N_ | P493明确将调度开销作为修正因子，指出其导致Goodput下降，与gold调度效率低致性能损失的主张方向一致。 | | |
| H17 | hit | N-3 | 原始产出速率  λ_raw [task/h]                            .25   spli | P604 | 在90:9:1任务画像下，单次完整任务的时间 T_total 分解为 T_prefill_9pct + T_decode_1pct，其中 T_prefill_9 | P604分解T_total为prefill+decode时间，实质覆盖λ_raw=3600/t_task的分解逻辑 | | |
| H18 | hit | N-3.1 | ? | P953 | B200在Prefill阶段（11.5K新输入token）的FLOPs需求为 2 * 11500 * 27e9 ≈ 6.2 TFLOPs，B200 INT8峰值 | P953明确用FLOPs/峰值算力×MFU计算prefill时间，覆盖核心分解逻辑 | | |
| H19 | hit | N-3.1.1 | ? | P1151 | Prefix Caching机制下，90%命中的KV Cache无需重新计算也无需从磁盘加载（若已在显存），但需注意：若缓存未命中，需重新执行Prefill；若 | P1151 明确使用 2×参数量×序列长公式计算 prefill 计算量，并分析其在总耗时中的占比，与 gold 节点核 | | |
| H20 | hit | N-3.1.2 | ? | P1213 | 在Decode阶段，由于有效带宽比(1.5-1.8x)远低于峰值算力比(2.8x)，H100相对于RTX 4090的吞吐优势被压缩，但在考虑电力成本后，H100 | P1213明确提及峰值算力比(2.8x)并说明其在Decode阶段因带宽限制导致吞吐优势压缩，实质刻画了峰值算力的角色与 | | |
| H21 | hit | N-3.1.3 | ? | P1067 | 对于[11520, 4096] x [4096, 4096]的GEMM，CUDA库（cuBLAS）在H100上会路由至Tensor Core路径（HMMA指令） | P1067明确讨论prefill GEMM的MFU范围及L2缓存影响机制，与gold因子角色一致 | | |
| H22 | hit | N-3.1.4 | ? | P1053 | N126中关于算术强度（AI）的计算需细化：对于单GEMM操作，AI = 2*M*N*K / (M*K*sizeof(BF16) + K*N*sizeof(BF | P1053明确计算GEMM段AI≈1024 FLOPs/Byte，远高于脊点，确认Compute-Bound，与gold | | |
| H23 | hit | N-3.1.4.1 | ? | P1053 | N126中关于算术强度（AI）的计算需细化：对于单GEMM操作，AI = 2*M*N*K / (M*K*sizeof(BF16) + K*N*sizeof(BF | P1053明确计算AI≈1024远高于脊点，确认Compute-Bound，与gold主张一致 | | |
| H24 | hit | N-3.1.4.2 | ? | P1165 | H100 SXM5在Decode Attention Kernel中的Kernel Launch Overhead约为0.1-0.2ms，占单步推理时间（~10 | P1165明确将Kernel Launch和Tail Effect列为损失项，量化其对带宽利用率的影响，与gold核心主 | | |
| H25 | hit | N-3.1.5 | ? | P1063 | Softmax归一化阶段的算术强度为 AI_Softmax = 2 FLOPs/Byte（每字节数据执行加法和除法/指数运算），远低于H100的脊点（~200- | P1063明确指出Softmax归一化阶段AI远低于脊点，属Memory-Bound，与gold核心主张一致 | | |
| H26 | hit | N-3.1.5.1 | ? | P1209 | 在H100 80GB INT8量化工作点下，Batch Size=1时，Decode阶段主要受内存带宽限制，GPU Tensor Core利用率极低（<5%）， | P1209明确指出Decode阶段受内存带宽限制且Tensor Core利用率低，实质刻画了memory-bound机制 | | |
| H27 | hit | N-3.1.5.2 | ? | P1209 | 在H100 80GB INT8量化工作点下，Batch Size=1时，Decode阶段主要受内存带宽限制，GPU Tensor Core利用率极低（<5%）， | P1209指出Decode阶段受内存带宽限制致Tensor Core利用率极低，实质刻画GEMM外HBM死时间致利用率低 | | |
| H28 | hit | N-3.1.6 | ? | P1069 | 在FlashAttention实现中，Softmax与QK^T及PV乘法融合在同一Kernel内，中间结果（Attention Weights Matrix,  | P1069明确指出Softmax融合后HBM开销为零，实质刻画了非GEMM算子融合减少HBM往返的机制，与gold核心主 | | |
| H29 | hit | N-3.2 | ? | P950 | B200在INT8精度下Decode阶段（权重读取主导）的每Token延迟理论下限为 13.5GB / 8000GB/s ≈ 1.69ms，相比H100 INT | P950 给出 Decode 延迟公式 W_Size/BW，与 gold 的带宽受限分解逻辑一致 | | |
| H30 | hit | N-3.2.1 | ? | P1207 | 在2x4090 INT4量化方案中，单卡24GB显存扣除INT4权重(13.5GB)后剩余10.5GB；扣除CUDA Context、cuDNN工作区及系统预留 | P1207明确计算INT4权重占用13.5GB并推导剩余显存，实质刻画权重字节在显存分配中的静态角色，与gold因子机制 | | |
| H31 | hit | N-3.2.2 | ? | P1115 | FP16精度下，27B模型（Llama-3-70B架构近似，27B参数量）权重占用54GB，128K上下文KV Cache占用约40GB（基于GQA，KV he | P1115明确计算每流KV Cache大小（40GB/128K），与gold因子角色一致 | | |
| H32 | hit | N-3.2.3 | ? | P1132 | H100 HBM3在随机gather访问模式下的有效带宽利用率约为标称值的65-75%，源于HBM的bank interleaving机制及高并发通道数对随机访 | P1132明确将H100有效带宽与标称峰值（3350GB/s）关联，刻画其作为理论上限的角色，符合gold因子定义。 | | |
| H33 | hit | N-3.2.4 | ? | P603 | Decode阶段的加权平均带宽利用率 η_avg 由权重读取占比 w_w 和 KV Cache 读取占比 w_k 决定，公式为 η_avg = (w_w * η | P603明确给出η_avg加权公式，实质刻画eta_bw的混合带宽机制及nuisance角色，与gold核心主张一致。 | | |
| H34 | hit | N-3.2.5 | ? | P921 | 在INT4量化下，Decode阶段权重读取的访问模式为连续大块顺序读（Sequential Large Block Read），因权重矩阵在HBM中按行连续存储 | P921明确描述权重顺序大读模式及理论带宽上限95%，与gold近峰值BW主张一致 | | |
| H35 | hit | N-3.2.6 | ? | P1159 | GDDR6X的Bank Conflict率由Row Hit Rate决定：在Random Gather模式下，Row Miss率约为60-70%，导致每次访问需 | P1159明确给出GDDR6X在Random Gather模式下η_gather≈0.45，实质刻画了gather效率因 | | |
| H36 | hit | N-3.2.6.1 | ? | P1143 | 在128K上下文且KV Cache分页（Page Size=16 tokens）场景下，由于每个Block的KV数据物理上分散在显存不同地址，Attention | P1143明确描述非连续小块随机聚集导致预取器失效，有效带宽下降，与gold因子机制一致 | | |
| H37 | hit | N-3.2.6.2 | ? | P1210 | H100 HBM3内存控制器在随机Gather访问模式下的功耗效率：每GB/s带宽消耗的额外功率约为0.1-0.2W/GB/s（基于HBM功耗密度估算）；若有效 | P1210明确提及Gather访问模式下有效带宽利用率65%，实质刻画η_gather<1的带宽折损机制 | | |
| H38 | hit | N-3.2.7 | ? | P1094 | RTX 4090 在 Decode 阶段的 L2 Cache 命中率近似为 0%，因为 KV Cache 工作集（40GB）远大于 L2 容量（72MB），且  | P1094明确指出KV Cache工作集远大于L2容量导致命中率≈0，数据直通GDDR6X，与gold核心主张一致。 | | |
| H39 | hit | N-3.2.8 | ? | P1171 | 在 RTX 4090 上执行 Batch=1 的 Q-K^T 矩阵乘法（M=1, K=128K, N=128）时，cuBLAS 库因 M 维度过小无法调度 Te | P1171明确指出M=1时cuBLAS路由至CUDA Core向量单元（GEMV路径），与gold核心主张一致 | | |
| H40 | hit | N-3.2.8.1 | ? | P1083 | H100 SXM5在Decode Attention Kernel中，由于矩阵乘维度M=1 (Batch=1 per head)，CUDA库实际路由至非Tens | P1083明确指出M=1时CUDA库路由至非Tensor Core路径，与gold主张一致 | | |
| H41 | hit | N-3.2.8.2 | ? | P1135 | 在27B模型Decode阶段，QKV投影矩阵乘法的算术强度约为10-20 FLOPs/Byte，虽低于H100脊点(296)但仍高于RTX 4090脊点(~14 | P1135明确指出QKV投影（GEMV）AI≈10-20低于H100脊点296，属Memory-Bound，与gold主 | | |
| H42 | hit | N-3.2.8.3 | ? | P338 | Decode阶段权重读取（Weight Read）的算术强度AI ≈ 2 FLOPs/Byte，远低于H100/A100的脊点（~150-300 FLOPs/B | P338指出GEMV算术强度远低于脊点，确认Memory-Bound且有效带宽利用率η主导，实质覆盖util_vec公式 | | |
| H43 | hit | N-3.2.9 | ? | P1035 | 当 Batch Size 增加到 B 时，Decode 阶段的算术强度线性增加为 AI_B = 2 / dtype_size * B (假设权重只读一次)；当  | P1035明确刻画Batch增大时Memory-Bound到Compute-Bound的regime切换点（n_opt≈ | | |
| H44 | hit | N-3.2.9.1 | ? | P905 | 在Batch=1时，矩阵乘法的N维（输出通道）或M维（输入通道）若小于Tensor Core的最小Tile尺寸（如16x16），CUDA库（cuBLAS/cuD | P905指出Batch=1时M维小于TC最小Tile致路由至CUDA Core，隐含Batch增大后M维满足TC要求，利 | | |
| H45 | hit | N-3.2.9.2 | ? | P1199 | H200在Batch=2 FP16工作点下，由于KV Cache读取(80GB)和权重读取(54GB)同时发生，HBM带宽利用率达到85%（标称4800GB/s | P1199明确Batch=2时KV总量80GB，Batch=3时120GB超容量，实质刻画n↑→KV总量线性增长→HBM | | |
| H46 | hit | N-3.2.9.3 | ? | P1035 | 当 Batch Size 增加到 B 时，Decode 阶段的算术强度线性增加为 AI_B = 2 / dtype_size * B (假设权重只读一次)；当  | P1035明确计算Memory-Bound到Compute-Bound的转折Batch Size（n_opt），实质刻画 | | |
| H47 | hit | N-4 | 任务通过率  G_pass [—]        nuisance              .25  B1 1.57x | P1152 | 总吞吐量（Goodput）的完整计算模型为：Goodput = (1 / (T_prefill + T_decode + T_retry)) * P_succe | P1152明确将P_success纳入Goodput公式，刻画其作为乘数的nuisance角色，与gold核心主张一致。 | | |
| H48 | hit | N-5 | 可行域  feasible_set          constraint            —           | P544 | 在NVIDIA A100 80GB上，INT4+INT8 KV配置的N_max约为2（80GB - 14GB - 1.5GB = 64.5GB剩余，64.5/1 | P544通过计算A100在INT4+INT8 KV下的N_max=2并对比其他配置，实质执行了可行域pass/fail判 | | |
| H49 | hit | N-5.1 | 显存容量门槛   n×KV + W ≤ 可用显存   → n_cap            leaf S-a | P1208 | 若KV Cache保持FP16精度（常见配置），128K上下文的KV Cache大小为 2 * 40 * 8 * 128 * 128000 * 2 bytes  | P1208明确计算剩余显存除以单请求KV Cache得Max Batch Size，实质覆盖显存容量门槛机制 | | |
| H50 | hit | N-5.2 | 带宽准入下限   BW_floor(quant)                     leaf S-a | N425 | 满足 20 tok/s 硬约束的最低物理内存带宽阈值（Peak BW）为 350 GB/s，计算公式为 (BW_req_weights + BW_req_KV_ | N425明确计算带宽下限并用于硬件筛选，与gold的BW_floor约束机制一致 | | |
| H51 | hit | N-5.3 | 缓存命中率     cache_hit_rate  nuisance  B8  7.6x       leaf S-b | P760 | 在vLLM中，若启用Prefix Caching，重试请求复用KV Cache的前提是Cache Block未被Evict；LRU策略下，若重试间隔Δt_ret | P760 明确刻画缓存命中率衰减导致重新 Prefill 增加计算负载，与 gold 因子角色一致 | | |
| H52 | hit | N-5.4 | 热节流约束     thermal_ok      constraint  ★第八刀      leaf S-a | P802 | 对于 5 年持有期策略，第 4-5 年的故障成本 C_fault_y4_5 不仅包含硬件替换成本，还包含因旧卡性能衰减（Thermal Throttling 频 | P802明确指出热节流导致频率降低10-15%，量化其对吞吐和成本的影响，与gold节点热节流约束的核心主张一致。 | | |
| M1 | miss | N-1.1.2.2.2 | ? | - | (判官判未覆盖) | 模型节点N59/N61仅用λ计算故障成本，未刻画热循环疲劳驱动的悬崖结构机制 | | |
| M2 | miss | N-1.1.2.2.3 | ? | - | (判官判未覆盖) | 模型输出聚焦LLM硬件成本，未涉及材料临界损伤D_crit，领域不匹配 | | |
| M3 | miss | N-1.1.2.3 | ? | - | (判官判未覆盖) | N57仅提价格波动区间，未刻画σ_price作为非确定性项不入加法的机制 | | |
| M4 | miss | N-2 | 有效利用率  u [—]                                      .25   spli | - | (判官判未覆盖) | 模型未将有效利用率分解为业务占空比×调度效率，仅涉及吞吐量/并发数等间接指标 | | |
| R1 | rand | (无对应 gold) | - | P740 | 在 GQA=8 架构下，Head-Major 布局使得单个 Attention Head 的 KV 数据在显存中连续分布，使得 L2 缓存（50MB）能容纳约  | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R2 | rand | (无对应 gold) | - | N353 | 为满足20 token/s硬约束，RTX 4060 Ti需要将权重进一步量化至INT3或采用稀疏化技术，使权重体积降至12.25 GB以下（245 GB/s / | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R3 | rand | (无对应 gold) | - | P1014 | 相比共享Prefix模式（假设共享后单序列增量显存仅为动态KV 4.0GB + 激活0.5GB = 4.5GB），不共享模式因重复存储前缀导致显存效率下降，最大 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R4 | rand | (无对应 gold) | - | P556 | Prefill 阶段 KV Cache 写入的数据量计算修正：对于 27B 模型（假设 Llama-3 架构，num_layers=32, num_kv_hea | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R5 | rand | (无对应 gold) | - | P1076 | N139中PagedAttention Block Table更新为O(1)指针写入，但该操作发生在GPU Kernel启动前的Host侧或Kernel内部的S | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R6 | rand | (无对应 gold) | - | P1102 | 在固定 $10k 预算下，2x4090 (PCIe) 方案的单位成功任务成本 (Cost/Success_Task) 比 1xH100 高约 1.5-2.0 倍 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R7 | rand | (无对应 gold) | - | P685 | 在Batch=1、128K上下文Decode阶段，激活值峰值显存占用的主要贡献者为当前层Attention Score矩阵（seq_len x n_heads  | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R8 | rand | (无对应 gold) | - | P1120 | 27B模型在TP=2张量并行下，每次All-Reduce通信的数据量为2×模型参数量×精度字节数（FP16下约108MB），该数据量由层数与隐藏维度决定，是通信 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R9 | rand | (无对应 gold) | - | N390 | N237中AI≈1.8 FLOP/Byte的计算基于单token视角，存在数学错误；对于Seq=5760的Prefill批量计算，GEMM算子的算术强度AI_g | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R10 | rand | (无对应 gold) | - | P478 | A100在Decode阶段权重读取（顺序大块读）的有效带宽利用率达90-95%，有效带宽≈2000 * 0.92 ≈ 1840 GB/s，因为HBM2e的顺序访 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R11 | rand | (无对应 gold) | - | N219 | Prefill阶段中，逐元素算子（Softmax/Normalization/Residual Add，占FLOPs的~5%）的算术强度 AI_elem ≈ 0 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R12 | rand | (无对应 gold) | - | P1161 | GDDR6X的预取粒度为32-byte，而HBM3的预取粒度为64-byte；在Random Gather模式下，GDDR6X的预取命中率约为30-40%，而H | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R13 | rand | (无对应 gold) | - | P536 | GPU驱动、CUDA上下文及推理引擎（vLLM/TensorRT-LLM）的固定运行时开销在INT8配置下约为1.5GB，其中CUDA Context占用0.5 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R14 | rand | (无对应 gold) | - | N286 | RTX 4090在激进2年退役策略下，其购入价格$2,000存在±15%的市场波动区间（新品发布前后及汇率波动），导致折旧基数的不确定性，需在成本模型中引入价格 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R15 | rand | (无对应 gold) | - | P1128 | 在 RTX 4090 上运行 27B 模型 Decode 阶段时，由于 KV Cache 工作集（~40GB FP16）远大于 L2 Cache 容量（72MB | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R16 | rand | (无对应 gold) | - | P586 | 若 PagedAttention 页大小过小（如 1 token，块大小 2KB），Prefix Cache 读取将退化为“随机 Gather”模式，HBM 银 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R17 | rand | (无对应 gold) | - | N156 | H100 SXM 在 Prefill 阶段（Compute-Bound, High Utilization）的实际功耗 P_prefill ≈ 650-700  | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R18 | rand | (无对应 gold) | - | P516 | 当KV Cache采用INT4存储时，随机Gather访问的有效带宽利用率较BF16下降约15%，即从0.65降至0.5525，主要因数据块大小减半至极限，导致 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R19 | rand | (无对应 gold) | - | P1167 | H100 SXM5在Decode阶段的KV Cache读取模式为Random Gather，其Row Miss率约为40-50%，导致每次访问需执行Precha | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R20 | rand | (无对应 gold) | - | N325 | 在 p=0.1 时，若 k=0.5 (中等效率内存管理)，N_eff = N_max * (1 - 0.5*0.9) = 0.55 * N_max。相比 N18 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R21 | rand | (无对应 gold) | - | P1110 | 在RTX 4090 24GB INT4量化工作点下，单卡通常难以稳定运行128K上下文（受限于KV Cache显存占用），常需采用2卡TP2或限制上下文长度；若 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R22 | rand | (无对应 gold) | - | P858 | 在90%前缀命中场景下，实际需要从HBM加载的KV Cache数据量仅为 128K * 10% * 0.19 MB ≈ 2.43 GB（新输入部分），而缓存命中 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R23 | rand | (无对应 gold) | - | P1007 | 在BF16精度下，27B模型若采用GQA-8（8 KV Heads），单序列128K上下文的KV Cache理论占用量计算为：128K * 32 Layers  | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R24 | rand | (无对应 gold) | - | P1198 | H200 141GB在FP16下运行27B模型(Batch=2)时，KV Cache工作集(80GB)远大于L2 Cache(50MB)，导致L2命中率<0.5 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R25 | rand | (无对应 gold) | - | N422 | 推理框架运行时固定开销（CUDA Context, PyTorch Runtime, Activation Buffers）的最小占用为 1.5 GB，而非 N | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R26 | rand | (无对应 gold) | - | P935 | 若KV Cache采用INT8量化，单序列128K上下文的KV占用从2.4GB降至1.2GB，释放的1.2GB显存可额外支持约2-4个并发序列（基于N59/N6 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R27 | rand | (无对应 gold) | - | P684 | 在Pass Rate P_pass=0.95的工作点，INT8量化导致的吞吐增益（带宽利用率提升带来的Decode加速，约+5%-10%）与准确率损失导致的重试 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R28 | rand | (无对应 gold) | - | P588 | Prefix Cache 读取阶段的访问模式为‘跨 Head 的准顺序 Gather’：每个 Attention Head 内部是 128K 长度的连续向量，但 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R29 | rand | (无对应 gold) | - | N206 | 对于27B模型（假设Llama-3-70B架构参数：L=80层, n_heads_kv=8, d_head=128），FP16下64K上下文的KV Cache大 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R30 | rand | (无对应 gold) | - | P1105 | H200 141GB 在 FP16 精度下可容纳 27B 模型权重 (54GB) 及 2 个完整 128K KV Cache (80GB)，Batch Size | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R31 | rand | (无对应 gold) | - | N191 | 27B 模型若采用 GQA 架构（如 Llama3-70B 缩小版或 Qwen2.5-27B 假设 L=48, n_heads_kv=8, D_head=128 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R32 | rand | (无对应 gold) | - | P397 | Prefill 阶段 Non-MatMul 算子（LayerNorm/RMSNorm/Softmax）的内存带宽竞争量化：这些算子算术强度 AI≈1-4，Mem | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R33 | rand | (无对应 gold) | - | P530 | 27B模型在INT8量化下，权重张量在对齐填充（Alignment Padding）后的实际显存占用为27.0005GB，填充开销约为5MB（占比0.02%）， | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R34 | rand | (无对应 gold) | - | P966 | DRAM Bank Conflict 率增加：顺序大块读通常映射到不同 Bank 以实现并行访问；而基于 Block Table 的随机/伪随机读会导致多个并发 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R35 | rand | (无对应 gold) | - | P813 | 在H100单请求（N=1）工作点下，显存利用率仅约30%（(13.5+10)/80），总吞吐即为单流Decode速度 ~11.3 tokens/s，单位成本 R | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R36 | rand | (无对应 gold) | - | N413 | 修正后的 RTX 4090 单位任务电费 Cost_elec_task = P_avg * 3600 / (N_max * 3600 / T_total) *  | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R37 | rand | (无对应 gold) | - | P926 | FP16基准下的任务通过率（Pass_Rate_FP16）并非固定为1.0，而是取决于任务难度，典型区间为0.90-0.98；若假设FP16通过率为0.95，则 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R38 | rand | (无对应 gold) | - | P755 | 在主流推理框架（如 TensorRT-LLM）中，INT8 反量化与 GEMV 计算融合（Fused Dequant-GEMV）时，反量化操作在寄存器中完成，F | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R39 | rand | (无对应 gold) | - | N277 | H100 SXM 在处理 5760 tokens Prefill (Batch=1) 时的算术强度 AI ≈ 1.8 FLOP/Byte，远小于其 Ridge  | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R40 | rand | (无对应 gold) | - | P878 | 在BF16精度下，27B模型Prefill阶段GEMM算子的权重读取访问模式为顺序大块读（Sequential Bulk Read），由GEMM的K维连续内存布 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R41 | rand | (无对应 gold) | - | P1176 | RTX 4090 的 GDDR6X 显存颗粒内部 Bank 数量为 16 (per chip)，但受限于 192-bit 总线宽度和控制器调度策略，在处理 12 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R42 | rand | (无对应 gold) | - | P489 | Decode阶段权重读取的字节占比 w_w 随精度变化：INT8下 w_w = 27GB / (27GB + 16GB) ≈ 62.8%，INT4下 w_w = | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R43 | rand | (无对应 gold) | - | P1127 | RTX 4090 在 Decode 阶段（Batch=1）的内存访问模式为“低粒度随机 Gather”，由 Attention 机制中 Query 向量与分散在 | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |
| R44 | rand | (无对应 gold) | - | P461 | Softmax算子的算术强度（AI）在M=11520时并非恒定为1.0，而是随Head Dim变化：AI_softmax = FLOPs / Bytes_Mov | (随机抽样的未匹配模型节点：人工判断它是否实质覆盖了任一 gold 节点) | | |

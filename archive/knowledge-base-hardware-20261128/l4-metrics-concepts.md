# origin: ai · 2026-12-02 · L4 微架构指标概念词典（R6 检索臂本地 wiki）

> 迁移说明（2026-12-08）：本文档正本已迁至 knowledgebase/hardware/research/l4-metrics-concepts.md（独立仓）；此处为旧库归档存档（随 pfb/knowledge-base/hardware 退役移入 archive/）。

> 用途: L4（微架构测量维度）概念定义 + 公式 + 典型量级，供 _local_corpus_search 的 grep 命中（任务卡 r6pre-wiki-taskcard.md）。
> 格式纪律: 每行含该维度至少一个别名（grep 按行取 snippet，术语稀疏 = snippet 没信息）。
> 数字纪律: 典型量级给区间不给假精确值; 公式均可从第一性原理推出; 拿不准的值标 [待核验]，不编。
> 规格锚点: knowledge-base/hardware/h100.json（字段: mem_bw_tbps / mem_gb / mem_type / flops_fp16_tflops / flops_int8_tops / tdp_w）。
> GPU 微架构 profiling 五维速览: SM occupancy / tensor core utilization / L2 cache hit rate / HBM SOL (带宽利用率) / kernel launch gap。

## SM Occupancy (SM占用率 / active warps per SM / NCU: sm__warps_active.avg.pct_of_peak_sustained_active)
- 定义(大白话): SM occupancy 衡量 SM 装得有多满——当前驻留的 warp 数占 SM 最大可驻留 warp 数的比例。
- 公式: occupancy = active_warps_per_SM / max_warps_per_SM（第一性原理: warp 是 SM 的调度单位，occupancy = 活跃 warp / 驻留上限）。
- NCU profiling 指标: sm__warps_active.avg.pct_of_peak_sustained_active 是该 metric 的直接读数；上限 max_warps_per_SM 由每 SM 最大驻留线程数 ÷ 32 推出（H100 = 64 warps/SM，即 2048 线程/SM，Ampere→Hopper 不变；来源: Wikipedia Hopper 架构页，2026-12-02 核验）。
- 典型量级: compute-bound kernel 的 SM occupancy 目标 50%-90% [待核验]；decode GEMV 是带宽 bound，occupancy 偏低（常 <30%）不一定代表性能差 [待核验]。
- 可从规格推: h100.json 无 occupancy 直接字段，只能经 SM 数 × 每 SM 最大驻留线程上限间接约束（h100.json 无 SM 数字段 [待核验]）。
- 常见误区: SM occupancy ≠ 性能；occupancy 过高会挤占寄存器与 L2 cache（register pressure 权衡）[待核验]。

## Tensor Core Utilization (tensor core 利用率 / TC 活跃占比 / NCU: sm__pipe_tensor_op_hmma.avg.pct_of_peak_sustained_active)
- 定义(大白话): tensor core utilization 衡量张量核心（TC）的时间片里有多少比例在做矩阵乘累加（MMA），而不是空闲或跑标量 ALU。
- 公式: tensor core utilization = TC 活跃周期数 / 总周期数（第一性原理: 利用率 = 有效工作周期 / 观测窗口总周期，NCU 按 pipe 计数）。
- 等价口径: tensor core utilization 也可用 TC 实际吞吐 / 峰值 TC 吞吐 表达（fp16 matmul 峰值 = flops_fp16_tflops，见 h100.json 字段）。
- 典型量级: 大 batch prefill GEMM 的 tensor core utilization 常 50%-80% [待核验]；decode 阶段 GEMV 形状瘦长，TC 利用率常 <20% [待核验]。
- 可从规格推: tensor core utilization 的分母 = h100.json 的 flops_fp16_tflops（H100 80GB-SXM 该字段当前为 null；NVIDIA 官网规格表: FP16 Tensor Core = 1979 TFLOPS with sparsity → **dense ≈ 990 TFLOPS**，2026-12-02 核验 nvidia.com/en-us/data-center/h100）；mem_bw_tbps=3.35 给出 roofline 拐点斜率。
- 常见误区: 看 tensor core 利用率必须配 flop 口径（dense/sparse、fp16/bf16/int8）；不同精度的 tensor core 利用率不可直接比较。

## L2 Cache Hit Rate (L2 命中率 / L2 cache hit rate / NCU: lts__t_sectors_srcunit_tex_op_read.sum 与 lts__t_sectors_op_read.sum 之比)
- 定义(大白话): L2 cache hit rate 衡量 L2 缓存读请求里有多少被 L2 接住（hit），而不是穿透到 HBM 显存（miss）。
- 公式: L2 cache hit rate = L2 命中读 sector 数 / 总读 sector 数（第一性原理: 命中率 = 命中 / (命中+未命中)，NCU 按 sector 粒度计数）。
- 典型量级: 大模型 decode 的 KV cache 反复读使 L2 命中率常 40%-70% [待核验]；纯流式一次性读（如 prefill 首过）L2 命中率常 <20% [待核验]。
- 可从规格推: h100.json 无 L2 容量字段（H100 SXM L2 = 50MB；来源: NVIDIA Hopper 架构 blog + Wikipedia Hopper 页，2026-12-02 核验），容量决定可驻留 KV cache 大小，进而决定 L2 命中率上限。
- 与 HBM SOL 的关系: L2 命中率越高，穿透 HBM 的流量越少，HBM 带宽利用率（HBM SOL）越低——两指标联动解读，不能孤立看。
- 常见误区: L2 命中率受工作集大小主导，换 batch size / seq len 后不可跨配置比较 L2 命中率。

## HBM SOL (HBM 带宽利用率 / bandwidth utilization / SOL = Speed Of Light / NCU: dram__throughput.avg.pct_of_peak_sustained_elapsed)
- 定义(大白话): HBM SOL 即 HBM 带宽利用率——实际显存读写流量占 HBM 峰值带宽的比例，SOL (Speed Of Light) 指离峰值还有多远。
- 公式: HBM 带宽利用率 = 实际 HBM 流量 (GB/s) / mem_bw_tbps（第一性原理: 利用率 = 实际吞吐 / 峰值吞吐；H100 80GB-SXM 分母 = 3.35 TB/s，见 h100.json mem_bw_tbps）。
- 典型量级: decode 场景（GEMV + KV 读为主）HBM 带宽利用率常 30%-60% [待核验]；prefill 大 GEMM 是 compute bound，HBM SOL 常 <30% [待核验]。
- Roofline 判据: 算术强度 (FLOP/byte) 低于 roofline 拐点 = mem_bw_tbps/flops_fp16_tflops 时，kernel 是 memory bound，HBM SOL 是首要瓶颈指标。
- 可从规格推: h100.json 的 mem_bw_tbps 与 mem_gb（HBM 容量约束 KV cache 上限）联合决定 decode 的 HBM 带宽利用率天花板。
- 常见误区: HBM SOL 高 ≠ 性能好（可能只是流量大）；要结合 tok/s 与 TPOT 一起读。

## Kernel Launch Gap (kernel 启动间隙 / launch overhead / GPU idle gap between kernels)
- 定义(大白话): kernel launch gap 是相邻两个 kernel 之间的 GPU 空隙——CPU 下发 kernel 到 GPU 真正开始执行之间的空闲时间，是纯开销。
- 公式: launch gap = Σ(相邻 kernel 间隔) / 总 kernel 数（第一性原理: 空隙 = 时间线上 kernel 外的空闲段，profiler timeline 直接可读）。
- 典型量级: 单次 kernel launch 开销常 2-10 μs 量级 [待核验]；小 kernel 密集的场景（如 attention 逐层多小 kernel）launch gap 占总时长常 10%-30% [待核验]，此时 CUDA graph 是标准解法。
- 与 SM occupancy 的关系: launch gap 期间 SM occupancy = 0，timeline 上表现为 occupancy 周期性跌零，是 profiler 识别 launch-bound 的特征签名。
- 可从规格推: kernel launch gap 与 h100.json 规格字段弱相关（主要是 CPU→GPU 命令通路延迟），h100.json 无对应字段 [待核验]；PCIe vs NVLink 拓扑影响多卡 launch 同步 [待核验]。
- 常见误区: 大 kernel（>1ms）场景 launch gap 占比极低，优化 launch 无收益——先看 kernel 时长分布再决定。

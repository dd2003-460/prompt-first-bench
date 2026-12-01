<!-- stage=01 arm=baseline run=1 model=qwen3.8-27b-mtp endpoint=127.0.0.1:8787 thinking=False elapsed=61.3s chars=7194 -->
```json
{
  "nodes": [
    {
      "id": "N1",
      "claim": "系统总吞吐 T_total 的瓶颈在于最小瓶颈环节，遵循木桶原理：T_total = min(T_compute_max, T_memory_bandwidth_max, T_pcie_transfer_max, T_power_limited_throughput)。需分别计算这四个理论上限，找出当前实际值(175 tok/s)最接近的那个瓶颈。",
      "level": "L1",
      "source": "knowledge",
      "supports": "a,b,c",
      "search_query": ""
    },
    {
      "id": "N2",
      "claim": "Memory-Bandwidth-Limited Throughput (MBWT): 在大Batch Decode阶段，GPU算力利用率通常低于10%，瓶颈转移至显存带宽。公式：T_max_MBW = (Total_HBM_Bandwidth_GB/s * 1024) / (Model_Weight_Size_GB + KV_Cache_Size_GB) * Batch_Size。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a,b",
      "search_query": ""
    },
    {
      "id": "N3",
      "claim": "Compute-Limited Throughput (CLT): 受限于Tensor Core FLOPs。公式：T_max_Compute = (Total_GPU_FLOPS * MFU) / (2 * Model_Parameters * Bytes_per_Weight)。",
      "level": "L2",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N4",
      "claim": "Power-Limited Throughput (PLT): 功耗墙限制了有效频率和加速能力。公式：T_max_Power = (Available_Power_Watts) / (Energy_Per_Token_Joules)。其中 Energy_Per_Token 依赖于量化精度和模型大小。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a,b,c",
      "search_query": ""
    },
    {
      "id": "N5",
      "claim": "PCIe Transfer Limitation: 若KV Cache或权重分布在CPU RAM中，PCIe带宽成为瓶颈。公式：T_max_PCIe = PCIe_Bandwidth / (Data_Size_Transferred_Per_Token)。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N6",
      "claim": "V100 SXM2 HBM2 总带宽为 900 GB/s (单卡)，4卡聚合为 3600 GB/s。",
      "level": "L3",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N7",
      "claim": "NVFP4 量化意味着每个参数占用 4 bits (0.5 bytes)。27B 参数模型权重大小为 27 * 10^9 * 0.5 / 1024^3 ≈ 12.9 GB。",
      "level": "L3",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N8",
      "claim": "V100 SXM2 FP16 Tensor Core 峰值算力约为 125 TFLOPS (单卡)，4卡聚合为 500 TFLOPS。",
      "level": "L3",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N9",
      "claim": "单卡功耗限制为 180W。V100 SXM2 标称 TDP 为 300W。180W 限制导致 GPU 核心频率降低，且可能影响 HBM 供电稳定性或能效比。",
      "level": "L3",
      "source": "given",
      "supports": "a,c",
      "search_query": ""
    },
    {
      "id": "N10",
      "claim": "X99 平台 PCIe 版本通常为 PCIe 3.0 x16，单向带宽约 15.75 GB/s。若使用 PCIe 4.0 (若主板支持且BIOS开启)，则为 31.5 GB/s。",
      "level": "L3",
      "source": "search",
      "supports": "a",
      "search_query": "X99 motherboard PCIe version bandwidth GB/s"
    },
    {
      "id": "N11",
      "claim": "NVFP4 量化在 V100 (Volta架构) 上的支持情况：Volta 原生不支持 INT4/FP4 Tensor Core 加速，需软件模拟或回退至 FP16/INT8 路径，导致有效算力大幅下降或仅利用 CUDA Cores。",
      "level": "L3",
      "source": "search",
      "supports": "a,b",
      "search_query": "vLLM NVFP4 quantization V100 Volta architecture support performance degradation"
    },
    {
      "id": "N12",
      "claim": "CUDA 12.8 Forward-Compat 模式下，V100 驱动兼容性可能导致部分优化内核（如 FlashAttention 或特定 GEMM 内核）无法启用，回退至通用慢速路径。",
      "level": "L3",
      "source": "search",
      "supports": "a",
      "search_query": "CUDA 12.8 forward compatibility V100 performance impact vLLM"
    },
    {
      "id": "N13",
      "claim": "KV Cache 大小计算：KV_Size = 2 * Num_Layers * Hidden_Dim * Head_Dim * Bytes_per_KV_Element * Sequence_Length * Batch_Size。对于 27B 模型，需具体层数和隐藏维度。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a,b",
      "search_query": ""
    },
    {
      "id": "N14",
      "claim": "27B 稠密 LLM 典型架构参数：Num_Layers ≈ 48, Hidden_Dim ≈ 4096, Num_Heads ≈ 32, Head_Dim ≈ 128。KV Cache per token per layer = 2 * 4096 * 2 bytes (FP16) ≈ 16 KB。",
      "level": "L3",
      "source": "search",
      "supports": "b",
      "search_query": "27B dense LLM architecture layers hidden dimension KV cache size"
    },
    {
      "id": "N15",
      "claim": "并发 6 时达到峰值 175 tok/s，意味着单流吞吐 ≈ 29.17 tok/s。此时 Memory Bandwidth Utilization 和 Compute Utilization 需分别计算以判断瓶颈。",
      "level": "L3",
      "source": "given",
      "supports": "a,b",
      "search_query": ""
    },
    {
      "id": "N16",
      "claim": "若瓶颈为 Memory Bandwidth：T_max_MBW @ Batch=6 ≈ (3600 GB/s * 1024) / (12.9 GB + KV_Cache_GB) * 6。若 KV_Cache 较小，T_max_MBW 应远高于 175 tok/s，说明 MBW 非主瓶颈。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a,b",
      "search_query": ""
    },
    {
      "id": "N17",
      "claim": "若瓶颈为 Power：180W 限制下，V100 有效算力可能降至 FP16 峰值的 50-70%。T_max_Power ≈ (4 * 180W) / (Energy_Per_Token)。若 Energy_Per_Token ≈ 0.5 J/token (估算)，T_max_Power ≈ 144 tok/s，接近观测值 175 tok/s，提示 Power 可能是主瓶颈。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a,c",
      "search_query": ""
    },
    {
      "id": "N18",
      "claim": "NVFP4 在 V100 上若未获得 Tensor Core 加速，实际 GEMM 效率极低，导致 Compute-Limited Throughput 远低于理论值。这可能是并发 >6 时吞吐下降的主因：Kernel Launch Overhead 和 Memory Access Pattern 恶化。",
      "level": "L3",
      "source": "search",
      "supports": "a",
      "search_query": "vLLM 4-bit quantization V100 batch size throughput drop kernel launch overhead"
    },
    {
      "id": "N19",
      "claim": "优化方向 1：降低功耗限制至 250W+（若电源允许），提升 GPU 频率和能效比。预期提升 10-20% 吞吐。",
      "level": "L3",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N20",
      "claim": "优化方向 2：更换量化格式为 INT8 或 AWQ，以获得更好的 V100 兼容性和 Tensor Core 支持。预期提升 20-40% 吞吐。",
      "level": "L3",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N21",
      "claim": "优化方向 3：调整 vLLM 配置，减小 Block Size 或启用 PagedAttention 优化，减少内存碎片和 Kernel Launch 开销。预期提升 5-15% 吞吐。",
      "level": "L3",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N22",
      "claim": "SHARED: Power Limit 与 Quantization 的交互：NVFP4 若未充分利用 Tensor Core，功耗限制对吞吐的影响更大；若改用 INT8，Tensor Core 利用率提高，功耗限制的影响相对减弱。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a,c",
      "search_query": ""
    },
    {
      "id": "N23",
      "claim": "SHARED: Batch Size 与 Memory Bandwidth 的非线性关系：Batch Size 增大时，KV Cache 占用增加，可能导致 OOM 或 Swap，进一步降低吞吐。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N24",
      "claim": "最终判断：主因是 NVFP4 在 V100 上缺乏高效 Tensor Core 支持 + 180W 功耗限制叠加，导致 Compute 和 Power 双重瓶颈。次因是 PCIe 带宽和 KV Cache 管理。",
      "level": "L1",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N25",
      "claim": "理论上限估算：在 180W 功耗限制下，4x V100 的 decode 吞吐上限约为 150-200 tok/s。当前 175 tok/s 已达上限的 87-117%，接近物理极限。",
      "level": "L1",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N26",
      "claim": "最佳单一优化：更换量化格式为 INT8/AWQ，以启用 V100 Tensor Core 加速。预期并发 6+ 档位吞吐提升 20-40%，突破 175 tok/s 瓶颈。",
      "level": "L1",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    }
  ]
}
```
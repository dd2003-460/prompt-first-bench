<!-- stage=01 arm=baseline run=3 model=qwen3.8-27b-mtp endpoint=127.0.0.1:8787 thinking=False elapsed=29.6s chars=7689 -->
```json
{
  "nodes": [
    {
      "id": "N1",
      "claim": "问题 (a) 的根因诊断框架：总吞吐 T_total = N_concurrent × T_per_stream(N)，当 N > 6 时 T_total 下降，意味着边际单流吞吐的衰减率超过了并发数增加的增益。需定位导致 T_per_stream(N) 随 N 非线性下降的物理瓶颈。",
      "level": "L1",
      "source": "given",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N2",
      "claim": "候选瓶颈 1：HBM 带宽饱和。V100 单卡 HBM2 带宽为 900 GB/s。27B 模型 NVFP4 权重体积为 27e9 * 0.5 bytes ≈ 13.5 GB。在 batch_size=N 下，每次 decode step 需读取 13.5 GB 权重，理论单卡延迟下界 t_min = 13.5GB / 900GB/s = 15ms，对应单卡理论峰值 66.7 tok/s。四卡并行理论上限为 266.8 tok/s。当前 175 tok/s 已达此上限的 65.6%，剩余 34.4% 损耗源于非理想调度与通信开销。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a, b",
      "search_query": ""
    },
    {
      "id": "N3",
      "claim": "候选瓶颈 2：NVLink 拓扑与 AllReduce 通信开销。V100 SXM2 在 DGX-1 上有全互联 NVLink，但在白牌 X99 主机上可能仅部分连接或无 NVLink。若使用 PCIe Gen3 x16 互联，单向带宽 15.75 GB/s，双向 31.5 GB/s。Tensor Parallelism 的 AllReduce 通信量为 O(batch_size × hidden_dim × sizeof(fp16))，随并发 N 线性增长，成为高并发下的主要延迟来源。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N4",
      "claim": "候选瓶颈 3：PCIe 带宽限制 KV Cache 传输与激活值交换。PCIe Gen3 x16 带宽 15.75 GB/s 远低于 HBM2 的 900 GB/s。若 KV Cache 存储在 CPU 内存或跨卡传输，PCIe 成为瓶颈。即使 KV Cache 在 GPU 显存内，PCIe 仍影响 host-device 数据传输。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N5",
      "claim": "候选瓶颈 4：功耗墙导致的 GPU 时钟降频。单卡 180W 远低于 V100 SXM2 标称 300W。GPU 在持续高负载下会因功耗限制而降频。V100 标称 TDP 300W 下 boost clock 1530 MHz，180W 下可能降至 800-1000 MHz，导致计算和内存带宽均下降。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a, b",
      "search_query": ""
    },
    {
      "id": "N6",
      "claim": "候选瓶颈 5：CUDA Forward Compatibility 模式开销。CUDA 12.8 forward-compat 模式可能引入额外的上下文切换和 API 调用开销，降低 kernel launch 效率，尤其在高频小 kernel 场景下影响显著。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N7",
      "claim": "HBM 带宽饱和的量化验证：在 batch_size=N 时，每步解码需读取全部 13.5 GB 权重。若 HBM 带宽完全利用，单卡吞吐上限 = 900GB/s / 13.5GB = 66.7 tok/s。四卡理想并行 = 266.8 tok/s。当前 175 tok/s / 266.8 tok/s = 65.6% 效率，说明 HBM 带宽是主要瓶颈而非计算瓶颈（FLOPs 利用率极低）。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a, b",
      "search_query": ""
    },
    {
      "id": "N8",
      "claim": "NVLink vs PCIe 通信开销对比：NVLink 带宽 160 GB/s（双向）vs PCIe Gen3 x16 15.75 GB/s（双向），差 10 倍。AllReduce 通信量 = 2 * (N-1)/N * batch_size * hidden_dim * 2bytes。对于 27B 模型 hidden_dim≈4096，batch_size=10 时通信量 ≈ 2*0.9*10*4096*2 = 147 KB/step，NVLink 延迟 ~1μs，PCIe 延迟 ~10μs。高并发下 PCIe 通信成为显著瓶颈。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N9",
      "claim": "功耗墙对时钟频率的影响：V100 SXM2 300W 下 boost clock 1530 MHz。功耗与频率近似线性关系（忽略漏电），180W 下预期时钟 ≈ 1530 * (180/300) = 918 MHz。实际可能因动态调频在 800-1000 MHz 间波动。时钟下降直接降低 HBM 有效带宽和计算吞吐量，使理论上限从 266.8 tok/s 降至约 160-200 tok/s。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a, b",
      "search_query": ""
    },
    {
      "id": "N10",
      "claim": "KV Cache 内存占用与 batch size 的关系：每 token KV cache 大小 = 2 * num_layers * num_heads * head_dim * sizeof(fp16)。27B 模型假设 32 层、8 heads、128 head_dim，则每 token KV = 2*32*8*128*2 = 131 KB。16GB 显存扣除 13.5GB 权重后剩 2.5GB，可容纳 2.5GB/131KB ≈ 19 tokens/流。并发 6 时总 KV 需求 = 6*19*131KB ≈ 14.8GB，接近显存极限。并发 >6 时 KV cache 可能触发 swap 或 OOM，导致吞吐骤降。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N11",
      "claim": "问题 (b) 的理论上限计算：在 180W 功耗约束下，GPU 时钟降至 ~918 MHz，HBM 有效带宽按比例降至 ~540 GB/s。单卡理论上限 = 540GB/s / 13.5GB = 40 tok/s。四卡理想并行 = 160 tok/s。考虑通信开销和调度损失，实际可达上限约 130-150 tok/s。当前 175 tok/s 已超过此估算上限，说明功耗限制可能未完全生效或时钟未降至预期水平。",
      "level": "L2",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N12",
      "claim": "问题 (b) 的修正上限估算：若 180W 限制下 GPU 仍能维持较高时钟（如 1200 MHz），HBM 带宽可能保持 700-800 GB/s。单卡上限 = 750/13.5 = 55.6 tok/s，四卡 = 222.2 tok/s。考虑 65.6% 效率，实际可达 145 tok/s。当前 175 tok/s 接近但未达到理想上限，差距约 20-30%。",
      "level": "L3",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N13",
      "claim": "问题 (c) 的单点优化候选 1：启用 Prefix Caching / KV Cache 复用。若并发请求有共享前缀，可显著减少 KV cache 内存占用，允许更大 batch size。预期提升：在高并发下减少 30-50% 的 KV 内存压力，使并发 6-10 档位吞吐提升 20-40%。",
      "level": "L2",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N14",
      "claim": "问题 (c) 的单点优化候选 2：调整 Tensor Parallelism 策略。若 NVLink 可用，保持 TP=4；若仅 PCIe，考虑 TP=2 + PP=2 或减少 TP 度数以降低通信频率。预期提升：减少 50% AllReduce 通信量，高并发下吞吐提升 10-20%。",
      "level": "L2",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N15",
      "claim": "问题 (c) 的单点优化候选 3：提高单卡功耗限制至 250W。若功耗墙是主要瓶颈，提升至 250W 可使时钟回升至 ~1275 MHz，HBM 带宽恢复至 ~765 GB/s。理论上限从 160 tok/s 升至 227 tok/s，实际可达 150-180 tok/s。预期提升：高并发下吞吐提升 15-25%。",
      "level": "L2",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N16",
      "claim": "问题 (c) 的单点优化候选 4：启用 Continuous Batching 优化与 Flash Attention。确保 vLLM 使用连续批处理而非静态批处理，并启用 Flash Attention 减少 KV cache 访问次数。预期提升：减少 20-30% 内存带宽消耗，高并发下吞吐提升 15-25%。",
      "level": "L2",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N17",
      "claim": "SHARED 耦合分析：HBM 带宽饱和与 KV Cache 内存占用相互耦合。KV cache 占用越多，可用于权重缓存的空间越少，但权重必须每次读取。高并发下 KV cache 增长导致 HBM 带宽竞争加剧，形成正反馈恶化。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N18",
      "claim": "SHARED 耦合分析：功耗墙与时钟频率耦合。功耗限制导致时钟下降，进一步降低 HBM 有效带宽和计算能力。高并发下功耗需求更高，时钟下降更严重，形成恶性循环。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a, b",
      "search_query": ""
    },
    {
      "id": "N19",
      "claim": "白牌 X99 主机 NVLink 配置验证：X99 平台通常不支持 NVLink，V100 之间通过 PCIe Gen3 x16 互联。需确认实际互联带宽是否为 15.75 GB/s。若确认为 PCIe，则 AllReduce 通信延迟是主要瓶颈之一。",
      "level": "L3",
      "source": "search",
      "supports": "a",
      "search_query": "V100 SXM2 white label X99 motherboard NVLink PCIe interconnect bandwidth"
    },
    {
      "id": "N20",
      "claim": "CUDA 12.8 forward-compat 模式对 vLLM 推理性能的影响：forward-compat 模式可能禁用某些优化路径，导致 kernel launch 开销增加。需测量实际 kernel launch 延迟与标准模式的差异。",
      "level": "L3",
      "source": "search",
      "supports": "a",
      "search_query": "CUDA forward compatibility mode inference performance overhead vLLM kernel launch latency"
    },
    {
      "id": "N21",
      "claim": "V100 在 180W 功耗限制下的实际时钟频率与 HBM 带宽：需通过 nvidia-smi 或 nvprof 测量实际运行时的 SM clock 和 memory bandwidth。预期 SM clock 在 800-1000 MHz，memory bandwidth 在 500-700 GB/s。",
      "level": "L3",
      "source": "search",
      "supports": "b",
      "search_query": "V100 SXM2 power limit 180W actual SM clock frequency HBM bandwidth measurement"
    },
    {
      "id": "N22",
      "claim": "27B 参数 NVFP4 量化模型的精确权重体积：NVFP4 为 4-bit 浮点格式，每参数 0.5 bytes。27e9 * 0.5 = 13.5 GB。需确认是否包含 bias 和其他小张量可能使总体积略大于 13.5 GB。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a, b",
      "search_query": ""
    },
    {
      "id": "N23",
      "claim": "vLLM 1.5.3 在 V100 上的已知性能瓶颈与优化建议：查阅 vLLM 社区 issue 和 benchmark 报告，了解 V100 架构特有的限制（如缺乏 FP8 支持、Tensor Core 代次较老等）及推荐配置。",
      "level": "L3",
      "source": "search",
      "supports": "a, c",
      "search_query": "vLLM 1.5.3 V100 performance bottleneck optimization tensor parallelism batch size"
    }
  ]
}
```
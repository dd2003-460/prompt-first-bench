<!-- stage=01 arm=baseline run=2 model=qwen3.8-27b-mtp endpoint=127.0.0.1:8787 thinking=False elapsed=20.8s chars=7023 -->
```json
{
  "nodes": [
    {
      "id": "N1",
      "claim": "Decode阶段的算术强度 (Arithmetic Intensity, AI) 约为 1 FLOP/Byte，导致大batch size下计算受限，小batch size下访存受限。",
      "level": "L1",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N2",
      "claim": "V100 SXM2 峰值算力为 125 TFLOPS (FP16 Tensor Core)，HBM2 带宽为 900 GB/s。",
      "level": "L1",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N3",
      "claim": "NVFP4 量化下，27B 模型的权重体积约为 13.5 GB (27e9 params * 4 bits / 8 bits per byte)。",
      "level": "L1",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N4",
      "claim": "单卡功耗限制为 180W，远低于 V100 SXM2 标称 TDP (300W)。",
      "level": "L1",
      "source": "given",
      "supports": "b, c",
      "search_query": ""
    },
    {
      "id": "N5",
      "claim": "理论 Decode 吞吐上限受限于 HBM 带宽，上限 = Bandwidth / Bytes_per_token = 900 GB/s / 13.5 GB ≈ 66.6 tokens/s/card。",
      "level": "L2",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N6",
      "claim": "4卡并行下的理论 Decode 总吞吐上限 ≈ 66.6 * 4 = 266.4 tokens/s。",
      "level": "L2",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N7",
      "claim": "当前实测峰值 175 tokens/s，距离理论带宽上限 266.4 tokens/s 还有约 34% 的提升空间 (175/266.4 ≈ 0.657)。",
      "level": "L2",
      "source": "given",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N8",
      "claim": "X99 白牌主机的 PCIe 拓扑通常为 PCIe 3.0 x16，单链路双向带宽约为 15.75 GB/s。",
      "level": "L1",
      "source": "search",
      "supports": "a",
      "search_query": "PCIe 3.0 x16 bandwidth GB/s"
    },
    {
      "id": "N9",
      "claim": "4卡模型切分 (Tensor Parallelism) 导致每步需要跨卡通信 KV Cache 或激活值。",
      "level": "L1",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N10",
      "claim": "随着并发数 (Batch Size) 增加，每步需要传输的 KV Cache 数据量线性增加，通信延迟占比上升，成为主要瓶颈。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N11",
      "claim": "KV Cache 大小估算：假设上下文长度 4096，Head Dim 128，Layers 32，Heads 32。每 token KV 大小 = 2 * 32 * 32 * 128 * 2 bytes (FP16) ≈ 512 KB。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N12",
      "claim": "并发 6 时，每步传输量 ≈ 6 * 512 KB = 3 MB。PCIe 3.0 x16 传输 3 MB 耗时 ≈ 3 MB / 15.75 GB/s ≈ 0.19 ms。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N13",
      "claim": "并发 10 时，每步传输量 ≈ 10 * 512 KB = 5 MB。PCIe 3.0 x16 传输 5 MB 耗时 ≈ 5 MB / 15.75 GB/s ≈ 0.32 ms。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N14",
      "claim": "Decode 单步计算时间估算：27B 模型，每 token 约 54 GFLOPs。V100 180W 限制下，实际算力可能降至 60-70 TFLOPS。单步耗时 ≈ 54 GFLOPs / 60 TFLOPS ≈ 0.9 ms。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N15",
      "claim": "通信时间与计算时间之比：并发 6 时 0.19/0.9 ≈ 21%；并发 10 时 0.32/0.9 ≈ 36%。通信开销随并发线性增长，导致总吞吐下降。",
      "level": "L3",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N16",
      "claim": "功耗限制 180W 可能导致 GPU 降频，影响计算速度。",
      "level": "L1",
      "source": "given",
      "supports": "a, b",
      "search_query": ""
    },
    {
      "id": "N17",
      "claim": "V100 在 180W 限制下，Tensor Core 频率可能从 1.5 GHz 降至 1.0-1.2 GHz，算力下降 20-30%。",
      "level": "L2",
      "source": "search",
      "supports": "b",
      "search_query": "V100 power limit 180W tensor core frequency reduction"
    },
    {
      "id": "N18",
      "claim": "CUDA 12.8 forward-compat 模式可能引入额外开销或不兼容，影响 kernel 执行效率。",
      "level": "L1",
      "source": "given",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N19",
      "claim": "Forward-compat 模式通常用于驱动版本高于 CUDA 运行时版本的情况，可能禁用部分优化特性。",
      "level": "L2",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N20",
      "claim": "优化方向：减少跨卡通信。",
      "level": "L1",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N21",
      "claim": "方案 1：使用 Pipeline Parallelism 代替 Tensor Parallelism，减少每步通信频率。",
      "level": "L2",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N22",
      "claim": "Pipeline Parallelism 下，每步仅传输激活值 (Activation)，而非整个 KV Cache。激活值大小 ≈ Batch * Hidden_Dim * 2 bytes ≈ 10 * 4096 * 2 = 80 KB。",
      "level": "L3",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N23",
      "claim": "Pipeline Parallelism 传输 80 KB 耗时 ≈ 80 KB / 15.75 GB/s ≈ 0.005 ms，相比 Tensor Parallelism 的 0.32 ms 降低 98%。",
      "level": "L3",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N24",
      "claim": "方案 2：提高 PCIe 带宽或改用 NVLink。",
      "level": "L2",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N25",
      "claim": "X99 白牌主机通常不支持 NVLink，且 PCIe 3.0 x16 是上限，硬件升级成本高。",
      "level": "L3",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N26",
      "claim": "方案 3：增大 Batch Size 以摊薄通信开销，但受限于显存。",
      "level": "L2",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N27",
      "claim": "V100 16GB 显存，NVFP4 权重 13.5 GB，剩余显存 2.5 GB 用于 KV Cache 和激活值。",
      "level": "L3",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N28",
      "claim": "KV Cache 占用：并发 10，上下文 4096，每 token 512 KB，总 KV ≈ 10 * 4096 * 512 KB / 4 cards ≈ 5.12 GB/cards，超出剩余显存。",
      "level": "L3",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N29",
      "claim": "显存不足导致无法增大 Batch Size，需使用 KV Cache 压缩或量化。",
      "level": "L3",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    },
    {
      "id": "N30",
      "claim": "综合判断：主因是 Tensor Parallelism 在高并发下 KV Cache 通信开销过大；次因是功耗限制导致的算力下降。",
      "level": "L1",
      "source": "knowledge",
      "supports": "a",
      "search_query": ""
    },
    {
      "id": "N31",
      "claim": "理论上限 266.4 tokens/s，当前 175 tokens/s，差距主要来自通信开销和算力未达峰值。",
      "level": "L1",
      "source": "knowledge",
      "supports": "b",
      "search_query": ""
    },
    {
      "id": "N32",
      "claim": "最优单一修改：改用 Pipeline Parallelism 或启用 KV Cache 量化/压缩，预计可将并发 10 的吞吐提升至 200+ tokens/s。",
      "level": "L1",
      "source": "knowledge",
      "supports": "c",
      "search_query": ""
    }
  ]
}
```
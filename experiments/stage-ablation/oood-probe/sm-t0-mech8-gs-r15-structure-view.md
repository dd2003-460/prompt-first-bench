# r15 结构视图 (320节点, 数字掩码, 共享节点去重↗)

角色: 公式/约束剪枝/候选枚举/数据查询/结构

```
N1[1·car·约束/剪枝] 可行性边界与资源占用：界定硬件能否在显存容量上容纳模型权重与KV Cache，以及在算力/带宽上满足⟨n
  N5[2·car·结构] ⟨n⟩B模型在FP⟨n⟩精度下权重占用约⟨n⟩GB，INT⟨n⟩约⟨n⟩GB，INT⟨n⟩约⟨n⟩GB，
    N22[3·car·结构] 主流⟨n⟩B模型在INT⟨n⟩（W⟨n⟩A⟨n⟩或W⟨n⟩A⟨n⟩）量化精度下，权重文件大小约为⟨n⟩G
      N90[4·car·结构] Llama-⟨n⟩-⟨n⟩B 架构中，Embedding 层参数量约为 ⟨n⟩ * ⟨n⟩ ≈ ⟨n⟩B
      N91[4·car·结构] 对于 ⟨n⟩B 模型（假设类似 Llama-⟨n⟩ 架构，Hidden Dim ⟨n⟩ Layers ⟨
      N92[4·car·结构] Qwen⟨n⟩-⟨n⟩B 模型架构参数：Hidden Size ⟨n⟩ Layers ⟨n⟩ Num A
      N93[4·car·结构] Llama-⟨n⟩-⟨n⟩B 架构参数：Hidden Size ⟨n⟩ Layers ⟨n⟩ Num A
      N94[4·car·结构] 在 GPTQ/AWQ INT⟨n⟩ 量化中，除权重外，还需存储 Scale 和 Zero-point 参
      N95[4·car·结构] 对于 ⟨n⟩K 上下文，若使用 Qwen⟨n⟩-⟨n⟩B (⟨n⟩ MB/token KV)，单流 FP
    N23[3·car·结构] 主流⟨n⟩B模型在INT⟨n⟩（GPTQ/AWQ）量化精度下，权重文件大小约为⟨n⟩GB（⟨n⟩e⟨n⟩
      N90[4·car·结构] ↗ Llama-⟨n⟩-⟨n⟩B 架构中，Embedding 层参数量约为 ⟨n⟩ * ⟨n⟩ ≈ ⟨n⟩B
      N91[4·car·结构] ↗ 对于 ⟨n⟩B 模型（假设类似 Llama-⟨n⟩ 架构，Hidden Dim ⟨n⟩ Layers ⟨
      N92[4·car·结构] ↗ Qwen⟨n⟩-⟨n⟩B 模型架构参数：Hidden Size ⟨n⟩ Layers ⟨n⟩ Num A
      N93[4·car·结构] ↗ Llama-⟨n⟩-⟨n⟩B 架构参数：Hidden Size ⟨n⟩ Layers ⟨n⟩ Num A
      N94[4·car·结构] ↗ 在 GPTQ/AWQ INT⟨n⟩ 量化中，除权重外，还需存储 Scale 和 Zero-point 参
      N95[4·car·结构] ↗ 对于 ⟨n⟩K 上下文，若使用 Qwen⟨n⟩-⟨n⟩B (⟨n⟩ MB/token KV)，单流 FP
  N6[2·car·结构] ⟨n⟩K上下文下KV Cache每token占用取决于层数和头维度，通常GQA架构下约为⟨n⟩-⟨n⟩M
    N24[3·car·结构] 以Llama-⟨n⟩-⟨n⟩B-Instruct为参考基准（尽管参数量不同，但架构相似），其GQA配置下
      N90[4·car·结构] ↗ Llama-⟨n⟩-⟨n⟩B 架构中，Embedding 层参数量约为 ⟨n⟩ * ⟨n⟩ ≈ ⟨n⟩B
      N91[4·car·结构] ↗ 对于 ⟨n⟩B 模型（假设类似 Llama-⟨n⟩ 架构，Hidden Dim ⟨n⟩ Layers ⟨
      N92[4·car·结构] ↗ Qwen⟨n⟩-⟨n⟩B 模型架构参数：Hidden Size ⟨n⟩ Layers ⟨n⟩ Num A
      N93[4·car·结构] ↗ Llama-⟨n⟩-⟨n⟩B 架构参数：Hidden Size ⟨n⟩ Layers ⟨n⟩ Num A
      N94[4·car·结构] ↗ 在 GPTQ/AWQ INT⟨n⟩ 量化中，除权重外，还需存储 Scale 和 Zero-point 参
      N95[4·car·结构] ↗ 对于 ⟨n⟩K 上下文，若使用 Qwen⟨n⟩-⟨n⟩B (⟨n⟩ MB/token KV)，单流 FP
    N26[3·car·结构] 对于⟨n⟩B FP⟨n⟩模型（权重⟨n⟩GB），在⟨n⟩GB显卡（如A⟨n⟩/H⟨n⟩）上，剩余显存为⟨
      N97[4·car·约束/剪枝] 在A⟨n⟩ ⟨n⟩GB上运行⟨n⟩B FP⟨n⟩模型，若采用PagedAttention且KV Cach
        N213[5·car·约束/剪枝] ⟨n⟩B 模型在 A⟨n⟩ ⟨n⟩GB 上运行 FP⟨n⟩ 权重时，仅加载模型权重即占用约 ⟨n⟩GB 
        N215[5·car·结构] 对于典型的 ⟨n⟩B 开源模型（如 Llama-⟨n⟩-⟨n⟩B 的缩小版或 Mistral 类架构），
        N216[5·car·约束/剪枝] 即使模型采用 GQA 架构，在 ⟨n⟩GB 显卡上运行 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 后
        N217[5·car·结构] RTX ⟨n⟩ 的 INT⟨n⟩ Tensor Core 吞吐量约为 FP⟨n⟩ 的 ⟨n⟩ 倍，但在 
      N98[4·car·结构] 对于⟨n⟩B INT⟨n⟩模型（权重~⟨n⟩GB），在⟨n⟩GB显卡上，若使用MQA/GQA架构减少KV
        N213[5·car·约束/剪枝] ↗ ⟨n⟩B 模型在 A⟨n⟩ ⟨n⟩GB 上运行 FP⟨n⟩ 权重时，仅加载模型权重即占用约 ⟨n⟩GB 
        N215[5·car·结构] ↗ 对于典型的 ⟨n⟩B 开源模型（如 Llama-⟨n⟩-⟨n⟩B 的缩小版或 Mistral 类架构），
        N216[5·car·约束/剪枝] ↗ 即使模型采用 GQA 架构，在 ⟨n⟩GB 显卡上运行 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 后
        N217[5·car·结构] ↗ RTX ⟨n⟩ 的 INT⟨n⟩ Tensor Core 吞吐量约为 FP⟨n⟩ 的 ⟨n⟩ 倍，但在 
      N99[4·car·结构] RTX ⟨n⟩在INT⟨n⟩量化下，由于CUDA Core数量庞大，其INT⟨n⟩ GEMM内核的效率约
        N213[5·car·约束/剪枝] ↗ ⟨n⟩B 模型在 A⟨n⟩ ⟨n⟩GB 上运行 FP⟨n⟩ 权重时，仅加载模型权重即占用约 ⟨n⟩GB 
        N215[5·car·结构] ↗ 对于典型的 ⟨n⟩B 开源模型（如 Llama-⟨n⟩-⟨n⟩B 的缩小版或 Mistral 类架构），
        N216[5·car·约束/剪枝] ↗ 即使模型采用 GQA 架构，在 ⟨n⟩GB 显卡上运行 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 后
        N217[5·car·结构] ↗ RTX ⟨n⟩ 的 INT⟨n⟩ Tensor Core 吞吐量约为 FP⟨n⟩ 的 ⟨n⟩ 倍，但在 
      N100[4·car·数据查询] 对于⟨n⟩B模型，FP⟨n⟩精度下Prefill阶段（⟨n⟩ tokens）在A⟨n⟩上的耗时约为⟨n⟩
        N218[5·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM在FP⟨n⟩精度下处理⟨n⟩ token Prefill的实测耗时 t ∈ 
        N219[5·car·数据查询] RTX ⟨n⟩在FP⟨n⟩精度下处理⟨n⟩ token Prefill的实测耗时 t ∈ [⟨n⟩ ⟨n
        N220[5·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM在FP⟨n⟩精度、Batch Size=⟨n⟩条件下，⟨n⟩B模型单Toke
        N221[5·car·数据查询] RTX ⟨n⟩在FP⟨n⟩精度、Batch Size=⟨n⟩条件下，⟨n⟩B模型单Token Decod
      N101[4·car·约束/剪枝] 在Batch Size=⟨n⟩时，A⟨n⟩的Tensor Core利用率低于⟨n⟩%，主要受限于显存带宽
        N222[5·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM在Batch Size=⟨n⟩时，Tensor Core利用率低于⟨n⟩%，
        N223[5·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM在Batch Size=⟨n⟩时，Tensor Core利用率提升至⟨n⟩%
        N224[5·car·结构] A⟨n⟩ ⟨n⟩GB SXM从Batch Size=⟨n⟩扩展到⟨n⟩时，单Token Decode延迟
        N225[5·car·数据查询] RTX ⟨n⟩在Batch Size=⟨n⟩时，Tensor Core利用率低于⟨n⟩%，主要瓶颈为显存
        N226[5·car·约束/剪枝] RTX ⟨n⟩在Batch Size=⟨n⟩时，受限于⟨n⟩GB显存容量，⟨n⟩B FP⟨n⟩模型（⟨n
      N102[4·car·结构] INT⟨n⟩量化引入的量化误差会导致⟨n⟩B模型在复杂推理任务上的通过率下降约⟨n⟩-⟨n⟩%，具体取决
        N227[5·car·结构] INT⟨n⟩量化应用于⟨n⟩B模型时，复杂推理任务通过率下降幅度 ≈ ⟨n⟩% - ⟨n⟩%，简单问答任
        N229[5·car·结构] FP⟨n⟩与INT⟨n⟩量化在⟨n⟩B模型上的内存占用比 = ⟨n⟩:⟨n⟩ (即INT⟨n⟩内存占用 
    N27[3·car·约束/剪枝] 对于⟨n⟩B INT⟨n⟩模型（权重~⟨n⟩GB），在⟨n⟩GB显卡（如RTX ⟨n⟩/⟨n⟩）上，剩余
      N97[4·car·约束/剪枝] ↗ 在A⟨n⟩ ⟨n⟩GB上运行⟨n⟩B FP⟨n⟩模型，若采用PagedAttention且KV Cach
        N213[5·car·约束/剪枝] ↗ ⟨n⟩B 模型在 A⟨n⟩ ⟨n⟩GB 上运行 FP⟨n⟩ 权重时，仅加载模型权重即占用约 ⟨n⟩GB 
        N215[5·car·结构] ↗ 对于典型的 ⟨n⟩B 开源模型（如 Llama-⟨n⟩-⟨n⟩B 的缩小版或 Mistral 类架构），
        N216[5·car·约束/剪枝] ↗ 即使模型采用 GQA 架构，在 ⟨n⟩GB 显卡上运行 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 后
        N217[5·car·结构] ↗ RTX ⟨n⟩ 的 INT⟨n⟩ Tensor Core 吞吐量约为 FP⟨n⟩ 的 ⟨n⟩ 倍，但在 
      N98[4·car·结构] ↗ 对于⟨n⟩B INT⟨n⟩模型（权重~⟨n⟩GB），在⟨n⟩GB显卡上，若使用MQA/GQA架构减少KV
        N213[5·car·约束/剪枝] ↗ ⟨n⟩B 模型在 A⟨n⟩ ⟨n⟩GB 上运行 FP⟨n⟩ 权重时，仅加载模型权重即占用约 ⟨n⟩GB 
        N215[5·car·结构] ↗ 对于典型的 ⟨n⟩B 开源模型（如 Llama-⟨n⟩-⟨n⟩B 的缩小版或 Mistral 类架构），
        N216[5·car·约束/剪枝] ↗ 即使模型采用 GQA 架构，在 ⟨n⟩GB 显卡上运行 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 后
        N217[5·car·结构] ↗ RTX ⟨n⟩ 的 INT⟨n⟩ Tensor Core 吞吐量约为 FP⟨n⟩ 的 ⟨n⟩ 倍，但在 
      N99[4·car·结构] ↗ RTX ⟨n⟩在INT⟨n⟩量化下，由于CUDA Core数量庞大，其INT⟨n⟩ GEMM内核的效率约
        N213[5·car·约束/剪枝] ↗ ⟨n⟩B 模型在 A⟨n⟩ ⟨n⟩GB 上运行 FP⟨n⟩ 权重时，仅加载模型权重即占用约 ⟨n⟩GB 
        N215[5·car·结构] ↗ 对于典型的 ⟨n⟩B 开源模型（如 Llama-⟨n⟩-⟨n⟩B 的缩小版或 Mistral 类架构），
        N216[5·car·约束/剪枝] ↗ 即使模型采用 GQA 架构，在 ⟨n⟩GB 显卡上运行 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 后
        N217[5·car·结构] ↗ RTX ⟨n⟩ 的 INT⟨n⟩ Tensor Core 吞吐量约为 FP⟨n⟩ 的 ⟨n⟩ 倍，但在 
      N100[4·car·数据查询] ↗ 对于⟨n⟩B模型，FP⟨n⟩精度下Prefill阶段（⟨n⟩ tokens）在A⟨n⟩上的耗时约为⟨n⟩
        N218[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM在FP⟨n⟩精度下处理⟨n⟩ token Prefill的实测耗时 t ∈ 
        N219[5·car·数据查询] ↗ RTX ⟨n⟩在FP⟨n⟩精度下处理⟨n⟩ token Prefill的实测耗时 t ∈ [⟨n⟩ ⟨n
        N220[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM在FP⟨n⟩精度、Batch Size=⟨n⟩条件下，⟨n⟩B模型单Toke
        N221[5·car·数据查询] ↗ RTX ⟨n⟩在FP⟨n⟩精度、Batch Size=⟨n⟩条件下，⟨n⟩B模型单Token Decod
      N101[4·car·约束/剪枝] ↗ 在Batch Size=⟨n⟩时，A⟨n⟩的Tensor Core利用率低于⟨n⟩%，主要受限于显存带宽
        N222[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM在Batch Size=⟨n⟩时，Tensor Core利用率低于⟨n⟩%，
        N223[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM在Batch Size=⟨n⟩时，Tensor Core利用率提升至⟨n⟩%
        N224[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM从Batch Size=⟨n⟩扩展到⟨n⟩时，单Token Decode延迟
        N225[5·car·数据查询] ↗ RTX ⟨n⟩在Batch Size=⟨n⟩时，Tensor Core利用率低于⟨n⟩%，主要瓶颈为显存
        N226[5·car·约束/剪枝] ↗ RTX ⟨n⟩在Batch Size=⟨n⟩时，受限于⟨n⟩GB显存容量，⟨n⟩B FP⟨n⟩模型（⟨n
      N102[4·car·结构] ↗ INT⟨n⟩量化引入的量化误差会导致⟨n⟩B模型在复杂推理任务上的通过率下降约⟨n⟩-⟨n⟩%，具体取决
        N227[5·car·结构] ↗ INT⟨n⟩量化应用于⟨n⟩B模型时，复杂推理任务通过率下降幅度 ≈ ⟨n⟩% - ⟨n⟩%，简单问答任
        N229[5·car·结构] ↗ FP⟨n⟩与INT⟨n⟩量化在⟨n⟩B模型上的内存占用比 = ⟨n⟩:⟨n⟩ (即INT⟨n⟩内存占用 
  N7[2·quo·约束/剪枝] 单流解码⟨n⟩ token/s的算力门槛约为每token需<⟨n⟩ms，对于内存带宽受限的解码阶段，所需
    N28[3·car·公式] Decode阶段每Token生成的计算复杂度约为 ⟨n⟩ * Params * BatchSize FL
      N97[4·car·约束/剪枝] ↗ 在A⟨n⟩ ⟨n⟩GB上运行⟨n⟩B FP⟨n⟩模型，若采用PagedAttention且KV Cach
        N213[5·car·约束/剪枝] ↗ ⟨n⟩B 模型在 A⟨n⟩ ⟨n⟩GB 上运行 FP⟨n⟩ 权重时，仅加载模型权重即占用约 ⟨n⟩GB 
        N215[5·car·结构] ↗ 对于典型的 ⟨n⟩B 开源模型（如 Llama-⟨n⟩-⟨n⟩B 的缩小版或 Mistral 类架构），
        N216[5·car·约束/剪枝] ↗ 即使模型采用 GQA 架构，在 ⟨n⟩GB 显卡上运行 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 后
        N217[5·car·结构] ↗ RTX ⟨n⟩ 的 INT⟨n⟩ Tensor Core 吞吐量约为 FP⟨n⟩ 的 ⟨n⟩ 倍，但在 
      N98[4·car·结构] ↗ 对于⟨n⟩B INT⟨n⟩模型（权重~⟨n⟩GB），在⟨n⟩GB显卡上，若使用MQA/GQA架构减少KV
        N213[5·car·约束/剪枝] ↗ ⟨n⟩B 模型在 A⟨n⟩ ⟨n⟩GB 上运行 FP⟨n⟩ 权重时，仅加载模型权重即占用约 ⟨n⟩GB 
        N215[5·car·结构] ↗ 对于典型的 ⟨n⟩B 开源模型（如 Llama-⟨n⟩-⟨n⟩B 的缩小版或 Mistral 类架构），
        N216[5·car·约束/剪枝] ↗ 即使模型采用 GQA 架构，在 ⟨n⟩GB 显卡上运行 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 后
        N217[5·car·结构] ↗ RTX ⟨n⟩ 的 INT⟨n⟩ Tensor Core 吞吐量约为 FP⟨n⟩ 的 ⟨n⟩ 倍，但在 
      N99[4·car·结构] ↗ RTX ⟨n⟩在INT⟨n⟩量化下，由于CUDA Core数量庞大，其INT⟨n⟩ GEMM内核的效率约
        N213[5·car·约束/剪枝] ↗ ⟨n⟩B 模型在 A⟨n⟩ ⟨n⟩GB 上运行 FP⟨n⟩ 权重时，仅加载模型权重即占用约 ⟨n⟩GB 
        N215[5·car·结构] ↗ 对于典型的 ⟨n⟩B 开源模型（如 Llama-⟨n⟩-⟨n⟩B 的缩小版或 Mistral 类架构），
        N216[5·car·约束/剪枝] ↗ 即使模型采用 GQA 架构，在 ⟨n⟩GB 显卡上运行 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 后
        N217[5·car·结构] ↗ RTX ⟨n⟩ 的 INT⟨n⟩ Tensor Core 吞吐量约为 FP⟨n⟩ 的 ⟨n⟩ 倍，但在 
      N100[4·car·数据查询] ↗ 对于⟨n⟩B模型，FP⟨n⟩精度下Prefill阶段（⟨n⟩ tokens）在A⟨n⟩上的耗时约为⟨n⟩
        N218[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM在FP⟨n⟩精度下处理⟨n⟩ token Prefill的实测耗时 t ∈ 
        N219[5·car·数据查询] ↗ RTX ⟨n⟩在FP⟨n⟩精度下处理⟨n⟩ token Prefill的实测耗时 t ∈ [⟨n⟩ ⟨n
        N220[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM在FP⟨n⟩精度、Batch Size=⟨n⟩条件下，⟨n⟩B模型单Toke
        N221[5·car·数据查询] ↗ RTX ⟨n⟩在FP⟨n⟩精度、Batch Size=⟨n⟩条件下，⟨n⟩B模型单Token Decod
      N101[4·car·约束/剪枝] ↗ 在Batch Size=⟨n⟩时，A⟨n⟩的Tensor Core利用率低于⟨n⟩%，主要受限于显存带宽
        N222[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM在Batch Size=⟨n⟩时，Tensor Core利用率低于⟨n⟩%，
        N223[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM在Batch Size=⟨n⟩时，Tensor Core利用率提升至⟨n⟩%
        N224[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM从Batch Size=⟨n⟩扩展到⟨n⟩时，单Token Decode延迟
        N225[5·car·数据查询] ↗ RTX ⟨n⟩在Batch Size=⟨n⟩时，Tensor Core利用率低于⟨n⟩%，主要瓶颈为显存
        N226[5·car·约束/剪枝] ↗ RTX ⟨n⟩在Batch Size=⟨n⟩时，受限于⟨n⟩GB显存容量，⟨n⟩B FP⟨n⟩模型（⟨n
      N102[4·car·结构] ↗ INT⟨n⟩量化引入的量化误差会导致⟨n⟩B模型在复杂推理任务上的通过率下降约⟨n⟩-⟨n⟩%，具体取决
        N227[5·car·结构] ↗ INT⟨n⟩量化应用于⟨n⟩B模型时，复杂推理任务通过率下降幅度 ≈ ⟨n⟩% - ⟨n⟩%，简单问答任
        N229[5·car·结构] ↗ FP⟨n⟩与INT⟨n⟩量化在⟨n⟩B模型上的内存占用比 = ⟨n⟩:⟨n⟩ (即INT⟨n⟩内存占用 
    N29[3·quo·数据查询] Decode阶段是Memory-Bound操作。每Token需要从显存读取所有权重。对于⟨n⟩B FP⟨
      N105[4·car·结构] 对于单流并发 (Batch=⟨n⟩)，硬件的有效利用率主要受软件栈（如 CUDA Kernel 优化、量
        N230[5·car·数据查询] 在RTX ⟨n⟩ (GDDR⟨n⟩X, ⟨n⟩ GB/s)上，使用llama.cpp (AVX⟨n⟩/F
        N232[5·car·数据查询] 在L⟨n⟩ (GDDR⟨n⟩ ⟨n⟩ GB/s)上，使用llama.cpp或vLLM运行⟨n⟩B INT
        N233[5·car·约束/剪枝] 在A⟨n⟩ ⟨n⟩GB (HBM⟨n⟩e, ⟨n⟩ GB/s)上，使用vLLM/TensorRT-LLM
        N234[5·car·数据查询] 在H⟨n⟩/H⟨n⟩ (HBM⟨n⟩/HBM⟨n⟩e, ⟨n⟩-⟨n⟩ GB/s)上，使用vLLM运行⟨
    N30[3·car·候选枚举] 对比候选硬件带宽：RTX ⟨n⟩ (⟨n⟩ GB/s) < ⟨n⟩ GB/s，理论上单流FP⟨n⟩ ⟨n
      N105[4·car·结构] ↗ 对于单流并发 (Batch=⟨n⟩)，硬件的有效利用率主要受软件栈（如 CUDA Kernel 优化、量
        N230[5·car·数据查询] ↗ 在RTX ⟨n⟩ (GDDR⟨n⟩X, ⟨n⟩ GB/s)上，使用llama.cpp (AVX⟨n⟩/F
        N232[5·car·数据查询] ↗ 在L⟨n⟩ (GDDR⟨n⟩ ⟨n⟩ GB/s)上，使用llama.cpp或vLLM运行⟨n⟩B INT
        N233[5·car·约束/剪枝] ↗ 在A⟨n⟩ ⟨n⟩GB (HBM⟨n⟩e, ⟨n⟩ GB/s)上，使用vLLM/TensorRT-LLM
        N234[5·car·数据查询] ↗ 在H⟨n⟩/H⟨n⟩ (HBM⟨n⟩/HBM⟨n⟩e, ⟨n⟩-⟨n⟩ GB/s)上，使用vLLM运行⟨
      N193[4·car·数据查询] RTX ⟨n⟩ 带宽 = ⟨n⟩ GB/s < ⟨n⟩ GB/s
        N376[5·car·约束/剪枝] RTX ⟨n⟩ 在 ⟨n⟩B INT⟨n⟩ Decode 阶段的有效显存带宽利用率约为 ⟨n⟩%-⟨n⟩
        N377[5·car·结构] RTX ⟨n⟩ 在 ⟨n⟩K 上下文下的 Decode 延迟抖动标准差 ≈ ⟨n⟩-⟨n⟩ ms，主要由
      N194[4·car·数据查询] RTX ⟨n⟩ 带宽 = ⟨n⟩ GB/s 且 ⟨n⟩ GB/s < ⟨n⟩ GB/s
        N378[5·car·结构] Kernel Launch Overhead ≈ ⟨n⟩-⟨n⟩ μs/op；累积影响占比 ≈ ⟨n⟩%
        N379[5·car·结构] 在 ⟨n⟩B INT⟨n⟩ 模型下，RTX ⟨n⟩ 的 Tensor Core 利用率在 Prefill
      N195[4·car·数据查询] RTX ⟨n⟩ 带宽 = ⟨n⟩ GB/s < ⟨n⟩ GB/s
      N196[4·car·数据查询] RTX ⟨n⟩ 带宽 = ⟨n⟩ GB/s 且 RTX ⟨n⟩ 带宽 < ⟨n⟩ GB/s
    N31[3·quo·约束/剪枝] 对于⟨n⟩B INT⟨n⟩模型（权重~⟨n⟩GB），满足⟨n⟩ tok/s所需最小带宽 = ⟨n⟩e⟨n
      N105[4·car·结构] ↗ 对于单流并发 (Batch=⟨n⟩)，硬件的有效利用率主要受软件栈（如 CUDA Kernel 优化、量
        N230[5·car·数据查询] ↗ 在RTX ⟨n⟩ (GDDR⟨n⟩X, ⟨n⟩ GB/s)上，使用llama.cpp (AVX⟨n⟩/F
        N232[5·car·数据查询] ↗ 在L⟨n⟩ (GDDR⟨n⟩ ⟨n⟩ GB/s)上，使用llama.cpp或vLLM运行⟨n⟩B INT
        N233[5·car·约束/剪枝] ↗ 在A⟨n⟩ ⟨n⟩GB (HBM⟨n⟩e, ⟨n⟩ GB/s)上，使用vLLM/TensorRT-LLM
        N234[5·car·数据查询] ↗ 在H⟨n⟩/H⟨n⟩ (HBM⟨n⟩/HBM⟨n⟩e, ⟨n⟩-⟨n⟩ GB/s)上，使用vLLM运行⟨
  N8[2·car·约束/剪枝] 基于显存容量和带宽门槛，T⟨n⟩、L⟨n⟩、RTX ⟨n⟩ ⟨n⟩GB等小显存卡无法运行FP⟨n⟩ ⟨n
    N32[3·car·结构] 在INT⟨n⟩量化（⟨n⟩-bit weight, ⟨n⟩-bit KV Cache）且单流并发（Bat
      N109[4·car·结构] 在⟨n⟩GB显存显卡（如RTX ⟨n⟩ Ti ⟨n⟩GB, RX ⟨n⟩ XT ⟨n⟩GB）上运行INT
        N235[5·car·结构] 在⟨n⟩GB显存显卡（如RTX ⟨n⟩ Ti ⟨n⟩GB）上，加载⟨n⟩B INT⟨n⟩权重（约⟨n⟩G
        N236[5·car·结构] KV Cache需求 = ⟨n⟩ bytes/token/head × num_heads × ⟨n⟩K
        N237[5·car·结构] 在⟨n⟩GB显卡上，若强制使用INT⟨n⟩ KV Cache以适配⟨n⟩K上下文，由于量化误差累积，在长
      N110[4·car·约束/剪枝] 若⟨n⟩GB显卡因显存不足无法运行标准⟨n⟩K上下文，采用PagedAttention或KV Cache
        N238[5·car·约束/剪枝] 在⟨n⟩GB显卡上，若采用PagedAttention并将KV Cache完全驻留在GPU显存（通过极度
        N239[5·car·约束/剪枝] 在⟨n⟩GB显卡上，若采用KV Cache Offload至CPU RAM策略，Decode阶段的每个T
        N240[5·car·约束/剪枝] 在⟨n⟩GB显卡上，若采用混合策略（Hot KV in GPU, Cold KV in CPU），由于⟨
      N111[4·car·结构] 在⟨n⟩GB显存显卡上，若强行将KV Cache量化至INT⟨n⟩或INT⟨n⟩以适配⟨n⟩K上下文，注
        N241[5·car·结构] 在主流开源推理框架（vLLM, llama.cpp, TensorRT-LLM）中，支持KV Cache
        N242[5·car·结构] 当KV Cache精度从FP⟨n⟩降至INT⟨n⟩时，长上下文（>⟨n⟩K tokens）下的注意力分数
      N113[4·car·约束/剪枝] RTX ⟨n⟩ (⟨n⟩GB, ⟨n⟩ GB/s) 在⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 配置下，剩
        N243[5·car·约束/剪枝] 对于RTX ⟨n⟩ (⟨n⟩GB)，若尝试通过Offload将部分KV Cache移至系统内存以解决显存
      N114[4·car·约束/剪枝] Radeon RX ⟨n⟩ XT (⟨n⟩GB, ⟨n⟩ GB/s) 在⟨n⟩B INT⟨n⟩ (⟨n⟩
        N244[5·car·结构] Radeon RX ⟨n⟩ XT (⟨n⟩GB) 在运行⟨n⟩B INT⟨n⟩模型时的实际显存占用 ≈ 
      N115[4·car·候选枚举] 在INT⟨n⟩量化下，⟨n⟩B模型权重为⟨n⟩GB。若KV Cache采用FP⟨n⟩ (⟨n⟩GB)，总
        N246[5·car·约束/剪枝] 基于⟨n⟩GB的显存下限，候选族中显存≥⟨n⟩GB的可行硬件包括：L⟨n⟩S (⟨n⟩GB), A⟨n⟩
      N116[4·quo·公式] 在INT⟨n⟩量化下，L⟨n⟩S (⟨n⟩GB) 可支持的最大并发流数：剩余显存 = ⟨n⟩ - ⟨n⟩
    N33[3·car·约束/剪枝] 对于显存容量在⟨n⟩GB-⟨n⟩GB之间的消费级/专业级显卡（如RTX ⟨n⟩ ⟨n⟩GB, RTX ⟨
      N109[4·car·结构] ↗ 在⟨n⟩GB显存显卡（如RTX ⟨n⟩ Ti ⟨n⟩GB, RX ⟨n⟩ XT ⟨n⟩GB）上运行INT
        N235[5·car·结构] ↗ 在⟨n⟩GB显存显卡（如RTX ⟨n⟩ Ti ⟨n⟩GB）上，加载⟨n⟩B INT⟨n⟩权重（约⟨n⟩G
        N236[5·car·结构] ↗ KV Cache需求 = ⟨n⟩ bytes/token/head × num_heads × ⟨n⟩K
        N237[5·car·结构] ↗ 在⟨n⟩GB显卡上，若强制使用INT⟨n⟩ KV Cache以适配⟨n⟩K上下文，由于量化误差累积，在长
      N110[4·car·约束/剪枝] ↗ 若⟨n⟩GB显卡因显存不足无法运行标准⟨n⟩K上下文，采用PagedAttention或KV Cache
        N238[5·car·约束/剪枝] ↗ 在⟨n⟩GB显卡上，若采用PagedAttention并将KV Cache完全驻留在GPU显存（通过极度
        N239[5·car·约束/剪枝] ↗ 在⟨n⟩GB显卡上，若采用KV Cache Offload至CPU RAM策略，Decode阶段的每个T
        N240[5·car·约束/剪枝] ↗ 在⟨n⟩GB显卡上，若采用混合策略（Hot KV in GPU, Cold KV in CPU），由于⟨
      N111[4·car·结构] ↗ 在⟨n⟩GB显存显卡上，若强行将KV Cache量化至INT⟨n⟩或INT⟨n⟩以适配⟨n⟩K上下文，注
        N241[5·car·结构] ↗ 在主流开源推理框架（vLLM, llama.cpp, TensorRT-LLM）中，支持KV Cache
        N242[5·car·结构] ↗ 当KV Cache精度从FP⟨n⟩降至INT⟨n⟩时，长上下文（>⟨n⟩K tokens）下的注意力分数
      N113[4·car·约束/剪枝] ↗ RTX ⟨n⟩ (⟨n⟩GB, ⟨n⟩ GB/s) 在⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 配置下，剩
        N243[5·car·约束/剪枝] ↗ 对于RTX ⟨n⟩ (⟨n⟩GB)，若尝试通过Offload将部分KV Cache移至系统内存以解决显存
      N114[4·car·约束/剪枝] ↗ Radeon RX ⟨n⟩ XT (⟨n⟩GB, ⟨n⟩ GB/s) 在⟨n⟩B INT⟨n⟩ (⟨n⟩
        N244[5·car·结构] ↗ Radeon RX ⟨n⟩ XT (⟨n⟩GB) 在运行⟨n⟩B INT⟨n⟩模型时的实际显存占用 ≈ 
      N115[4·car·候选枚举] ↗ 在INT⟨n⟩量化下，⟨n⟩B模型权重为⟨n⟩GB。若KV Cache采用FP⟨n⟩ (⟨n⟩GB)，总
        N246[5·car·约束/剪枝] ↗ 基于⟨n⟩GB的显存下限，候选族中显存≥⟨n⟩GB的可行硬件包括：L⟨n⟩S (⟨n⟩GB), A⟨n⟩
      N116[4·quo·公式] ↗ 在INT⟨n⟩量化下，L⟨n⟩S (⟨n⟩GB) 可支持的最大并发流数：剩余显存 = ⟨n⟩ - ⟨n⟩
    N34[3·car·结构] 在INT⟨n⟩量化下，⟨n⟩B模型总显存需求 = ⟨n⟩GB + (⟨n⟩~⟨n⟩)GB > ⟨n⟩GB
      N109[4·car·结构] ↗ 在⟨n⟩GB显存显卡（如RTX ⟨n⟩ Ti ⟨n⟩GB, RX ⟨n⟩ XT ⟨n⟩GB）上运行INT
        N235[5·car·结构] ↗ 在⟨n⟩GB显存显卡（如RTX ⟨n⟩ Ti ⟨n⟩GB）上，加载⟨n⟩B INT⟨n⟩权重（约⟨n⟩G
        N236[5·car·结构] ↗ KV Cache需求 = ⟨n⟩ bytes/token/head × num_heads × ⟨n⟩K
        N237[5·car·结构] ↗ 在⟨n⟩GB显卡上，若强制使用INT⟨n⟩ KV Cache以适配⟨n⟩K上下文，由于量化误差累积，在长
      N110[4·car·约束/剪枝] ↗ 若⟨n⟩GB显卡因显存不足无法运行标准⟨n⟩K上下文，采用PagedAttention或KV Cache
        N238[5·car·约束/剪枝] ↗ 在⟨n⟩GB显卡上，若采用PagedAttention并将KV Cache完全驻留在GPU显存（通过极度
        N239[5·car·约束/剪枝] ↗ 在⟨n⟩GB显卡上，若采用KV Cache Offload至CPU RAM策略，Decode阶段的每个T
        N240[5·car·约束/剪枝] ↗ 在⟨n⟩GB显卡上，若采用混合策略（Hot KV in GPU, Cold KV in CPU），由于⟨
      N111[4·car·结构] ↗ 在⟨n⟩GB显存显卡上，若强行将KV Cache量化至INT⟨n⟩或INT⟨n⟩以适配⟨n⟩K上下文，注
        N241[5·car·结构] ↗ 在主流开源推理框架（vLLM, llama.cpp, TensorRT-LLM）中，支持KV Cache
        N242[5·car·结构] ↗ 当KV Cache精度从FP⟨n⟩降至INT⟨n⟩时，长上下文（>⟨n⟩K tokens）下的注意力分数
      N113[4·car·约束/剪枝] ↗ RTX ⟨n⟩ (⟨n⟩GB, ⟨n⟩ GB/s) 在⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 配置下，剩
        N243[5·car·约束/剪枝] ↗ 对于RTX ⟨n⟩ (⟨n⟩GB)，若尝试通过Offload将部分KV Cache移至系统内存以解决显存
      N114[4·car·约束/剪枝] ↗ Radeon RX ⟨n⟩ XT (⟨n⟩GB, ⟨n⟩ GB/s) 在⟨n⟩B INT⟨n⟩ (⟨n⟩
        N244[5·car·结构] ↗ Radeon RX ⟨n⟩ XT (⟨n⟩GB) 在运行⟨n⟩B INT⟨n⟩模型时的实际显存占用 ≈ 
      N115[4·car·候选枚举] ↗ 在INT⟨n⟩量化下，⟨n⟩B模型权重为⟨n⟩GB。若KV Cache采用FP⟨n⟩ (⟨n⟩GB)，总
        N246[5·car·约束/剪枝] ↗ 基于⟨n⟩GB的显存下限，候选族中显存≥⟨n⟩GB的可行硬件包括：L⟨n⟩S (⟨n⟩GB), A⟨n⟩
      N116[4·quo·公式] ↗ 在INT⟨n⟩量化下，L⟨n⟩S (⟨n⟩GB) 可支持的最大并发流数：剩余显存 = ⟨n⟩ - ⟨n⟩
N2[1·car·结构] 单位有效吞吐成本结构：分析不同硬件（CPU/GPU/NPU）在折旧、电力及采购成本下的单位时间或单位To
  N9[2·car·候选枚举] 在“高能效比/低功耗”工作点（如L⟨n⟩/T⟨n⟩级别），虽然单价低，但若无法承载⟨n⟩B模型则成本为无
    N36[3·car·结构] 假设存在某种特殊量化（如⟨n⟩-bit）或稀疏化技术使得T⟨n⟩/L⟨n⟩能勉强运行⟨n⟩B模型，由于其
      N118[4·car·约束/剪枝] 在 T⟨n⟩ (⟨n⟩GB, ⟨n⟩ GB/s) 上，即使采用 ⟨n⟩-bit 量化 (权重~⟨n⟩GB
        N249[5·car·约束/剪枝] T⟨n⟩ (⟨n⟩GB, ⟨n⟩ GB/s) 在⟨n⟩B ⟨n⟩-bit量化(权重~⟨n⟩GB) + I
        N251[5·car·约束/剪枝] 由于T⟨n⟩无法在单卡内实现满足⟨n⟩ tok/s约束的并发推理，若强行通过CPU Offload或降低
      N120[4·quo·结构] RTX ⟨n⟩ 带宽 (⟨n⟩ GB/s) = L⟨n⟩ 带宽 (⟨n⟩ GB/s) × ⟨n⟩
        N252[5·quo·数据查询] RTX ⟨n⟩ 在 ⟨n⟩B INT⟨n⟩ 模型下的理论单流 Decode 极限速度约为 ⟨n⟩ tok
  N10[2·quo·候选枚举] 在“中端性价比”工作点（如RTX ⟨n⟩/⟨n⟩/A⟨n⟩级别），折旧成本与电力成本比例约为⟨n⟩:⟨n
    N37[3·quo·数据查询] 以RTX ⟨n⟩ (⟨n⟩GB) 为例，在INT⟨n⟩精度下，其折旧成本（按⟨n⟩年直线折旧，假设市场价
      N121[4·car·结构] 在 RTX ⟨n⟩ (⟨n⟩GB) 上运行 ⟨n⟩B INT⟨n⟩ 模型，若采用激进并发策略 (例如 ⟨
        N255[5·car·约束/剪枝] 在 RTX ⟨n⟩ (⟨n⟩GB) 上运行 ⟨n⟩B INT⟨n⟩ 模型，受限于显存容量（⟨n⟩GB -
        N256[5·car·结构] Decode 速度 < ⟨n⟩ tok/s 且 ⟨n⟩ tok/s > Decode 速度；上下文长度 
      N122[4·car·候选枚举] 若 RTX ⟨n⟩ 仅运行 ⟨n⟩ 流 (低利用率)，其每小时电力成本固定为 ⟨$⟩，折旧成本固定为 ⟨
        N257[5·car·结构] RTX ⟨n⟩ 单流模式下的实际任务吞吐量约为 ⟨n⟩-⟨n⟩ tasks/hour（基于 ⟨n⟩ to
        N258[5·car·候选枚举] 在 RTX ⟨n⟩ 单流模式下，由于无法通过增加并发来分摊固定的折旧成本（~⟨$⟩/h），且电力成本随任
    N38[3·car·约束/剪枝] 中端显卡（如RTX ⟨n⟩/⟨n⟩）在⟨n⟩B INT⟨n⟩模型上的最大并发流数受限于显存（~⟨n⟩GB
      N123[4·car·公式] RTX ⟨n⟩ 与 RTX ⟨n⟩ 的最大并发流数 N_max ∈ [⟨n⟩ ⟨n⟩]；RTX ⟨n⟩ 
        N259[5·car·公式] RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ 模型时，单流 KV Cache (⟨n⟩K
        N260[5·car·公式] RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ 模型时，单流 KV Cache (⟨n⟩K
        N262[5·car·候选枚举] 在单流并发工作点下，RTX ⟨n⟩ 的单任务电力成本 C_⟨n⟩ 与 RTX ⟨n⟩ 的 C_⟨n⟩ 之
        N263[5·car·公式] RTX ⟨n⟩ 和 RTX ⟨n⟩ 均无法支持 ⟨n⟩-⟨n⟩ 流并发运行 ⟨n⟩B 模型（N_max=
      N124[4·car·候选枚举] 在‘高成本低性’工作点，若强行在 RTX ⟨n⟩/⟨n⟩ 上运行 ⟨n⟩K 上下文的多流 (如 ⟨n⟩-
        N264[5·car·约束/剪枝] 若在 RTX ⟨n⟩/⟨n⟩ 上强行通过 CPU Offload 或多卡互联模拟 '多流'，由于 PCI
        N265[5·car·候选枚举] RTX ⟨n⟩ 和 RTX ⟨n⟩ 均为单卡 ⟨n⟩GB 显存，不支持真正的 ⟨n⟩-⟨n⟩ 流并发 ⟨
  N11[2·car·候选枚举] 在“高性能数据中心”工作点（如A⟨n⟩/H⟨n⟩），虽然单机架成本高，但凭借高并行度和高带宽，单位Tok
    N39[3·car·约束/剪枝] 在⟨n⟩B模型INT⟨n⟩量化(⟨n⟩GB权重)及⟨n⟩K上下文(约⟨n⟩GB KV Cache)场景下
    N40[3·car·数据查询] A⟨n⟩ ⟨n⟩GB在满载运行时的典型功耗约为⟨n⟩W(SXM)，而H⟨n⟩ SXM约为⟨n⟩W，这构成
    N41[3·car·结构] 在本地部署场景下，A⟨n⟩ ⟨n⟩GB PCIe版本的初始采购成本 ≈ H⟨n⟩ SXM版本的初始采购成
  N12[2·car·结构] ⟨n⟩:⟨n⟩:⟨n⟩的缓存命中比意味着Prefill阶段仅处理⟨n⟩%的新Token，Decode阶段
    N43[3·car·结构] 在⟨n⟩:⟨n⟩:⟨n⟩的token分布下，Prefill阶段处理的⟨n⟩个新token(⟨n⟩% of
      N126[4·car·数据查询] 对于⟨n⟩B模型，单次Prefill ⟨n⟩ token在A⟨n⟩/H⟨n⟩上的耗时约为⟨n⟩-⟨n⟩m
        N266[5·car·数据查询] 在 A⟨n⟩ ⟨n⟩GB SXM (⟨n⟩ TFLOPS FP⟨n⟩) 上，⟨n⟩B 模型 ⟨n⟩ to
        N267[5·car·数据查询] 在 A⟨n⟩ 上，⟨n⟩B 模型单步 Decode 的理论耗时约为 Weight_Size / Band
        N268[5·car·数据查询] 对于 ⟨n⟩ token 输出的任务，A⟨n⟩ 的 Decode 总耗时约为 ⟨n⟩ * ⟨n⟩ ms 
N3[1·quo·结构] 精度-可靠性权衡：评估不同量化精度（INT⟨n⟩/INT⟨n⟩/FP⟨n⟩）对任务通过率（Accurac
  N13[2·car·结构] FP⟨n⟩精度下任务通过率为基线P_base，INT⟨n⟩精度下通过率通常下降⟨n⟩-⟨n⟩%，INT⟨
  N14[2·quo·公式] 在“高精度/低重试”工作点（FP⟨n⟩/INT⟨n⟩），单次推理成本高，但重试次数接近⟨n⟩，总期望成本
    N50[3·car·公式] ⟨n⟩B模型在INT⟨n⟩精度下的单次任务基准推理成本（Cost_infer_INT⟨n⟩）相比FP⟨n
      N129[4·car·结构] INT⟨n⟩量化导致任务通过率P_pass下降，假设P_pass从⟨n⟩%降至⟨n⟩%，则期望重做次数增
        N269[5·car·结构] 针对代码生成类任务，INT⟨n⟩量化（相比FP⟨n⟩）导致的单元测试通过率（P_pass）下降幅度通常在
        N270[5·car·结构] 针对数学推理类任务，INT⟨n⟩量化导致的准确率下降幅度通常在 ⟨n⟩%-⟨n⟩% 之间（例如从 ⟨n⟩
        N271[5·car·结构] 针对通用问答/摘要类任务，INT⟨n⟩量化导致的回答质量评分（如Rouge-L或人工打分归一化）下降幅度
        N272[5·car·约束/剪枝] 在H⟨n⟩ ⟨n⟩GB SXM上运行⟨n⟩B FP⟨n⟩模型，受限于显存容量（权重~⟨n⟩GB + KV
        N273[5·car·结构] H⟨n⟩在FP⟨n⟩精度、⟨n⟩-⟨n⟩流并发下的单任务电力成本估算约为 ⟨$⟩-⟨$⟩，高于同等条件下
        N274[5·car·结构] 在代码生成任务中，若FP⟨n⟩的P_pass为⟨n⟩%，INT⟨n⟩的P_pass为⟨n⟩%，则考虑重试
        N275[5·car·结构] 对于数学推理任务，FP⟨n⟩与INT⟨n⟩的P_pass差异约为⟨n⟩%，这一差异对总成本的敏感度低于代
      N130[4·car·结构] 在FP⟨n⟩精度下，虽然Decode速度慢（带宽需求高），但若硬件支持高并发（如H⟨n⟩多流），单位任务
        N269[5·car·结构] ↗ 针对代码生成类任务，INT⟨n⟩量化（相比FP⟨n⟩）导致的单元测试通过率（P_pass）下降幅度通常在
        N270[5·car·结构] ↗ 针对数学推理类任务，INT⟨n⟩量化导致的准确率下降幅度通常在 ⟨n⟩%-⟨n⟩% 之间（例如从 ⟨n⟩
        N271[5·car·结构] ↗ 针对通用问答/摘要类任务，INT⟨n⟩量化导致的回答质量评分（如Rouge-L或人工打分归一化）下降幅度
        N272[5·car·约束/剪枝] ↗ 在H⟨n⟩ ⟨n⟩GB SXM上运行⟨n⟩B FP⟨n⟩模型，受限于显存容量（权重~⟨n⟩GB + KV
        N273[5·car·结构] ↗ H⟨n⟩在FP⟨n⟩精度、⟨n⟩-⟨n⟩流并发下的单任务电力成本估算约为 ⟨$⟩-⟨$⟩，高于同等条件下
        N274[5·car·结构] ↗ 在代码生成任务中，若FP⟨n⟩的P_pass为⟨n⟩%，INT⟨n⟩的P_pass为⟨n⟩%，则考虑重试
        N275[5·car·结构] ↗ 对于数学推理任务，FP⟨n⟩与INT⟨n⟩的P_pass差异约为⟨n⟩%，这一差异对总成本的敏感度低于代
    N51[3·car·结构] FP⟨n⟩精度下的任务通过率P_pass_FP⟨n⟩通常接近⟨n⟩（>⟨n⟩%），因为全精度推理几乎无量
      N132[4·car·结构] 若任务对精度极度敏感（如代码生成、数学推理），FP⟨n⟩的P_pass可能仍非⟨n⟩%，需根据具体任务类
        N269[5·car·结构] ↗ 针对代码生成类任务，INT⟨n⟩量化（相比FP⟨n⟩）导致的单元测试通过率（P_pass）下降幅度通常在
        N270[5·car·结构] ↗ 针对数学推理类任务，INT⟨n⟩量化导致的准确率下降幅度通常在 ⟨n⟩%-⟨n⟩% 之间（例如从 ⟨n⟩
        N271[5·car·结构] ↗ 针对通用问答/摘要类任务，INT⟨n⟩量化导致的回答质量评分（如Rouge-L或人工打分归一化）下降幅度
        N272[5·car·约束/剪枝] ↗ 在H⟨n⟩ ⟨n⟩GB SXM上运行⟨n⟩B FP⟨n⟩模型，受限于显存容量（权重~⟨n⟩GB + KV
        N273[5·car·结构] ↗ H⟨n⟩在FP⟨n⟩精度、⟨n⟩-⟨n⟩流并发下的单任务电力成本估算约为 ⟨$⟩-⟨$⟩，高于同等条件下
        N274[5·car·结构] ↗ 在代码生成任务中，若FP⟨n⟩的P_pass为⟨n⟩%，INT⟨n⟩的P_pass为⟨n⟩%，则考虑重试
        N275[5·car·结构] ↗ 对于数学推理任务，FP⟨n⟩与INT⟨n⟩的P_pass差异约为⟨n⟩%，这一差异对总成本的敏感度低于代
  N15[2·quo·候选枚举] 在“低精度/高重试”工作点（INT⟨n⟩），单次推理成本降低约⟨n⟩-⟨n⟩%，但若通过率降至⟨n⟩%，
    N58[3·quo·公式] 最优量化精度拐点P_threshold满足E_Cost_INT⟨n⟩(P_pass) = E_Cost_
      N133[4·quo·公式] 在INT⟨n⟩量化下，⟨n⟩B模型针对此类固定任务的通过率P_pass_INT⟨n⟩约为⟨n⟩-⟨n⟩，
        N276[5·quo·结构] 在采用 Prefix Caching 且仅重算后缀的激进重试策略下，INT⟨n⟩ 量化导致的精度损失主要
        N277[5·quo·公式] 在采用全量重算的保守重试策略下，由于 Prefill 阶段对权重的累积误差更敏感，INT⟨n⟩ 的 P_
      N134[4·car·公式] 在INT⟨n⟩量化下，⟨n⟩B模型的任务通过率P_pass_INT⟨n⟩通常高于⟨n⟩，接近FP⟨n⟩水
        N278[5·car·公式] 在激进重试策略下，INT⟨n⟩ 量化的高保真度使得 P_pass_INT⟨n⟩ ≈ ⟨n⟩ - ⟨n⟩（
        N279[5·car·结构] 在保守重试策略下，尽管 INT⟨n⟩ 精度高，但由于全量重算放大了硬件浮点运算的非确定性（Non-det
      N135[4·car·公式] 纯推理成本比r = Cost_infer_INT⟨n⟩ / Cost_infer_INT⟨n⟩主要取决于
        N280[5·car·结构] 在 Memory-Bound 的高带宽硬件（如 H⟨n⟩/H⟨n⟩）上，INT⟨n⟩ 相比 INT⟨n⟩
        N281[5·car·结构] 在 Compute-Bound 的低带宽或消费级硬件（如 RTX ⟨n⟩/⟨n⟩）上，INT⟨n⟩ 相比
      N136[4·quo·结构] 综合N⟨n⟩-N⟨n⟩，当P_pass_INT⟨n⟩ > r (约⟨n⟩) 时，INT⟨n⟩的期望成本低
N4[1·car·约束/剪枝] 并发扩展性与系统开销：考察在维持单流⟨n⟩ token/s约束下，硬件支持的最大并发流数及其边际成本变化
  N16[2·quo·约束/剪枝] 在单卡显存容量受限（<⟨n⟩GB）的硬件上，由于KV Cache与模型权重的显存竞争，最大并发流数受限于
    N61[3·car·公式] S_KV ∈ [⟨n⟩ ⟨n⟩] GB (当 context_length = ⟨n⟩K 且 preci
      N139[4·car·公式] 若采用INT⟨n⟩量化KV Cache，S_KV_Q⟨n⟩ = S_KV_F⟨n⟩ / ⟨n⟩ ≈ ⟨n
    N62[3·quo·公式] 最大并发流数N_max由公式 N_max = floor((VRAM_Total - VRAM_Weig
      N140[4·quo·公式] 在A⟨n⟩ ⟨n⟩GB (VRAM_Total=⟨n⟩GB) 运行⟨n⟩B INT⟨n⟩ (VRAM_W
      N141[4·quo·公式] 在RTX ⟨n⟩ ⟨n⟩GB (VRAM_Total=⟨n⟩GB) 运行⟨n⟩B INT⟨n⟩ (VRA
    N63[3·car·公式] 对于RTX ⟨n⟩ (⟨n⟩GB) 运行INT⟨n⟩ ⟨n⟩B模型，假设VRAM_Weights≈⟨n⟩
      N143[4·car·结构] RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ 模型时，若采用 PagedAttentio
      N144[4·car·结构] RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ 模型时，若将上下文窗口从 ⟨n⟩K 截断或
      N145[4·car·结构] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，若将 KV Cach
        N282[5·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，KV Cache 量化为 INT⟨n⟩
        N283[5·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，为满足 ⟨n⟩ tok/s/流的硬约束
        N284[5·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发（满足 ⟨n⟩ tok/s
      N146[4·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重 (⟨n⟩GB) 下，即使采用最激进的 KV
        N285[5·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重下，显存容量仅支持 ⟨n⟩ 流并发（⟨n⟩G
        N286[5·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重下，若采用 INT⟨n⟩ 量化 KV Cac
      N147[4·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，若 KV Cache
        N288[5·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发（满足 ⟨n⟩ tok/s
      N148[4·car·数据查询] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显存
        N289[5·car·结构] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N290[5·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N291[5·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
        N292[5·car·结构] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下，每小时完成任务数约为 
        N293[5·car·数据查询] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下的总功耗约为 ⟨n⟩W（
        N294[5·car·结构] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N295[5·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N296[5·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
    N87[3·car·约束/剪枝] 轴⟨n⟩ 访问模式：在单卡显存容量受限（<⟨n⟩GB）的硬件上，由于KV Cache与模型权重的显存竞 
      N182[4·car·约束/剪枝] 工作点A（高显存低带宽）：RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 
        N349[5·car·公式] 在激进策略中，'保留缓存仅重做Decode'的前提是失败发生在Decode阶段且Prefill结果未被污
        N351[5·car·数据查询] RTX ⟨n⟩ 在实际 LLM 推理内核（如 vLLM/TensorRT-LLM）中，针对 INT⟨n⟩
        N353[5·car·数据查询] RTX ⟨n⟩ 在单流 ⟨n⟩B INT⟨n⟩ 推理时的平均功耗约为 ⟨n⟩W（介于 Idle ⟨n⟩W
      N183[4·car·约束/剪枝] 工作点B（中显存中带宽）：RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 
        N355[5·car·数据查询] RTX ⟨n⟩ 在 LLM 推理 Decode 阶段的平均实际功耗 ≈ ⟨n⟩-⟨n⟩W，且 ⟨n⟩-⟨
      N184[4·car·候选枚举] 工作点C（低显存高带宽）：L⟨n⟩S (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ (⟨n⟩GB) + 
        N356[5·car·结构] L⟨n⟩S 在 ⟨n⟩B INT⟨n⟩ 权重 + ⟨n⟩K INT⟨n⟩ KV Cache 配置下，单流
        N357[5·car·数据查询] L⟨n⟩S 支持 ⟨n⟩ 流并发（基于 INT⟨n⟩ KV Cache），此时总功耗约为 ⟨n⟩-⟨n⟩
      N206[4·car·约束/剪枝] 轴⟨n⟩ 执行路径 dispatch：轴⟨n⟩ 访问模式：在单卡显存容量受限（<⟨n⟩GB）的硬件上，由
      N207[4·car·约束/剪枝] 轴⟨n⟩ 缓存驻留层级：轴⟨n⟩ 访问模式：在单卡显存容量受限（<⟨n⟩GB）的硬件上，由于KV Cac
    N88[3·car·约束/剪枝] 轴⟨n⟩ 执行路径 dispatch：在单卡显存容量受限（<⟨n⟩GB）的硬件上，由于KV Cache与
      N185[4·car·约束/剪枝] 在单卡显存<⟨n⟩GB的硬件上，若采用CPU Offload策略（将非活跃权重或KV Cache卸载至系
        N358[5·car·结构] 在 PCIe ⟨n⟩ x⟨n⟩ 接口下，CPU Offload 策略导致的 Decode 阶段带宽瓶颈约
        N359[5·car·约束/剪枝] 若尝试通过增大 Batch Size 或优化 Offload 顺序来缓解 PCIe 瓶颈，由于 Deco
      N186[4·car·结构] 在单卡显存<⟨n⟩GB的硬件上，若启用Paged Attention/FlashAttention等内存
      N208[4·car·约束/剪枝] 轴⟨n⟩ 访问模式：轴⟨n⟩ 执行路径 dispatch：在单卡显存容量受限（<⟨n⟩GB）的硬件上，由
      N209[4·car·约束/剪枝] 轴⟨n⟩ 缓存驻留层级：轴⟨n⟩ 执行路径 dispatch：在单卡显存容量受限（<⟨n⟩GB）的硬件上
      N210[4·car·约束/剪枝] 轴⟨n⟩ 竞争条件：轴⟨n⟩ 执行路径 dispatch：在单卡显存容量受限（<⟨n⟩GB）的硬件上，由
    N89[3·car·约束/剪枝] 轴⟨n⟩ 缓存驻留层级：在单卡显存容量受限（<⟨n⟩GB）的硬件上，由于KV Cache与模型权重的显存
      N187[4·car·约束/剪枝] 在单卡显存<⟨n⟩GB的硬件上，若将KV Cache完全驻留在GPU显存（L⟨n⟩ Cache），虽避免
      N188[4·car·数据查询] 在单卡显存<⟨n⟩GB的硬件上，若采用混合缓存策略（Hot KV in GPU, Cold KV in 
      N211[4·car·约束/剪枝] 轴⟨n⟩ 访问模式：轴⟨n⟩ 缓存驻留层级：在单卡显存容量受限（<⟨n⟩GB）的硬件上，由于KV Cac
      N212[4·car·约束/剪枝] 轴⟨n⟩ 执行路径 dispatch：轴⟨n⟩ 缓存驻留层级：在单卡显存容量受限（<⟨n⟩GB）的硬件上
  N17[2·car·约束/剪枝] 在大显存数据中心GPU（A⟨n⟩/H⟨n⟩/H⟨n⟩）上，⟨n⟩ token/s/流的约束通常不是算力瓶
    N64[3·car·结构] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重(⟨n⟩GB) + ⟨n⟩K KV Cac
      N143[4·car·结构] ↗ RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ 模型时，若采用 PagedAttentio
      N144[4·car·结构] ↗ RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ 模型时，若将上下文窗口从 ⟨n⟩K 截断或
      N145[4·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，若将 KV Cach
        N282[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，KV Cache 量化为 INT⟨n⟩
        N283[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，为满足 ⟨n⟩ tok/s/流的硬约束
        N284[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发（满足 ⟨n⟩ tok/s
      N146[4·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重 (⟨n⟩GB) 下，即使采用最激进的 KV
        N285[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重下，显存容量仅支持 ⟨n⟩ 流并发（⟨n⟩G
        N286[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重下，若采用 INT⟨n⟩ 量化 KV Cac
      N147[4·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，若 KV Cache
        N288[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发（满足 ⟨n⟩ tok/s
      N148[4·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显存
        N289[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N290[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N291[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
        N292[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下，每小时完成任务数约为 
        N293[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下的总功耗约为 ⟨n⟩W（
        N294[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N295[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N296[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
    N65[3·car·结构] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重(⟨n⟩GB) + ⟨n⟩K KV Cac
      N143[4·car·结构] ↗ RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ 模型时，若采用 PagedAttentio
      N144[4·car·结构] ↗ RTX ⟨n⟩ (⟨n⟩GB) 运行 ⟨n⟩B INT⟨n⟩ 模型时，若将上下文窗口从 ⟨n⟩K 截断或
      N145[4·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，若将 KV Cach
        N282[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，KV Cache 量化为 INT⟨n⟩
        N283[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，为满足 ⟨n⟩ tok/s/流的硬约束
        N284[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发（满足 ⟨n⟩ tok/s
      N146[4·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重 (⟨n⟩GB) 下，即使采用最激进的 KV
        N285[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重下，显存容量仅支持 ⟨n⟩ 流并发（⟨n⟩G
        N286[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重下，若采用 INT⟨n⟩ 量化 KV Cac
      N147[4·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，若 KV Cache
        N288[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发（满足 ⟨n⟩ tok/s
      N148[4·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B FP⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显存
        N289[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N290[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N291[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
        N292[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下，每小时完成任务数约为 
        N293[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下的总功耗约为 ⟨n⟩W（
        N294[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N295[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N296[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
    N66[3·car·结构] H⟨n⟩ ⟨n⟩GB 在 ⟨n⟩B INT⟨n⟩ 权重(⟨n⟩GB) + ⟨n⟩K KV Cache (
      N149[4·car·数据查询] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，⟨n⟩ 流并发时的总功耗约为 ⟨n⟩W
        N289[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N290[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N291[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
        N292[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下，每小时完成任务数约为 
        N293[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下的总功耗约为 ⟨n⟩W（
        N294[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N295[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N296[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
      N150[4·car·数据查询] H⟨n⟩ ⟨n⟩GB SXM 的当前市场租赁价格 ≈ ⟨$⟩-⟨$⟩/hour；折旧成本 = (⟨$⟩ 
        N289[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N290[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N291[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
        N292[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下，每小时完成任务数约为 
        N293[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下的总功耗约为 ⟨n⟩W（
        N294[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N295[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N296[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
      N151[4·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，⟨n⟩ 流并发时的总功耗约为 ⟨n⟩W
        N305[5·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩K 上下文、⟨n⟩ 流并发配置下，
        N306[5·car·结构] 在 A⟨n⟩ ⟨n⟩GB SXM 上运行 ⟨n⟩B INT⟨n⟩ 模型且满足 ⟨n⟩ tok/s 解码速
        N307[5·car·结构] A⟨n⟩ ⟨n⟩GB SXM 的电力成本敏感性分析显示，若电价从 ⟨$⟩/kWh 上升至 ⟨$⟩/kWh
        N308[5·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N309[5·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM 在主流云平台（AWS/GCP/Azure）的按需实例 Opex ≈ ⟨$⟩
        N310[5·car·结构] 在 A⟨n⟩ ⟨n⟩GB SXM 上，若采用竞价实例（Spot）策略，虽然单价低至 ⟨$⟩/hour，但
        N311[5·car·数据查询] H⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N312[5·car·结构] H⟨n⟩ ⟨n⟩GB SXM 在主流云平台的按需实例价格 P_on-demand ∈ [⟨$⟩ ⟨$⟩]
      N152[4·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM 的当前市场租赁价格 ∈ [⟨$⟩ ⟨$⟩]/hour；折旧成本 = (⟨$
        N305[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩K 上下文、⟨n⟩ 流并发配置下，
        N306[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上运行 ⟨n⟩B INT⟨n⟩ 模型且满足 ⟨n⟩ tok/s 解码速
        N307[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 的电力成本敏感性分析显示，若电价从 ⟨$⟩/kWh 上升至 ⟨$⟩/kWh
        N308[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N309[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在主流云平台（AWS/GCP/Azure）的按需实例 Opex ≈ ⟨$⟩
        N310[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上，若采用竞价实例（Spot）策略，虽然单价低至 ⟨$⟩/hour，但
        N311[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N312[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在主流云平台的按需实例价格 P_on-demand ∈ [⟨$⟩ ⟨$⟩]
      N154[4·car·数据查询] H⟨n⟩ ⟨n⟩GB SXM 的当前市场租赁价格 ∈ [⟨$⟩ ⟨$⟩]/hour；折旧成本 = (⟨$
        N305[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩K 上下文、⟨n⟩ 流并发配置下，
        N306[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上运行 ⟨n⟩B INT⟨n⟩ 模型且满足 ⟨n⟩ tok/s 解码速
        N307[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 的电力成本敏感性分析显示，若电价从 ⟨$⟩/kWh 上升至 ⟨$⟩/kWh
        N308[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N309[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在主流云平台（AWS/GCP/Azure）的按需实例 Opex ≈ ⟨$⟩
        N310[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上，若采用竞价实例（Spot）策略，虽然单价低至 ⟨$⟩/hour，但
        N311[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N312[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在主流云平台的按需实例价格 P_on-demand ∈ [⟨$⟩ ⟨$⟩]
    N67[3·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 的带宽为 ⟨n⟩ GB/s，在 ⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 下
      N149[4·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，⟨n⟩ 流并发时的总功耗约为 ⟨n⟩W
        N289[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N290[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N291[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
        N292[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下，每小时完成任务数约为 
        N293[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下的总功耗约为 ⟨n⟩W（
        N294[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N295[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N296[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
      N150[4·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的当前市场租赁价格 ≈ ⟨$⟩-⟨$⟩/hour；折旧成本 = (⟨$⟩ 
        N289[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N290[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N291[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
        N292[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下，每小时完成任务数约为 
        N293[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下的总功耗约为 ⟨n⟩W（
        N294[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N295[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N296[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
      N151[4·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，⟨n⟩ 流并发时的总功耗约为 ⟨n⟩W
        N305[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩K 上下文、⟨n⟩ 流并发配置下，
        N306[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上运行 ⟨n⟩B INT⟨n⟩ 模型且满足 ⟨n⟩ tok/s 解码速
        N307[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 的电力成本敏感性分析显示，若电价从 ⟨$⟩/kWh 上升至 ⟨$⟩/kWh
        N308[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N309[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在主流云平台（AWS/GCP/Azure）的按需实例 Opex ≈ ⟨$⟩
        N310[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上，若采用竞价实例（Spot）策略，虽然单价低至 ⟨$⟩/hour，但
        N311[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N312[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在主流云平台的按需实例价格 P_on-demand ∈ [⟨$⟩ ⟨$⟩]
      N152[4·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的当前市场租赁价格 ∈ [⟨$⟩ ⟨$⟩]/hour；折旧成本 = (⟨$
        N305[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩K 上下文、⟨n⟩ 流并发配置下，
        N306[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上运行 ⟨n⟩B INT⟨n⟩ 模型且满足 ⟨n⟩ tok/s 解码速
        N307[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 的电力成本敏感性分析显示，若电价从 ⟨$⟩/kWh 上升至 ⟨$⟩/kWh
        N308[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N309[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在主流云平台（AWS/GCP/Azure）的按需实例 Opex ≈ ⟨$⟩
        N310[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上，若采用竞价实例（Spot）策略，虽然单价低至 ⟨$⟩/hour，但
        N311[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N312[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在主流云平台的按需实例价格 P_on-demand ∈ [⟨$⟩ ⟨$⟩]
      N154[4·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的当前市场租赁价格 ∈ [⟨$⟩ ⟨$⟩]/hour；折旧成本 = (⟨$
        N305[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩K 上下文、⟨n⟩ 流并发配置下，
        N306[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上运行 ⟨n⟩B INT⟨n⟩ 模型且满足 ⟨n⟩ tok/s 解码速
        N307[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 的电力成本敏感性分析显示，若电价从 ⟨$⟩/kWh 上升至 ⟨$⟩/kWh
        N308[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N309[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在主流云平台（AWS/GCP/Azure）的按需实例 Opex ≈ ⟨$⟩
        N310[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上，若采用竞价实例（Spot）策略，虽然单价低至 ⟨$⟩/hour，但
        N311[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N312[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在主流云平台的按需实例价格 P_on-demand ∈ [⟨$⟩ ⟨$⟩]
      N197[4·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM 的带宽 = ⟨n⟩ GB/s
      N198[4·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM 的带宽 = ⟨n⟩ GB/s
        N380[5·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 模型下，单流 Decode 阶段的实际内存带宽
      N199[4·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM 的带宽 = ⟨n⟩ GB/s
        N381[5·car·结构] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，若启用 Prefix Caching 
    N68[3·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB SXM 的带宽为 ⟨n⟩ GB/s，在 ⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 下
      N149[4·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，⟨n⟩ 流并发时的总功耗约为 ⟨n⟩W
        N289[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N290[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N291[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
        N292[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下，每小时完成任务数约为 
        N293[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下的总功耗约为 ⟨n⟩W（
        N294[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N295[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N296[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
      N150[4·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的当前市场租赁价格 ≈ ⟨$⟩-⟨$⟩/hour；折旧成本 = (⟨$⟩ 
        N289[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N290[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N291[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
        N292[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下，每小时完成任务数约为 
        N293[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩ 流并发下的总功耗约为 ⟨n⟩W（
        N294[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重 (⟨n⟩GB) 下，剩余 ⟨n⟩GB 显
        N295[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，单流 Decode 理论速度约为 ⟨n
        N296[5·car·约束/剪枝] ↗ H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，满足 ⟨n⟩ tok/s/流 硬约束的
      N151[4·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，⟨n⟩ 流并发时的总功耗约为 ⟨n⟩W
        N305[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩K 上下文、⟨n⟩ 流并发配置下，
        N306[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上运行 ⟨n⟩B INT⟨n⟩ 模型且满足 ⟨n⟩ tok/s 解码速
        N307[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 的电力成本敏感性分析显示，若电价从 ⟨$⟩/kWh 上升至 ⟨$⟩/kWh
        N308[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N309[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在主流云平台（AWS/GCP/Azure）的按需实例 Opex ≈ ⟨$⟩
        N310[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上，若采用竞价实例（Spot）策略，虽然单价低至 ⟨$⟩/hour，但
        N311[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N312[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在主流云平台的按需实例价格 P_on-demand ∈ [⟨$⟩ ⟨$⟩]
      N152[4·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的当前市场租赁价格 ∈ [⟨$⟩ ⟨$⟩]/hour；折旧成本 = (⟨$
        N305[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩K 上下文、⟨n⟩ 流并发配置下，
        N306[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上运行 ⟨n⟩B INT⟨n⟩ 模型且满足 ⟨n⟩ tok/s 解码速
        N307[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 的电力成本敏感性分析显示，若电价从 ⟨$⟩/kWh 上升至 ⟨$⟩/kWh
        N308[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N309[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在主流云平台（AWS/GCP/Azure）的按需实例 Opex ≈ ⟨$⟩
        N310[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上，若采用竞价实例（Spot）策略，虽然单价低至 ⟨$⟩/hour，但
        N311[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N312[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在主流云平台的按需实例价格 P_on-demand ∈ [⟨$⟩ ⟨$⟩]
      N154[4·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的当前市场租赁价格 ∈ [⟨$⟩ ⟨$⟩]/hour；折旧成本 = (⟨$
        N305[5·car·约束/剪枝] ↗ A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 权重、⟨n⟩K 上下文、⟨n⟩ 流并发配置下，
        N306[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上运行 ⟨n⟩B INT⟨n⟩ 模型且满足 ⟨n⟩ tok/s 解码速
        N307[5·car·结构] ↗ A⟨n⟩ ⟨n⟩GB SXM 的电力成本敏感性分析显示，若电价从 ⟨$⟩/kWh 上升至 ⟨$⟩/kWh
        N308[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N309[5·car·数据查询] ↗ A⟨n⟩ ⟨n⟩GB SXM 在主流云平台（AWS/GCP/Azure）的按需实例 Opex ≈ ⟨$⟩
        N310[5·car·结构] ↗ 在 A⟨n⟩ ⟨n⟩GB SXM 上，若采用竞价实例（Spot）策略，虽然单价低至 ⟨$⟩/hour，但
        N311[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB SXM 的购买价格（Capex）在 ⟨n⟩-⟨n⟩ 年市场均价约为 ⟨$⟩ - ⟨
        N312[5·car·结构] ↗ H⟨n⟩ ⟨n⟩GB SXM 在主流云平台的按需实例价格 P_on-demand ∈ [⟨$⟩ ⟨$⟩]
      N200[4·car·数据查询] H⟨n⟩ ⟨n⟩GB SXM 带宽 = ⟨n⟩ GB/s
        N382[5·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 模型下，单流 Decode 阶段的实际内存带宽
      N201[4·car·数据查询] H⟨n⟩ ⟨n⟩GB SXM 的带宽 = ⟨n⟩ GB/s
        N383[5·car·数据查询] H⟨n⟩ SXM 在 ⟨n⟩B INT⟨n⟩ 权重 Decode 阶段（Memory-Bound），实际
        N384[5·car·数据查询] H⟨n⟩ SXM 在 ⟨n⟩B INT⟨n⟩ 模型下，Prefill 阶段（Compute-Bound）
        N385[5·car·结构] H⟨n⟩ SXM 的 ⟨n⟩GB HBM⟨n⟩ 显存中，在 ⟨n⟩B INT⟨n⟩ 权重（约 ⟨n⟩GB
        N386[5·car·约束/剪枝] H⟨n⟩ SXM 在 ⟨n⟩ 流并发 ⟨n⟩B INT⟨n⟩ 推理时，由于 Decode 阶段完全 Me
        N387[5·car·约束/剪枝] H⟨n⟩ SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，若将 ⟨n⟩K 上下文的 KV Cache 从 H
        N388[5·car·结构] H⟨n⟩ SXM 的 HBM⟨n⟩ 显存在长时间高负载（⟨n⟩W 持续运行）下，若散热设计良好（SXM 
        N389[5·car·数据查询] H⟨n⟩ ⟨n⟩GB 在 ⟨n⟩B INT⟨n⟩ 权重 Decode 阶段，实际有效显存带宽利用率约为理
        N390[5·car·数据查询] H⟨n⟩ ⟨n⟩GB 在 ⟨n⟩B INT⟨n⟩ 模型下，Prefill 阶段的实际算力利用率约为理论峰
      N202[4·car·数据查询] H⟨n⟩ ⟨n⟩GB SXM 带宽 = ⟨n⟩ GB/s
        N383[5·car·数据查询] ↗ H⟨n⟩ SXM 在 ⟨n⟩B INT⟨n⟩ 权重 Decode 阶段（Memory-Bound），实际
        N384[5·car·数据查询] ↗ H⟨n⟩ SXM 在 ⟨n⟩B INT⟨n⟩ 模型下，Prefill 阶段（Compute-Bound）
        N385[5·car·结构] ↗ H⟨n⟩ SXM 的 ⟨n⟩GB HBM⟨n⟩ 显存中，在 ⟨n⟩B INT⟨n⟩ 权重（约 ⟨n⟩GB
        N386[5·car·约束/剪枝] ↗ H⟨n⟩ SXM 在 ⟨n⟩ 流并发 ⟨n⟩B INT⟨n⟩ 推理时，由于 Decode 阶段完全 Me
        N387[5·car·约束/剪枝] ↗ H⟨n⟩ SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，若将 ⟨n⟩K 上下文的 KV Cache 从 H
        N388[5·car·结构] ↗ H⟨n⟩ SXM 的 HBM⟨n⟩ 显存在长时间高负载（⟨n⟩W 持续运行）下，若散热设计良好（SXM 
        N389[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB 在 ⟨n⟩B INT⟨n⟩ 权重 Decode 阶段，实际有效显存带宽利用率约为理
        N390[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB 在 ⟨n⟩B INT⟨n⟩ 模型下，Prefill 阶段的实际算力利用率约为理论峰
    N69[3·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB 的带宽为 ⟨n⟩ GB/s，在 ⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 下，单流 
      N155[4·car·结构] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩ 流并发、INT⟨n⟩ 权重配置下，每小时可完成约 ⟨n⟩ 个任
      N203[4·car·数据查询] H⟨n⟩ ⟨n⟩GB 的带宽 = ⟨n⟩ GB/s
        N383[5·car·数据查询] ↗ H⟨n⟩ SXM 在 ⟨n⟩B INT⟨n⟩ 权重 Decode 阶段（Memory-Bound），实际
        N384[5·car·数据查询] ↗ H⟨n⟩ SXM 在 ⟨n⟩B INT⟨n⟩ 模型下，Prefill 阶段（Compute-Bound）
        N385[5·car·结构] ↗ H⟨n⟩ SXM 的 ⟨n⟩GB HBM⟨n⟩ 显存中，在 ⟨n⟩B INT⟨n⟩ 权重（约 ⟨n⟩GB
        N386[5·car·约束/剪枝] ↗ H⟨n⟩ SXM 在 ⟨n⟩ 流并发 ⟨n⟩B INT⟨n⟩ 推理时，由于 Decode 阶段完全 Me
        N387[5·car·约束/剪枝] ↗ H⟨n⟩ SXM 在 ⟨n⟩B INT⟨n⟩ 权重下，若将 ⟨n⟩K 上下文的 KV Cache 从 H
        N388[5·car·结构] ↗ H⟨n⟩ SXM 的 HBM⟨n⟩ 显存在长时间高负载（⟨n⟩W 持续运行）下，若散热设计良好（SXM 
        N389[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB 在 ⟨n⟩B INT⟨n⟩ 权重 Decode 阶段，实际有效显存带宽利用率约为理
        N390[5·car·数据查询] ↗ H⟨n⟩ ⟨n⟩GB 在 ⟨n⟩B INT⟨n⟩ 模型下，Prefill 阶段的实际算力利用率约为理论峰
      N204[4·quo·数据查询] H⟨n⟩ ⟨n⟩GB 的带宽 = ⟨n⟩ GB/s
        N394[5·quo·数据查询] 在 H⟨n⟩ 上运行 ⟨n⟩B INT⟨n⟩ 模型（权重约 ⟨n⟩GB）时，单流 Decode 的理论极
      N205[4·car·数据查询] H⟨n⟩ ⟨n⟩GB 缓存驻留层级的带宽 = ⟨n⟩ GB/s
        N395[5·car·结构] H⟨n⟩ ⟨n⟩GB 显存容量足以容纳 ⟨n⟩B INT⟨n⟩ 权重（~⟨n⟩GB）及 ⟨n⟩ 并发流的
    N70[3·car·数据查询] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩ 流并发时的总功耗约为 ⟨n⟩W (SXM) 至 ⟨n⟩W (P
      N156[4·car·结构] A⟨n⟩ ⟨n⟩GB PCIe 版本在 ⟨n⟩ 流并发下的总功耗为 ⟨n⟩W，单任务电力成本为 ⟨n⟩ 
      N157[4·car·约束/剪枝] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩ 流并发下的理论 Decode 速度为 ⟨n⟩ tok/s/流，
    N71[3·car·约束/剪枝] H⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩ 流并发时的总功耗约为 ⟨n⟩W；每小时每流可完成 ⟨n⟩ 个任
  N18[2·car·结构] 在多卡互联（NVLink/PCIe）场景下，若单卡显存不足以承载⟨n⟩B模型+多流KV，需启用张量并行（
    N73[3·car·结构] 对于 ⟨n⟩B 模型，单张 RTX ⟨n⟩ (⟨n⟩GB) 或 RTX ⟨n⟩ (⟨n⟩GB) 显存不足
    N74[3·car·结构] 在 PCIe ⟨n⟩ x⟨n⟩ 互联下，双向带宽约为 ⟨n⟩ GB/s。对于 ⟨n⟩B 模型的 TP=⟨
    N75[3·car·数据查询] 对于 NVLink 互联 (如 A⟨n⟩/H⟨n⟩)，带宽高达 ⟨n⟩+ GB/s。通信开销极低。但对于
  N19[2·car·约束/剪枝] 在边缘/消费级硬件（RTX ⟨n⟩/⟨n⟩/L⟨n⟩）上，由于缺乏HBM高带宽内存，Prefill阶段（
    N76[3·car·约束/剪枝] RTX ⟨n⟩ (⟨n⟩GB, ⟨n⟩ GB/s) 在 ⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 下，剩余
      N160[4·car·数据查询] RTX ⟨n⟩ 的显存架构为 GDDR⟨n⟩，其有效带宽利用率（Memory Utilization）在
        N314[5·car·约束/剪枝] RTX ⟨n⟩ 的 GDDR⟨n⟩ 理论峰值带宽为 ⟨n⟩ GB/s，在 ⟨n⟩B INT⟨n⟩ 权重（
        N315[5·car·结构] 在 ⟨n⟩B INT⟨n⟩ 模型下，RTX ⟨n⟩ (⟨n⟩GB) 扣除权重 (⟨n⟩GB) 和系统开销
      N162[4·car·约束/剪枝] RTX ⟨n⟩ 的 TDP 为 ⟨n⟩W，但在 LLM 推理（特别是 Memory-Bound 的 De
        N316[5·car·结构] RTX ⟨n⟩ 在 LLM Decode 阶段的实际功耗 P_actual ∈ [⟨n⟩W, ⟨n⟩W]
        N317[5·car·约束/剪枝] RTX ⟨n⟩ 的 PCIe ⟨n⟩ x⟨n⟩ 接口带宽为 ⟨n⟩ GB/s，若发生 KV Cache 
    N77[3·car·约束/剪枝] RTX ⟨n⟩ 的单流 Decode 速度约为 ⟨n⟩ GB/s / ⟨n⟩ GB ≈ ⟨n⟩ tok/
      N160[4·car·数据查询] ↗ RTX ⟨n⟩ 的显存架构为 GDDR⟨n⟩，其有效带宽利用率（Memory Utilization）在
        N314[5·car·约束/剪枝] ↗ RTX ⟨n⟩ 的 GDDR⟨n⟩ 理论峰值带宽为 ⟨n⟩ GB/s，在 ⟨n⟩B INT⟨n⟩ 权重（
        N315[5·car·结构] ↗ 在 ⟨n⟩B INT⟨n⟩ 模型下，RTX ⟨n⟩ (⟨n⟩GB) 扣除权重 (⟨n⟩GB) 和系统开销
      N162[4·car·约束/剪枝] ↗ RTX ⟨n⟩ 的 TDP 为 ⟨n⟩W，但在 LLM 推理（特别是 Memory-Bound 的 De
        N316[5·car·结构] ↗ RTX ⟨n⟩ 在 LLM Decode 阶段的实际功耗 P_actual ∈ [⟨n⟩W, ⟨n⟩W]
        N317[5·car·约束/剪枝] ↗ RTX ⟨n⟩ 的 PCIe ⟨n⟩ x⟨n⟩ 接口带宽为 ⟨n⟩ GB/s，若发生 KV Cache 
    N78[3·quo·数据查询] RTX ⟨n⟩ 功耗 ⟨n⟩W。单流每小时完成 ⟨n⟩ * ⟨n⟩ / ⟨n⟩ ≈ ⟨n⟩ 个任务。单任
      N160[4·car·数据查询] ↗ RTX ⟨n⟩ 的显存架构为 GDDR⟨n⟩，其有效带宽利用率（Memory Utilization）在
        N314[5·car·约束/剪枝] ↗ RTX ⟨n⟩ 的 GDDR⟨n⟩ 理论峰值带宽为 ⟨n⟩ GB/s，在 ⟨n⟩B INT⟨n⟩ 权重（
        N315[5·car·结构] ↗ 在 ⟨n⟩B INT⟨n⟩ 模型下，RTX ⟨n⟩ (⟨n⟩GB) 扣除权重 (⟨n⟩GB) 和系统开销
      N162[4·car·约束/剪枝] ↗ RTX ⟨n⟩ 的 TDP 为 ⟨n⟩W，但在 LLM 推理（特别是 Memory-Bound 的 De
        N316[5·car·结构] ↗ RTX ⟨n⟩ 在 LLM Decode 阶段的实际功耗 P_actual ∈ [⟨n⟩W, ⟨n⟩W]
        N317[5·car·约束/剪枝] ↗ RTX ⟨n⟩ 的 PCIe ⟨n⟩ x⟨n⟩ 接口带宽为 ⟨n⟩ GB/s，若发生 KV Cache 
    N79[3·car·数据查询] RTX ⟨n⟩ (⟨n⟩GB, ⟨n⟩ GB/s) 在 ⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 下，剩余
      N164[4·car·结构] RTX ⟨n⟩ 在 ⟨n⟩B INT⟨n⟩ 权重下，若使用 PagedAttention 或 Flash
        N318[5·quo·结构] RTX ⟨n⟩ 在 ⟨n⟩B INT⟨n⟩ 权重下，PagedAttention 的 KV Cache 
      N165[4·car·数据查询] RTX ⟨n⟩ 的有效显存带宽受驱动和内核优化影响，通常仅为理论峰值 ⟨n⟩ GB/s 的 ⟨n⟩%-⟨
    N80[3·quo·数据查询] RTX ⟨n⟩ 功耗 ⟨n⟩W。单流每小时完成 ⟨n⟩ * ⟨n⟩ / ⟨n⟩ ≈ ⟨n⟩ 个任务。单任
      N166[4·quo·数据查询] RTX ⟨n⟩ 的市场残值或二手价格约为 ⟨$⟩-⟨$⟩（⟨n⟩-⟨n⟩ 年行情），若按 ⟨n⟩ 年直线
      N167[4·quo·结构] 基于修正后的实际速度 (~⟨n⟩ tok/s) 和总持有成本 (~⟨$⟩/hour)，RTX ⟨n⟩ 单
    N81[3·car·约束/剪枝] L⟨n⟩ (⟨n⟩GB, ⟨n⟩ GB/s) 在 ⟨n⟩B INT⟨n⟩ (⟨n⟩GB) 下，剩余显存 
      N168[4·car·约束/剪枝] L⟨n⟩ 显卡的有效显存带宽利用率在 LLM 推理内核（如 llama.cpp 或 vLLM CUDA 
        N319[5·car·约束/剪枝] 在 L⟨n⟩ (Ada Lovelace) 上运行 ⟨n⟩B INT⟨n⟩ 模型时，若采用 ⟨n⟩-bi
        N320[5·car·结构] 若尝试通过降低 KV Cache 精度（如从 FP⟨n⟩ 降至 INT⟨n⟩ 或 FP⟨n⟩）来缓解显存
      N169[4·quo·数据查询] NVIDIA L⟨n⟩ 的当前市场新购价格约为 ⟨$⟩-⟨$⟩。按 ⟨n⟩ 年直线折旧计算，每小时折旧成
        N321[5·quo·数据查询] NVIDIA L⟨n⟩ 的单卡官方建议零售价（MSRP）约为 ⟨$⟩ - ⟨$⟩，但在 ⟨n⟩-⟨n⟩ 
        N322[5·quo·数据查询] 基于修正后的市场价格 ⟨$⟩ 和 ⟨n⟩ 年直线折旧，L⟨n⟩ 的每小时折旧成本约为 ⟨$⟩；加上 ⟨n
    N82[3·car·数据查询] L⟨n⟩ 功耗 ⟨n⟩W。单流每小时完成 ⟨n⟩ * ⟨n⟩ / ⟨n⟩ ≈ ⟨n⟩ 个任务。单任务电力
      N170[4·car·数据查询] L⟨n⟩ 显卡的市场零售价格约为 ⟨$⟩ - ⟨$⟩（参考二手或企业采购价），按 ⟨n⟩ 年直线折旧计算
        N323[5·car·数据查询] N⟨n⟩ 所述的 ⟨$⟩-⟨$⟩/hour 折旧成本基于 ⟨$⟩-⟨$⟩ 的价格是错误的算术推导（⟨$⟩
      N171[4·car·约束/剪枝] L⟨n⟩ 在 ⟨n⟩B INT⟨n⟩ 模型下的实际有效带宽利用率通常为理论峰值的 ⟨n⟩%-⟨n⟩%（受
        N324[5·car·约束/剪枝] 在 L⟨n⟩ (Ada Lovelace) 上运行 ⟨n⟩B INT⟨n⟩ 模型时，若采用 FP⟨n⟩ 
N20[2·car·结构] 在固定任务画像下，考虑重试机制的有效单次任务计算负载系数 $K_{eff}$ 定义为 $K_{eff} 
N83[3·car·约束/剪枝] 在⟨n⟩:⟨n⟩:⟨n⟩的token分布下，单个任务的总计算量主要由Prefill阶段的⟨n⟩%新输入t
  N172[4·car·结构] 在任务失败重试的场景下，如果系统采用“全量重算”策略（即不保留失败任务的 KV Cache），则重试一次
    N328[5·car·结构] 对于低算力硬件（如 RTX ⟨n⟩），全量重算策略下 Prefill 耗时 ≈ ⟨n⟩s，导致重试期间的
  N173[4·car·结构] 在任务失败重试的场景下，如果系统采用“保留 KV Cache 仅重算 Decode”策略（即保留成功的 
    N331[5·car·结构] 保留 KV Cache 策略要求硬件具备足够的显存同时存储当前任务和重试任务的 KV Cache，对于 
N84[3·quo·公式] 期望单任务成本公式为 E_Cost = (C_prefill + C_decode) / P_pass，
  N174[4·quo·结构] 对于 ⟨n⟩B 模型，Prefill 阶段（⟨n⟩ tokens）的电力消耗占比 ∈ [⟨n⟩%, ⟨n
    N333[5·quo·数据查询] 在 H⟨n⟩ SXM (⟨n⟩W TDP) 上，⟨n⟩B INT⟨n⟩ 模型的 ⟨n⟩ token Pr
    N334[5·quo·数据查询] 在 RTX ⟨n⟩ (⟨n⟩W TDP) 上，⟨n⟩B INT⟨n⟩ 模型的 ⟨n⟩ token Pre
    N335[5·quo·数据查询] 在 A⟨n⟩ SXM (⟨n⟩W TDP) 上，⟨n⟩B INT⟨n⟩ 模型的 ⟨n⟩ token Pr
  N175[4·car·公式] 期望任务成本 E_Cost 对通过率 P_pass 的敏感度分析显示，当 P_pass < ⟨n⟩ 时，
    N336[5·car·约束/剪枝] 当任务通过率 P_pass = ⟨n⟩ 时，采用全量重算策略，平均每个成功任务需执行 ⟨n⟩ 次完整推理
    N337[5·car·结构] 当任务通过率 P_pass = ⟨n⟩ 时，采用全量重算策略，平均每个成功任务需执行 ⟨n⟩ 次完整推理
    N338[5·car·结构] 当任务通过率 P_pass = ⟨n⟩ 时，采用全量重算策略，平均每个成功任务需执行 ⟨n⟩ 次完整推理
N85[3·car·结构] 不同硬件在Prefill阶段的吞吐差异显著影响重试惩罚系数。高算力硬件（如H⟨n⟩，~⟨n⟩ TFLOP
  N176[4·car·数据查询] 在⟨n⟩B INT⟨n⟩模型下，H⟨n⟩ (SXM) 执行⟨n⟩ token Prefill的理论耗时约
    N339[5·quo·结构] H⟨n⟩ SXM 执行 ⟨n⟩B INT⟨n⟩ 模型 ⟨n⟩ token Prefill 的理论计算量为
    N340[5·quo·结构] H⟨n⟩ SXM 在 ⟨n⟩W 峰值功耗下，若 Prefill 实际耗时 ⟨n⟩ 秒，则对应能耗为 ⟨n
  N177[4·car·数据查询] 在⟨n⟩B INT⟨n⟩模型下，RTX ⟨n⟩ 执行⟨n⟩ token Prefill的理论耗时约为 ⟨
    N341[5·car·数据查询] RTX ⟨n⟩ 的 FP⟨n⟩ Tensor Core 峰值算力 ≈ ⟨n⟩ TFLOPS；INT⟨n⟩
    N342[5·car·数据查询] 在 Prefill 阶段（Compute-Bound），RTX ⟨n⟩ 的 GPU 核心利用率 ∈ [⟨
  N178[4·car·结构] 若每次重试均需重新执行完整Prefill，RTX ⟨n⟩相对于H⟨n⟩的每次重试额外电力成本增量约为 ⟨
    N343[5·car·结构] H⟨n⟩_SXM_⟨n⟩_token_Prefill_time ∈ [⟨n⟩ ⟨n⟩] 秒 (基于 FP
    N344[5·car·数据查询] Decode 阶段单流速度差距 ≈ ⟨n⟩-⟨n⟩ × 单位倍数，且该差距 < Prefill 阶段算力
N86[3·car·公式] 在Prefix Caching机制下，若缓存命中率为⟨n⟩%，则重试时仅需重新计算那⟨n⟩%未命中部分（
  N179[4·car·结构] 在Prefix Caching策略下，若仅重做未命中的⟨n⟩%上下文（⟨n⟩%输入+⟨n⟩%输出），重试
    N345[5·car·结构] Prefill 计算量 = ⟨n⟩ tokens (⟨n⟩%) 且 实际能耗 ∈ [原值 × ⟨n⟩%,
    N346[5·car·结构] 在 Prefix Caching 策略下，RTX ⟨n⟩ 的重试能耗 ≈ ⟨n⟩ Wh，H⟨n⟩ 的重试
  N180[4·car·公式] 在保守策略（失败即清除缓存，全量重算）下，重试的平均额外成本系数为 (⟨n⟩-P_pass)/P_pas
    N349[5·car·公式] ↗ 在激进策略中，'保留缓存仅重做Decode'的前提是失败发生在Decode阶段且Prefill结果未被污
    N351[5·car·数据查询] ↗ RTX ⟨n⟩ 在实际 LLM 推理内核（如 vLLM/TensorRT-LLM）中，针对 INT⟨n⟩
    N353[5·car·数据查询] ↗ RTX ⟨n⟩ 在单流 ⟨n⟩B INT⟨n⟩ 推理时的平均功耗约为 ⟨n⟩W（介于 Idle ⟨n⟩W
  N181[4·car·公式] 在激进策略（保留正确前缀缓存，仅重做后缀）下，重试的边际成本仅为单次完整成本的⟨n⟩%。若P_pass=
    N349[5·car·公式] ↗ 在激进策略中，'保留缓存仅重做Decode'的前提是失败发生在Decode阶段且Prefill结果未被污
    N351[5·car·数据查询] ↗ RTX ⟨n⟩ 在实际 LLM 推理内核（如 vLLM/TensorRT-LLM）中，针对 INT⟨n⟩
    N353[5·car·数据查询] ↗ RTX ⟨n⟩ 在单流 ⟨n⟩B INT⟨n⟩ 推理时的平均功耗约为 ⟨n⟩W（介于 Idle ⟨n⟩W
N189[4·quo·数据查询] 在⟨n⟩B INT⟨n⟩量化下，RTX ⟨n⟩ (⟨n⟩GB) 的总拥有成本(TCO)约为 ⟨$⟩/ho
  N360[5·quo·数据查询] RTX ⟨n⟩ 的静态硬件购置成本在⟨n⟩-⟨n⟩年市场均价 C ∈ [⟨$⟩ ⟨$⟩]，按⟨n⟩年直线
  N361[5·quo·结构] RTX ⟨n⟩ 在执行 ⟨n⟩B INT⟨n⟩ 模型推理（Prefill+Decode混合负载）时的实际
  N362[5·quo·数据查询] A⟨n⟩ ⟨n⟩GB SXM 静态硬件购置成本 ∈ [⟨$⟩ ⟨$⟩] (⟨n⟩-⟨n⟩二手/现货均价)
  N363[5·quo·数据查询] A⟨n⟩ ⟨n⟩GB SXM 在执行 ⟨n⟩B INT⟨n⟩ 模型推理（⟨n⟩流并发）时的实际总功耗约为
N190[4·quo·结构] 有效FLOPs负载 ≈ (⟨n⟩% × Output FLOPs) + (⟨n⟩% × Prefill 
  N364[5·quo·结构] 在 ⟨n⟩:⟨n⟩:⟨n⟩ 的 Token 分布下，单次任务的总计算量（Total FLOPs）由两部分
  N365[5·quo·公式] ⟨n⟩B 模型在 Prefill 阶段的计算复杂度为 O(N^⟨n⟩ * D) 主导（其中 N 为序列长
  N366[5·quo·公式] ⟨n⟩B 模型在 Decode 阶段的计算复杂度为 O(N * D) 每步，生成 ⟨n⟩ 个 token
N191[4·car·结构] 在RTX ⟨n⟩上运行⟨n⟩B INT⟨n⟩模型，单流Decode速度 ≈ ⟨n⟩ tok/s；假设任务
  N368[5·car·数据查询] 考虑到内核启动开销、KV Cache 访问延迟及非理想内存对齐，RTX ⟨n⟩ 在 ⟨n⟩B INT⟨n
  N369[5·car·数据查询] 在 RTX ⟨n⟩ 上，处理 ⟨n⟩ tokens 的 Prefill 阶段耗时约为 ⟨n⟩-⟨n⟩ 秒
  N370[5·car·结构] 单个任务的总耗时 = Prefill 时间 + Decode 时间 = (⟨n⟩~⟨n⟩)s + (⟨n
  N371[5·car·约束/剪枝] RTX ⟨n⟩ 在单流模式下的理论最大任务吞吐率为 ⟨n⟩s / ⟨n⟩s ≈ ⟨n⟩ tasks/ho
N192[4·quo·公式] 综合成本比较：RTX ⟨n⟩ (INT⟨n⟩ P_pass=⟨n⟩) 的单成功任务成本 = (TCO_h
  N372[5·quo·约束/剪枝] RTX ⟨n⟩ 在 ⟨n⟩B INT⟨n⟩ 模型下，⟨n⟩K 上下文的单流 Decode 实际速度 ∈ 
  N373[5·quo·数据查询] RTX ⟨n⟩ 在 LLM 推理负载下的平均功耗约为 ⟨n⟩-⟨n⟩W（非 TDP ⟨n⟩W），导致其每
  N374[5·quo·结构] 在 P_pass=⟨n⟩ 且采用 Prefix Caching 保留策略下，RTX ⟨n⟩ 的单成功任务
  N375[5·quo·结构] A⟨n⟩ ⟨n⟩GB SXM 在 ⟨n⟩B INT⟨n⟩ 模型、⟨n⟩ 流并发、P_pass=⟨n⟩ 条
```

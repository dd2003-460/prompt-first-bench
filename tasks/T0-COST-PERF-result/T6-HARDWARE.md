# T6 · 实际硬件族与 (S,h) 条件选型

> **结果状态：待核验，不是实测采购排行榜。** 价格、整机功耗、算力/带宽效率、软件兼容、质量 G 和每流连续 20 tok/s 未测；所以不能把卡片理论规格或模拟值称为通过硬约束。`hardware-scenarios.csv` 是 9×8 的可重跑、带合成成本的对照；不假装 4×V100 或其他卡已测。

## 不同定义与来源
S=总 token（含输出，示例 8K/32K/64K=8000/32000/64000）；h=总 token 中已命中前缀比例；输出固定 1%，故新输入比例 `x=.99−h`。`h=.90` 精确对应题面 90:9:1；它不等于请求命中概率，也不等于 Lead 脚本以输入为分母的 h。h=.98 意味 98:1:1，不是原场景外推事实。

本表 P/D **定义为先行模型单任务周期中 prefill/完整 decode 的哪段时间更长**，而不是独立资源可叠加上界，也不是把 Lead α* 交点的浮点误差当屋顶。它是模型时间分摊诊断、不是已实测的真实硬件瓶颈；计算时间交叠、TP 通信、prefill 显存带宽和排队都未模拟。P 候选优先比较**有效 FLOP/整机成本**（电费占主导时才近似 FLOP/J）；D 则比较**有效带宽/整机成本**（同样限制下近似 B/J），两者均必须同时检查质量、全系统成本和 SLO。Lead 在 64K/h=.9 报 P、α*=.46；其分配算法与本表不同，下文/REPORT 分别记录，不能把任一情景提升为无条件事实。

## 可核验厂商规格（峰值，不是 workload 吞吐）

| 族/代表 SKU | 厂商公开指标 | 本题适配/数据缺口 |
|---|---|---|
| **4×V100 PCIe 16GB**（强制） | 每卡16GB HBM2、峰值900GB/s、FP16 Tensor 112 TFLOPS、250W；4卡名义合计64GB/3600GB/s/448TF，仅示意，不承诺线性聚合。[NVIDIA 产品说明](https://images.nvidia.com/content/tesla/pdf/Tesla-V100-PCIe-Product-Brief.pdf)、[数据表](https://images.nvidia.com/content/technologies/volta/pdf/tesla-volta-v100-datasheet-letter-fnl-web.pdf) | 4×16G TP=4；PCIe 与 SXM2 物理平台及互联不可混同。用户提供二手 **约¥1000/卡**仅为参考，非实时成交核验；需主机/风道/供电/交换互联报价、卡健康、老卡kernel与TP实现。CC7.0无原生FP8，软件模拟及 η=.5–.7 均未实测；不得把新架构原生FP8吞吐套用。 |
| RTX 3090（Ampere） | 24GB、936GB/s、350W板卡；[NVIDIA Ampere 白皮书](https://www.nvidia.com/content/PDF/nvidia-ampere-ga-102-gpu-architecture-whitepaper-v2.pdf) | 27B FP16单卡放不下；W4/缓存精度与质量须确认。 |
| RTX 4090（Ada） | 24GB、1008GB/s、450W板卡；[NVIDIA 产品页](https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/rtx-4090/) / [架构表](https://images.nvidia.com/aem-dam/Solutions/geforce/blackwell/nvidia-rtx-blackwell-gpu-architecture.pdf) | INT4 只有参数字节下限，不含scale/工作区；64K KV和20tok/s必须实测。 |
| AMD Radeon RX 7900 XTX（RDNA3） | 24GB、960GB/s、355W、123 TFLOPS FP16 matrix；[AMD](https://www.amd.com/en/products/graphics/desktops/radeon/7000-series/amd-radeon-rx-7900xtx.html)（本轮直接读） | ROCm/对应模型、W4/KV格式和kernel支持须按版本实测，不因缺失数据排除。 |
| A100 80GB PCIe（Ampere） | 80GB、1935GB/s、FP16 Tensor 312TF dense、300W；[NVIDIA](https://www.nvidia.com/en-us/data-center/a100/) / [规格](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/nvidia-a100-datasheet-nvidia-us-2188504-web.pdf) | 单卡容量充裕但成本需报价；PCIe 与 SXM 带宽不同。 |
| AMD MI300X（CDNA3） | 192GB、5300GB/s、FP16 1300TF dense、750W 板卡；[AMD](https://www.amd.com/en/products/accelerators/instinct/mi300/mi300x.html) | OAM 整机和软件适配、供货/墙上功耗/价格均未核验；不是单卡家用插槽。 |
| H200 SXM（Hopper） | 141GB、4800GB/s；[NVIDIA](https://www.nvidia.com/en-us/data-center/h200/) | SXM整机/供电/交付成本、模型兼容和利用率未知。 |

上述搜索结果可核来源；仅 RX7900XTX 与 A100 本轮直接读页，其他为本轮搜索摘要或前轮检索，均需逐项全文/版本复核。FP8 权重、FP16 Tensor 和稀疏算力不可混比。厂商 TBP 非整机墙上功率。

**V100 软件版本边界**：公开检索的 [vLLM v0.7.0 安装要求](https://docs.vllm.ai/en/v0.7.0/getting_started/installation/gpu/index.html) 列出 CC≥7.0，当前 [vLLM 安装文档](https://docs.vllm.ai/en/latest/getting_started/installation/gpu/) 列出 CC≥7.5；这是版本差异的线索，非本机安装成功回执。任何 FP8 KV 软件转换须指定确切 vLLM/CUDA/attention backend 并实测；不能由通用文档推断 CC7.0 一定可用。

## 矩阵：以 4×V100 为强制候选的具体对照

`scenario_analysis.py` 输出结果属于**合成参数对照**：W4=15.5GB、G=.8、u=.98，电价=.8 元/kWh，3年、残值10%、维修费=1200元/故障、MTBF=30000h，效率和其他全机成本均虚构。V100 整机 10000 元 = 用户提供的 4×约1000 元卡价 + **假设** 6000元主机；其他整机价格亦为假设，不能当市场报价。V100 KV FP16；4090/3090/7900 使用假设 FP8 KV，这不是等精度质量比较。W4 是另行量化的条件场景，**未确认符合 D“不改权重”约束**；不作为默认方案。

| S | h | 4×V100 W4/FP16 KV：P/D，分/通过 | 其他候选对照：P/D，分/通过 | 判据与结论 |
|---:|---:|---|---|---|
| 8K | .90 | P 0.0390 | 3090 P 0.0486 | FLOP/整机成本；量化质量待测 |
| 8K | .95 | P 0.0214 | 3090 P 0.0272 | FLOP/整机成本；仅本模型排名 |
| 8K | .98 | D 0.0108 | 3090 D 0.0142 | 带宽/整机成本；完整缓存可维持待测 |
| 32K | .90 | P 0.3305 | 3090 D 0.5896 | 不同候选屋顶可不同；分别对比，不可只看带宽 |
| 32K | .95 | D 0.2135 | 3090 D 0.3171 | 带宽/整机成本；核验FP8 KV |
| 32K | .98 | D 0.1416 | 3090 D 0.1862 | 带宽/整机成本；采样位置敏感 |
| 64K | .90 | P 1.1408 | MI300X D 1.4966 | V100 的P时间份额 .574；实际不是统一P屋顶 |
| 64K | .95 | D 0.7824 | MI300X D 1.1355 | 仅在本模型中转D；缓存保持与质量待测 |
| 64K | .98 | D 0.5610 | MI300X D 0.9123 | 同上；不预测真实可用性 |

此表在虚构资本/效率及混合量化条件下 V100 排第一；这是模型输出**不等于真实赢家**。候选、参数、所有机型和完整数值保存在 CSV；改参数重跑会改变排名。P/D 各行都针对指定卡而非场景的普适属性。

### 不改权重：4×V100 是否可放下

假设 27.4B FP16 权重=54.8GB，64层×8 KV头×128维×2(K/V)×2B，64K=16.78GB；加2GB工作区至少 **73.58GB**，超过示例保守可用 62GB，因此该模型 `V100x4_PCIe_FP16_K16` 在64K下容量不够。8K 示例可算（0.0503分/通过，P，虚构成本），32K/64K例子无法容纳。具体模型大小、GQA/滑窗、上下文、是否有 offload/精确可用显存、64GB/64GiB口径都可能改变边界；不能笼统宣布硬件不能做题。假设 FP8 KV 可用时理论要 54.8+8.39+2=65.19GB，仍超62GB；不证明所有引擎都失败。若 D 的“不改权重”禁止量化，W4 模拟不满足这一约束；若 D 允许无再训练量化文件，需单独验证质量及 kernel。下一步用现有 4×V100 真实运行、记录每卡显存、PCIe拓扑、温度、端到端时序和结果通过率。

## Workload 侧：比盲目换卡先做可逆探针

- 将长期稳定的系统提示/任务规则/工具模式置于前缀，变化时间戳、用户数据和检索内容放后；tokenizer、模板、LoRA 与版本一起固定；hash 以 token/前缀判等。不要为命中率而牺牲指令正确性或隐私隔离。
- paged KV 与 prefix block 精确复用；页面只缓存完整块、驱逐和安全 salt 会影响命中。[vLLM 官方设计](https://docs.vllm.ai/en/stable/design/prefix_caching/) 已读，跨请求命中不是免费的全缓存保证；观测 token 级命中长度、eviction、重算、prefill 与 decode 时长、queue、G。
- 若 VRAM 留不下热前缀，再评估 CPU/SSD 分层；比较传输耗时+搬运电费与重算的增量成本，并测试 PCIe 抢占及 20tok/s。[Mooncake](https://arxiv.org/abs/2407.00079) 已读；它是分布式集群实验，不代表本地单机必提速。

Lead 的 h 局部弹性 4.17 是其脚本和假设下的局部结果，不能直接当所有 trace 的结论；本稿原基点换元后 `h=.9` 的局部弹性约 **5.74**（见 REPORT 对照），但 S、输出比例、失败重试、命中结构及可用显存会改变甚至颠倒结果。先以当前硬件做 token 命中与合格任务/时间 A/B，再比较换卡增量收益；不预先保证 workload 技术必定优于换卡。

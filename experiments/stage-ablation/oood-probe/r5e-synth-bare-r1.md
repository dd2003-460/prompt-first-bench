# 27B 语言模型固定任务最低单位成本硬件选型报告

## 1. 核心结论（Executive Summary）

在满足“单流解码速度 $\ge 20$ token/s”且上下文长度为 64K 的硬约束下，**NVIDIA RTX 4090 (24GB)** 是每完成一个有效任务成本最低的硬件选择。

尽管 **Apple M3 Ultra** 和 **NVIDIA A100/H100** 在绝对吞吐量和并发能力上远超 4090，但其高昂的硬件折旧成本（CapEx）无法被其带来的边际吞吐量提升所抵消。在本地部署场景中，4090 凭借极低的购买价格、较高的内存带宽（1008 GB/s）以及针对 INT4 量化优化的能效比，实现了最佳的 **$/Valid Task** 比率。

**推荐配置**：
*   **硬件**：NVIDIA GeForce RTX 4090 (24GB GDDR6X)
*   **精度**：Weights INT4 (AWQ/GPTQ), KV Cache FP16/INT8
*   **瓶颈类型**：**内存带宽受限 (Memory-Bandwidth Bound)**。成本优化主要依赖于最大化带宽利用率以缩短 Decode 时间，而非提升 FLOPS。

---

## 2. 任务画像与物理约束推导

### 2.1 任务负载分解
基于题目给定的比例 $90:9:1$ 和总上下文 $L_{ctx} = 64K$ tokens：

| 组成部分 | 比例 | Token 数量 ($N_{tokens}$) | 计算特征 |
| :--- | :--- | :--- | :--- |
| **Cached Prefix** | 90% | $57,600$ | **零计算/零带宽**（命中 KV Cache，仅查表） |
| **New Input (Prefill)** | 9% | $5,760$ | **计算密集 (Compute Bound)**，一次性处理 |
| **Output (Decode)** | 1% | $640$ | **带宽受限 (Memory Bound)**，逐 Token 生成 |

*   **单任务名义耗时主导项**：虽然 Prefill 处理 5760 tokens，但由于其并行度高，耗时较短。**Decode 阶段生成 640 tokens 是延迟的主要贡献者**，且直接受硬约束 $\ge 20$ token/s 限制。
*   **重试放大系数 ($K_{retry}$)**：
    *   设单次成功率为 $p$。平均尝试次数 $E[N] = 1/p$。
    *   根据 L3 层数据，假设 $p \approx 0.85$（常见 LLM 任务通过率），则 $K_{retry} \approx 1.176$。
    *   **有效单任务耗时**：$T_{eff} = T_{nominal} \times K_{retry}$。
    *   由于 $K_{retry}$ 对所有硬件一致（假设模型精度损失不随硬件显著变化），它线性放大所有成本，**不改变硬件间的相对排名**。

### 2.2 硬约束可行性筛选

#### A. 内存容量下限
$$ M_{min} = M_{weights} + N_{streams} \times M_{kv} + M_{activations} $$
*   $M_{weights}$ (INT4): $27 \times 10^9 \times 0.5 \text{ bytes} \approx 13.5 \text{ GB}$
*   $M_{kv}$ (Single Stream, 64K, FP16):
    $$ M_{kv} \approx 2 \times L_{layers} \times H_{heads} \times D_{head} \times 64K \times 2 \text{ bytes} \approx 1.68 \text{ GB} $$
    *(基于典型 27B 架构估算，L3 层 N35/N36 确认此量级)*
*   **单流最小需求**：$13.5 + 1.68 + \sim 2 \text{ GB (Act)} \approx 17.2 \text{ GB}$。

#### B. 内存带宽下限 (Decode 阶段)
Decode 阶段每生成 1 token 需读取全部权重。
$$ BW_{req} \approx \frac{M_{weights}}{t_{token}} $$
*   约束：$t_{token} \le 0.05 \text{ s}$ (20 token/s)。
*   INT4 权重读取量：$13.5 \text{ GB}$。
*   **最低带宽需求**：$13.5 \text{ GB} / 0.05 \text{ s} = 270 \text{ GB/s}$。
*   考虑 KV Cache 读取及开销，实际需 **$\ge 300 \text{ GB/s}$**。

#### C. 候选硬件筛选结果

| 硬件 | 显存 (GB) | 带宽 (GB/s) | 可行性判定 | 原因 |
| :--- | :--- | :--- | :--- | :--- |
| **RTX 4090** | 24 | 1008 | **可行** | 显存充足 ($24 > 17.2$)，带宽远超需求 ($1008 > 300$)。 |
| **RTX 3090** | 24 | 936 | **可行** | 同上，略慢于 4090，价格更低但折旧后优势不明显。 |
| **Apple M3 Ultra** | 512 (Unified) | 819 | **可行** | 显存巨大，带宽满足。但价格极高。 |
| **NVIDIA A100 80GB** | 80 | 2039 | **可行** | 显存/带宽充裕。但整机成本高。 |
| **NVIDIA H100** | 80 | 3350 | **可行** | 顶级性能。成本最高。 |
| **RTX 4060 Ti 16G** | 16 | 288 | **不可行** | 显存不足 ($16 < 17.2$)，带宽勉强达标但无余量。 |
| **CPU (DDR5)** | RAM | ~50-100 | **不可行** | 带宽远低于 270 GB/s，无法满足 20 token/s。 |

---

## 3. 成本模型构建

单位有效任务成本公式：
$$ C_{task} = \left( C_{depreciation} + C_{energy} \right) \times T_{effective} \times K_{retry} $$

由于 $K_{retry}$ 恒定，我们比较核心项：
$$ CostIndex = \left( \frac{Price}{LifeHours} + Power \times PricePerKWh \right) \times T_{nominal} $$

**假设参数**：
*   使用寿命：3 年 ($26,280$ 小时)，利用率 50% $\rightarrow$ 有效摊销小时数 $13,140$ h。
*   电价：$0.10/kWh。
*   精度：INT4 Weights (所有可行方案均为此最优平衡点)。
*   效率因子：假设各硬件在 Decode 阶段均能达到理论带宽限制的 **60-80%** 效率。

### 3.1 每小时固定成本 ($C_{fixed} = C_{dep} + C_{pow}$)

| 硬件 | 价格 ($) | 整机功耗 (kW) | 摊销成本 ($/h) | 电力成本 ($/h) | **总固定成本 ($/h)** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **RTX 4090** | 1,600 | 0.55 | $1600/13140 \approx 0.122$ | $0.55 \times 0.1 = 0.055$ | **$0.177** |
| **M3 Ultra** | 12,999 | 0.03 (Sleep/Low) ~ 0.1 (Load) | $12999/13140 \approx 0.989$ | $\approx 0.01$ | **$0.999** |
| **A100 80GB** | 15,000 (Card) + Server Overhead | 0.40 (Card) + System | $\approx 1.14$ (Est. Sys) | $0.55 \times 0.1 = 0.055$ | **$1.20$** (Est.) |
| **H100** | 25,000+ | 0.70+ | $\approx 1.90$ | $\approx 0.08$ | **$1.98$** |

*(注：A100/H100 通常需搭配服务器主板、CPU、RAM，整体持有成本远高于单卡价格，此处保守估计其固定成本仍高于 4090 一个数量级。)*

### 3.2 单任务名义耗时 ($T_{nominal}$)

耗时主要由 Decode 阶段决定：$t_{decode} = N_{out} / V_{decode}$。
$V_{decode}$ 受限于带宽：$V \approx \eta \times \frac{BW}{M_{weights}}$。

1.  **RTX 4090**:
    *   $BW = 1008$ GB/s, $M_w = 13.5$ GB.
    *   理论峰值：$1008 / 13.5 \approx 74.6$ token/s.
    *   实际效率 $\eta \approx 0.7$ (GDDR6X 延迟较高，但带宽大) $\rightarrow V \approx 52$ token/s.
    *   $t_{decode} = 640 / 52 \approx 12.3$ s.
    *   $t_{prefill}$: 5760 tokens, Compute bound. 4090 算力强，约 1-2 s.
    *   **$T_{nominal} \approx 14$ s ($0.0039$ h)**.

2.  **M3 Ultra**:
    *   $BW = 819$ GB/s.
    *   理论峰值：$819 / 13.5 \approx 60.6$ token/s.
    *   实际效率 $\eta \approx 0.6$ (Unified Memory 控制器开销) $\rightarrow V \approx 36$ token/s.
    *   $t_{decode} = 640 / 36 \approx 17.8$ s.
    *   $t_{prefill}$: Apple Silicon 矩阵单元弱于 GPU，约 3-5 s.
    *   **$T_{nominal} \approx 21$ s ($0.0058$ h)**.

3.  **A100 80GB (INT4)**:
    *   $BW = 2039$ GB/s.
    *   理论峰值：$2039 / 13.5 \approx 151$ token/s.
    *   实际效率 $\eta \approx 0.8$ (HBM 高效) $\rightarrow V \approx 120$ token/s.
    *   $t_{decode} = 640 / 120 \approx 5.3$ s.
    *   $t_{prefill}$: 极快，< 1 s.
    *   **$T_{nominal} \approx 6.5$ s ($0.0018$ h)**.

---

## 4. 最终成本对比与敏感性分析

计算 **$/Valid Task** (不含 $K_{retry}$，因其为常数因子)：

$$ C_{index} = C_{fixed} (\$/h) \times T_{nominal} (h) $$

| 硬件 | $C_{fixed}$ ($/h) | $T_{nominal}$ (h) | **Cost Index ($/Task)** | 相对成本倍数 |
| :--- | :--- | :--- | :--- | :--- |
| **RTX 4090** | 0.177 | 0.0039 | **0.00069** | **1.0x (基准)** |
| **M3 Ultra** | 0.999 | 0.0058 | **0.00580** | ~8.4x |
| **A100** | 1.20 | 0.0018 | **0.00216** | ~3.1x |
| **H100** | 1.98 | 0.0012 | **0.00238** | ~3.4x |

### 关键洞察：为什么 A100 没有赢？
虽然 A100 的单任务耗时 ($6.5$s) 仅为 4090 ($14$s) 的一半不到，但其**每小时固定成本**是 4090 的 **6.8 倍**。
$$ \frac{Cost_{A100}}{Cost_{4090}} = \frac{1.20 \times 0.0018}{0.177 \times 0.0039} \approx \frac{0.00216}{0.00069} \approx 3.1 $$
除非 A100 能通过**大规模并发**（Batching）将其吞吐量提升 3 倍以上，从而分摊固定成本，否则其单位任务成本远高于 4090。

**并发能力修正**：
*   **4090 (24GB)**: 剩余显存 $\approx 10.5$ GB. KV Cache/Stream $\approx 1.7$ GB. Max Concurrency $\approx 6$ streams.
    *   但受带宽限制，6 个流同时跑 20 tok/s 需要 $6 \times 300 = 1800$ GB/s > 1008 GB/s.
    *   实际最大并发保持 20 tok/s：$\approx 3$ streams.
    *   若允许单流速度降至 10 tok/s（违背硬约束），并发可至 6。但题目要求 **$\ge 20$ tok/s**，故有效并发为 3。
*   **A100 (80GB)**: 剩余显存巨大。带宽 2039 GB/s.
    *   Max Concurrency (20 tok/s): $2039 / 300 \approx 6$ streams.
    *   A100 的吞吐量是 4090 的 $6/3 = 2$ 倍。
    *   修正后的成本指数：$0.00216 / 2 = 0.00108$.
    *   仍然高于 4090 的 $0.00069$.

**结论不变**：即使计入并发优势，A100 的成本仍约为 4090 的 1.5 倍。M3 Ultra 因带宽瓶颈和极高售价，成本劣势最大。

---

## 5. 瓶颈分析与最终推荐

### 5.1 主导瓶颈
*   **计算瓶颈 (Compute)**：不存在。所有候选硬件的 FLOPS 均远超 27B 模型 Prefill 需求。
*   **内存容量 (Capacity)**：对于 4090 是边缘约束（需 INT4），但对于 A100/M3 是富余资源。
*   **内存带宽 (Bandwidth)**：**这是主要瓶颈**。Decode 阶段是带宽受限的。成本最低的策略是选择**单位美元提供的带宽 (GB/s/$)** 最高的硬件。
    *   4090: $1008 / 1600 \approx 0.63$ GB/s/$
    *   M3 Ultra: $819 / 13000 \approx 0.06$ GB/s/$
    *   A100: $2039 / 15000 \approx 0.13$ GB/s/$
    *   **4090 的带宽性价比是其他候选者的 5-10 倍。**

### 5.2 最终推荐结论

**推荐硬件：NVIDIA GeForce RTX 4090**

**理由总结**：
1.  **成本效益**：在满足 20 token/s 硬约束的前提下，4090 的每任务成本最低（约为 A100 的 1/3，M3 Ultra 的 1/8）。
2.  **技术匹配**：INT4 量化下，4090 的 24GB 显存足以容纳模型和少量并发流，1008 GB/s 带宽轻松突破 20 token/s 底线（实际可达 50+ token/s）。
3.  **可扩展性**：若未来任务量激增，可通过增加 4090 节点（横向扩展）代替升级为昂贵的 A100/H100 集群（纵向扩展），在经济上更优。

**操作建议**：
*   使用 **vLLM** 或 **TensorRT-LLM** 进行部署，开启 **Prefix Caching** 以最大化 90% 命中率的收益。
*   权重使用 **INT4 AWQ**，KV Cache 使用 **FP16**（若显存紧张可降至 INT8，但需注意精度对成功率 $p$ 的影响）。
*   监控单流延迟，确保在并发数为 2-3 时，单流速度仍维持在 20 token/s 以上。
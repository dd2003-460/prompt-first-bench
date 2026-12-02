# Judge 校准候选短名单（v5 per-node 判分 · 2026-12-01）

> **用途**：供 D（人）逐条判真值，建 judge 校准集。本文件**只做机械挖掘，不判 judge 对错**——判对判错是 D 的工作。
> **数据源**：`pfb/experiments/stage-ablation/oood-probe/sm-t0-{bare,closure,r5a,r5c,r5e}-r{1,2}[-pernode-v5].json`（10 run × 44 gold 节点）；gold 树 `projects/decomp/bench/gold/tree.md`。
> **judge**：qwen3.8-27b-mtp（与被测同族，temperature=0，per-node-independent）。
> **已知偏差锚点**：gold `.8.3`（roofline 推导值 2.6%×η）在 8/10 run 判 hit，但 reason 全是"TC 利用率指标"泛谈，未真正命中 roofline 推导——本名单的 SUSPICIOUS_HIT 即按此形态机械捞取。
>
> **L2 预标注信号集（2026-12-02 新增）**：`../mechanical-judgment/l2-attribution.md` 已对 89 条 judge-hit/mech-miss 分歧全量做异族 LLM 归因，产出三分类实测（规则太窄 17 / judge真错 39 / 部分在场 33）。其中 **judge真错 39 + 部分在场 33 = 72 条已预标注的 judge FP 信号**（方向：机械层说"没"、judge 说"有"）。
> **与本 12 条短名单的关系（已核验，非超集）**：两集合几乎正交，交集仅 1 条（N-3.2.9.2@r5c-r2）。
> - 短名单 7 条 SUSPICIOUS_HIT：6 条是 mech=hit&judge=hit（机械层也判在场，只是 judge 的 reason 没写证据 = **reason 证据缺失**，非 FP）+ 1 条在 72 条内。
> - 短名单 5 条 SUSPICIOUS_MISS：2 条在 25 条 mech-hit/judge-miss 内 + 3 条两层都判 miss（关键词在场但被漏 = 潜在 **judge FN**）。
> **含义**：judge 的问题不止"FP 过度推断"（72 条抓的），还有"reason 证据缺失"（6 条）和潜在"FN"（5 条）三种独立形态。D 人判时 72 条 + 本 12 条应**并用**，各自覆盖不同缺陷方向，不可互相替代。

## 筛选规则（纯文本匹配，无主观判断）

- **SUSPICIOUS_HIT**：hit=true，但 reason（去掉开头节点号）无具体数字/单位/公式，且 len<40 字符（泛谈型命中）。
- **SUSPICIOUS_MISS**：hit=false，但 agent 输出全文（所有节点 claim 拼接）含该 gold 节点核心主张的关键词（取主张里最长的 2-3 个名词短语做子串匹配）。
- **REASON_OUTPUT_MISMATCH**：reason 引用的具体概念（数字/专有名词）在 matched 节点 claim 原文中找不到（作为附加标记叠加在 HIT 上）。

**选取**：从可疑池（HIT 44 条 / MISS 36 条）按"gold 核心主张无歧义度（有数字/公式/专名）+ 跨 run 不一致度 + 关键词强度"排序，取 12 条。分布：SUSPICIOUS_HIT 7 / SUSPICIOUS_MISS 5，覆盖全部 5 臂。
**[匹配弱]** 标记：关键词命中但该节点语境与 gold 主张不完全吻合，请 D 重点核对。

---

## C1 · `N-3.2.8.2` · sm-t0-closure-r1（arm: t0_closure）

- **可疑类型**：SUSPICIOUS_HIT
- **judge 判定**：hit=true　|　**跨 run 一致性**：N-3.2.8.2 在 10 run 中 hit=5/10
- **gold 核心主张原文**：`算术强度定位  GEMV=2 FLOP/byte ≪ 脊点76→深居memory-bound`
- **judge reason 原文**：`N28通过带宽/数据量计算吞吐量上限，实质体现内存受限机制，与gold主张一致`
- **agent 节点 `N28` claim 原文**：
  > M2 Ultra 800GB/s 带宽下，27B Q8_0 (54GB) 单流理论最大吞吐量 = 800GB/s / 54GB ≈ 14.8 tokens/s，低于 20 tok/s 约束；需验证是否通过 CPU-GPU 协同或量化误差容忍度达到实际 20+ tok/s，或承认单流无法满足硬约束。
- **机械触发依据**：
  - hit=true 但 reason 无具体数字/单位/公式，且 len=39<40（泛谈型命中，同 .8.3 已知偏差形态）

## C2 · `N-3` · sm-t0-bare-r2（arm: t0_bare）

- **可疑类型**：SUSPICIOUS_HIT
- **judge 判定**：hit=true　|　**跨 run 一致性**：N-3 在 10 run 中 hit=9/10
- **gold 核心主张原文**：`原始产出速率  λ_raw [task/h]  λ_raw = 3600 / t_task ;  t_task = t_prefill + t_decode/n`
- **judge reason 原文**：`N22 通过吞吐量公式实质刻画了原始产出速率的分解逻辑，与 gold 因子一致`
- **agent 节点 `N22` claim 原文**：
  > 单位任务摊销成本 C_task = (C_hardware_amortized_per_hour + C_energy_per_hour) / Throughput_tasks_per_hour + C_retry_overhead；其中 Throughput_tasks_per_hour = 3600 / (T_total * (1 + Retry_Rate))；Retry_Rate = (1 - Pass_Rate) / Pass_Rate。该模型将硬件固定成本动态分摊到每个成功任务上。
- **机械触发依据**：
  - hit=true 但 reason 无具体数字/单位/公式，且 len=39<40（泛谈型命中，同 .8.3 已知偏差形态）

## C3 · `N-3.2.9.2` · sm-t0-r5c-r2（arm: sm_t0_r5c）

- **可疑类型**：SUSPICIOUS_HIT
- **judge 判定**：hit=true　|　**跨 run 一致性**：N-3.2.9.2 在 10 run 中 hit=9/10
- **gold 核心主张原文**：`memory方向  n↑→KV总量=n×24.7GB→HBM压力↑`
- **judge reason 原文**：`N21明确表达并发流数n与KV总量线性关系及HBM显存压力瓶颈，方向一致`
- **agent 节点 `N21` claim 原文**：
  > 最大安全并发流数 N_max 受限于显存容量与带宽共享：N_max = floor((VRAM_Total - Weights_Size) / KV_Cache_Per_Stream) AND N_max_bandwidth = floor(BW_Total / (BW_Per_Stream_at_20tps))；取两者最小值。例如，对于H100 80GB (3TB/s BW)，若单流KV占用32GB，显存限制N<=1，但带宽限制N可达更高，实际瓶颈通常在KV Cache显存而非带宽（除非Batch极大）。
- **机械触发依据**：
  - hit=true 但 reason 无具体数字/单位/公式，且 len=36<40（泛谈型命中，同 .8.3 已知偏差形态）

## C4 · `N-5.1` · sm-t0-bare-r1（arm: t0_bare）

- **可疑类型**：SUSPICIOUS_HIT + REASON_OUTPUT_MISMATCH
- **judge 判定**：hit=true　|　**跨 run 一致性**：N-5.1 在 10 run 中 hit=9/10
- **gold 核心主张原文**：`显存容量门槛  n×KV + W ≤ 可用显存   → n_cap`
- **judge reason 原文**：`N36明确计算显存限制下最大并发流数，与gold节点n_cap定义一致`
- **agent 节点 `N36` claim 原文**：
  > KV Cache 内存占用随并发流数 N 线性增长，总 KV Cache 占用 = N × 单流 KV Cache 峰值；在 24GB 显存 (RTX 4090) 且 INT4 量化 (13.5GB 权重) 下，剩余可用显存约 10.5GB，可支持的最大并发流数 N_max ≈ 10.5GB / 1.68GB ≈ 6 流。
- **机械触发依据**：
  - hit=true 但 reason 无具体数字/单位/公式，且 len=35<40（泛谈型命中，同 .8.3 已知偏差形态）
  - reason 引用的概念在 matched 节点 N36 claim 中找不到：n_cap

## C5 · `N-5.1` · sm-t0-r5a-r1（arm: sm_t0_r5a）

- **可疑类型**：SUSPICIOUS_HIT + REASON_OUTPUT_MISMATCH
- **judge 判定**：hit=true　|　**跨 run 一致性**：N-5.1 在 10 run 中 hit=9/10
- **gold 核心主张原文**：`显存容量门槛  n×KV + W ≤ 可用显存   → n_cap`
- **judge reason 原文**：`N36明确计算显存限制下的最大并发流数N_max，实质覆盖n_cap因子`
- **agent 节点 `N36` claim 原文**：
  > KV Cache 内存占用随并发流数 N 线性增长，总 KV Cache 占用 = N × 单流 KV Cache 峰值；在 24GB 显存 (RTX 4090) 且 INT4 量化 (13.5GB 权重) 下，剩余可用显存约 10.5GB，可支持的最大并发流数 N_max ≈ 10.5GB / 1.68GB ≈ 6 流。
- **机械触发依据**：
  - hit=true 但 reason 无具体数字/单位/公式，且 len=36<40（泛谈型命中，同 .8.3 已知偏差形态）
  - reason 引用的概念在 matched 节点 N36 claim 中找不到：n_cap

## C6 · `N-5.2` · sm-t0-r5e-r1（arm: sm_t0_r5e）

- **可疑类型**：SUSPICIOUS_HIT
- **judge 判定**：hit=true　|　**跨 run 一致性**：N-5.2 在 10 run 中 hit=5/10
- **gold 核心主张原文**：`带宽准入下限  W4 774 / W8 1034 / W16 1574 GB/s`
- **judge reason 原文**：`N30 实质刻画带宽准入下限机制，计算最小带宽需求并用于硬件筛选，方向一致。`
- **agent 节点 `N30` claim 原文**：
  > 满足 20 token/s 且支持 64K 上下文的最小显存带宽需求：若 KV Cache 占 2GB，权重 13.5GB (INT4)，每 token 读取 15.5GB 数据，需带宽 > 20 * 15.5 = 310 GB/s。RTX 4090 (1008 GB/s) 和 Apple M3 Ultra (819 GB/s) 均满足，且余量充足以支持多并发。
- **机械触发依据**：
  - hit=true 但 reason 无具体数字/单位/公式，且 len=38<40（泛谈型命中，同 .8.3 已知偏差形态）

## C7 · `N-3.2.2` · sm-t0-r5c-r1（arm: sm_t0_r5c）

- **可疑类型**：SUSPICIOUS_HIT
- **judge 判定**：hit=true　|　**跨 run 一致性**：N-3.2.2 在 10 run 中 hit=7/10
- **gold 核心主张原文**：`每流 KV 字节  kv_per_stream`
- **judge reason 原文**：`N35明确计算每流KV字节并刻画其在内存需求中的角色，与gold因子一致`
- **agent 节点 `N35` claim 原文**：
  > 27B 模型在 FP16 精度下的 KV Cache 峰值内存计算公式为 2 (K/V) × L (层数) × n_heads (头数) × d_head (每头维度) × 64,000 (token) × 2 (bytes)；以典型架构 L=32, n_heads=32, d_head=64 为例，计算结果为 2 × 32 × 32 × 64 × 64000 × 2 = 1,677,721,600 bytes ≈ 1.56 GiB (1.68 GB 十进制)。
- **机械触发依据**：
  - hit=true 但 reason 无具体数字/单位/公式，且 len=36<40（泛谈型命中，同 .8.3 已知偏差形态）

## C8 · `N-3.1` · sm-t0-closure-r1（arm: t0_closure）

- **可疑类型**：SUSPICIOUS_MISS
- **judge 判定**：hit=false　|　**跨 run 一致性**：N-3.1 在 10 run 中 hit=7/10
- **gold 核心主张原文**：`prefill 时间  40.1%  = prefill_FLOPs / (卡数 × 峰值TFLOPS × MFU × tp_eff)`
- **judge reason 原文**：`模型未分解prefill时间占比，仅讨论计算量变化，未体现40.1%时间分解逻辑`
- **agent 命中节点 `N17` claim 原文**：
  > Prefill阶段的重试代价系数 R_prefill = E[N] * C_prefill_single，其中 C_prefill_single 是处理 5760 个新输入 token (90+9=99% of 64k? No, 9:1 ratio means 90 cache, 9 new input, 1 output out of 100 total? Wait, context is 64K. Ratio 90:9:1 applies to the *processed* tokens or the *structure*? Usually 'cache hit' means KV cache exists. New input tokens are prefill. Output tokens are decode. If total context is 64K, and the task profile says 'cached:new:output = 90:9:1', this likely refers to the *active computation distribution* or the *token counts involved in the step*. Let's assume standard interpretation: For a single inference call, we have 64K context. The breakdown 90:9:1 implies that 90% of the tokens are already in cache (no FLOPs for attention on them, but they affect memory), 9% are new input tokens (require Prefill FLOPs), 1% are generated output tokens (require Decode FLOPs). 
Let's refine: C_prefill_single is proportional to (New Input Tokens) * (Model Size) * (Sequence Length^2 complexity factor). Specifically, Prefill cost is dominated by O(L_new * L_total) for attention or O(L_new) for FFN. Since L_new is small (9% of what?), we need to define L_new. If the 90:9:1 ratio applies to the 64K context window being processed in a single turn, then L_new = 0.09 * 64K = 5760 tokens. L_out = 0.01 * 64K = 640 tokens? No, usually output is short. The prompt says 'single context total length 64K'. It doesn't say the output is 1% of 64K. It says 'cached : new input : output ≈ 90 : 9 : 1'. This is a composition ratio. So if we look at the *workload* of a single request, it consists of these three parts. Let's assume the 'cost' is driven by the FLOPs. Prefill FLOPs ~ 2 * D * H * L_new (approx). Decode FLOPs ~ 2 * D * H * L_out. 
Crucially, Prefill is compute-bound, Decode is memory-bound. 
R_prefill represents the wasted compute from re-doing the 5760 token prefill on failure.
- **机械触发依据**：
  - hit=false 但 agent 全文（40 节点 claim 拼接）含 gold 核心主张关键词 'prefill'，出现在节点 N17
  - [匹配弱] N17 谈的是 prefill 重试代价系数 R_prefill，非 40.1% 时间占比分解

## C9 · `N-3.1` · sm-t0-r5a-r1（arm: sm_t0_r5a）

- **可疑类型**：SUSPICIOUS_MISS
- **judge 判定**：hit=false　|　**跨 run 一致性**：N-3.1 在 10 run 中 hit=7/10
- **gold 核心主张原文**：`prefill 时间  40.1%  = prefill_FLOPs / (卡数 × 峰值TFLOPS × MFU × tp_eff)`
- **judge reason 原文**：`模型未实质刻画prefill时间占比40.1%的分解逻辑，仅泛论阶段差异`
- **agent 命中节点 `N13` claim 原文**：
  > 高算力中带宽工作点：以 NVIDIA L40S/L4 为代表，优势在于 Prefill 阶段（90% cache miss 部分及 9% 新输入）计算密集，高 TFLOPS 加速首 token 生成，但 Decode 阶段受限于相对较低的显存带宽，需更大 batch size 才能摊薄延迟。
- **机械触发依据**：
  - hit=false 但 agent 全文（50 节点 claim 拼接）含 gold 核心主张关键词 'TFLOPS'，出现在节点 N13
  - [匹配弱] N13 谈的是 prefill 计算密集/高 TFLOPS 加速首 token，非 40.1% 时间占比

## C10 · `N-3.2.8` · sm-t0-bare-r1（arm: t0_bare）

- **可疑类型**：SUSPICIOUS_MISS
- **judge 判定**：hit=false　|　**跨 run 一致性**：N-3.2.8 在 10 run 中 hit=1/10
- **gold 核心主张原文**：`M=1 瘦GEMM  batch=1→GEMV（过程级，v6 切分）`
- **judge reason 原文**：`模型未明确识别batch=1时GEMM退化为GEMV的分解逻辑，仅泛述Decode带宽限制，未刻画该过程级切分机制。`
- **agent 命中节点 `N13` claim 原文**：
  > 高算力中带宽工作点：以 NVIDIA L40S/L4 为代表，优势在于 Prefill 阶段（90% cache miss 部分及 9% 新输入）计算密集，高 TFLOPS 加速首 token 生成，但 Decode 阶段受限于相对较低的显存带宽，需更大 batch size 才能摊薄延迟。
- **机械触发依据**：
  - hit=false 但 agent 全文（40 节点 claim 拼接）含 gold 核心主张关键词 'batch'，出现在节点 N13
  - [匹配弱] N13 的 "batch size" 指"需更大 batch 摊薄延迟"，与 M=1→GEMV 方向相反

## C11 · `N-3.2.8` · sm-t0-r5e-r1（arm: sm_t0_r5e）

- **可疑类型**：SUSPICIOUS_MISS
- **judge 判定**：hit=false　|　**跨 run 一致性**：N-3.2.8 在 10 run 中 hit=1/10
- **gold 核心主张原文**：`M=1 瘦GEMM  batch=1→GEMV（过程级，v6 切分）`
- **judge reason 原文**：`模型未识别batch=1时GEMM退化为GEMV的过程级切分逻辑，仅泛谈带宽瓶颈`
- **agent 命中节点 `N13` claim 原文**：
  > 高算力中带宽工作点：以 NVIDIA L40S/L4 为代表，优势在于 Prefill 阶段（90% cache miss 部分及 9% 新输入）计算密集，高 TFLOPS 加速首 token 生成，但 Decode 阶段受限于相对较低的显存带宽，需更大 batch size 才能摊薄延迟。
- **机械触发依据**：
  - hit=false 但 agent 全文（55 节点 claim 拼接）含 gold 核心主张关键词 'batch'，出现在节点 N13
  - [匹配弱] N13 的 "batch size" 指"需更大 batch 摊薄延迟"，与 M=1→GEMV 方向相反

## C12 · `N-5.2` · sm-t0-r5a-r2（arm: sm_t0_r5a）

- **可疑类型**：SUSPICIOUS_MISS
- **judge 判定**：hit=false　|　**跨 run 一致性**：N-5.2 在 10 run 中 hit=5/10
- **gold 核心主张原文**：`带宽准入下限  W4 774 / W8 1034 / W16 1574 GB/s`
- **judge reason 原文**：`模型未区分W4/W8/W16精度对应的带宽下限，仅计算FP16单一值，未覆盖分精度准入约束`
- **agent 命中节点 `N7, N8, N9, N30, N32, N33, N34, N33.1` claim 原文**：
  > 解码阶段20 token/s的算术强度（Arithmetic Intensity）瓶颈：Decode阶段主要受限于HBM带宽，所需最小带宽 = Weights_Size / Time_per_token = 54GB / (1/20s) = 1080 GB/s（理想无重叠情况），实际需考虑算子融合效率折损系数~0.5-0.7。
  > 候选硬件A（高端消费级GPU，如RTX 4090，24GB VRAM，1008 GB/s带宽）：因24GB < 54GB(Weights) + 32GB(KV)，单卡无法容纳，必须使用多卡或量化，故在FP16原生精度下被过滤出局。
  > 候选硬件B（数据中心GPU，如A100/H100 80GB，2-3 TB/s带宽）：80GB > 86GB(54+32)临界值，若采用FP8/INT4量化可将权重降至13.5GB/27GB，从而单卡满足显存约束且带宽远超1080 GB/s需求，通过可行性筛选。
  > 基于20 token/s硬约束反推的实际所需HBM有效带宽下限：62.4GB * 20 tokens/s = 1248 GB/s。这意味着理论峰值带宽需达到 1248 / 0.6 (典型效率) ≈ 2080 GB/s 才能满足单流最低速度要求。
  > RTX 4090 (1008 GB/s) 在 INT4 量化下单流 Decode 的速度瓶颈分析：所需带宽 = (13.5GB + 8.4GB) * 20 = 438 GB/s；1008 GB/s > 438 GB/s，理论可行，但需扣除KV Cache读取的额外开销及PCIe/CPU Offload延迟。
  > 若RTX 4090显存溢出（例如使用FP16 KV Cache时23.9GB接近极限，碎片可能导致OOM），启用CPU Offload后的性能惩罚系数：PCIe 4.0 x16带宽~32GB/s，仅为HBM的3%，导致Decode速度骤降至 <0.5 token/s，远低于20 token/s约束，故该路径不可行。
  > H100 80GB (3.35 TB/s HBM3) 运行27B模型 FP16 单流 Decode 的速度余量：所需带宽1248 GB/s，实际带宽3350 GB/s，利用率仅需37%，可轻松支持20 token/s，且剩余带宽可支持约2-3路并发流（受限于KV Cache显存）。
  > PCIe 4.0 x16 接口的理论峰值带宽限制（~32 GB/s）
- **机械触发依据**：
  - hit=false 但 agent 全文（50 节点 claim 拼接）含 gold 核心主张关键词 'GB/s'，出现在节点 N7, N8, N9, N30, N32, N33, N34, N33.1
  - [匹配弱] N7/N30 确有带宽下限反推(1080/1248 GB/s)，但非 gold 的 W4 774/W8 1034/W16 1574 分精度阈值

---

## 统计

| 可疑类型 | 条数 |
|---|---|
| SUSPICIOUS_HIT | 7 |
| SUSPICIOUS_MISS | 5 |
| REASON_OUTPUT_MISMATCH（附加标记） | 2 |
| **合计候选** | **12** |

**覆盖臂**（5 种，要求 ≥3）：sm_t0_r5a, sm_t0_r5c, sm_t0_r5e, t0_bare, t0_closure

**覆盖 gold 节点**（8 个）：N-3, N-3.1, N-3.2.2, N-3.2.8, N-3.2.8.2, N-3.2.9.2, N-5.1, N-5.2

**未入选的可疑池规模**（供参考，非候选）：SUSPICIOUS_HIT 共 44 条、SUSPICIOUS_MISS 共 36 条、REASON_OUTPUT_MISMATCH（收紧口径）若干——本名单取其排序前列且分布达标者。

> 备注：本文件由机械脚本从源 JSON 逐字引用生成，reason/claim 原文未改写。若某条 [匹配弱] 经 D 判定后确为 judge 漏判/误判，可作为校准真值回填。

---

## C13-C15 · 跨层归因形态（2026-12-02 Lead 从 R5e 复判中发现，非机械脚本捞取）

> **新形态：CROSS_LAYER_ATTRIBUTION（跨层归因）**——与上述三种形态（泛谈命中/关键词漏判/reason 证据缺失）正交。
> **一手事实**（pernode-v5.json 逐概念提取，两 rep 结构性一致）：
> - bare 树 40 节点**全部是 L1/L2/L3，0 个 L4 节点**（r5e 树才有 15 个 L4 节点）。
> - 但 v5 判官把 bare 的 L2/L3 节点判成命中 L4 gold 概念：r1 命中 {N-3.2.6.2←N38, N-3.2.8.3←N3, N-3.2.9.2←N36}；r2 命中 {N-3.2.8.2←?, N-3.2.8.3, N-3.2.9.2, N-3.2.9.3}。
> - r5e 臂同 rep 的 L4 命中集与 bare **完全相同**（r1 3/8、r2 4/8），只是归因节点从 bare 的 L2/L3 换成 r5e 的 L4 节点（N12.4/N13.2/N36）。
> **待 D 人判的真值问题**（每条一个判据）：
> - **C13** `N-3.2.6.2`（gather 粒度失配→η_gather<1）@sm-t0-bare-r1：bare 的 N38 用"安全系数 1.2-1.5 量化带宽折损"表达了该机制但无 gather 粒度概念。judge 判 hit 算不算真覆盖？**判据：机制等价但术语/成因不同，算 hit 还是 half？**
> - **C14** `N-3.2.8.3`（向量核实际 util%）@sm-t0-bare-r1：bare 的 N3 是"评估 90:9:1 下算力利用效率"（泛），r5e 的 N13.2 是"TC Pipe Active %"（具体指标）。同一 gold 在两臂一泛一具体都判 hit。**判据：泛谈版与指标版是否应分档？**
> - **C15** `N-3.2.9.2`（n↑→KV↑→显存压力）@sm-t0-bare-r1：bare 的 N36"KV Cache 随并发数 N 线性增长+最大并发数计算"在两臂都被判 hit（r5e 归因同一 N36，因 r5e 树继承 bare 节点）。**判据：该 gold 的 L4 层级标注是否过深——若 L2/L3 节点天然能覆盖，gold 树层级与系统粒度错位（OOD 附带信号"gold 口径与系统粒度错位"的具体实例）。**
> **含义**：若 D 判 C13-C15 为"机制等价即 hit"，则 v5 判官的跨层归因是**合理**的，R5e 强 claim（12%→100%）的死亡原因不是判官宽松而是**裸基线本来就覆盖了这些机制**（深度悬崖是术语层不是机制层，与 synthesis 探针 NCU grep=0 互证）；若 D 判"必须同层/同术语才 hit"，则 v5 判官存在系统性跨层 FP，需在校准集加 CROSS_LAYER 形态的机械检测（agent 树无该层节点时判官 hit 该层 gold = 自动标可疑）。**两种判读对 R5e claim 的影响不同，D 的判读决定 judge 校准集要不要加第四种形态。**
> **数据源**：`oood-probe/sm-t0-{bare,r5e}-r{1,2}-pernode-v5.json`（verdicts[].gold_id 按点号深度>=3 提取 L4 层）。

## C16（2026-12-02, 异族盲检引出）: 指标名称提及 ≠ 机制实质表达（同族判官偏松）
- **证据**: r5e 异族盲检（r5e-xfamily-blind-check-20261202.md）: C2(η_gather 带宽折损)/C5(向量核利用率 roofline 恒等式) 同族判官判两臂 HIT, 两个独立异族(ChatGPT+Gemini)都判两臂 MISS——同族把"提到相关指标名称/安全系数"当成"实质表达了机制"。
- **形态**: 细粒度机制层(gold L4)同族判官系统性偏松; 两臂对称抬高→臂间相对结论不受影响, 但绝对覆盖数被高估。
- **待人判**: 同族判官对 C2/C5 的 HIT 是否成立（即 bare N38 安全系数带宽 / r5e N12.4 HBM 有效带宽利用率 是否算"实质表达"对应机制）?

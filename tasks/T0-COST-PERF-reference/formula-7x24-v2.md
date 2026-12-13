# origin: ai
# 性价比目标函数 L v2：7×24 连续 batch 推理（并入 arena 01a2702a 发现的两缺陷）
# 日期 2026-12-14 | 基于 2026-12-13 v1 骨架
# 变更：缺陷1(缓存attention不能省) + 缺陷2(共享算力竞争) → 见 arena-baseline-defects-20261214.md

## 0. 相对 v1 的两处修正（arena agent 独立发现，待 T7 交叉验证）

### 修正 A：prefill FLOPs 不能按"新 token 数"简单缩放
v1 假设：90% prefix 命中 → prefill 只对 ~10% token 计算。
修正：命中前缀免**重算 KV**，但每个新 token 仍对**全 seq_len**（含命中前缀）做 QK^T attention。
- FFN 段 FLOPs ∝ 新 token 数（前缀 FFN 已算过，KV 复用）
- Attention 段 FLOPs ∝ 新 token 数 × 全 seq_len（每个新 token 看全部上下文）
- 64K 长上下文时 attention 段 ≫ FFN 段（O(seq) vs O(1) per token），v1 低估 prefill 计算量。

### 修正 B：prefill/decode 共享算力，不是独立两屋顶
v1 假设：P_sustained = min(R_compute, R_bandwidth)（两相独立取低）。
修正：continuous batching 下 prefill 与 decode **同时在同一批卡上跑**，共享 FLOPS 和 HBM 带宽。
- 引入资源分配系数 α ∈ [0,1]：α 的算力/带宽给 prefill，(1−α) 给 decode。
- 联合约束：P_sustained 是 α 的最优分配下的**联合**吞吐，不是简单 min。
- α 由调度策略决定（如 vLLM 的 chunked-prefill 抢占式调度），是**新结构变量**。

## 1. 目标函数（不变）

L(T) = P_sustained(α) / C̄(T)　　[output / $ / hour，越大越好]

## 2. 性能侧 P_sustained（v2：共享资源联合约束）

### 2.1 两相各自的资源需求（per output token）
- **Decode**：每 output token 读全权重 N·b_w bytes（bandwidth-bound），FLOPs ≈ 2N（小，不绑算力）
- **Prefill**：每 input token FFN FLOPs ≈ 2N，attention FLOPs ≈ 4·d·seq_len（长上下文主导）

### 2.2 缓存修正后的 prefill 工作量
设 prefix 命中率 h（h=0.9），上下文长度 S，新 token 数 = (1−h)·S：
```
Prefill_FLOPs_per_task = (1−h)·S · [ 2N(FFN) + 4·d·S(attention, 对全 S) ]
```
（attention 项对全 S 而非 (1−h)S —— 这是修正 A 的核心）

### 2.3 联合吞吐（修正 B）
令 prefill 任务到达率 λ_p（tasks/s，每个 task 含 S 个 input token），decode 流数 B：
```
算力约束:  λ_p · Prefill_FLOPs_per_task / S  +  B · 2N  ≤  α·FLOPS_eff   (prefill 摊到每 input token + decode)
带宽约束:  B · N·b_w  ≤  (1−α)·BW_eff        (decode 读权重)
          + KV 读写流量 ≤ 共享带宽余量
```
P_sustained（output tokens/s）= B · μ，其中 μ（每流 decode 速率）由上述耦合约束解出：
```
μ = min over α ∈ [0,1] 满足算力约束的  [ (1−α)·BW_eff / (N·b_w) ]
```
**极限情形**：
- prefill 轻（h→1 或 S 短）→ α→0 → 退回 v1 的 decode 带宽屋顶
- prefill 重（h→0 或 S 长）→ α→大 → 算力被 prefill 吃掉，decode 带宽屋顶下移
- **最优 α = 让两约束同时紧的点**（互补松弛），一般 α* < 1

### 2.4 B_max（VRAM 约束，不变）
```
B_max = floor( (VRAM_total − N·b_w − overhead) / (kv_per_token · S) )
kv_per_token = 2 · n_layers · d_kv · b_kv
```

## 3. 成本侧 C̄(T)（不变，v1 已完整）
```
C̄(T) = (CapEx − Residual(T))/T + P_draw(ρ)·$/kWh + (1/MTBF)·(c_repair + c_downtime)
```
7×24 下能耗项主导（电费常 > 摊销卡价）。

## 4. 基础变量全集（v2：21 个）

**性能组（10）**：N, d, FLOPS_peak, MFU, HBM_BW, BE, b_w, VRAM_total, S(seq_len), h(prefix命中率)
**成本组（9）**：CapEx, Residual(T), P_idle, P_peak, ρ, $/kWh, MTBF, c_repair, c_downtime
**结构参数（2）**：T(持有期), α*(最优资源分配，由调度策略+负载决定)

（相对 v1 的 18 个：+d(模型维度)、+h(命中率)、+α*(联合约束)，−B_target(被 α 和 B_max 取代)）

## 5. 可推导 vs 需外查（v2）

| 变量 | 可推导 | 需外查 |
|------|--------|--------|
| N, d, n_layers, d_kv, FLOPS_peak, HBM_BW, VRAM_total | 模型卡+datasheet | 厂商官网/模型卡 |
| MFU, BE | 不可推 | 实测/vLLM bench/SemiAnalysis |
| h(命中率) | 不可推（workload 依赖） | 实测 trace |
| α*(最优分配) | 半推（给定调度策略可解） | 调度器实测 |
| P_idle, P_peak | 部分推(TDP) | 实测功耗 |
| $/kWh, Residual, MTBF, c_repair, c_downtime | 不可推 | 电价表/二手市场/SLA/维修报价 |

## 6. 紧凑极限（7×24, decode 主导, prefill 轻）
h→高 且 S 不长时 α*→0，退回 v1 紧凑式：
L ≈ [B·BW_eff/(N·b_w)] / [P_draw·$/kWh + (CapEx−Residual)/T]
→ 性价比 ∝ 带宽能效(tokens/J)，卡价只进摊销。
**但长上下文(64K)+低命中(h 低)时 α* 显著 > 0，紧凑式失效，必须用 §2.3 联合约束**——这是 v2 相对 v1 的实质推进。

## 7. 下一步
- T5：对 21 变量做敏感性分析（弹性 = ∂lnL/∂lnx），见 sensitivity-analysis.py
- T7：修正 A/B 两条 + 24 个 ③ 类数值 → xcheck-requests 攒批，Lead 代跑 Gemini+battle

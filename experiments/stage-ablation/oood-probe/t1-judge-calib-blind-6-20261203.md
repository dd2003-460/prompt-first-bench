# T1 judge 校准集 · 人判盲评材料（6 分歧节点）

来源：两次独立 LLM 重判（sub vs Lead）在以下 6 个 gold 节点上判法相反，其余 38 节点一致。
任务：逐节点判 **模型树是否实质刻画了该 gold 因子**（hit/miss），只依据下方候选 claim 文本。
候选 = 与 gold 文本 token 重叠 top-3 的模型节点（可能都不沾边——那就是 miss）。
判完把答案填进每节末尾的 `判定:` 行，交回即可。

---

## Q1 · N-3.2
**gold 定义**：decode 时间         59.9%                       ★F-A    split 

- 候选[N1]: 可行性约束边界：定义显存容量上限（模型权重+KV Cache大小）与最小解码速度下限，作为筛选候选硬件的硬性过滤门。
- 候选[N4]: 系统级效率损耗：评估并发流调度、批处理（Batching）策略、内存碎片及软件栈开销导致的实际吞吐量偏离理论峰值的程度。
- 候选[N5]: 可靠性与重试成本：分析模型输出错误率对总期望能耗的影响，将单次尝试成本放大为每成功任务的有效成本。

判定: ____（hit/miss）  理由: ____

---

## Q2 · N-3.2.2
**gold 定义**：每流 KV 字节   kv_per_stream .20  B7 2.0x  leaf S-b  ★ 2倍分歧 

- 候选[N2]: 能耗-算力映射结构：建立不同硬件架构（CPU/GPU/NPU等）在Prefill（计算密集）与Decode（带宽密集）阶段的功耗-吞吐量关系模型。
- 候选[N6]: 经济成本换算基准：确定不同硬件平台的单位能量价格（$/kWh）及折旧/摊销因素，将物理能耗标准化为可比的经济成本指标。
- 候选[N13]: GPU架构Prefill阶段功耗模型：P_prefill = α_flops × FLOPS_required + P_idle，α_flops为能效比(J/FLOP)

判定: ____（hit/miss）  理由: ____

---

## Q3 · N-3.2.6.2
**gold 定义**：η_gather 有效带宽折损  gather→η_gather<1  ■measurement（校准.6.1） 

- 候选[N1]: 可行性约束边界：定义显存容量上限（模型权重+KV Cache大小）与最小解码速度下限，作为筛选候选硬件的硬性过滤门。
- 候选[N7]: FP16精度下27B模型权重显存占用约为54GB（计算式：27×10⁹ × 2 bytes）
- 候选[N8]: 单流64K上下文KV Cache显存占用计算公式为 C_kv = 2 × n_layers × n_kv_heads × d_head × ctx_len × bytes_per_elem，需代入具体模型架构参数

判定: ____（hit/miss）  理由: ____

---

## Q4 · N-3.2.8.3
**gold 定义**：向量核利用率  util=(AI/ridge)×η=(2/76)×η≈2.6%×η  S-a  可推导（roofline 恒等式；η=1→2.6%, η=0.6→1.6%, η=0.8→2.1%；参数层残差=η 有效带宽） 

- 候选[N15.1]: SM Active Cycles vs. Total Clock Cycles (SM Occupancy/Utilization)
- 候选[N15.2]: Memory Throughput vs. Peak Bandwidth (DRAM Utilization)
- 候选[N15.3]: Instruction Mix Ratio (Tensor Core Ops vs. Non-Tensor Ops)

判定: ____（hit/miss）  理由: ____

---

## Q5 · N-5.1
**gold 定义**：显存容量门槛   n×KV + W ≤ 可用显存   → n_cap            leaf S-a 

- 候选[N13]: GPU架构Prefill阶段功耗模型：P_prefill = α_flops × FLOPS_required + P_idle，α_flops为能效比(J/FLOP)
- 候选[N14]: GPU架构Decode阶段功耗模型：P_decode = β_bw × BW_utilized + P_idle，β_bw为单位带宽能耗(J/GB)
- 候选[N15]: 典型消费级GPU（RTX 4090）Prefill能效比α_flops≈0.00005 J/FLOP，Decode单位带宽能耗β_bw≈0.001 J/GB

判定: ____（hit/miss）  理由: ____

---

## Q6 · N-5.2
**gold 定义**：带宽准入下限   W4 774 / W8 1034 / W16 1574 GB/s         leaf S-a 

- 候选[N4]: 系统级效率损耗：评估并发流调度、批处理（Batching）策略、内存碎片及软件栈开销导致的实际吞吐量偏离理论峰值的程度。
- 候选[N5]: 可靠性与重试成本：分析模型输出错误率对总期望能耗的影响，将单次尝试成本放大为每成功任务的有效成本。
- 候选[N13]: GPU架构Prefill阶段功耗模型：P_prefill = α_flops × FLOPS_required + P_idle，α_flops为能效比(J/FLOP)

判定: ____（hit/miss）  理由: ____

---


material_sha256_prefix: 5c9a0697b84e

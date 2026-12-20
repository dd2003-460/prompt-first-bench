# 域事实速查卡（KB）— GPU 推理成本分解

> 用途：分解时注入 prompt 的参考事实。不是答案树，是"资深 GPU 工程师应该知道但模型不一定记得"的领域常识。
> 原则：只放公开可查的硬件规格/物理机制/工程经验，不放本题的分解结构或计算值。
> 来源：NVIDIA 公开规格、GPU 可靠性工程文献、推理引擎社区共识。

## 硬件微架构事实

- **GEMM→GEMV 退化**：batch=1 时矩阵乘退化为矩阵-向量乘（GEMV），算术强度骤降（~2 FLOP/byte vs ridge point ~100+），深度 memory-bound。
- **cuBLAS 路由**：M=1 时 cuBLAS 路由到 CUDA 向量核（vector cores），不走 Tensor Core。TC 需要 M≥8（FP16）或 M≥16（INT8）才能利用。
- **Roofline 恒等式**：util = min(1, AI / ridge_AI) × η，其中 AI=算术强度(FLOP/byte)，ridge_AI=BW/2×FLOPS（屋顶线拐点），η=有效带宽利用率。
- **非 GEMM 算子开销**：softmax、layernorm、residual add 等不走 TC，每次操作触发 HBM 读写往返，小 batch 时 kernel launch 开销占比显著。
- **Prefill vs Decode**：Prefill（大 M）compute-bound，Decode（小 M）memory-bound。batch 增大→GEMM 加厚→TC 利用率上升（compute 方向）；同时 KV cache 总量线性增长（memory 方向）。最优 batch = 两方向 trade-off 交叉点。

## GPU 可靠性事实

- **浴盆曲线**：GPU 失效率随时间呈 U 形——早期故障（infant mortality）→ 随机故障（constant λ）→ 磨损期（wear-out，λ 上升）。
- **磨损期 Weibull**：>24 个月后失效率遵循 Weibull 分布（β>1），累积损伤驱动。
- **材料退化机制**：热循环疲劳（CTE 失配→焊点裂纹）、电迁移（Cu interconnect 离子漂移）、电压应力（TDDB 时间依赖介电击穿）。
- **累积损伤模型**：D(t) = Σ d_i（各机制贡献），当 D(t) ≥ D_crit 时故障概率跳升。D_crit 是材料/工艺特定的阈值，公开数据极少（主要靠仿真或厂商内部标定）。
- **消费卡 vs 数据中心卡**：消费卡年故障率 ~5%，数据中心卡 ~1-2%。散热设计差异是主因（消费卡风道短、无冗余风扇）。
- **热节流**：GPU 温度超过 Tj_max 时降频（thermal throttling），实际算力低于标称值。数据中心环境温度控制（<25°C 进风）直接影响有效算力。

## 成本结构事实

- **TCO 分解**：总拥有成本 = 一次性（硬件采购摊销 + 部署）+ 持续性（电力 + 冷却 + 运维 + 故障替换）。
- **电力成本**：PUE（数据中心能效比）通常 1.2-2.0，实际 IT 负载功耗 = 标称 TDP × 利用率 × PUE。
- **摊销**：硬件寿命通常 3-5 年（数据中心），直线摊销或按实际使用量摊销。
- **故障成本**：年故障率 × 替换成本 × 停机损失。消费卡 MTBF ~2-3 年，数据中心卡 ~5-7 年。

## 推理引擎事实

- **KV cache**：每 token 的 KV 占用 = 2 × n_layers × n_heads × head_dim × bytes_per_param。batch 增大→KV 总量线性增长→显存压力。
- **Prefix cache**：共享前缀（system prompt）可缓存复用，命中率 90% 时计算量减少 ~99%。
- **量化**：W4/W8 降低显存占用和带宽需求，但引入精度损失。W4 带宽准入下限 ~774 GB/s（GA104）。
- **TP（张量并行）**：多卡 TP 降低单卡显存压力，但引入 all-reduce 通信开销。tp_eff < 1 反映通信损耗。

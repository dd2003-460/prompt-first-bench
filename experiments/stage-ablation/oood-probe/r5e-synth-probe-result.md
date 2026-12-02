# R5e synthesis 探针结果

# origin: ai · 2026-12-02 · 任务卡 r5e-synth-probe-taskcard.md（重派版 3/2）

## 运行状态
- 脚本：`oood-probe/r5e-synth-probe.py`（任务卡【脚本】逐字复制，diff 校验 VERBATIM_OK）
- 6 次 LLM 调用全部成功，无 connection 错误，无重试触发。全程 ~7min（8787 当时不挤）。
- 日志：`oood-probe/r5e-synth-probe.log`（DONE, exit 0）
- 产物：
  - `oood-probe/r5e-synth-bare-r1.md`（7470c）
  - `oood-probe/r5e-synth-r5e-r1.md`（7942c）

## 两棵最终 bottleneck 结论

### bare（40 节点，无 L4 诊断层）
**结论：内存带宽受限（Memory-Bandwidth Bound）是主导瓶颈。**
原文引用（§5.1 主导瓶颈）：
> **内存带宽 (Bandwidth)**：**这是主要瓶颈**。Decode 阶段是带宽受限的。成本最低的策略是选择**单位美元提供的带宽 (GB/s/$)** 最高的硬件。

另 §1 推荐配置处："**瓶颈类型**：**内存带宽受限 (Memory-Bandwidth Bound)**。成本优化主要依赖于最大化带宽利用率以缩短 Decode 时间，而非提升 FLOPS。"

### r5e（55 节点，含 15 个 L4 诊断节点）
**结论：显存容量（Memory Capacity）是主导瓶颈，带宽"部分是"但未成为并发限制因素。**
原文引用（§5.1 瓶颈类型判定）：
> **容量瓶颈 (Capacity-Bound)?** **是 (主导瓶颈)**。
> 在 24GB 显存的 4090 上，INT4 权重占 13.5GB，剩余空间仅够支持 **~6 路并发** 的 64K 上下文 KV Cache。并发数 $N_{max}$ 直接决定了吞吐量 $R_{eff}$。因此，**显存容量**是限制单位成本的主要硬件瓶颈。

同节对带宽的判定："**带宽瓶颈 (Memory-Bound)?** **部分是**。Decode 阶段受限于带宽，决定了单流速度上限。但 4090 的 1008 GB/s 带宽远超 20 tok/s 的需求，因此带宽未成为**并发**的限制因素。"

## 是否一致
**推荐硬件一致（都是 RTX 4090 INT4），但 bottleneck 类型判定相反：bare=带宽主导，r5e=容量主导。**

按任务卡判据：深度（15 个 L4 诊断节点）**改变了**最终 bottleneck 结论 → 该信号支持 claim 保留（深度改变了结论，不是无差别加深）。

注意区分两层：
- 硬件推荐（4090）：两棵一致，深度没改这个。
- bottleneck 归因（带宽 vs 容量）：两棵相反。r5e 的答案把"瓶颈"从 decode 阶段的物理机制（带宽）转移到了成本模型的约束维度（容量→并发数→吞吐→$/task）。这更像是 L4 诊断节点引入了并发/KV 容量视角后，"瓶颈"一词的所指发生了漂移（机制瓶颈 vs 经济性约束），而非同一问题上的实质反转。判读时建议按"bottleneck 定义域不同"处理，而不是简单的"深度改结论"。

## NCU 诊断维度是否进 r5e 答案
**否，全部缺席。** 逐项 grep r5e-synth-r5e-r1.md：Tensor Core / L2 命中率 / HBM 带宽 / Launch Gap / SM 占用（含 occupancy、NCU 字样）均为 0 命中。r5e 答案的"瓶颈分析"停留在宏观资源层（容量/带宽/计算三分类），15 个 L4 诊断节点的内容没有以 NCU 微观维度形式渗透进最终答案。

## 附带观察
- 两棵答案的推导链、数值口径不同（bare 用 η 效率因子估 decode 速度；r5e 用并发流数估吞吐），单位成本数值也不同（bare: $0.00069/task；r5e: $0.00034/task），量级差 ~2.4x，源于 r5e 计入了 6 路并发摊薄而 bare 按单流+有限并发修正。这本身也说明 L4 层改变了成本建模路径，不只是 bottleneck 标签。
- 单次探针（r1），无重复采样；bottleneck 反转可能是温度 0.7 下的单次波动，判 claim 时建议与更多 seed 交叉。

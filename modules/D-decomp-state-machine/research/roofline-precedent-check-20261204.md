# Roofline 先例交叉验证（2026-12-04）

**为什么查**：T20 方向的核心论断——"硬件无关的计算结构（公式/层级）只出现一次，每个硬件只是代入不同参数（屋顶线），不该 per-SKU 复制子树"——需要一个领域先例背书。这是 Lead 的方向判断（sub 无网络），走 ego-browser 已登录通道交叉验证。

**问题**（两源同问，轻改写）：Roofline 模型是否是 AI 推理性能建模的标准框架，把硬件无关的计算结构（算术强度、memory-bound vs compute-bound 区间）与 per-hardware 参数（峰值带宽、峰值 FLOPS、脊点）分开？即同一套解析结构跨 GPU 复用，每个硬件只是不同的屋顶线，而非每 SKU 一套模型？

## 源 1：ChatGPT（chatgpt.com，已登录）
**答**：是的，标准框架。一般不需要为每个 GPU SKU 建独立解析模型——保留同一计算结构，对不同硬件屋顶线求值。
- 硬件无关：算术强度(AI)、运算强度(OI)、FLOP/op、访存模式、workload。
- 硬件相关：峰值 FLOPS、峰值带宽、由此决定的脊点 I_ridge = P_peak/BW_peak。
- 核心方程 P_attainable = min(P_peak, BW_peak × AI)。
- 同一 workload 可在 GPU A 上 memory-bound、GPU B 上 compute-bound（峰值比不同）。
- **重要限定**：Roofline 在 workload 表征层硬件无关，不在实际执行层——不同 GPU 还有 cache 层级/有效带宽、访存粒度、Tensor Core、kernel 效率、occupancy、launch 开销、多卡通信的差异。更准确表述 = **一个 workload 模型 + 硬件特定屋顶线参数 + 架构特定效率修正**。对 LLM 推理是有用的 first-order 框架，但基础 Roofline 不能完整预测端到端 token 延迟。
- 原始引用：Williams, Waterman & Patterson, "Roofline: An Insightful Visual Performance Model for Multicore Architectures", CACM 2009。

## 源 2：Perplexity（perplexity.ai，已登录，15 来源）
**答**：你的表述基本正确——**一个可复用的 roofline 结构，per-SKU 硬件参数定义每个 GPU 各自的屋顶线**。
- 同一 roofline 解析模板适用于 A100/H100/L4/AMD GPU/TPU；换硬件改变的是屋顶线参数和脊点，不是底层模型。
- NVIDIA 明确用这个框架做 AI co-design，模型被描述为架构无关、适用 CPU/GPU/TPU。
- **重要限定**："标准框架"应读作标准 first-order/bounding 框架，不是单一通用预测器。真实 GPU 推理还依赖 kernel 效率、cache 层级、occupancy、launch 开销、Tensor Core 利用率、精度、batch、通信、prefill vs decode；**分层 Roofline 变体（hierarchical Roofline）跨 cache 层级扩展基础模型**以处理部分效应。
- 例：小 batch LLM decode 常 memory-bound（每 token 读权重），大 batch prefill 随 AI 上升变 compute-bound——同一解析结构解释两者，只有硬件屋顶线和 workload 强度不同。
- 来源含 developer.nvidia（NVIDIA 官方）、docs.nersc 等 15 条。

## 一致性判决
**两源一致（high conf）**：D 的直觉有领域先例支撑——通用结构（公式/层级/机制）只出现一次，实例化是参数代入不是结构复制。
**两源共同的限定（必须带上，不能只报利好）**：Roofline 是 **first-order/bounding** 框架，不是完整预测器。cache 层级、kernel 效率、occupancy 等是**架构特定修正项**——这些修正项本身是硬件相关的，但它们是**叠加在共享结构上的修正因子**，不是"每硬件一套独立结构"。

## 给 T20 的结论（可直接用）
1. **方向正当性**：T20 的"硬件=准入叶子 + 代入行，递归只走过程轴"与 Roofline 范式同构——workload 结构共享，硬件是参数代入。D 的 cache/SRAM 层级通用性直觉 = hierarchical Roofline 跨 cache 层级的扩展，领域内有名有姓（不是 AI 臆造）。
2. **M 规则的领域对应**：per-SKU 兄弟归并成"每卡一行工作点表"= 把"同一 workload 模型代入 N 个屋顶线参数"表达成表格，而非 N 棵子树。
3. **验收判据④的理论锚**：通用公式指纹重复检测（同一公式 ≥2 次且各带子树 = 结构被实例化）对应 Roofline 的"同一解析模板不应 per-SKU 重建"。
4. **不能过度声称**：T20 产物是 first-order 结构分解，不是端到端延迟预测器。汇报时不得把"结构对了"说成"能预测性能了"——cache 层级/kernel 效率这些架构修正项是 next-order 项，T20 不承诺它们。

## 给 worker 的即用结论
- 方向：✅ 正当（两源 high conf，NVIDIA 官方背书）。
- 边界：first-order 框架，不承诺端到端预测。
- 落点：T20 验收判据④（公式指纹重复）有理论锚；M 规则（per-SKU 归并）= 表格化代入。

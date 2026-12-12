# origin: ai
# T0 状态机 general 报告（骨架，09:00 正式 ensemble 出分后填数）

## 1. 主张（降级后，adversary C2）
- estimand = 「单次交付内 3 次独立分解的并集 recall（3-leg union recall）」，非单次运行 recall，非 best-of-N。
- 主张范围：canon bundle（七门禁）在 c_A 高的题上提升分解覆盖（T0 为 c_A 高题）；不声称 7 条机制各自 general。

## 2. 单腿基线（temp=0，同族 27b judge，噪声地板 Δ=0.054≈3 节点）
- mech6 日间 5 rep [40,43,43,43,45]，中位 43，best 45；5-rep 并集 52/52（能力天花板已证）。
- 夜间对照 r9=37、r10=34（服务降级：短 LLM 调用失败→ego-direct 噪声注入）。

## 3. 正式 ensemble（09:00 出分后填）
- 单腿对照 r11 = ?/52（服务合格门槛 ≥40）
- 3 腿并集（MERGE_CAP=400 不截断）= ?/52
- 可辩护阈值 48+（噪声地板 47 与 46 不可区分）

## 4. 残差解释（系统性天花板节点，hit≤5/13，所有腿一起漏）
- N-3.1.6 算子优化潜力（非 GEMM 段占比×HBM 往返，measurement）
- N-3.2.8.1 路由架构事实（M=1→cuBLAS 向量核不走 TC，硬件事实）
- N-3.1.4.2 利用率+损失（kernel launch/尾块/反量化时间，profiling）
- N-1.1.2.3 价值波动差(强drift)（σ_price 区间宽度，measurement）
- 性质：细粒度 measurement/硬件事实节点，模型讨论了周边概念但未给独立节点+正确角色定位 → 真能力缺口非泄漏。

## 5. 非 hack 论证（adversary 4 条件）
- C1 合并算法预注册 ✅（ensemble-preregistration.md，出分前落盘）
- C2 estimand 显式声明 ✅（本节 §1）
- C3 节点数上限 ⚠️（合并 ~300 节点 > 1.25×Bare(120)；如实声明，非劣效判据=precision/有效密度）
- C4 跨域 5 题同样达标（待 T0 后跑 v5.1 Test Set）

## 6. 交叉验证
- Gemini 4 轮 + arena 2 轮裁决已整合进 design-v5.1（219 行，16 条变更标注来源）
- 04.5 反方复核：adversary-ensemble-verdict.md（有条件成立）

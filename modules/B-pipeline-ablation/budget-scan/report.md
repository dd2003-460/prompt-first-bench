# origin: ai
# budget-scan 报告 — 结论 + 证据指针

1. **P2 成立：停止机制是 rep 间变量**——重跑批 300 档 r1 撞 depth-wall（252 节点）而 r2/r3 撞 budget-wall（300 节点）；原批"300 档 realized=budget"不是稳健属性，是 cache 共享展开路径的产物。指针：data/q6-budget-scan-rerun/r3_verdict.txt + rerun-notes.md（置信度：高，停止原因字段直接可读）。
2. **metacog 均值偏移**：重跑批 2/3 点 > 原批 max（0.2536/0.3310 vs 原 max 0.2227）——原批 metacog 曲线受 cache 污染。指针：r3_verdict.txt §2（置信度：中，n=3 重跑）。
3. **断点重算：true_optimal_bp=475（ss 0.09848），bp_475 F=2.884 p=0.0739**——内部最优存在但未过 0.05 显著线。指针：data/gpu-30pt-breakpoint-recompute-20261124.json（置信度：中，n=30 era-matched）。
4. **阈值形状稳健性：thr=0.7 时 bin 均值单调性 false**（0.24/0.37/0.39/0.36）——曲线形状对阈值敏感。指针：data/threshold-shape-robustness-20261124.json（置信度：中）。
5. **gap-检索耦合：cor(gap,retrieval)=+0.029 / cor(gap,post_acc)=+0.064，均 ns（n=15, GPU 单域单 era）**——D 的 AGI 定义 (a)→(b) 耦合在该样本下未检出。指针：research/gap-retrieval-coupling.py docstring（存储计算，可复跑）（置信度：中，ns 结果 + 单域）。
6. **metacog 断点诊断：post_acc≈0 根因是质询-修复环全断**（rework 46 节点救回 0/46，search degraded 65%），不是网络问题。指针：research/metacog-loop-design-20261122.md（置信度：高，budget-150-r1 逐节点可复核）。

## 素材缺口
- P3 的嵌入模型替换下峰位置对照未在此列文件内汇总结论（原始数据在 embedding-model-robustness json）。

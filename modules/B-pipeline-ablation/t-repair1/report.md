# origin: ai
# t-repair1 报告 — 结论 + 证据指针

| 臂 | repair_rate | ci95 | per-rep |
|---|---|---|---|
| baseline | 0.0518 (193/10) | [0.0259, 0.0829] | 0.060/0.039/0.061 |
| fixA | 0.0342 (234/8) | [0.0128, 0.0598] | 0.048/0.012/0.046 |
| fixB | 0.0556 (162/9) | [0.0247, 0.0926] | 0.044/0.138/0.031 |
| fixAB | 0.0161 (186/3) | [0.0000, 0.0376] | 0.013/0.021/0.017 |

1. **P-B：fixB 0.0556 > corpus 基线 0.037 数值成立，但与同 seed baseline 臂 0.0518 相比 TOST 等价（delta=+0.0037）——无实质增益**。指针：data/t-repair1/t-repair1-analysis.json predictions.P-B（置信度：中，fixB rep_spread=0.107 过大，方向读法降权）。
2. **P-A 不可测**（Q6 域 value_mismatch 分母=0）；间接观察 fixA angle 事件修复率 0.0313 低于 baseline 0.0518。指针：predictions.P-A.indirect（置信度：低，间接推断）。
3. **Fix-AB 组合最差（0.0161）**，per-rep 方向一致偏低——组合无叠加收益。指针：arms.fixAB（置信度：中）。
4. **总体：两类修复在 Q6 域均未带来可证净收益，baseline rework-as-is 已是局部最优**。指针：analysis.json caveats 三条（置信度：中）。

## 素材缺口
- P-A 的 gpu 域补臂未执行（testable=false）；无 per-node 明细落盘（只有聚合计数）。

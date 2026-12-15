# origin: ai · 2026-12-01 · Q1 派发前对齐检查（PREFLIGHT.md 规程）

```
qid: Q1 (H100 PCIe vs SXM)
三轴: 题面=硬件变体(同代GPU两封装, 变量=算力/带宽/互联) / gold=吞吐差来源的物理量(TFLOPS/TB/s/互联带宽) / 判官=节点主张覆盖(per-node judge)
结论: PASS（三轴同域=硬件物理；Q3 的反面案例——Q3 题面软件/gold 硬件才 BLOCK）
```

gold 升级：gold-facts.md（事实表）→ gold-gpu-h100-pcie-sxm/tree.md（22 节点树，5 黑盒，F13 正交自检 6 对全 PASS）。
gold-facts.md 保留为锚点明细（树内引用），不删。

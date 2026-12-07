# origin: ai
# g1-large-sample 报告 — 结论 + 证据指针

1. **S0 基线：nat coverage 0.600±0.205，soc 0.957±0.075（各 n=30）**——P1 成立（差距 35.7pp）。指针：reports/G1-large-sample-report.md（置信度：高，n=30 + 交叉验证 A3 pilot 0.611≈prod 0.600）。
2. **A3/A4 三臂对比表当时未补完**（报告中 §3 标"运行中"）。指针：同上（置信度：—，素材缺口）。
3. 后续收口见 B 侧 production-final-report（三 lever 180 run 全量：输出端检查规则无效、过程示范弱正向不显著、知识型断点两者都救不了）。指针：../B-pipeline-ablation/research/production-final-report.md（置信度：中，同族 judge caveat）。

## 素材缺口
- 本单元报告停在 S0 基线节；A3/A4 的 n=30 最终对比表在本 module 无落盘（在 B 侧 production-final 收口）。

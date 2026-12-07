# origin: ai
# t23-hetero-judge 报告 — 结论 + 证据指针

1. **gold 可达但 S2+ 臂在断网环境下运行——调研阶段名存实亡；三层故障按因果链排列，检索层是根因**（S2/S3 sources 字段实测为空/极少）。指针：reports/T23-gold-gap-diagnosis.md（置信度：高，sources 字段可直接复核）。
2. **异族通道 2026-11-05 双双阻塞**：arena=reCAPTCHA Enterprise 持续触发（IP/会话级）；本地 GLM-4.7-Flash=推理死循环（简单事实核查烧完 2000 token）。恢复方案已登记。指针：research/T23-hetero-judge-blocker.md（置信度：高，状态记录带时间点）。
3. **semi-hetero（Qwen2.5-7B）per-arm 分与同族 27b 并存**：S0 0.855 / S1 0.896 / S2 0.847 / S3 0.915（n 极小，仅方向参考）。指针：research/T23-semihetero-analysis.md（置信度：低，非真异源 conf cap 0.5 + n≤6/臂）。

## 素材缺口
- 检索通道恢复后的重跑对比从未执行（P1 未验证）。

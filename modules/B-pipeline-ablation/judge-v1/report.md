# origin: ai
# judge-v1 报告 — 结论 + 证据指针

1. **MAGNET 伪影确诊并修复**：MAGNET_LIMIT=3 是二元清零开关（≥3 命中 → unit 整个剔除），导致 401 节点树 cov=0.0 < 316 节点树 0.222 的方向反转；修复后 cov 重算。指针：research/judge-v1-magnet-artifact-20261123.md（置信度：高，代码级根因）。
2. **权重敏感性：峰在 150 对 0.5/0.5 与纯 depth 稳健，纯 cov 下 150/300 平**——finding 3 不完全是权重人造产物，但纯 cov 口径下峰不尖锐。指针：research/judge-v1-weight-ablation-20261123.md（置信度：中，n_nodes 匹配后 n=2@719 档）。
3. **L4 结论层首测：严格口径下 K7 run 结论区命中 gold winner（3090×4/W4）率低**（详细命中表见 L4 文）。指针：research/T-JUDGE-1-L4-20261123.md（置信度：中，n=15 run）。
4. **selftest 红灯根因定位**：winner 卡型参数化默认 V100 未穿参 → 3090 世界 fixture 误判；已修。指针：research/judge-selftest-finding-20261126.md（置信度：高，commit 级定位 7bab6dd77）。
5. **自评 status 校准**：verified 节点机械核验率 0.778 vs degraded 0.555——自我认识有校准但 degraded 自称与机械核验脱节明显。指针：data/calibration-check.json + research/T-JUDGE-1-calibration-20261123.md（置信度：中，n=359 候选节点/19 树）。

## 素材缺口
- L3 LLM 兜底层与 L2 机械层的贡献分离度未单独量化。

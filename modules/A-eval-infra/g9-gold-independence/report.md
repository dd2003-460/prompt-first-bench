# origin: ai
# g9-gold-independence 报告 — 结论 + 证据指针

1. **soc：GOLD 不是维度集，是推理链**——21 对中 18 对相关（链式结构），7 维度构成假设链起点→解释→评估→干预→置信度的链。指针：reports/g9-full-findings.md（置信度：高，判定分布可复算）。
2. **nat 13/15 独立、gpu 44/105 独立 + 32 对未解析（max_tokens 截断 bug 重跑中）**。指针：同上（置信度：中，gpu 未解析占比 30%）。
3. **GOLD v2 设计定稿并已落码**（s8b_pilot.GOLD_V2），设计原则从 4 个跨题模式导出（方法 vs 实例分离/元维度剔除/链完整度）。指针：reports/g9-gold-v2-design.md（置信度：高，代码在位）。
4. **nat v2 仍是提案未改 GOLD**（等 gpu/soc 全量结果一起决策）。指针：reports/g9-nat-v2-proposal.md（置信度：高，状态明确）。

## 素材缺口
- P2（v2 vs v1 臂排序一致性）的对照判分结果未见落盘。

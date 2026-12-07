# origin: ai
# 单元: judge-v1 — 客观机械 judge 线（v1.0 spec → embedding+LLM 兜底 → 校准/消融/修复）

## 命题
领域知识有客观完整结构（gold 树），judge 可以不依赖 LLM 主观打分：embedding 匹配为主、LLM 只兜底 gold 上无近似的情况。由此得到的分数可复现、方差可控，能支撑 K7 Pareto 分析与因果归因。

## 可证伪预言
- P1: 机械 judge 的 same-input→same-output 成立（任取两跑同输入，分数逐位一致；不一致 → 机械性破窗）。
- P2: MAGNET_LIMIT=3 的二元清零是 cov 伪影源——修复后 cov 单调性恢复（节点多的树 cov 不应低于节点少的树）。
- P3: "峰在 150" 的发现不依赖 ad-hoc 的 0.5/0.5 权重（权重敏感性消融下峰位置稳健；若峰随权重漂移 → finding 是 judge 人造产物）。
- P4: 模型自评 status 与机械来源核验的对齐率可量化（对齐率高 → 自我认识校准成立；脱节 → 失效证据）。

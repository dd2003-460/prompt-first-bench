# origin: ai
# 单元: scoring-engine — 六维判分引擎演进（v1→v4 + rubric 硬化）

## 命题
stage-ablation 的六维评分（M1 事实/M2 结构/M3 对冲/M4 缺口/M5 锚定/M6 来源）可以用纯规则 + 定点 LLM judge 稳定复现，且历次口径修正只会移除系统性失明、不会改变臂间相对排序。

## 可证伪预言
- P1: v4 的 M2/M5 口径修正后，旧口径恒 0/失明的维度获得非退化区分度（若修正后仍无区分度 → 维度本身无效）。
- P2: rubric v3.3 的 Case B（方法论型 gold 不要求复现 gold 数值）消除 UNDECIDABLE 风暴（若修后 M1 仍大面积 0 → 盲区在别处）。

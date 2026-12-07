# origin: ai
# 单元: tpr17 — T-PR-17 续跑窗口因果归因（381→719）

## 命题
从 checkpoint（r3, 381 节点）续跑到 719 节点窗口的增量质量，可以被 T4/T5 设计（canonical / null-control / verify-off 三条件 × 3 rep）分离出"真修复 vs 运气 vs 验证关闭效应"。

## 可证伪预言
- P1: canonical 臂的增量 verified 率显著高于 null-control（否则续跑增量无因果解释力）。
- P2: verify-off 臂相对 canonical 的落差 = 验证环节的贡献（落差≈0 → 验证环节在该窗口无效）。
- 效力声明（预写）：n=3/臂 <5 → UNDERPOWERED 哨兵，方向粗检级，非最终结论。

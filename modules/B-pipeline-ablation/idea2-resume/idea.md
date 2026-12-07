# origin: ai
# 单元: idea2-resume — checkpoint-as-cache 一致性实验（A 从头 vs B resume）

## 命题
把 checkpoint 当 cache 续拆（B 臂 --resume）相对从头跑（A 臂）：① 节点内容核心（claim/level/parent_ids/source）零漂移；② wall time 有可测节省；③ 漂移只出现在 LLM 生成的运行时字段（evidence/edge_type/status）。

## 可证伪预言
- P1: B 前 122 节点与 checkpoint 的 claim 逐字一致率 = 100%（<100% → 内容核心不保真，resume 语义破产）。
- P2: B 相对 A 的 wall time 节省在 n=3 配对下显著（paired t |t|>4.303）。
- P3: L1 检查（自报下限/工作点约束）的 PASS/FAIL 在 A/B 臂间可比且分歧可归因到 resume 引入的节点。

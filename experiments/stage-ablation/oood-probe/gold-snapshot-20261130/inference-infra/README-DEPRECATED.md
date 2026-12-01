# DEPRECATED — 本快照已废弃（2026-12-01 D 指令）

本目录 `inference-infra/tree.md` 是 2026-11-30 R4 coverage 基线判分时使用的 gold 快照
（25 节点版，与当时 canonical 逐字节一致）。

**废弃原因**：题头含 SLO/硬件数字（3090×4/96GB/TTFT<2s/TPOT<60ms/并发≥8），但这些数字
**原题（t17 task-inference-infra.txt）中不存在**——是 AI 写 gold 时编入的"第三版题面"，
构成 题面←gold 污染源。基于本快照的判分结果（q3 旧题面 0.68/0.52）结构性偏低，仅作历史
证据保留，**不得再作为判分基准**。

**现行 gold**：`projects/decomp/bench/gold-inference-infra/tree.md`（v3，30 节点，
题面锚定 Q3-v2 干净题面 + N-7 微架构分支）。

**废弃版存档**：`projects/decomp/bench/archive/gold-inference-infra-contaminated-20261201/`。

# origin: ai

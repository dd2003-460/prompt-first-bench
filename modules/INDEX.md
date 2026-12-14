# modules/ 索引

> 研究线路总览（散点结论收拢+复现标签+跨模块连接图）：`../RESEARCH-LINES.md`（2026-12-14，56 单元 report 逐一读取提炼）
> **2026-12-02 归类整理**：把散落在 `research/` 顶层、`tasks/` 顶层及 `tasks/` 下非 module 命名实验簇目录的内容，按主题归入对应 module。脚本/文档里的旧路径引用已同步更新（114 文件 / 375 处）。
>
> **2026-12-06 T11-r2 五段重构（现行结构）**：顶层 `research/` 与 `tasks/` 目录**取消并删除**（内容已归位，迁移映射见 `RENAME-MAP-T11.md`，报告见 `T11-MIGRATION-REPORT.md`）。**module（`modules/<M>/`）是唯一容器**，其下每个研究单元 `<unit>/` 按五段组织：① `idea.md`（假设/提案）② `research/`（调研/撞车/文献）③ `design.md`（预注册/规格/分解）④ `data/`（实验产物，只读；任务卡/回执落 `data/cards/`）⑤ `report.md`（分析/结论）。代码文件（`.py`/`.sqlite`/`.json` 等）留单元根不进五段。本轮新增单元：`00-ops/`（运维/元任务）、`F-theory/idea53-tree-score/`、`F-theory/agi-budget-paper/`、`E-sota-benchmark/drb-bench/`、`G-think-mechanism/harness-evolution/`、`G-think-mechanism/sci-capacity/`、`B-pipeline-ablation/optimize-T35/`。

| 条目 | 说明 |
|---|---|
| A-eval-infra/ | judge/rubric/scoring 评估基建（data/ reports/ research/ scripts/）。2026-12-02 迁入实验簇：`mechanical-judgment/`（rubric v6 机械判分）、`XREF-external-reference/`（外部引用核验）。2026-12-08 单元化补 8 单元：`scoring-engine/` `judge-v2/` `s8-pilots/` `s10-rubric-hardening/` `g1-large-sample/` `g9-gold-independence/` `t23-hetero-judge/` `workshop-publication/`（无归属文件登记 `_shared-data.md`） |
| B-pipeline-ablation/ | B 管线消融（data/ reports/ research/ scripts/ misc/ + legacy-* 迁移目录）。2026-12-02 迁入主实验任务簇 `stage-ablation/`（T17 消融）。2026-12-08 单元化补 8 单元：`judge-v1/` `tpr17/` `t-repair1/` `objfmt-hack/` `budget-scan/` `ftm-bench/` `idea2-resume/` `t8-cluster/`（T8 系三线+fullloop 载荷合并，判据见其 data.md）；`stage-ablation/` 补全五段（原仅 data/） |
| C-objective-goodhart/ | C 目标 goodhart。2026-12-02 迁入实验簇 `taste-boundary/`（MI 预算探针）。2026-12-08 单元化补 2 单元：`salpha-objective/` `text-objective-goodhart/` |
| D-decomp-state-machine/ | 分解状态机核心（data/legacy-* 历史 run 数据, reports/ research/ scripts/）。2026-12-02 迁入实验簇：`T53-bus/`（T53b 消融 run 总线）、`10-decomposition/`（#10 分解树）。2026-12-08 单元化补 2 单元：`sm-bench/`（状态机核心+S5 benchmark+论文线）、`q-battery-gold-match/`（Q probe 线）；`lg-pilot*`/`10-decomposition/` 补缺段 |
| E-sota-benchmark/ | SOTA/DRB benchmark（data/legacy-* , reports/ research/ scripts/ misc/）。2026-12-02 迁入实验簇 `gpu-gold-tree-completion/`（Q9 gold 树 MFU 微架构）。2026-12-08 单元化补 3 单元：`sm-bench-sota/` `q9-memory-axis/` `paper-arxiv/`；`drb-bench/` 补全五段、`gpu-gold-tree-completion/` 补 idea/data/report（S5 任务卡登记 `tasks/` 原位，登记代替搬迁） |
| F-theory/ | 理论（gradient-descent/ reports/ research/）。2026-12-02 迁入实验簇 `idea53-goal/`（idea53 论文投稿线：manuscript-scoped/ submission/ archive/）。2026-12-06 新增单元 `idea53-tree-score/`（idea53 树结构评分线）、`agi-budget-paper/`（AGI 预算论文收口线，含 report/ 论文正文）。2026-12-08 单元化补 1 单元：`idea53-theory/`（toy-model 簇：flip/电阻/MI 判死线）；`agi-budget-paper/` `gradient-descent/` 补缺段（T-PUB-1 卡登记 `tasks/` 原位） |
| G-think-mechanism/ | 思考机制线（D-Style 质疑机制：定义/探针/触发/OOD/实验/论文）。2026-11-28 D 指正"module 应注册自己的 task 分类"，7 个 tasks/ 顶层目录迁入：d-general-judgment/ rsi-pilot/ think-trigger/ oood-general-probe/ learn-to-think/ think-mechanism-paper/ autoresearch-sm/。2026-12-02 另迁入实验簇 `autonomous-reliability/`（judge drift/RSI 可靠性）。2026-12-06 新增单元 `harness-evolution/`（harness 演化调研）、`sci-capacity/`（RLHF 科研能力上限）。2026-12-08 单元化补 2 单元：`closed-loop-agent/`（闭环研究 agent 系统，物理簇暂留 `tasks/` 原位——绑活 arena 计划 TASK-PLAN-CLOSEDLOOP 在途，回执路径写死，完成后归位）、`rule-injection-bench/`（D 行为规则注入认知机制） |
| H-spell-key/ | 咒语钥匙（2026-12-01）。用 4 句简单咒语（第一性原理/递归分解/正交完备/苏格拉底质疑）验证能否等效激活 PFB 各阶段复杂 prompt 的能力。key-prompt 分阶段文件夹，小 scope 先测 stage01 分解，允许 rework。三臂：咒语/底座(=V0-baseline)/裸跑。判据=机械自洽(idea53-scorer)+离散精确匹配（非嵌入）。前置调研 modules/H-spell-key/research/drift-perturbation-sensitivity-20261201.md |
| 00-ops/ | 运维/元任务（2026-12-06 自原 `tasks/00-ops/` 迁入，作为 module 级容器）：goal-queue、ralph-loop-runner、agent-orchestration、outreach、workshop-automation、BIGDIR/IDEA-review 等 + `data/cards/archive/`（历史重组产物、一次性 diff） |
| IDEA-INDEX.md | idea 索引 |
| RENAME-MAP-T11.md | T11-r2 五段重构迁移映射（范围 A research/ 29 文件 / 范围 B 单元五段 / 范围 C 234 任务卡 → 单元 data/） |
| T11-MIGRATION-REPORT.md | T11-r2 迁移验收报告（五段齐全度 / 引用清理 / 完整性核验） |

## 单元五段约定（2026-12-06 起，取代旧 tasks/ 约定）

- 顶层 `tasks/` 已取消删除。任务卡/回执不再单独存放，随所属单元落 `<unit>/data/cards/`（保留原 `tasks/<M>/` 子目录结构）。
- 每个研究单元 `<unit>/` 五段：① `idea.md` ② `research/` ③ `design.md` ④ `data/`（只读产物 + `cards/` 任务卡）⑤ `report.md`；缺段不强补。
- 运维/元任务归 `modules/00-ops/`（module 级容器，其产物落 `00-ops/data/cards/`）。
- 实验簇目录（含 decomposition/receipts/research 子结构的整簇）归到对应 `modules/<M>/<unit>/` 下，按五段落位。

# modules/ 索引

> **2026-12-02 归类整理**：把散落在 `research/` 顶层、`tasks/` 顶层及 `tasks/` 下非 module 命名实验簇目录的内容，按主题归入对应 module。脚本/文档里的旧路径引用已同步更新（114 文件 / 375 处）。idea53 主线 note 按 D 要求保留在顶层 `research/`。

| 条目 | 说明 |
|---|---|
| A-eval-infra/ | judge/rubric/scoring 评估基建（data/ reports/ research/ scripts/）。2026-12-02 迁入实验簇：`mechanical-judgment/`（rubric v6 机械判分）、`XREF-external-reference/`（外部引用核验） |
| B-pipeline-ablation/ | B 管线消融（data/ reports/ research/ scripts/ misc/ + legacy-* 迁移目录）。2026-12-02 迁入主实验任务簇 `stage-ablation/`（T17 消融） |
| C-objective-goodhart/ | C 目标 goodhart。2026-12-02 迁入实验簇 `taste-boundary/`（MI 预算探针） |
| D-decomp-state-machine/ | 分解状态机核心（data/legacy-* 历史 run 数据, reports/ research/ scripts/）。2026-12-02 迁入实验簇：`T53-bus/`（T53b 消融 run 总线）、`10-decomposition/`（#10 分解树） |
| E-sota-benchmark/ | SOTA/DRB benchmark（data/legacy-* , reports/ research/ scripts/ misc/）。2026-12-02 迁入实验簇 `gpu-gold-tree-completion/`（Q9 gold 树 MFU 微架构） |
| F-theory/ | 理论（gradient-descent/ reports/ research/）。2026-12-02 迁入实验簇 `idea53-goal/`（idea53 论文投稿线：manuscript-scoped/ submission/ archive/） |
| G-think-mechanism/ | 思考机制线（D-Style 质疑机制：定义/探针/触发/OOD/实验/论文）。2026-11-28 D 指正"module 应注册自己的 task 分类"，7 个 tasks/ 顶层目录迁入：d-general-judgment/ rsi-pilot/ think-trigger/ oood-general-probe/ learn-to-think/ think-mechanism-paper/ autoresearch-sm/。2026-12-02 另迁入实验簇 `autonomous-reliability/`（judge drift/RSI 可靠性） |
| H-spell-key/ | 咒语钥匙（2026-12-01）。用 4 句简单咒语（第一性原理/递归分解/正交完备/苏格拉底质疑）验证能否等效激活 PFB 各阶段复杂 prompt 的能力。key-prompt 分阶段文件夹，小 scope 先测 stage01 分解，允许 rework。三臂：咒语/底座(=V0-baseline)/裸跑。判据=机械自洽(idea53-scorer)+离散精确匹配（非嵌入）。前置调研 modules/H-spell-key/research/drift-perturbation-sensitivity-20261201.md |
| IDEA-INDEX.md | idea 索引 |

## 任务目录约定（tasks/）

- `tasks/<M>/`：各 module 的规范任务书（TASK-<M><序号>-* 命名，见 `tasks/RENAME-MAP.md`）。
- `tasks/00-ops/`：运维/元任务（goal-queue、ralph-loop-runner、agent-orchestration、outreach、workshop-automation、BIGDIR/IDEA-review 等）+ `archive/`（历史重组产物、一次性 diff）。
- 实验簇目录（含 decomposition/receipts/research 子结构的整簇）归到对应 `modules/<M>/` 下，不再放 tasks/ 顶层。

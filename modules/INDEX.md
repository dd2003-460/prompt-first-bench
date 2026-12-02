# modules/ 索引

| 条目 | 说明 |
|---|---|
| A-eval-infra/ | judge/rubric/scoring 评估基建（data/ reports/ research/ scripts/） |
| B-pipeline-ablation/ | B 管线消融（data/ reports/ research/ scripts/ misc/ + legacy-* 迁移目录） |
| C-objective-goodhart/ | C 目标 goodhart |
| D-decomp-state-machine/ | 分解状态机核心（data/legacy-* 历史 run 数据, reports/ research/ scripts/） |
| E-sota-benchmark/ | SOTA/DRB benchmark（data/legacy-* , reports/ research/ scripts/ misc/） |
| F-theory/ | 理论（gradient-descent/ reports/ research/） |
| G-think-mechanism/ | 思考机制线（D-Style 质疑机制：定义/探针/触发/OOD/实验/论文）。2026-11-28 D 指正"module 应注册自己的 task 分类"，7 个 tasks/ 顶层目录迁入：d-general-judgment/ rsi-pilot/ think-trigger/ oood-general-probe/ learn-to-think/ think-mechanism-paper/ autoresearch-sm/（物理迁移待 sm-run5 batch1 完成后执行，路径引用同步更新） |
| H-spell-key/ | 咒语钥匙（2026-12-01）。用 4 句简单咒语（第一性原理/递归分解/正交完备/苏格拉底质疑）验证能否等效激活 PFB 各阶段复杂 prompt 的能力。key-prompt 分阶段文件夹，小 scope 先测 stage01 分解，允许 rework。三臂：咒语/底座(=V0-baseline)/裸跑。判据=机械自洽(idea53-scorer)+离散精确匹配（非嵌入）。前置调研 research/drift-perturbation-sensitivity-20261201.md |
| IDEA-INDEX.md | idea 索引 |

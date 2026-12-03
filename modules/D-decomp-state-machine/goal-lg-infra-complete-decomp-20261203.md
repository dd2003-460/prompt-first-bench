# origin: ai
# goal: lg-infra-complete（stage-gate 状态机，2026-12-03 建）
# 触发：D 12-03 指令"把基础设施搞好再说" + "能不能定成目标，然后注意工程规范"
# 本文 = 该 goal 的 00-decomp 产出（分解树 + 缺口清单 + 量化验收）

## 目标

把 LG 状态机基础设施补全：01→02→02.5→03→04.5 五阶段闭环，含搜索上图、状态视图、跨阶段 rework、arena 交叉。这是 T0 主线（D 分解引擎）可靠运行的地基——基础设施没闭环，T0 的实验结果不可信（状态机跑挂=实验作废）。

## 分解树

```
lg-infra-complete
├── [基础件前置] P5a 状态视图 lg_status.py ✅ 8f5141a87（P5b/P6a 依赖它，非平级）
├── [改动项]（六项 MECE：不同产物、无重叠、覆盖 D 点名三件 + rework）
│   ├── P5b 四图串联 pipeline.py ✅ 02282c743（01→02.5→03→04.5，SqliteSaver 跨进程 resume）
│   ├── P5c arena 交叉 SOP ✅ 542dfb0e9（半手动：状态机 interrupt→Lead 备盲打材料→arena 跑→回填）
│   ├── P6a 建 graph02.py 本体 🔄 在跑（sub）
│   │   节点：plan(拟查询)→search(真 rg 命中 fixtures)→verify(核对覆盖)→gate
│   │   gate 完整逻辑（D 12-03 rework 第 3 条：搜索驱动分解决策）：
│   │     ① 全 covered → PASS（找到定义→按定义拆分，来源进 02.5 claims）
│   │     ② 有 pending + rework < MAX → 回 plan rework（换检索词重试）
│   │     ③ 有 pending + 零进展强停（本地+网络+小众社区全穷尽）→ 标记 status=phenomenological + PASS（保留唯象因子，不强行分解，带标记继续往下）
│   │   4 场景：A 全命中 / B 部分缺口(负例) / C 零命中(rework→命中) / D interrupt-resume
│   │   [待补] 场景 E：零命中(rework→仍零命中→唯象因子 PASS)——P6a 验收时补
│   ├── P6b 02 接进 pipeline.py ⏳ 待 P6a
│   │   链变 01→02→02.5→03→04.5；PIPE-A/PIPE-D 三调用验证；回归 p3 8 + p2 14
│   │   内部子环节（供 sub 死后缩小重派）：STAGES 插段 / bridge_01_to_02 / bridge_02_to_025 / FORCE_FIXED 透传 / PIPE 验证
│   └── P7 跨阶段 rework（回退边）⏳ 待 P6b
│       pipeline.py 现为单向链（stage_index 只增）。roadmap §2 设计了 repair_stage 条件边
│       （04.5 终审发现证据链断→回退上游阶段重做），线没接。
│       实现：pipeline.py 加回退边 + PIPE-E 场景（注入 04.5 断点→回退 03→重跑→PASS）
│       内部子环节（供 sub 死后缩小重派）：04.5 gate 加 repair_stage / pipeline 捕获回退 / MAX_ROLLBACKS 护栏 / PIPE-E 场景
└── [横切验收层] P8 收口（非正交兄弟——它核验上述全部改动项，不产独立文件）
    全量回归 + 验收标准逐条核验 + commit 留痕 + goal complete
```

**MECE 自检（D 12-03 判据：节点间正交完备 + 节点内可分解性）**：
- 正交（互斥）：六个改动项各产独立文件（lg_status.py / pipeline.py / SOP 文档 / graph02.py / pipeline.py 接线段 / pipeline.py 回退边+graph045），无重叠。P5a 标基础件前置（被 P5b/P6a 依赖），P8 降横切验收层（不产文件，只核验 P5-P7 产出）——两者此前误标为兄弟节点，已修正。
- 完备（穷尽）：覆盖 D 点名三件（搜索上图=P6a+P6b、状态视图=P5a、arena 接线=P5c）+ 四图串联（P5b）+ rework（P7）。无遗漏。
- 可分解性：改动项拆到"交付物级"即到位（每项=一个可独立验证的文件/改动）；更细的改动点（P6b 五环节 / P7 四环节）下沉到任务书"分段改"节，不塞进树里爆叶子——sub 死后按任务书子环节缩小重派，不必把树拆碎。

## 缺口清单

| 子项 | 缺什么 | 状态 |
|------|--------|------|
| P6a | graph02.py 本体 + 4 场景 | 在跑（sub） |
| P6b | pipeline.py 接 02 + PIPE-A/D/E 验证 | 待 P6a |
| P7 | pipeline.py 回退边 + PIPE-E 跨阶段 rework 场景 | 待 P6b |
| P8 | 全量回归 + 验收核验 | 待 P7 |

## 量化验收标准（机器可检查）

1. **graph02.py**：4 场景（A/B/C/D）全 PASS；search 节点真 rg 命中 fixtures（回执含命中输出原文，非 mock）。
1.5. **唯象因子分支（D 12-03 rework 第 3 条）**：gate 零进展强停后不 FAIL，标记 `status=phenomenological` + PASS（本地+网络+小众社区穷尽→保留唯象因子不强行分解）；场景 E（零命中→rework→仍零命中→唯象 PASS）补进 run.py。P6a 验收后小补丁（P6a-2）。
2. **pipeline.py 五段链**：01→02→02.5→03→04.5；PIPE-A（全程）/PIPE-D（interrupt-resume）三调用 exit 0；状态文件 summary 走完全链。
3. **PIPE-E 跨阶段 rework**：注入 04.5 证据链断点→回退 03 重跑→PASS（证明回退边真生效，非单向）。
4. **回归**：p3 8 场景 + p2 14 场景（含 02-A/B/C/D）全过；B 组 False 负例预期（负例必须 False，防全 True 假阳性）。
5. **arena SOP**：文档落盘（已有 542dfb0e9）。
6. **独立核验**：每项 Lead 复跑（不信 sub 自报）+ commit 留痕。

## 工程规范（本 goal 全程遵守）

**A. 代码架构规范（D 12-03 定义：模块化 / 接口清晰 / 正交完备分类）**
- **模块化**：单文件单一职责，节点/图/管线/状态视图各归各文件；巨文件（>300 行且多职责）必须拆。违反实例：graph01.py 477 行（3 节点+gate+6 helper 混装）→ 登记 P9 重构。
- **接口清晰**：每个图统一暴露 `build_graph(checkpointer)` + 显式 state schema（TypedDict）；跨图数据交换只走 bridge 函数（签名即契约），不直接摸对方内部状态。
- **正交完备分类**：节点职责正交（一个节点一件事）；文件内按职责分区（schema/LLM/解析/节点/路由）；同层模块分类完备（p2 放 01/02/03 图，p3 放 02.5/04.5 图+管线+状态视图，不混放）。

**B. 流程规范**
- **任务表五列**：依赖/读行/写行/commits/载体（decomposition.md）。
- **sub 任务卡含 canonical 五维**：派发前跑 `scripts/check-taskcard-canonical.sh`，非 0 不放行。
- **拆小防 MTP 复读循环**：读>300 行或写>100 行必拆（P5b 实证：大任务 sub 死于复读循环，拆"只修 bug"小任务才活）。
- **Lead 独立核验**：不信 sub 自报，Lead 复跑验证（P5a 实证：sub 报 PASS，Lead 复跑发现 interrupt 分支状态空白）。
- **每步 commit 留痕**：git add <具体文件>，不 add -A。

## 失败降级

- sub 复读循环死 → 诊断半成品（文件存在？bug 已识别？）→ 派"只修 bug"小任务（P5b 先例）。
- arena 不可用 → 本地 conf-0.2，loop 不豁免（P5c SOP 已覆盖半手动流程）。
- 回归挂 → 定位是新改动还是既有回归（bisect），不盲目重试。

## 与 T0 主线的关系

本 goal 是 T0（D 分解引擎）的地基。T0 主线当前被 D 决策阻塞（G07 合并、G08 范式重设计待裁，论文已暂停）。基础设施没闭环前，回 T0 主线也没有可自主推进的项——所以本 goal 是当前 top-1。本 goal complete 后，T0 主线的实验才可信。

## [待核验]

- [待核验] P6a sub 回来后：graph02.py 的 search 节点是否真 rg（非 mock）？4 场景是否全 PASS？——Lead 复跑验证。
- ~~[待核验] P7 回退边的 LangGraph 实现方式~~ → 已定案（12-03 地基复核一手事实）：pipeline.py 单遍 for 循环（126 行）需转 while 手动管 index；回退目标按断点类型映射（missing_source→02 / missing_verification→03），不硬编码；MAX_ROLLBACKS=2 计数随 ps 落盘。设计已写入 p7-task-spec-20261203.md。

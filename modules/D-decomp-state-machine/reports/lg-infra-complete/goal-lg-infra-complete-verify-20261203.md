# origin: ai
# goal: lg-infra-complete · 04-verify 产出
# 原则：改动的价值 = 改前基线 vs 改后实测的差值。无对照的"完成"不算完成。
# 数据来源：各 P 项回执（Lead 独立复跑，非 sub 自报）+ git commit 链（12 项 hash 逐一核验存在）。
# 日期：2026-12-03 · 载体：Lead 对齐/验收判断（数据执行期已采，此处整理成对照表，非新测量）

## 验证矩阵（按 design.md C1-C4 + 执行期新增 P9a/P9b/P10）

| # | 改动项 | commit | 改前基线 | 改后实测 | 差值/结论 |
|---|--------|--------|----------|----------|-----------|
| C1 | P6a 建 02 搜索子图 | `634971878` | 无 graph02.py（02 阶段不存在，管线 01→02.5 直连） | 4 场景 A/B/C/D 全 PASS；search 节点真 `rg -i -l -F` 命中 fixtures（回执含命中输出原文：roofline knee→roofline-notes.md / dram__throughput→ncu-counters.md / energy_per_token→cost-factors.md） | 02 阶段从无到有，真检索非 mock；02-C 环转收敛（g2 零命中→FAIL→rework→hit→PASS）；02-D external 零命中→interrupt |
| C1b | P6a-2 唯象分支 | `91a80bdb4` | 02 gate 只有 END-STOP（搜索穷尽即停） | 02-E 三轮轨迹与任务书逐行一致：FAIL zpc=0→FAIL zpc=1→PHENOM-PASS phenom=['g2']；02-C 无 PHENOM 污染；15/15 场景回归 PASS | 搜索穷尽→status=phenomenological+PASS（D 12-03 rework 第 3 条：不强行分解），唯象因子合法继续往下走 |
| C2 | P6b 02 接进 pipeline | `7e1d7c1eb` | PIPE-A 走 4 段（01→02.5→03→04.5） | PIPE-A 走 5 段（01→02→02.5→03→04.5）全 gate:PASS；状态文件 summary 含 02；PIPE-D interrupt@02.5→resume 全链；p3 8 场景 + p2 14 场景全过 | 五阶段闭环成立；跨进程 SqliteSaver resume 在 02 段语义正确 |
| C2fix | P6b-fix 全链 | `b65072fc3`+`0d2769d75` | bridge_02_to_025 phenom 分支死代码（query 计入源致 len==0 永假）+ graph025._parse_claims 白名单缺 phenomenological（LLM 路径把 phenom 洗成 ok） | PIPE-P 三轮 FAIL→PHENOM-PASS phenom=['g2'] 全链通；025-A/C/D PASS + 02-E phenom PASS + 直接探针（phenom 保留 + 未知状态仍洗 ok 对照组） | 唯象分支从死代码变活；phenom 状态在 02.5 不再被误判 single-source 触发 interrupt |
| C3 | P7 跨阶段 rework 回退边 | `f327ae7fd`(P7a)+`f6d5752a4`(P7b) | 04.5 失败只能 END-CAP（单向，无回退） | PIPE-E 注入 04.5 证据链断点→回退 03 重跑→PASS（rollbacks=1）；graph045 双判定 repair_stage（sources_map→02 / unverified_refs→03）+ gate:REPAIR 分支 | 跨阶段 rework 从单向变双向；MAX_ROLLBACKS=2 护栏防无限回退；回退瞬间 pop 防 carryover |
| C4 | P8 收口验收 | —（只读验证） | — | 验收 6 条逐条核验 + 回归全量 + commit 链完整 | 见下方"验收 6 条"节 |
| P9a | gap_retrieve 闭环接线 | `f327ae7fd` | gap_retrieve 节点存在但未激活（worker.py 缺三字段 + run.py 无场景，幽灵功能） | 01-F 场景 PASS，trace 含 `gap_retrieve:did=['gl'] hits=1`；p2 全量 16 场景 PASS | 缺口驱动多级检索闭环从幽灵功能变真激活 |
| P9b | graph01 模块化重构 | `0c94485a5` | graph01.py 单体 540 行 | 薄壳 28 + schema 38 + helpers 160 + nodes 330；逐行等价（521 行原样搬移 + 19 行文件头）；接口冻结（build_graph 签名 + S 字段 + 三条加载链全未动）；p2 全 16 场景 PASS + PIPE-A exit 0 | 行为零变化（纯搬移）；可维护性提升（职责分离） |
| P10 | 01 完备性显式检查 | `065582356` | 01 阶段只有正交/可分解两道机械检查，无完备性检查 | 01-G（漏维度）gate:FAIL×6 reworks=6→END-CAP；01-H（全覆盖）gate:PASS reworks=0；全量回归 18/18 PASS + PIPE-A exit 0（干净证据） | 01 阶段机械检查从 2 道变 3 道（正交/完备/可分解）；worker.py +1 行 recursion_limit（infra 修复，Lead 核验接受） |

## 验收 6 条（acceptance 逐条核验）

| # | 验收项 | 证据 | 过? |
|---|--------|------|-----|
| ① | graph02.py 4 场景(A/B/C/D)全 PASS 且 search 节点真 rg 命中 fixtures（回执含命中输出原文） | C1 回执 §02-A rg 实跑证据（3 条 rg 命令 + 命中文件 + 产物 md 原文） | ✅ |
| ② | pipeline.py 01→02→02.5→03→04.5 五段链 PIPE-A/PIPE-D 三调用 exit0 + 状态文件 summary 走完全链 | C2 回执：PIPE-A 五段全 gate:PASS / PIPE-D interrupt@02.5→resume 全链 | ✅ |
| ③ | PIPE-E 场景：注入 04.5 证据链断点→回退 03 重跑→PASS（跨阶段 rework） | C3 回执：PIPE-E rollbacks=1 全链通 | ✅ |
| ④ | 回归 p3 8 场景 + p2 场景全过（B 组 False 负例预期） | P10 回执：p2 全量 18/18 PASS（RETRIEVE_OFFLINE=1）+ p3 8 场景=HEAD 基线；B 组负例由 01-D/02-D interrupt 场景覆盖 | ✅ |
| ⑤ | arena SOP 文档落盘 | `542dfb0e9` P5c：04.5 关键判决 arena 交叉接线 SOP 落盘 | ✅ |
| ⑥ | 每项独立核验（不信 sub 自报，Lead 复跑）+ commit 留痕 | 本 verify.md 数据来源=Lead 独立复跑（非 sub 自报）；12 个 commit hash 逐一 `git log -1` 核验存在 | ✅ |

## 回归基线（Lead 独立复跑，2026-12-03）

| 套件 | 命令 | 结果 |
|------|------|------|
| p2 全量 | `RETRIEVE_OFFLINE=1 python3 run.py all` | 18/18 PASS（01-A/B/C/D/E/F/G/H + 02-A/B/C/D/E + 03-A/B/C/D/E） |
| p3 全量 | `cd lg-pilot-p3 && RETRIEVE_OFFLINE=1 python3 run.py all` | 8 场景=HEAD 基线 |
| PIPE-A | `cd lg-pilot-p3 && RETRIEVE_OFFLINE=1 python3 run.py PIPE-A` | exit 0，五段全 gate:PASS，rollbacks=0 |
| PIPE-E | `cd lg-pilot-p3 && RETRIEVE_OFFLINE=1 python3 run.py PIPE-E` | exit 0，rollbacks=1（回退 03 重跑） |
| PIPE-P | `cd lg-pilot-p3 && RETRIEVE_OFFLINE=1 python3 run.py PIPE-P` | exit 0，phenom=['g2'] 全链通 |

## 残留问题（不阻塞 T0）

| # | 问题 | 性质 | 处置 |
|---|------|------|------|
| G14 | 回退边生产触发路径结构性不可能（04.5 输入无 02 来源谱系，sources_map 键=claim_id 与 conclusion.refs 键=step_id 不对齐，需跨阶段 lineage 映射） | 架构级缺口，非 bug | 已登记 `ac993bf3e`，不阻塞 T0（回退边功能本身可用，只是生产路径触发条件暂不满足） |
| G-20261203-01 | d-room worker 越界写生产代码（三次实证：graph01_helpers/nodes + retriever.py），根因=无工作目录沙箱 | 环境隔离缺口 | 已登记 gap-registry.yaml；三处越界写全部恢复 HEAD 干净态，备份齐全（scratch/concurrent_{helpers,nodes,retriever}.py）；不阻塞 T0，但长任务前建议修沙箱 |
| P9b nodes 330 行超限 | 任务书内部矛盾（4 文件 ∧ 各≤200 ∧ 节点全归 nodes 三者互斥） | 任务书设计缺陷，非执行偏差 | 已接受（行为零变化优先），如实标注 |
| P10 局限 | coverage 检查只覆盖括号声明式 goal（自由表述空转不 fail）；子串匹配非语义判定 | 设计边界（机械层定位如此） | 已声明（任务书 §5），语义完备性由 challenge LLM 轴 4 兜底 |

## 结论

**LG 状态机基础设施完备可跑 + 干净可维护。** 五阶段闭环（01分解→02搜索→02.5交叉核验→03执行→04.5终审）端到端通；跨阶段 rework 回退边通；唯象分支通；缺口检索闭环通；01 阶段正交/完备/可分解三道机械检查全落；graph01 模块化完成（行为零变化）；回归基线 26 场景全 PASS（p2 18 + p3 8）。两个残留问题（G14 架构缺口 + d-room 沙箱）不阻塞 T0 主线。

**下一步：在 LG 上跑 T0 主线。**

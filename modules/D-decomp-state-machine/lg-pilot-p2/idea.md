# origin: ai
# lg-pilot-p2 单元 · idea（补写 2026-12-08，抽自 research/lg-pilot-p2-task.md + lg-migration-roadmap.md 头部）

## 命题
1-loop 的 01 目标分解 + 02 信息调研(local-first) + 03 行动分解可完整移植到 LG 带环子图，
且"LLM 只在生成节点、其余节点确定性"的设计在真实负载上成立。
（来源：research/lg-pilot-p2-task.md 交付物节、research/lg-migration-roadmap.md 设计原则节）

## 可证伪预言
1. **每阶段一个带环子图**（work→verify→gate，gate 不过环转，rework 有上限）能跑通四场景
   （正常/注入缺口/强制 FAIL/崩溃续跑）× 两图，共 8 场景全 PASS。
   反证：任一场景 gate 失控或轨迹不符预期。
2. **ghost feature 激活**：graph01 的 gap_retrieve 闭环（节点+gate 分支+route 边+5 级引擎）
   在磁盘但从未激活——补 worker 三字段 + 01-F 场景后应 PASS（hits 非零、1 轮收敛）。
   反证：01-F 不收敛或 hits=0。
3. **完备半边有机械检查**：goal 括号声明的每个维度必须被因素名覆盖或显式 out-of-scope
   （coverage 机械层，确定性，不靠 LLM 语义层概率性质疑）。
   反证：漏维度且无 OOS 声明时机械层不拦。
4. **停止判据动态化**：rework 前 LLM 自判"剩余缺口还有检索空间吗"+ 零进展护栏
   （连续 2 轮填充增量 0 → 强停）+ 硬上限 6 轮。
   反证：固定轮数预算导致误停/误续。

## 置信度
命题 conf 0.75（任务书+回执齐全；⚠️ P9b 重构期间发生过并发写事故，on-disk 状态曾被另一 actor 改动，
见 receipts/p9-refactor-20261203.md §5——本单元代码状态的干净度需以 git 为准）。

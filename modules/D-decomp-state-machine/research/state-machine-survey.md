# 状态机选型调研：有没有"可改节点"的可靠状态机框架

> 2026-12-01 · D 问"看看有没有类似的可以改节点的可靠状态机"
> 背景：LG 迁移 1-loop 已验证机制成立（P2/P3 8/8 + LLM-live + P0 二级层强化 + P0.5 真实 goal 端到端），但"LG 配当骨架"只证了 LG 能用，没证 LG 是最优选择。工具优先红线：别自己造轮子，先查业界有没有现成的更可靠的。
> 本调研是 P4/P5 的地基复核：LG 是不是最优骨架，先确认再往下盖。

## 调研问题
在"支持改节点"+"可靠"两个约束下，业界有哪些成熟的状态机/workflow 引擎？我们该继续自建 LG，还是用现成的？

## "改节点"维度（正交）
- **A 动态路由**：运行时根据状态选下一个节点（条件边）
- **B 运行时增删节点**：动态图
- **C 运行时改节点逻辑**：热替换
- **D 运行时改图拓扑**：改连接关系
- **E 节点可重入/可重放**：崩溃后从 checkpoint 恢复

## "可靠"维度（正交）
- **F 持久化**：状态落盘，进程重启不丢
- **G 崩溃恢复**：崩溃后从最后 checkpoint 继续
- **H 可重放**：事件溯源，可重放执行历史
- **I 幂等**：节点重试无副作用
- **J 可观测**：执行轨迹/调试

## 我们 LG 当前支持（一手事实，来自 graph01/graph025/graph045 实现）
- 支持：A（条件边）、F（SqliteSaver）、G（checkpoint resume）、J（trace）
- 弱项：H（无 event sourcing，只有 checkpoint）、I（部分，靠 _drop_dead 清洗）、B-D（不支持运行时改图）

## 候选方案（按假设适配度初排）
- **durable execution**：Temporal / Restate / Inngest —— H 维度最强，最可能补 LG 弱项
- **workflow orchestration**：Prefect / Dagster / Airflow —— 动态 DAG（B/D 维度），agent 场景适配度待验证
- **流程引擎**：Camunda（BPMN）—— 运行时流程修改，企业向
- **状态机库**：XState —— 动态状态机定义（B/C 维度），轻量，无内置持久化
- **LG 同类（agent 框架）**：CrewAI / AutoGen / Semantic Kernel —— 对照

## 调研方法
ego-browser（GitHub API 拉 stars/desc + 网页 LLM 交叉 2 站：ChatGPT + Perplexity），web_search 禁用（付费）。

## 候选方案 GitHub 数据（来源①，2026-12-01 GitHub API）
| 框架 | stars | 定位 |
|---|---|---|
| LangGraph | 45645 | Build resilient agents（agent 图） |
| XState | 30592 | State machines, statecharts, actors（JS/TS 为主） |
| Temporal | 24804 | Temporal service（durable execution） |
| Prefect | 24264 | workflow orchestration for data pipelines |
| Dagster | 16499 | orchestration for data assets |
| Inngest | 6091 | stateful step functions + AI workflows（serverless） |
| Restate | 4762 | resilient apps tolerating infra faults（单二进制，官方支持 Python） |
| Camunda | 4369 | **Agentic Orchestration Platform**（已从纯 BPMN 转 agentic） |

## 交叉验证结果（ChatGPT + Perplexity，2026-12-01）

### 一致（high conf）
1. **LG 可靠性短板是真实的**：checkpoint 是 super-step 粒度（非每条副作用）、副作用非 exactly-once、**非真 event sourcing**（存 state snapshot 非 event history）。两站完全一致。
2. **Temporal = 可靠性最强**（event sourcing + 崩溃恢复 + 确定性重放）。
3. **本地单机 Python agent 首选 LG + SQLite**——两站一致，我们的选择是对的，不用换骨架。
4. LG 的动态性 = conditional edges + interrupt + 状态驱动下一步，**不是"运行中改已编译图"**。

### 分歧（对我们无意义）
- "运行时改图最强"：ChatGPT=Camunda（实例级修改），Perplexity=XState（actor 动态 spawn）。
  - Camunda 是企业 BPMN（两站都说对动态研究任务树过重）；XState 是 JS/TS 生态（Perplexity 明确说 Python agent 别首选）。
  - **我们 1-loop 需要的是 conditional edges + interrupt + 阶段回退（repair_stage），不是"运行中改已编译图"**——LG 已有能力已覆盖，这个分歧不影响选型。

### 关键发现：LG 的结构性短板 = 三职责耦合
ChatGPT 建议"三职责分离"（Graph Definition / Execution State / Execution Journal 分开），**正好戳中我们 2026-12-01 刚修的 stale checkpoint 问题**：LG 的 checkpoint 同时承担了图定义、执行状态、审计日志三个职责，这是它可靠性的结构性短板。最便宜的补强不是换框架，是把 Execution Journal 从 checkpoint 里拆出来（append-only trace 文件）。

## 结论（ready-to-use）
1. **继续用 LG，不换骨架**（两站一致推荐本地单机 Python agent 用 LG + SQLite）。
2. **LG 可靠性短板可控**：我们当前场景的副作用主要是 LLM 调用（可重放/幂等）+ 文件写入（可覆盖写/幂等）+ checkpoint 本身——都可做成幂等，super-step 粒度 + 非 exactly-once 的影响可控。
3. **补强路径（不换框架，补三件事）**：
   - ① 副作用幂等：LLM 调用 + 文件写入都做幂等键（已有 _drop_dead 清洗，扩展到所有副作用节点）。
   - ② 三职责分离：把 Execution Journal 从 checkpoint 拆出来，落 append-only trace 文件（最便宜，不用换框架）。**✅ 2026-12-01 已落地**：`lg-pilot-p2/journal.py`（JournalCallback 挂 config['callbacks']，LG 原生回调）+ worker 接线 + run.py B 场景独立性断言。P2 回归 8/8 全绿。
   - ③ 必要时 Restate：如果要 event sourcing 级审计 + 副作用 exactly-once，Restate 比 Temporal 轻（官方支持 Python + 单二进制），给副作用节点加一层 durable step——当前不急。
4. **"改图"需求已被 LG 覆盖**：1-loop 的阶段回退 = conditional edges + interrupt，不需要 XState 的 actor 动态 spawn 或 Camunda 的实例级修改。
5. **对 P4/P5 的含义**：P4（04 执行上图）的降级方案（图内只做派单→等回执→验收核对，执行体留 sub/terminal）正好规避了 LG 副作用 exactly-once 的短板——执行体的副作用在图外，图内节点只做幂等的状态读写。这个降级方案被本次调研佐证为正确。

## 补强②落地实证（2026-12-01，journal.py + P2 回归）

**独立性验证**（B 场景改造）：删掉整个 checkpoints 表 + 换新 thread 重跑同一 goal，
journal 文件仍在、seq 跨两次进程连续累加（4→8）——审计日志独立于 checkpoint 存活。
checkpoint 全丢时执行时间线仍可回放，"三职责"真正分开了。

**实测发现 1：super-step 非 exactly-once 有了第一手证据**（此前只是 LLM 转述）：
01-B journal 显示崩溃后 `ortho-check` 被重新 enter（seq 3 enter → seq 4 再次 enter，
中间无 exit = 崩溃点），resume 后整节点重跑。幸好 artifact 写入有幂等守卫
（`if s not in ex`），所以产物无重复 section、trace 无重复条目。
**推论：所有带副作用的节点必须自带幂等守卫，LG 不会帮你保证只跑一次。**

**实测发现 2：LG callback 的坑**（踩过的，省后人时间）：
- `callbacks` 必须放 `config['callbacks']`，不是 `invoke()` 的 kwarg（传 kwarg 静默失效，journal 空文件）。
- `on_chain_end` 的 metadata **不带** `langgraph_node`（`on_chain_start` 带）——exit 要用 run_id→node 映射配对。
- enter 无配对 exit = 崩溃点定位信号，journal 天然带这个诊断能力。

**遗留（不影响 P4）**：LG 内部 super-step 调度会产生重复的 gate enter/exit 对
（journal seq 6-9 可见），属 LG 内部事件噪声，journal 如实记录不清洗——
它本来就是"发生了什么"的日志，不是"干净视图"。

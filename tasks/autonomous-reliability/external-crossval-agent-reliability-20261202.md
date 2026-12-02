# 外部交叉验证 — 长时程自主 agent 可靠性架构审视

# origin: ai · 2026-12-02 · ego-browser ChatGPT（已登录会话，会话标题"长时程 Agent 可靠性审视"）

## 背景
D 问"如何从 general 目标持续稳定地按分解流程独立执行"。本地判断：组件齐（状态机+任务表+机械门禁+异族核验+心跳），缺漂移报警。去外部核同类系统失败模式，看结论有无盲区。

## ChatGPT 核心结论（原文要点，非逐字）

### 1. Hamming 距离方案：保留，但不能是唯一漂移指标
- Hamming 只测"行为变了"，不测"变差了"（4 个锚点翻转可能是修正了旧错误）。
- 需三个独立监控量：**Hamming（行为漂移）+ FP/FN vs 已知标注（质量方向）+ Calibration Error（置信度失准）**。
- **锚点必须分层**：明确命中 / 明确未命中 / 语义近似但不等价 / 部分满足 / 关键数值缺失 / 反事实 / 边界。**尤其要加入机械门禁与 judge 意见不一致的案例**——防止 judge 逐渐迎合自己的历史判定。

### 2. 不只监控 judge，还要监控分解器
分解器退化更隐蔽（judge 可重复固定样本，分解器不能）。对每个周期的任务树算：
Q_t = w1·Coverage + w2·Dependency + w3·Atomicity + w4·Verifiability
Coverage 应尽可能由原始目标的约束清单**机械核对**（不是 LLM 自评）。

### 3. 六个缺失的可靠性模式
| 模式 | 要点 | 本系统现状 |
|---|---|---|
| 3.1 分层预算+熔断 | 全局/阶段/任务/重试四级预算；reserve 15%；降级模式（正常→节约→保护→暂停）；**预算由外部调度器控制，不由 agent 自决** | 无（research-agi-budget 是推理预算，不是 agent 资源预算） |
| 3.2 Goal Drift vs Execution Drift | 两种漂移诊断不同：Goal Drift=完成的不再是原目标（需不可变 Goal Contract + change_policy=explicit_approval）；Execution Drift=目标对但执行低效/震荡（看单位资源有效进展、重复失败、计划修改频率、任务状态反复转换） | stage-gate goal JSON 近似 Goal Contract 但无不可变性/变更审批 |
| 3.3 事件溯源 checkpoint | TASK_STARTED/EXECUTED/VERIFIED/COMMITTED 分离；执行成功≠提交成功 | git commit + 2-loop backup→execute→review→commit 部分覆盖；"执行了但未提交"的对账缺失 |
| 3.4 幂等性 | IdempotencyKey=Hash(run_id,task_id,action_id)；执行前查重；非幂等操作要补偿路径；at-least-once + 幂等键，不追求 exactly-once | **本系统已发生过重复派发事故**（research-agi-budget 状态记录：11-29 重复派发走缓存逐字节一致）——真实痛点非理论 |
| 3.5 上下文预算独立故障域 | L0 目标/L1 任务/L2 已验证事实/L3 轨迹/L4 原始输出 五层；**压缩前后机械审计**（Goal Contract 完整？未完成任务保留？已验证事实带来源？假设仍标假设？checkpoint 可恢复？）任一失败不允许覆盖旧状态 | Hermes 自动压缩 + "压缩后第一轮特别小心"启发式规则；无机械审计 |
| 3.6 Watchdog 进程隔离 | Supervisor（心跳/熔断/超时）/ Orchestrator（状态迁移/预算/提交）/ Worker（干活）三进程；**agent 不能改自己的监控阈值、不能绕过预算** | keepalive + stop_hook 存在，但 agent 对自身循环有实质控制权 |

### 4. 两个易遗漏机制
- **Evidence Provenance**：异族≠独立——两模型可能共享同一错误中间摘要/同一错误资料/同一分解器错误前提。交叉核验要查证据来源独立性（independence_group），不只查模型意见一致。
- **State Reconciliation**：恢复时对账——"无法确定是否完成的操作，不能默认为未完成"（否则恢复机制本身成为重复劳动/破坏性副作用来源）。对应本系统"把死的当活的等/把活的当死的核验"两条已烧过的教训。

### 5. 五平面架构（ChatGPT 建议的总图）
1. Goal Integrity（冻结目标/硬约束/完成条件/变更审批）
2. Execution Control（分解/状态机/调度/工具权限/幂等）
3. Verification & Drift（机械门禁/异族核验/校准锚点/漂移检测/进展检测）
4. Durable State（事件日志/checkpoint/恢复对账/证据溯源）
5. Resource & Safety（全局预算/配额/超时/熔断/Supervisor/降级暂停）
闭环：Goal Contract → Decompose → Execute → Verify → Commit → Monitor → Resume/Continue

## 与本系统本地证据的独立收敛（第二来源核验）
ChatGPT 的缺口清单与本地操作史独立吻合：
- 幂等性缺口 ↔ 重复派发事故（有 commit 记录）
- State Reconciliation ↔ 长跑进程崩溃教训（"没报错没 traceback 没落盘"，AGENTS.md 执行纪律节）
- 上下文审计 ↔ 压缩后"凭记忆"幻觉风险（source-trace 规则的由来）
- 分解器监控 ↔ D 多次纠正"分解树是草稿纸但只有最终目标不动"（Goal Contract 的本地版本）
→ 两个独立来源收敛，conf 0.85（ChatGPT 为单一 LLM 源，但被本地操作史交叉印证）。

## 对本系统 T2 漂移探针的直接修正
1. **锚点分层**：当前 12 条锚点全是 definite_miss（机械铁证缺席）——单一分层。需补：明确命中锚点（gold 值在场的 run 节点）+ judge-机械不一致锚点（双向归因的 89 正向/22 反向样本里选）。
2. **监控量**：T2 探针已含 accuracy_vs_l1（质量方向），Hamming 为主指标；calibration error 暂缺（judge 不输出置信度，需 rubric 改造，记入 T4 置信度门控）。
3. **分解器漂移**：新增任务——任务树 Coverage 机械核对（goal 约束清单 vs 任务表行覆盖），每周期算一次。

## 新增任务建议（ROI 排序）
| 候选 | 收益 | 成本 | 处置 |
|---|---|---|---|
| T5 Goal Contract 冻结（stage-gate goal JSON 加 invariants + change_policy，改动需显式审批） | 高（Goal Drift 检测地基，D 的"只有最终目标不动"原则的机械版） | 极低（改 schema + 检查脚本） | 立任务 |
| T6 锚点分层扩充（命中锚点 + 不一致锚点进校准集） | 高（T2 探针从"行为漂移"升级到"质量方向"可判） | 低（从双向归因数据选，机械提取） | 立任务 |
| T7 分解器漂移度量（任务树 Coverage 机械核对） | 中高（分解质量退化是 D 点名的缺口） | 中（需定义 goal 约束清单格式） | 立任务 |
| T8 幂等键（派发前查重 run_id+task_id+action_id） | 中（防重复派发事故复发） | 低 | 立任务 |
| T9 压缩审计（压缩前后 Goal Contract/未完成任务/假设标记机械核对） | 中 | 中（hook 层） | 候选，等 T5 落地 |
| T10 分层预算+熔断/降级模式 | 高但抽象 | 高（调度器层改造） | 候选，先观察 |
| T11 事件溯源+恢复对账 | 高但抽象 | 高 | 候选，git commit 已部分覆盖 |

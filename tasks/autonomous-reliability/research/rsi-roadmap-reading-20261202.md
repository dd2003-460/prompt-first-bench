# 深读 — RSI 可靠性路线图 (arXiv 2611.37168) 设计模式提取与任务表映射（2026-12-02）

# origin: ai
# 触发: autonomous-reliability goal 文献调研（mature-solutions-survey-20261202.md 待办第 1 条）。
# 论文: "What Improves, Who Drives It: A Roadmap Towards Reliable Recursive Self-Improvement" (2026-11, 综述/路线图)。
# 方法: 本地 HTML（research/arxiv-2611.37168.html, 1.2MB）python 去标签提取纯文本，按章节 grep 精读。
# 引文核验: 本报告所有引文均已在 HTML 原文逐条 grep 验证（50 条全部命中，2026-12-02）。
# 约束: 不修改 decomposition.md，映射与修正建议仅在本报告，由 Lead 裁定。

## §1 论文大纲（13 节 + 每节核心论点）

| 节 | 标题 | 核心论点（1-2 句） |
|---|---|---|
| 1 | Introduction | 能力增益不保证后续迭代继续改进；改进能力≠产生更多改进的能力。提出两轴分类学（What Improves × Who Drives Improve）+ 七个里程碑路线图，目标是 reliable/sustainable/verifiable RSI。 |
| 2 | Preliminaries | 形式化 A^(k)=(M^(k),H^(k);E^(k))（模型/执行结构/环境）与改进过程 X^(k+1)=I^(k)(X^(k);Φ^(k))（演化目标/反馈/improver）。两轴正交：改进对象 vs 反馈来源。 |
| 3 | Milestone I: Refining Output | 任务内迭代批评-修订（Self-Refine/RCI/CoVe）+ 外部证据修复（CRITIC/SWE-agent）。关键边界：被更新的对象是什么，而非批评来自模型还是外部工具；任务内修订不构成持久改进。 |
| 4 | Milestone II: Training Foundation Model | 参数化改进两条路：内禀能力（推理/自纠，STaR/GRPO/SCoRe）与适应性能力（工具/记忆/技能的选择协调，Toolformer/Memory-R1/SkillRL）。 |
| 5 | Milestone III: Evolving Agent Harness | 工作流/工具/记忆/技能/整体编排五类 harness 演化。记忆要效用敏感筛选、技能要故障定位+回滚+契约修复、harness 编辑要回归测试验证。 |
| 6 | Milestone IV: Building Environment | 环境合成→编排→演化三阶段。规模化引入可靠性挑战：自动生成环境需系统性验证（状态一致性/可执行性/接口可靠性/规则可审计性）。 |
| 7 | Milestone V: Automating Feedback | 四类反馈：人导向/环境落地/AI 辅助（LLM judge/agent judge/决策模型 judge）/演化反馈。judge 有位置偏差等伪影；级联路由收益依赖联合错误模式；演化反馈需独立锚点防评估标准漂移。 |
| 8 | Milestone VI: Co-Evolving Agent and Environment | 异步（交替更新）与同步（联合优化）共进化。一侧更新成为另一侧的信号（regret/失败诊断/能力边界）。 |
| 9 | Milestone VII: Approaching RSI | 核心章节：meta-improvement（improver 本身可编辑）→ 相继更强 agent（继承≠improver 变强）→ 可验证递归改进（improvement@k、受控延续比较、风险控制的更新接受、独立评估锚点）。 |
| 10 | Benchmarks and Evaluation | 按两轴组织的基准表。评估须区分三层：修订质量 / 后续任务收益 / 更强的未来改进能力。反馈评估须分离"改进期间可用的信号"与"仅用于最终验收的测量"，控制时间泄漏。 |
| 11 | Applications | 软件工程/自主 AI 研究/科学发现/Web 与数字 agent/开放世界具身 agent 五个应用域（对本系统参考性低，略）。 |
| 12 | Challenges and Future Directions | 12.1 Trustworthy RSI 是可靠性核心：评估器与 improver 共演化时评估独立性、行为约束保持（安全回归）、跨代可追溯性+独立审计+回放+回滚。12.4 RSI 基础设施：外部 harness 管实验+独立验证+验证过的修改跨轮累积。12.5 智能爆炸：验证成本递增可能约束长期增长。 |
| 13 | Conclusion | 中心洞见：产生更强的 agent 不必然意味着发展出更强的改进机制。可靠 RSI 要求证明修订后的 improver 可保留、可重用、并在可比条件下产生更大的未来改进。 |


## §2 设计模式清单（16 条，均带原文位置 + 机制 + 适用条件）

> 格式：模式名 | 位置 | 机制（含原文引文） | 适用条件。引文均为 HTML 原文逐字（已 grep 验证）。

### A 组：评估/反馈可靠性（对应本系统 judge 线 T1-T2、T6）

**P1 独立评估锚点（independent evaluation anchors）** | §9.3, §10.2, §12.1 |
"RQGM and Who Grades the Grader highlight the need for independent evaluation anchors"（§9.3）；"comparing feedback versions requires fixed or independently anchored references; improved internal scores alone cannot establish more reliable evaluation"（§10.2）。
机制：当评估器本身参与演化时，必须存在环外的固定/独立锚点集合，用它度量评估器变化是否有效；内部分数上升本身不构成评估器变可靠的证据。
适用条件：评估器（judge/rubric/指标）是可被修改或会随策略演化的对象。

**P2 锚点移除检验（anchor-removal test）** | §7.4 |
"Who Grades the Grader evolves evaluation metrics by composing failure detectors against anchored references"（§7.4）；"Its anchor-removal results further show that downstream skill gains do not necessarily establish the validity of an evolved evaluation metric"（§7.4）
机制：把演化后的评估器与锚点参考做对照，检验去掉锚点后指标是否仍然有效——下游技能增益不能反推评估指标有效（防止"评估器和被评对象一起漂"）。
适用条件：评估指标/判据是演化目标之一时（本系统 rubric v6 改版正是这种情况）。

**P3 位置偏差等 judge 伪影登记** | §7.3.1 |
"Position bias and other evaluation artifacts can distort model-generated preferences, as documented by empirical studies and broader judge surveys"（§7.3.1）。
机制：judge 输出存在系统性伪影（位置偏差、冗长偏好等），校准必须把伪影作为一等公民测量，不能只测一致率。
适用条件：任何用 LLM 做 pairwise/排序判定的场景（本系统异族 battle 判定直接适用）。

**P4 级联路由 + 校准到指定人判一致水平（trust-or-escalate）** | §7.3.3 |
"JETTS finds competitive reranking but weaker step-level search than process reward models"（§7.3.3）；"Trust or Escalate calibrates selective acceptance to a specified level of human agreement"（§7.3.3）；"Rubric-judging experiments find correlated decision-model and generative-judge errors that limit cascade accuracy gains in the tested workloads"（§7.3.3）。
机制：廉价决策模型先判，不确定样本升级到强 judge/人判；升级阈值按"达到指定的人判一致水平"校准。关键警告：两级 judge 的错误若相关，级联几乎不涨精度——必须验证联合错误模式。
适用条件：多级 judge 成本差异大、需要控制人判比例的回路（本系统 L1 机械→L2 异族→L3 人判正是三级级联）。

**P5 判官版本化 + 诊断可用性披露** | §10.2 |
"Reports should specify judge versions, prompts, and whether diagnoses are available during improvement"（§10.2）。
机制：每次评估记录 judge 版本/prompt/判据，并区分"改进过程中可用的诊断"与"仅事后验收的测量"——两者混淆会把泄漏的信号当成真实增益。
适用条件：任何跨时间比较评估结果的系统（本系统 T2 已按 prompt sha 版本化基线，方向被验证）。

**P6 反馈效用三要素** | §7.2 |
"Feedback utility depends on test coverage, reference correctness, and the properties captured by assessment rules"（§7.2）。
机制：自动反馈的可靠性 = 测试覆盖率 × 参考正确性 × 规则捕获的属性集；三者任一不足，反馈信号就是带噪的。
适用条件：环境落地反馈（可执行检查/单元测试/机械锚点）——本系统 L1 机械真值的质量上限由此界定。

### B 组：更新接受/回滚（对应本系统 T5 Goal Contract、T8 幂等键）

**P7 风险控制的更新接受（SGM/SAGE/anytime-valid）** | §9.3, §12.1 |
"SGM controls erroneous commitments under adaptive testing; SAGE applies paired, regression-aware statistical acceptance; and anytime-valid certificates support auditable acceptance of constrained self-modifications"（§9.3）；"statistical acceptance mechanisms and risk-controlled self-modification provide initial safeguards for candidate updates"（§12.1）。
机制：把"接受一次修改"当成统计假设检验：成对比较（新旧版本同条件跑）、回归感知（不许牺牲已有能力）、anytime-valid 证书（随时可停、误接受率可控）。
适用条件：agent 自己决定接受/拒绝修改的系统——本系统 rubric 永久 patch、goal 不变量变更、harness 配置变更都应走此机制而非拍脑袋。

**P8 回归测试验证弱点驱动编辑** | §5.5 |
"Self-Harness validates weakness-driven edits through regression tests"（§5.5）。
机制：针对弱点的修改必须过回归测试套件——防止修一处坏一片（capability degradation and interference，§1 也提到）。
适用条件：任何"看到弱点就改"的自修回路（本系统 rubric patch、decomposition 修正）。

**P9 技能网络故障定位 + 回滚（PSN）** | §5.4 |
"PSN revises skill networks with fault localization and rollback, while SkillForge and ContractSkill support diagnosis-driven or contract-guided local repair"（§5.4）。
机制：修改前先定位故障在哪个组件（fault localization），修改粒度=故障粒度（local repair），并保留回滚点；契约引导的局部修复=修改不能破坏契约声明的行为。
适用条件：模块化系统（本系统 judge 校准集/漂移探针/军师 watchdog 是模块，改哪个模块要先定位是哪个模块坏了）。

**P10 预提交门控防技能污染（pre-commit gating）** | §12.1 |
"When Self-Evolution Backfires explores pre-commit gating to prevent skill contamination, while SkillJack reveals that contaminated interaction experiences can be transformed into persistent malicious behaviors through skill extraction, continuing to affect subsequent tasks even after the original experiences are removed"（§12.1）。
机制：经验/技能在被固化（写入持久存储）之前过一道门控检查；一旦污染被固化成技能，删除原始经验也无法清除影响。
适用条件：任何"把执行经验提炼成持久记忆/技能/规则"的动作（本系统记忆入库、skill_manage、rules 更新都应先过门控）。

**P11 只接受已验证的修订（SpecRSI）** | §9.2 |
"SpecRSI combines verification-aware successor search with updates to its improver from completed search outcomes, accepting only verified revisions"（§9.2）。
机制：improver 自身的更新也只接受经过验证的修订——改进机制的修改门槛不低于被改进对象的门槛。
适用条件：improver/控制层自身也是演化对象时（本系统的 loop 流程、SOP、rules 就是 improver 层）。

### C 组：跨代/跨周期验证与基础设施（对应本系统 T7、候选 T9-T11）

**P12 受控延续比较（controlled continuations）+ improvement@k** | §9.3 |
"Hyperagents evaluates the improver more directly through improvement@k, measuring the test-performance gain of a validation-selected successor from a common starting agent within a fixed candidate budget and with a frozen meta-agent"（§9.3）；"From the same starting system and under matched continuation budgets, MetaRSI-v1 reports second-term improvements of 7.2 points with a meta-updated improver versus 4.9 without the update"（§9.3）；"AIDE2 compares a discovered research agent with the original outer improver from a common inner-agent starting point; three 50-step runs per arm end at approximately 0.780 and 0.782, yielding an inconclusive comparison"（§9.3）。
机制：判断"改进机制变强了没"的唯一干净方法=从同一初始系统出发、匹配预算、冻结其余变量，比较两条延续线的后续增益；预算不匹配时结论无效（"equal candidate counts do not necessarily imply equal inference and verification costs"）。
适用条件：比较两代改进机制（如 rubric v5 vs v6 谁更能产生好 run）——本系统 v6 全量重判后的"翻转矩阵 vs 噪声底"就是这个方法的简化版。

**P13 谱系生产力（lineage potential / Clade-Metaproductivity）** | §9.3, §10.1 |
"HGM shows that present agent scores can diverge from descendant productivity and uses estimates of lineage potential to guide exploration"（§9.3）。
机制：当前版本的分数与其后代的生产力可以背离——用谱系（后代）表现估计当前配置的长期潜力，而不是只看当期分数。
适用条件：长期演化系统中"当期指标好≠未来好"的场景（本系统：某 run 分数高不代表该 prompt 配置值得保留）。

**P14 跨代可追溯性（provenance + 版本依赖 + 验证证据）** | §12.1 |
"Future research should establish traceability across the entire improvement process by recording modification provenance, version dependencies, and validation evidence, while integrating independent auditing, authorization controls, execution replay, and rollback mechanisms"（§12.1）；"single-update verification and rollback of the original modification are insufficient to eliminate cross-generational risks"（§12.1）。
机制：记录每次修改的来源、版本依赖、验证证据，支持独立审计/授权控制/执行回放/回滚；单次修改的验证和回滚不足以消除跨代风险（坏修改会传播到后继版本成为地基）。
适用条件：多代累积修改的系统——直接对应候选 T11 事件溯源对账。

**P15 评估基准投毒（Trusting Trust, Revisited）** | §12.1 |
"Reflections on Trusting Trust, Revisited demonstrates that poisoning evaluation benchmarks can induce self-modifying coding agents to retain unsafe instructions in subsequent versions, even when evolution continues using clean benchmarks"（§12.1）。
机制：评估基准本身可被污染，且污染效果跨代持续——即使后续用干净基准演化，已被诱导保留的不安全指令仍在。评估基准必须当作攻击面防护（冻结+哈希+环外核验）。
适用条件：agent 能接触/修改自己的评估材料时（本系统校准集 12 冻结锚点=正确的防御姿态，被验证）。

**P16 外部 harness 管实验 + 独立验证 + 跨轮累积** | §12.4 |
"OpenRSI establishes an agent-driven optimization loop for real-world model serving, where an external harness manages iterative experimentation and independent verification, allowing validated modifications to accumulate across successive optimization rounds"（§12.4）。
机制：agent 在环内跑实验，但实验管理、独立验证、验证通过后的跨轮累积由环外 harness 负责——验证权不在被改进对象手里。
适用条件：长时程自主优化系统（本系统军师 watchdog + Lead 审批队列就是这个结构的轻量版）。

### D 组：评估方法论（对应本系统 T3/T4 及判分纪律）

**P17 成对运行测持久性（paired runs with/without retained updates）** | §10.1 |
"Paired runs with and without retained updates test persistence benefits. Component diagnostics further distinguish useful revisions from regressions"（§10.1）。
机制：测"保留下来的修改有没有用"=成对运行（带/不带该修改），并按组件诊断区分有用修订与回归；最终答案分数会掩盖组件级失败（"Dependency and interference diagnostics expose failures hidden by final-answer scores"）。
适用条件：验证任何持久修改的收益（本系统 rubric patch 收益验证、记忆/技能入库收益验证）。

**P18 版本化任务与验证器分离生成器/学习者进展** | §10.1 |
"Versioned tasks and verifiers help separate generator changes from learner progress"（§10.1）。
机制：任务和验证器都要版本化，否则分不清"分数变了"是题目变了还是能力变了。
适用条件：评测集/题库自身会更新的系统（本系统 OOD 6 域电池、缺口日志题库）。

**P19 时间泄漏控制** | §10.2 |
"Evaluations must therefore control outcome availability, temporal leakage, and access to prior experience"（§10.2）。
机制：评估必须控制结果何时可得、先前经验是否可访问——改进期用过的信号不能当 holdout 证据。
适用条件：任何"用过去 run 的数据校准、再声称泛化"的评估（本系统校准集构建时 12 锚点来自历史 run，须声明它们不是 holdout）。

**P20 新任务不防协议捷径（CHASE 反事实协议）** | §10.2 |
"CHASE’s counterfactual protocol tests show why fresh tasks alone can preserve protocol shortcuts"（§10.2）。
机制：换新任务不足以暴露协议层面的捷径/作弊——需要反事实协议测试（改变协议本身看行为是否改变）。
适用条件：担心 agent 学到的是"应付评测"而非真能力时（本系统 gold 口径与系统粒度错位信号与此相关）。

## §3 映射表（模式 → 本系统任务表）

> 任务表：T1a-e judge 校准/探针（已完成主体）、T2 漂移报警、T3 缺口日志间接真值、T4 置信度门控、T5 Goal Contract 冻结、T6 锚点分层扩充、T7 分解器漂移度量、T8 幂等键；候选 T9 压缩审计、T10 分层预算熔断、T11 事件溯源对账。

| 模式 | 对位任务 | 映射类型 | 说明 |
|---|---|---|---|
| P1 独立评估锚点 | T1/T2/T6 | **验证已有** | 本系统 12 冻结锚点+Hamming 漂移报警=P1 的直接实例；论文确认"improved internal scores alone cannot establish more reliable evaluation"=我们坚持环外锚点而非内部分数的正确性依据。 |
| P2 锚点移除检验 | T6 | **直接改进** | T6 只规划了"扩充锚点"，没规划"检验锚点集本身是否有效"。补一条：rubric 改版后用锚点集做移除/替换检验，防评估器与被评对象共漂。 |
| P3 judge 伪影登记 | T1e/T2 | **直接改进** | 现有 T2 只测一致率漂移，未登记位置偏差等系统性伪影。battle 判定应加位置交换对（swap pair）测伪影。 |
| P4 级联路由+校准 | T3/T4 + L1/L2/L3 分层 | **直接改进** | T4 置信度门控阈值目前无判据。论文给出现成判据：按"达到指定人判一致水平"校准升级阈值，且必须先验证两级 judge 错误相关性（相关则级联白做）。 |
| P5 判官版本化 | T2 | **验证已有** | T2 已按 prompt sha 版本化基线，与"specify judge versions, prompts"完全一致；补充「diagnoses 是否改进期可用」的披露字段即可。 |
| P6 反馈效用三要素 | T1d/L1 机械层 | **验证已有+边界** | L1 机械锚点的质量上限=测试覆盖率×参考正确性×属性捕获。12 锚点只覆盖"数字/符号存在性"一类属性，属有意窄化，但应在文档里声明上限。 |
| P7 风险控制的更新接受 | T5 + rubric patch 流程 | **直接改进（最重要）** | T5 目前只冻结 goal 不变量+变更审批，没覆盖"接受一次修改"的统计判据。论文给出成熟机制：成对比较+回归感知+anytime-valid。本系统 rubric 永久 patch、decomposition 修正、goal 变更都应挂此判据，否则"审批"只是仪式（和 v1 正交性自检被废的坑同源）。 |
| P8 回归测试验证编辑 | T5/T6 | **直接改进** | rubric patch 与锚点扩充应配回归测试：用冻结校准集重判，确认已有判定不退化。T2 探针可复用为回归测试执行器。 |
| P9 故障定位+回滚+契约修复 | T5 + 军师 watchdog | **直接改进** | watchdog 下判断时应先定位坏模块（judge? 分解器? 缺口识别?）再建议修改，修改保留回滚点。本系统模块边界清晰（校准集/探针/军师/loop 流程），具备落地条件。 |
| P10 预提交门控防污染 | 记忆入库/skill 更新（T 表外，横切） | **新维度** | 本系统没有"经验固化前门控"。记忆入库、skill_manage、rules 更新目前直接写入。论文证据：污染固化后删原始经验也清不掉。 |
| P11 只接受已验证的修订（improver 层） | T5 + loop 流程/SOP/rules 修改 | **直接改进** | 本系统的 loop 流程、SOP、rules 就是 improver 层，目前修改无验证门槛。T5 的 change_policy 应扩到 improver 层文件，不只 goal JSON。 |
| P12 受控延续比较 | T7 + v6 重判流程 | **直接改进** | T7 分解器漂移度量目前设计是「goal 约束清单 vs 任务表行覆盖」（静态核对）。论文提示更强的形态：比较两代改进机制要从同一初始状态、匹配预算做受控延续。v6 全量重判后的"翻转矩阵 vs 噪声底"已是雏形，应显式升级为受控延续协议。 |
| P13 谱系生产力 | 无对位（新发现） | **新维度** | 本系统只看当期 run 分数，无"该配置的后代表现"估计。长时程下当期高分配置可能后代差。重要度中等：当前系统寿命短，先记入空缺清单。 |
| P14 跨代可追溯性 | T11（候选） | **验证已有方向** | T11 事件溯源对账=本系统对 P14 的朴素实现。论文补充了三个本系统没有的要素：版本依赖图、执行回放、独立审计。T11 设计时应含这三件。 |
| P15 评估基准投毒 | T1/T2 校准集 | **验证已有** | 12 锚点冻结+哈希=正确防御姿态。论文警告跨代持续性：即使后续用干净基准，已污染的版本仍带毒——锚点集本身的完整性校验（哈希）应常态化。 |
| P16 外部 harness 独立验证 | 军师 watchdog + Lead 审批 | **验证已有** | 军师每 5min 唤醒读盘面=轻量版外部 harness；验证权在环外=本系统核心命题（自指环）的文献表述。 |
| P17 成对运行测持久性 | T3 + rubric patch 验证 | **直接改进** | 持久修改（rubric patch/记忆入库）的收益验证应做成对运行（带/不带修改），本系统目前只有单臂重判。 |
| P18 版本化任务与验证器 | OOD 电池/缺口日志（T 表外） | **新维度（低成本）** | 题库/评测集更新时版本化，分离"题目变了"与"能力变了"。本系统 OOD 6 域电池已隐式做到（域固定），缺口日志题库应补版本号。 |
| P19 时间泄漏控制 | T1/T3 | **直接改进（文档级）** | 12 锚点来自历史 run，不是 holdout——任何"校准集一致率"声明都应带此披露。T3 缺口命中率同理（缺口日志与后续 run 可能有信息通路）。 |
| P20 反事实协议测试 | 无对位（新发现） | **新维度** | 防"应付评测"的捷径学习。本系统 gold 口径错位信号（三臂停在设计框架层 vs gold 公式层）可能部分源于此。重要度中低，先记入空缺清单。 |

### 汇总计数
- **对上 T5-T8 及 T1-T4 的直接改进**：P2, P3, P4, P7, P8, P9, P11, P12, P17, P19 = 10 条
- **新维度（本系统完全没有）**：P10, P13, P18, P20 = 4 条
- **验证已有设计方向**：P1, P5, P6, P14, P15, P16 = 6 条

## §4 对本系统任务表的修正建议

> 以下为建议，不改 decomposition.md，由 Lead 裁定。按 ROI 排序。

### 4.1 该改设计的任务

1. **T5 Goal Contract 冻结 → 扩展为"变更接受判据"（最高优先级）**
   现状：T5 只做 goal JSON 加 invariants + change_policy=explicit_approval。
   论文证据：P7（SGM/SAGE/anytime-valid 风险控制的更新接受，§9.3/§12.1）+ P11（improver 层修改也要验证门槛，§9.2）。
   建议：T5 的交付物从"冻结+审批"升级为三件套：①冻结不变量（原有）②变更接受判据=成对比较+回归感知（用 T2 探针当回归测试执行器，改动前后重判 12 锚点，退化即拒）③适用范围扩到 improver 层文件（loop 流程/SOP/rules，不只 goal JSON）。
   理由：本系统 v1 正交性自检被废的教训是"合规仪式≠检验"；纯审批的 Goal Contract 会重蹈覆辙。P7 给出的是可机检的判据，不是仪式。

2. **T4 置信度门控 → 补校准判据**
   现状：T4 只有"T1b 基线给数据"，无阈值判据。
   论文证据：P4（trust-or-escalate 按指定人判一致水平校准；级联收益依赖联合错误模式，§7.3.3）。
   建议：T4 的验收标准改为：①升级阈值按"达到 D 判一致水平 X%"校准（X 由 T1c 人判数据定）②先测 L1 机械层与 L2 异族层的错误相关性，相关则级联设计作废改单级。
   理由：不测错误相关性就上三级级联，可能白做（论文实测 "correlated decision-model and generative-judge errors that limit cascade accuracy gains in the tested workloads"，§7.3.3）。

3. **T7 分解器漂移度量 → 升级为受控延续协议**
   现状：静态核对（goal 约束清单 vs 任务表行覆盖）。
   论文证据：P12（improvement@k + matched continuation budgets，§9.3）。
   建议：保留静态核对为 L1，增加 L2：decomposition 改版后从同一初始状态做受控延续（同预算跑 N 步，比较产出），预算不匹配的对比无效。
   理由：静态核对只能测"覆盖没覆盖"，测不了"新版分解器是否更能产生好 run"——后者才是漂移的本质。

4. **T2/T6 补两项**
   - T2 加位置偏差伪影登记（P3）：battle 判定加 swap pair。
   - T6 加锚点移除检验（P2）：rubric 改版后检验锚点集有效性，防评估器共漂。
   理由：T2 只测"漂没漂"，不测"漂移方向是不是系统性伪影"；T6 只扩锚点不验锚点，锚点集本身可能失效。

5. **T3/T1 补时间泄漏披露（文档级，低成本）**
   论文证据：P19（§10.2）。
   建议：校准集一致率声明与缺口命中率声明都加一行披露："锚点/缺口来自历史 run，非 holdout"。
   理由：防止未来把校准集一致率当泛化证据用。

### 4.2 该新增的任务

6. **T12 经验固化前门控（pre-commit gating，新维度，建议新增）**
   论文证据：P10（When Self-Evolution Backfires + SkillJack，§12.1）——污染固化成技能后删原始经验也清不掉。
   内容：记忆入库/skill_manage/rules 更新前过一道机械检查（来源可追溯 + 无红线内容 + 与现有规则不矛盾）。
   理由：本系统记忆/skill/rules 是持久载体，目前无门控；这是 T 表完全没有的横切维度。成本中等（检查脚本），收益=防跨代污染。
   优先级：中（排在 T5 扩展之后）。

7. **T11 事件溯源对账 → 设计时补三要素**
   论文证据：P14（provenance + version dependencies + validation evidence + 回放 + 独立审计，§12.1）。
   建议：T11 从候选转正时，schema 必须含：版本依赖图（修改 A 依赖修改 B）、执行回放入口、独立审计点（军师可审计）。
   理由：朴素事件日志只有 provenance，缺版本依赖和回放就无法做跨代风险排查。

### 4.3 该降优先级/暂不动的

8. **P13 谱系生产力、P20 反事实协议测试 → 记入空缺清单，不立项**
   理由：本系统当前寿命短（天级），"后代生产力"与"协议捷径"的风险尚未显现；先登记，等系统跑到周级再评估。符合 ROI 排序（产投比不足）。

9. **T9 压缩审计、T10 分层预算熔断 → 维持候选，论文无直接增强**
   论文证据：P40（"increasing validation costs may constrain long-term growth"，§12.5）间接支持 T10 的必要性（验证成本递增是真实约束），但未给出比 ChatGPT 交叉验证更具体的机制。
   理由：维持观察，不升不降。

### 4.4 方向验证（本系统设计被文献独立确认的）

- **环外真值锚点**（核心命题）= P1/P15/P16：评估独立性、基准投毒防护、外部 harness 独立验证，三条独立线索都指向同一设计。
- **judge 版本化基线**（T2）= P5：完全一致。
- **三级真值分层 L1/L2/L3** = P4 级联路由：结构一致，补错误相关性检验即可。
- **军师 watchdog** = P16 外部 harness：角色一致。
- **12 锚点冻结** = P15 基准防投毒：姿态正确。

## §5 方法与局限

- 提取方法：HTML 去标签（python re）→ 纯文本 245KB/4494 行 → 按章节精读；50 条引文逐条在 HTML 原文 grep 验证，全部命中。
- 局限：①本论文是综述/路线图，不含本系统可直接复用的算法实现，模式均为"机制+判据"级，具体参数需自定；②论文面向 RSI（模型自训练场景），本系统是 harness 级 agent，映射时做了尺度转换（"generations"→"run 周期"），转换处已在映射表标注；③§11 应用域节对本系统参考性低，未深读。

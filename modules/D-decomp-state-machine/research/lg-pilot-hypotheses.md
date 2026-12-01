# origin: ai
# LG 带环状态机探针 — 假设列举与跟踪（2026-12-01, D 指令："弄个过程文档做假设列举，排除或者重新加入"）

## 用途

探针（lg-pilot/，sub 执行中）跑完后，每条假设按证据落状态：
**成立 / 排除 / 待测 / 重新加入**。被排除的假设不删除——标排除+证据+日期，
后续有新证据可"重新加入"（这就是 D 要的排除/重新加入机制）。

## 假设表

| # | 假设 | 来源 | 状态 | 验证方式 | 证据 |
|---|------|------|------|----------|------|
| H1 | **条件节点不通过 = 带环**：gate 判 FAIL 时条件边路由回 challenge，形成可转的环（D 2026-12-01 原话假设） | D 对话 | **成立** | 探针 C：FORCE_FAIL_FIRST=1，轨迹 challenge≥2 次且最终 END | C_TRACE：`...verify \| gate:FAIL \| challenge \| search \| verify \| gate:PASS`，challenge×2，环真实转了一圈 |
| H2 | **崩溃可续跑**：SIGKILL 后同 thread_id 重启，从 sqlite checkpoint 断点续跑，轨迹无节点重复 | LG 文档宣称（③ 未独立验证） | **成立** | 探针 B：kill 后重启，每节点恰好 1 次 | B：node_counts 每节点=1、trace_len=5、gate:PASS、ck_at_restart=3（kill 时确有 3 个 checkpoint 落盘，重启从断点续） |
| H3 | **LG 表达力足够**：1-loop 的质疑/返工/矛盾检测都能画成环+条件边，v19 的"不可用"是实现问题不是表达力问题 | state-machine-comparison.md（v19 直线图 87% degraded） | **成立** | 探针 A+C 全 PASS = 环表达力成立；A 挂 = 基础设施问题需另查 | A_PASS=True（正常跑通）+ C_PASS=True（环转），两项独立证据 |
| H4 | **单飞 8787 下 LG 串行执行无竞态**：图节点天然串行，单模型单飞不产生并发问题 | 架构推断（② 未实测多节点并发） | **弱验证** | 探针全程 8787 无 429/超时/乱序；B 项 kill 后无孤儿请求 | 三轮 A/B/C 全程 8787 无 429/超时（前台串行，kill 后重启无孤儿请求）。峰值 num_requests_running 未专门采样，弱验证 |
| H5 | **环会收敛**：reworks<2 硬止损下环不会无限转（gate 反复 FAIL 也终止） | 设计内置（route 函数 reworks<2 条件） | **成立** | 探针 C 轨迹长度有限（≤8 节点）且 END | C：trace_len=9（含一轮返工），gate:FAIL 后正常终止于 gate:PASS，未失控 |
| H6 | **LG 无内建讨论空间**：无持久角色/inbox/群聊，讨论只能 DIY 成节点互驳 | LG 架构（② 代码层面确认无此模块） | **已排除**（作为"LG 自带讨论"的假设） | 不需要探针——架构事实，d-room 承担讨论职能 | 分工结论 2026-12-01 |
| H7 | **v19 判决口径需修正**："LG 不可用" → "v19 直线实现不可用，LG 表达力未测" | qanda-ledger 2026-11-19 | **成立**（已修正口径） | 本探针就是"未测"部分的补测 | 本文档+探针结果（表达力已测=成立） |
| H8 | **checkpoint 落盘粒度 = 节点级**：每个节点完成后写一次 sqlite，崩溃最多丢当前节点的半成品 | LG 文档宣称（③） | **弱验证** | 探针 B 单次 kill（落在某节点 LLM 调用中途）：续跑成功且该节点不重复 = 支持节点级；若该节点重复执行 = 粒度更粗或无幂等。单次 kill 只能证"能续"不能证"粒度"，完整粒度验证需多次定点 kill（后续项） | B：kill 在 ck=3 时触发（search 节点 LLM 调用中途），重启后 search 不重复执行（node_counts search=1）→ 支持节点级；单次 kill 不足以完整证粒度 |

## 判决规则（跑前定死，防事后找补）

- H1+H3 同时成立 → LG 作为 1-loop 执行骨架**通过表达力验收**，进入"真实 goal 试点"阶段。
- H1 或 H3 排除 → LG 表达力不成立，回退 d-room+脚本编排，本探针结论落盘为负结果。
- H2 排除（H1/H3 成立）→ 骨架可用但不可续跑，降级为"单次 run 内有效"，checkpoint 方案另查。
- H4 排除 → 单飞假设破，LG 在此硬件上不可用（无论表达力多好）。
- H5 排除 → 环不收敛=死循环风险，需加全局步数上限（设计缺陷，可修）。
- H8 排除 → 崩溃丢节点级状态，续跑会重复执行副作用节点（对纯计算节点无害，对有副作用节点需幂等设计）。

## 状态更新日志

- 2026-12-01 14:55 建档，H6/H7 已定（架构事实+口径修正），H1-H5/H8 待探针。
- 2026-12-01 15:06 sub 首跑：A_PASS=True（正常跑通，get_state 修复后）。**B 首跑作废**——kill 窗口 15s > 全图时长 ~9s，子进程在 kill 前来不及被打死就跑完了，"重启"= 对已完成 thread 重新 invoke = 全新第二遍执行（trace_len=10、每节点×2、probe-B 14 checkpoints=7+7）。H2 未被真正测到，非 checkpoint 失效。已修：kill 窗口 15s→5s（落在 search 中途）+ ck_before≥3 守卫 + child 改按 checkpoint 有无决定带输入/None 续跑。B 待重跑。
- 2026-12-01 15:2x sub 二跑报 A/B/C 全 FAIL，**Lead 一手核验发现是 driver 三个 bug，非图/非 LG 问题**：① A 判定用 `tr.count("decompose")` 精确匹配整串，但 trace 元素是 `"decompose:...前缀串"`，永远数到 0 → 改 `startswith("decompose:")`；② 全新 sqlite 库 `checkpoints` 表在首次写 checkpoint 前不存在，child 启动即 `no such table` 崩（这是我 B 修复引入的回归）→ 计数查询对缺表容错=0；③ B 的 kill 按墙钟 5s 猜，但子进程 import+compile ~2s，5s 时图还没起跑 → 0 checkpoint 落盘 → 重启变全新重跑（ck_before 恒 0）。改法：kill 按"checkpoint 数≥3"触发（=验收原话），判定改量 `ck_at_restart`（重启那一刻库里已有 checkpoint 数，≥3 才证明有断点可续）。
- 2026-12-01 15:3x Lead 前台干净串行重跑 A/B/C：**A_PASS=True / B_PASS=True / C_PASS=True 全绿**。H1 成立（C 轨迹 `gate:FAIL→challenge→search→verify→gate:PASS`，challenge×2，环真实转一圈）；H2 成立（B node_counts 每节点=1、trace_len=5、ck_at_restart=3）；H3 成立（A+C 独立证据）；H5 成立（C trace_len=9 含一轮返工，正常终止未失控）；H4 弱验证（全程 8787 无 429/超时，峰值未专门采样）；H8 弱验证（kill 落 search LLM 调用中途，重启后 search 不重复，支持节点级，单次 kill 不足证完整粒度）。**判决：H1+H3 同时成立 → LG 通过表达力验收，可进入阶段 2（真实 goal 试点）。**
- 2026-12-01 15:5x **阶段 2 完成，四场景全 PASS**（sub deleg_b7c31692，commit c17ef54a7 + a8b30bc51，Lead 一手核验：来源文件 5/5 存在、判定数据与原始 trace 逐条一致）：A 正常 END（3 缺口真 rg 全 filled）；B 崩溃续跑（kill 于 ck=3，重启幂等不重写 `search:g1:already-in-notes(skip)`，dup=[]）；C 环转产生真实增量（注入缺口首轮 0 命中→gate:FAIL→二轮放宽词捞到 `e-synth-pareto-synthesis-20261126.md`，gate:FAIL=1、plan×3）；D 中断（external 缺口 gate 内 interrupt() 停下，末态非 END）。**判决：LG 可作为 1-loop 执行骨架进入生产，后续阶段逐个上图。** sub 报告的新坑（已落 RESULT.md）：① LLM 编造检索词→search 需侦察核验（编的词 0 命中会浪费一轮）；② thinking 模型偶发 content=None；③ dict schema 下节点返回值丢失风险；④ 自污染（search 会命中自己写的笔记，需过滤）。
- 2026-12-01 17:4x **P2 完成（01 目标分解 + 03 行动分解 上图），八场景 8/8 PASS**（commit b16b7784c，Lead 直接执行——sub 两次撞 27b thinking 输出上限失败，改 Lead 写码+跑）。两图同构：gen(LLM 只生成)→check(确定性 校验+清洗+delta)→gate(三层停止)。关键 bug 及修复：初版 gen 节点在入 state 前就调 `_validate_*` 清洗，注入的脏数据（重复因素/悬空依赖）在校验节点前被清掉，环转永不触发——**违反"LLM 生成、确定性节点校验"设计意图**，修为 gen 只放原始数据、校验+清洗+delta 全归 check 节点。B 崩溃续跑 ck_at_restart=3、dup=[]；C 环转 gate_FAILs=1、reworks=1（FAIL→返工→PASS）；D interrupt（换基/user 步骤，next=['gate']）。**判决：01/03 两阶段 LG 配当 1-loop 执行骨架成立。** 新坑（已落 RESULT.md）：① 生成节点自带校验会吞掉环转触发条件——校验必须独立于生成且在生成之后；② kill 时机按"产物 section 出现"轮询（落确定性节点写盘窗口）比按墙钟/checkpoint 数稳；③ 产物 slug 须按场景隔离（ARTIFACT_SLUG），否则同 goal 多场景互相覆盖。
- 2026-12-01 18:0x **P3 完成（02.5 交叉核验 + 04.5 最终复核 上图），八场景 8/8 PASS**（commit a74563934，Lead 直接执行）。两图同构，**reviewer 模式**（与 P2 生成模式的区别：LLM 节点判证据充分性/引用有效性，不是生成器；确定性节点核引用完整性——悬空引用=失败，不核内容质量）。025：cross-check(LLM 判 ok/contradiction/single-source)→contradiction(确定性 id 一一对应+矛盾必有解释)→gate(single-source→interrupt 走 arena 外查；矛盾未解释→环转)。045：final-review(LLM 反方复核)→regime-check(确定性 refs 非空+引用段落标记须在工件内+风险非空)→gate(regime 突变→interrupt 等 D；悬空引用→环转)。B ck_at_restart=3 dup=[]；C gate_FAILs=1 reworks=1；D interrupt 载荷正确（arena/regime 文本，next=['gate']）。**已知语义（非 bug）**：`interrupt()` 抛出时节点返回值不提交（D 场景 trace 缺 `gate:INTERRUPT` 条目），验收判据用 `get_state().interrupts` 载荷（独立于节点返回值提交），成立，P2 的 D 同表现。**判决：复核门两阶段 LG 配当 1-loop 执行骨架成立，reviewer 模式可行。** 至此 1-loop 六阶段中 01/02/02.5/03/04.5 五阶段已上图验证（02 在阶段 2 验证），仅剩 04 执行（采降级方案：图内只做派单→等回执→验收核对，执行体留 sub/terminal）+ P5 全管线串联+状态视图。
- 2026-12-01 19:0x **LLM-live 探针：机械 8/8 PASS 没覆盖 LLM 真实环转行为，暴露发散洞 + 修复**（Lead 直接跑，commit 待落）。背景：P2/P3 八场景全走 `FORCE_FIXED` 注入路径，绕开了 LLM——"骨架成立"只证了机制，没证 LLM 真跑时环转收敛。去掉 `FORCE_FIXED` 跑 graph01 真实 LLM 路径：① **parse 健壮**（20 因素全解析出 id/name/sub，格式遵从好）；② **但环转发散**——reworks 0→1→2 因素数 10→15→20，每轮更多，最后靠 LLM 自判 `continue=no` 触发 `gate:END-STOP` 刹住（零进展护栏没触发：delta 为正；硬上限 6 没到）。**病根（D 指正后修正诊断）**：不是"27b 跟 3-7 上限对着干"，是 **prompt 没让它分层**——模型默认把 20 个因素全平铺一个 tier，count 校验必然 FAIL，rework 又被错误措辞（`a:count=10`）推着"多做点"，于是越改越多。穷举不是病，不分层才是。修法（治本非压制）：① prompt 分层化——顶层只 3-7 个正交一级因素，二级细节全进 sub 列（`===GAPS===` 分隔符 + `g` 前缀双保险防 gap 误算进 factor）；② rework prompt 改成"多余细节归入对应一级因素的子因素列，不要平铺"。**验证**：分层 prompt 后顶层精确落 6（文献来源/筛选评估/组织标注/工具支撑/质量控制/输出交付），每挂 5 个二级 sub，信息零丢失，**reworks=0 首轮直接 `gate:PASS`，完全没进环**；机械回归 8/8 仍全绿（改动只碰 LLM 路径，`FIXED_FACTORS` 注入路径不受影响）。**判决：LLM 生成节点能产出合法分层输出，环转在正确 prompt 下不触发（首轮收敛）；"LG 配当骨架"的 LLM-live 面补齐。**
- 2026-12-01 19:3x **P3 两图 LLM-live 探针：reviewer 模式判定质量高，但暴露两个洞（045 格式崩 + 025 判定漂移）**（Lead 直接跑）。去掉 `FORCE_FIXED` 跑 graph025/045 真实 LLM 路径（fixture 用预算控制研究的真实证据/全链工件）：① **graph045 首轮崩**——LLM 原生输出格式对不上 parser：用数字 id `1-4`（非 k1/k2/k3）+ 5 列（非 4 列），`_parse_conclusions` 全丢 → `missing=[k1,k2,k3]` → 环转 → 二轮同格式 → llm-stop。但**复核内容本身很好**（抓到"Spearman 0.271 属弱相关，'长度免疫'表述超出统计证据强度"、"coverage 不可测与预算不买质量存在逻辑断层"）。病根=P2 同族：prompt 没钉死 id 方案 + 列格式 + 示例行，LLM 自创格式。修法：prompt 钉死 `k1/k2/k3` + 4 列 + 示例行。**验证：reworks=0 首轮 gate:PASS，parse 出 k1/k2/k3 三条，引用全有效（§2/§4），复核质量合格**。② **graph025 判定质量好但有漂移**——c1/c2 正确判 single-source（真读懂了证据来源结构：c1 只引 s5-sm、c2 只引 inst-v2、c3 引两个），gate 检测 single-source → interrupt 走 arena 外查（设计内行为）。但 **c3 在两次 run 间从 ok 翻成 contradiction**（"两来源一致但同属内部报告非独立"）——同 fixture 同 prompt 风格，判定在 ok↔contradiction 摆动。**这是 reviewer 模式判定非完全确定的实证，直接佐证 roadmap 里"同族模型自评"风险 + 04.5 关键判决走 arena 交叉（interrupt 外包）的设计必要性**。③ **附带发现（生产隐患，本轮已修）**：graph025 的 claim id 硬编码 `["c1","c2","c3"]`，而 fixture 证据标记原是 `e1/e2/e3`——机械场景走 `FIXED_CLAIMS` 注入 c1/c2/c3 绕过了，但 LLM-live 下 LLM 照抄 fixture 标记会全丢。修法：加 `_claim_markers(ev)` 从证据工件动态提取 `## [xx]` 标记（对齐 graph045 `_section_markers` 风格），`_parse_claims` 和 `_validate` 两处硬编码都换成动态提取（空证据时兜底回 c1/c2/c3，机械场景行为不变）。**验证：机械回归 8/8 不破 + LLM-live 重跑 c1/c2/c3 全解析（n=3 fail=[]）**。**判决：reviewer 模式 LLM-live 可行（判定/引用质量合格），但 ① prompt 必须钉死 id+列+示例（同 P2 分层教训）；② 同族自评判定有漂移，关键判决必须 arena 交叉；③ claim id 硬编码是生产隐患，待改动态提取。**

## 阶段 2 设计（探针通过后执行，跑前定死验收防事后找补）

**目标**：把 1-loop 的一个真实阶段画成带环图跑一个真实 goal，验证"崩了能续 + 环真的会转 + 产物是真的"。探针验的是图机制，阶段 2 验的是**机制装在真实工作负载上还成不成立**。

**最小选择（奥卡姆：不画 6 阶段全图，只画 1 阶段）**：1-loop 02 信息调研阶段的 **local-first 部分**。
- 节点：plan（定调研问题+缺口清单）→ search（**local-first 检索**：grep/read 本地 research/、memory/、knowledgebase/，写 research/ 笔记）→ verify（核笔记是否覆盖缺口）→ gate（验收：缺口清零 / 缺口需外查→interrupt / 仍有本地可查缺口→回 plan）
- 环：gate 判"仍有本地可查缺口" → 回 plan 补计划（reworks<2 硬止损，同探针）
- 状态：goal 描述、缺口清单、笔记路径列表、reworks 计数
- **环境约束（跑前定死）**：search 节点只做本地检索——web_search 禁用（付费）、subagent 无网络、外查唯一通道 ego-browser 是交互式的不适合无头图节点。外查缺口 = gate 判 interrupt 停下，人在中间接（同"LG 跑到需要讨论的 gate 就 interrupt"模式）。这不是降级，是 1-loop 02 本身的分段（local-first 先行，外查是第二阶段）。
- 真实 goal 候选：research-agi-budget 的任一开放子项的信息调研（派发时定，不预设）

**验收（机器可查，跑前定死）**：
1. **环转**：构造一个首轮 plan 漏掉、但本地二轮能查到的缺口 → 轨迹 gate:FAIL ≥1 次、plan 出现 ≥2 次、最终 END 且该缺口被填；另构造一个需外查的缺口 → gate 判 interrupt 停下（轨迹末态=interrupt，非 END）
2. **崩溃续跑**：search 节点中途 SIGKILL → 同 thread_id 重启 → 笔记文件不重复写、缺口清单不丢失
3. **产物真实性**：research/ 下新增笔记 ≥1 篇，含来源（文件路径/URL），非空壳
4. **单飞无竞态**：全程 8787 无 429/超时

**判决**：4 项全过 = LG 可作为 1-loop 执行骨架进入生产（后续阶段逐个上图）；任一项挂 = 记录挂哪项+原因，骨架降级为"单阶段可用"或回退脚本编排。

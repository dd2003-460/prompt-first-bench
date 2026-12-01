# LG 移植 1-loop：端到端路线图

> 2026-12-01 · Lead 落盘（D 问"有完整规划吗"后补账）。
> 验收物：1-loop 六阶段全部跑在 LG 带环状态机上，D 通过状态视图（非 graph 渲染）看到项目进展。
> 前置判决：阶段 1 表达力 PASS（220435b13）、阶段 2 真实负载 PASS（c17ef54a7）。

## 0. 设计原则（阶段 1/2 已验证，不变）

1. **LLM 只在"生成"节点**：拟缺口/拟步骤/复核判断用 LLM；检索/核对/裁决/依赖检查全确定性。
2. **每阶段一个带环子图**：work → verify → gate，gate 不过环转（rework 有上限），跨阶段 repair 走条件边回退。
3. **interrupt() 是人工/外部接口**：owner=user 的步骤、外查缺口、arena 核验——停下等人接，不硬闯。
4. **每节点 ≤1 次 LLM 调用**，8787 单飞，全程可轨迹回放。
5. **停止机制（2026-12-01 D 修订：停止判据动态化）**：每轮 rework 前 LLM 自判"剩余缺口还有检索空间吗"（信源可用性/数量是动态的，固定轮数预算是错判据）；护栏 1=零进展（连续 2 轮填充增量为 0 → 强制停，确定性、不依赖 LLM 状态，崩溃续跑后依然成立）；护栏 2=硬上限（6 轮封顶，防状态损坏）。

## 1. 阶段映射表（1-loop → LG 子图）

| 1-loop 阶段 | LG 节点构成 | LLM 节点 | 确定性节点 | 环/回退 | interrupt |
|---|---|---|---|---|---|
| 01 目标分解 | decompose → ortho-check → gate | decompose（递归分解） | ortho-check（正交/完备机械核对：因素重叠检测、空缺清单非空、叶子原子性） | 不原子→回 decompose | 换基（不可逆）→interrupt 等 D |
| 02 信息调研 | plan → search → verify → gate | plan（拟缺口/检索词，已验证） | search（真 rg 本地优先）、verify（笔记覆盖核对） | pending→回 plan（≤2） | external 缺口→interrupt |
| 02.5 交叉核验 | cross-check → contradiction → gate | cross-check（对抗核验 prompt） | contradiction（来源数≥2、独立性机械核对） | 矛盾未解释→回 cross-check | arena 对抗核验→interrupt（外包通道） |
| 03 行动分解 | step-gen → dep-check → gate | step-gen（步骤生成+owner 标注） | dep-check（依赖环检测、owner 标注完整性、验收方式非空） | 有环/缺 owner→回 step-gen | user 步骤确认→interrupt |
| 04 执行验证 | exec → accept-check | （无，或 exec 内嵌 sub 调用） | accept-check（对照 03 验收方式逐项核产物存在性） | 验收不过→回 exec（≤2） | 长时任务/危险操作→interrupt |
| 04.5 最终复核 | final-review → regime-check | final-review（反方复核 prompt） | regime-check（证据链完整性机械核对：每结论有来源引用） | 缺口→条件边回退到 repair_stage 对应子图 | 换基/regime 突变→interrupt 等 D |

**reviewer 的角色**（00-common-review）：每个 gate 节点内置 reviewer prompt（独立 prompt + 只读工件），回执 = gate 判定输入。已知弱点：同族模型自评 → 关键判决（04.5）加 arena 交叉（interrupt 外包），与现有"环外校验"规则对齐。

## 2. 分阶段实施（每阶段验收 = 四场景同款：正常/崩溃续跑/环转/中断）

| 期 | 内容 | 工作量 | ROI | 依赖 |
|---|---|---|---|---|
| P2 | 01 + 03 上图（两个纯规划阶段） | 中（复用 02 的图骨架） | **最高**——这俩是 Lead 现在手工干的活，自动化省最多人力 | 无 |
| P3 | 02.5 + 04.5 上图（复核门） | 中 | 高——质量闸，防"假完成"下游叠加 | P2 |
| P4 | 04 执行上图 | 大（任意命令执行、长时任务、sub 调度） | **低**——建议 04 留在图外：LG 只管状态跟踪+验收核对，执行仍走 sub/terminal | P3 |
| P5 | 全管线串联 + 状态视图 | 小 | 高（D 可见性需求） | P2-P4 |

**P4 的降级方案（推荐）**：04 不放进 LG 节点内执行。LG 的 04 子图只做"派单→等回执→验收核对"，执行体仍是 sub/terminal（现状已跑通）。理由：把任意命令塞进图节点 = 崩溃恢复语义爆炸（kill 在 rm 中途怎么办），收益却低——执行层已经有 2-loop 管着。

## 3. 状态视图设计（D 的可见性需求）

D 要看项目状态，不看 graph。三层：

1. **LG 每节点落盘状态文件**：`<goal>/lg-status.json` = {当前阶段, 当前节点, 缺口计数, rework 计数, 最近 5 条 trace, 更新时间}。确定性写入，不靠 LLM。
2. **bridge 到 stage-gate**：gate PASS → stage_advance；interrupt → 状态标"等人接"。D 现有的 stage-gate 视图（stage_status）直接复用，不用新造 UI。
3. **人话摘要**：状态文件里带一行 `summary`（如"02 进行中：5 缺口已填 3，二轮检索中"），由确定性模板拼，不靠 LLM 总结。

## 4. 风险与对策

| 风险 | 对策 |
|---|---|
| 同族模型自评（reviewer=同模型） | 关键判决（04.5）arena 交叉 interrupt；平时标"仅相对有效" |
| LLM 编造检索词/步骤（阶段 2 已实证） | 确定性核验前置（_drop_dead 模式推广到所有 LLM 节点输出） |
| 崩溃恢复语义随节点复杂度膨胀 | P4 降级方案：执行留图外；图内节点只做读/写文件/LLM 调用三类幂等操作 |
| 自污染（search 命中自己产物） | 检索排除本 goal 输出目录（已实现，推广） |
| 全管线 LLM 调用成本 | 估算：单 goal 全程 15-25 次 27b 调用，8787 单飞 <30 min，成本可忽略 |

## 5. 当前判决与下一步

- **判决**：路线成立。P2 完成（01+03，8/8 PASS，b16b7784c）、P3 完成（02.5+04.5，8/8 PASS，a74563934）。P4 采降级方案。**LLM-live 补齐（2026-12-01）**：机械 8/8 全走 `FORCE_FIXED` 注入，没证 LLM 真跑时环转收敛。P2 graph01 首轮发散（10→15→20），病根=prompt 没让它分层（模型默认平铺一个 tier，非"跟 3-7 上限对着干"），prompt 分层化后首轮精确落 6 个一级+30 个二级 sub、reworks=0 直接 PASS。P3 两图 LLM-live：graph045 首轮崩（LLM 自创数字 id+5 列对不上 parser），prompt 钉死 k1/k2/k3+4 列+示例行后 reworks=0 首轮 PASS、复核质量合格；graph025 判定质量高（真读懂证据来源结构）但 c3 在 run 间 ok↔contradiction 漂移——**同族自评判定非完全确定的实证，佐证 04.5 关键判决必须 arena 交叉**。机械回归 8/8 均不破。
- **P2 经验（P3 已沿用）**：① 生成节点不校验，校验+清洗+delta 归确定性 check 节点；② kill 时机按产物 section 轮询；③ 产物 slug 按场景隔离；④ sub 写大代码撞 27b 输出上限（两次实证），图代码 Lead 直接写，sub 只跑验证/写报告。
- **P3 新增经验**：① reviewer 模式可行（LLM 判证据充分性、确定性核引用完整性，与生成模式同构）；② `interrupt()` 抛出时节点返回值不提交——验收判据用 `get_state().interrupts` 载荷，不用 trace 末条。
- **LLM-live 新增经验（2026-12-01）**：① 机械场景（`FORCE_FIXED` 注入）只证机制不证 LLM 行为，"骨架成立"必须补 LLM-live 探针（去 `FORCE_FIXED` 跑真实路径）才算补齐；② 发散/崩的病根常是 prompt 没说清结构（平铺 vs 分层 / id 方案+列数+示例行），不是模型能力或上限冲突——修 prompt 比加约束/改图便宜且治本；③ 分层（顶层 3-7 + 细节进 sub）比压制（"只保留 3-7 个"）对——信息全留、只归层，压制会真丢信息；④ **reviewer 模式同族自评判定有 run 间漂移（ok↔contradiction），关键判决必须 arena 交叉（interrupt 外包），不能信单模型自评**；⑤ LLM 节点输出格式必须钉死（id 方案+列数+示例行），parser 硬编码 id 是生产隐患——应像 graph045 用 `_section_markers` 动态提取合法标记。
- **P0 完成（2026-12-01）**：graph01 二级层强化。prompt 加 `===SUBS===` 段（每个二级一行：一级id/二级名/交付物/验收标准），parser 挂 `sub_detail`，gate 仅 LLM 路径检查（SUBS 段完全缺失才 fail，部分缺失只记 trace 不 rework——避免格式螺旋），artifact 落盘二级要素。**LLM-live 验证：28/28 二级全带交付物+验收（01 阶段两项口径 100%；此前 P0 之前产物用四项全量口径仅 17%，因当时二级是纯名词连两项都不满足），reworks=0 首轮 PASS**。样例质量具体可验收（"命名规则配置文件 | 所有文件 100% 匹配正则校验"）。
- **driver 修复（2026-12-01）**：`run.py clean()` 原来只删 RESULT+artifact，不清 DB 里该 thread 的 stale checkpoint——B（崩溃续跑）场景第二次跑时首次 spawn 就 resume 到脏状态，`ck_at_restart>=1` 断言挂掉。表现为"机械回归 6/8"（01-B/03-B False），与图机制无关。修复：clean() 加 `delete from checkpoints where thread_id='p2-<tag>'`。验证：B 场景连跑两遍（第二遍带残留）PASS，全量 8/8 不需预清 DB。
- **P0.5 完成（2026-12-01）**：LG 接真实 goal 端到端（graph01 真实路径，无 fixture）。goal=「设计预算控制实验：验证预算大小(300/500/800 tokens)对研究覆盖面的影响，在 Pareto 边界上选择性价比最优的预算档位」（取自 research-agi-budget 子项④）。结果：reworks=0 首轮 PASS，6 个一级（BUDGET/COVERAGE/EXPERIMENT/ANALYSIS/COST-BENEFIT/APPLICATION）、30 个二级全带 wp 要素（100%）、5 个真实 gap（含 external：API 限流对实验一致性的干扰）。样例质量贴合 goal（"300 tokens基准组: 实验配置文档+执行记录 | 完成3次独立实验且token消耗误差<5%"）。**两个观察**：① LLM 自发用语义 id（BUDGET 而非 1）——parser 不硬编码 id 方案，兼容；② 300/500/800 三个基准组二级本质是同一任务的不同参数化，正交性存疑——ortho-check 只做机械核对（dups/atomic），语义正交性靠 LLM 自律，这是已知局限（reviewer 图 graph025 可补）。
- **状态机选型调研 + 补强②完成（2026-12-01）**：D 问"有没有可改节点的可靠状态机"。8 候选（LG/XState/Temporal/Prefect/Dagster/Inngest/Restate/Camunda）GitHub 数据 + ChatGPT/Perplexity 交叉（详见 `research/state-machine-survey.md`）。结论：**不换骨架**（两站一致：本地单机 Python agent 首选 LG+SQLite；"改图"需求=conditional edges+interrupt+阶段回退，LG 已覆盖；Camunda 太重/XState 是 JS 生态）。LG 可靠性短板真实（super-step 粒度/副作用非 exactly-once/非真 event sourcing，两站一致+本次 journal 实测第一手证据）。**补强②已落地**：`journal.py`（Execution Journal 从 checkpoint 拆出，append-only JSONL，LG 原生 callback 接入）+ B 场景独立性断言（checkpoint 全删后 journal 仍存活、seq 跨进程连续）。P2 回归 8/8 全绿。踩坑：callbacks 必须进 config 不能进 invoke kwarg；on_chain_end metadata 不带 langgraph_node。
- **复杂推理 goal 探针（2026-12-01，D 质疑"文献调研 goal 全是先验知识可决定、不正交不完备、无结构化推理"后换 goal 重跑）**：goal=「Mac 32GB 本地部署 Qwen3.8-27B（Qwen/Qwen3.8-27B-Instruct），OpenAI 兼容 API，首 token<5s、8k 上下文、内存≤30GB」。reworks=0 首轮 PASS，6 一级/28 二级/6 gap。**发现：分解质量由 goal 的信号密度决定，不由图机制决定**——开放 goal（文献调研）产出 PM 教科书清单（纯回忆，二级是"相关性阈值/命名规范"），约束 goal（硬数字+硬件+时限）产出技术方案（二级是"Q4_K_M vs Q5_K_S 三维权衡/32GB 内存分配预算 20+8+4/Metal Flash Attention 成熟度"），gap 也从填充物（合规版权）变真风险（GGUF 工具链未验证/KV Cache 碎片化泄漏）。**对 1-loop 的含义：01 阶段 goal 输入必须带硬约束（数字/硬件/时限），否则分解退化为回忆而非推理——这是输入端信号量问题，不是 graph01 的 bug**。已知残留：验收标准出现幻觉基线（"从 8.2s 降至 3.1s"的 8.2s 无实测依据）——01 阶段可接受，03 行动分解阶段必须替换为实测值。产物 `lg-pilot-p2/result-complex.json`。
- **格式决策（2026-12-01 D 拍板）**：扁平 TAB 表维持（27b 鲁棒性优先，暂不换 markdown 树）。交叉/乘积/汇总的扩展方案=加可选 `expr` 列（节点表达式引用子因素 id，如 `F1 × F2 / F3`）——关系类型不用枚举，公式即关系，同构于 gold 树根节点公式写法（Q3 gold `c_serve = c_hour / (λ_out × u)`）；解析不变（split-by-TAB）。markdown 树留给大型工程的人读结构，机器读中间产物保持扁平。触发条件：某 goal 二级需要第三层，或出现跨节点共享/汇总关系。
- **分解质量量化 + 01 阶段三层分工实证（2026-12-01，详见 `research/q-battery-gold-match-20261201.md`）**：graph01 跑 pfb 题库 Q2/Q3/Q4（带 gold 树），叶子覆盖 38-53% 稳定区间=27b 系统上限；两个系统性缺陷（框定错位：标量分解→项目域清单；结构点全漏：常数/门槛/breakeven）。干预实验：prompt 结构提示修框定（+12pp）、oracle reviewer 反馈补入 4/4（+5pp）。**01 阶段分工定型：确定性模板管框定 / arena judge 管结构点发现（同族自评漂移结论一致）/ 27b 多轮管补入**。
- **下一步（2026-12-01 优先级修正）**：
  - P1：P4（04 执行上图，降级方案：图内只做派单→等回执→验收核对，执行体留 sub/terminal）。
  - P2：P5（全管线串联+状态视图，D 可见性）。
  - graph025 claim id 动态提取已修完（`_claim_markers` 风格，机械回归 8/8 + LLM-live 验证）。
- **不做的事**：graph 可视化渲染（D 明确不需要）、04 图内执行（降级方案）。

## 2026-12-01 收口：分解质量量化 + 检索管线
- 两轴评估定型：recall 轴（概念覆盖）/ 结构轴（正交/可执行/可下游消费）。
- 结构轴：graph >> bare（100% 可执行 work-package vs 散文 0 可解析）——不经判官，硬结论。
- recall 轴：机制级不可测（判官噪声 ±8pp > 效应量级）。官方口径 graph01 输出 0.32–0.48，距到 gold（≥20/25）远。
- 检索管线（检索→提取→显式补入）：架构成立，效应大小当前不可判。
- 仪器教训：跨实验比分数先核同一把尺（关键词 vs 语义判官差 2 倍）；同族 thinking 判官有 ±8pp 采样噪声。
- 详见：bare-vs-graph-20261201.md / retrieval-node-20261201.md / official-rescore-20261201/

## 2026-12-01 最终图景：图机制 = trade，非免费午餐（官方尺首组干净对照）
Q2 同题同模型同判官：bare 自由散文 recall 0.75/0.96 >> graph 脚手架 0.29-0.50。
- **recall 轴**：bare >> graph（脚手架牺牲语义覆盖——约束表格只列因子名，说不出实质主张）
- **结构轴**：graph >> bare（100% 可执行 work-package vs 散文 0 可解析）
- **结论**：图机制不是"提升分解质量"，是**用 recall 换结构**的 trade。值不值取决于下游：
  要可执行任务分解→graph；要知识覆盖/论证深度→bare。
- 多轮补入（q2m 0.50, landmarks 2/3）是缩小 recall gap 的有效杠杆（方向成立，n=1 在噪声边缘）。
- 此前"recall 轴相当"是关键词尺假象，已推翻（见 official-rescore-20261201/）。

## 2026-12-01 晚：Q3 域复现 + 题面污染修复
- Q3 原题×gold 双向污染坐实（gold 题头含编造 SLO，原题无；constrained 题面又从 gold 题头抄）→ Q3 全系列旧数据作废。
- Q3-v2 干净组合（原题+自洽 SLO，SLO 经 ChatGPT 环外核验 aggressive-but-feasible）：bare r1 = 0.80，graph01 = 0.52（28pp >> 噪声带）→ **trade 结论从 Q2 单域升级为两域复现**。
- 判官噪声带修正：Q2 r1/r2 波 21pp → 噪声是输入相关的，不是固定 ±8pp。
- 自指环去偏（ChatGPT+Gemini 两源一致）：排序 = 确定性判分 > 人工核验 gold > 异族判官 > 增大 n；gold 核验降级抽检版（3 landmark + 未命中节点）。
- 详见：official-rescore-20261201/README.md / web-llm-selfref-debias-20261201.md / q3-slo-validity-20261201.md

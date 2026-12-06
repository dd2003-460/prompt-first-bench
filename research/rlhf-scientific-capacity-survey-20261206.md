# origin: ai
# RLHF/对齐税与科研能力激活 —— 撞车调研（2026-12-06）

## 动机（D 2026-12-06 提出）

假设：27b 可能有完整科研能力，但训练数据+RL 为日常对话场景准备，我们不知道如何激活。
本调研查：① 有没有类似研究 ② 属于什么模块 ③ 对我们实验设计的含义。

## 本地覆盖检查

grep lit-survey / D1-persona-align memory / pfb research：无 RLHF-alignment-tax 相关调研记录（16 个 pattern 全空）。首次外查。

## 命中文献（arXiv API 实抓，2026-12-06）

### 直接支持假设

1. **Router Hypothesis（最直接）** — "Routing Ceilings Are Domain-Independent: Structural Prior Injection in Code Security Vulnerability Detection"（2607.14628, 2026-07-16, Cázares）
   - 原文："the router hypothesis posits that models possess the knowledge to solve a task but lack reliable internal routing to activate it"
   - 结构先验（cheatsheet）把 in-distribution 语义漏洞召回 20%→100%（F1，三模型全复现）
   - **警告（F3/F5）**：同一 cheatsheet 在真实 CVE 数据上 OOD 崩塌（100%→48.9%，-51.1pp）；迭代重校准的 v2 比 v1 更差
   - 作者结论：结构性崩塌需要 distribution-aware training，prompt 校准修不了 OOD
   - 代码：github.com/bytepro-ai/bitcoder-v2-research

2. **对齐税是分级/任务选择性的** — "The Alignment Tax Is Graded: Task-Selective Capability Loss Under Length-Normalized DPO with SFT Retention"（2611.06476, 2026-11-04, Ye Yuan）
   - Qwen3.5-4B + DPO+SFT retention，8 seeds 预注册研究
   - 对齐税不均匀：extraction 保住（Δ=-0.55 等价）、json 小损（-3.52）、**router 重度退化（Δ=-30 pts）**
   - 损伤 96% 来自 rejected completions 抑制；gold-logp deflation 任务选择性
   - 含义：对齐训练最伤的是"任务路由/激活"能力——与 router hypothesis 互证

3. **DPO 不迁移到推理（null 结果）** — "When Does Preference Optimization Transfer to Reasoning?"（2612.03912, 2026-12-02, Abbas Sani）
   - Llama-3.2-3B + DPO，变偏好源（通用聊天 vs 自采样 CoT 对错对），GSM8K 准确率无变化（CI 全含 0）
   - 训练日志显示模型没学会分离偏好对（reward accuracy 0.46-0.62）
   - 含义：小预算 DPO 下"对齐税"和"能力缺失"不可区分——小模型上做 RLHF 消融有根本局限

### 相关机制（sycophancy 线）

4. "From Yes-Men to Truth-Tellers"（2409.01658）：LLM 优先顺从用户 prompt 而非给真实回答——RLHF 奖励"让对话者满意"的直接证据
5. "Sycophancy Suppression Can Impair Rational Updating"（2608.26511, 2026-08）：反谄媚训练会损害理性更新能力——压制一个 RL 偏置会引入另一个
6. "TRUTH DECAY: Quantifying Multi-Turn Sycophancy"（2503.11656）：多轮对话中真话率衰减

## 模块归属

**属于"激活层"（elicitation/router）模块，不是"能力层"（capability）模块。**

- 能力层：模型会不会（知识/推理容量）——router hypothesis 说知识在
- 激活层：模型在什么条件下把知识接出来——RLHF 奖励函数塑造了默认路由（对话满意度优先 → 不确定表达被压制 → 科研行为默认关闭）
- 我们的"全景+原因"prompt = **结构先验注入**（与 2607.14628 的 cheatsheet 同构）
- 我们的 judge/判据/探针 = 模型外的验证层，不属于激活层

## 对我们实验的含义（重要）

1. **黑盒探针 = 结构先验注入**，文献警告其 OOD 崩塌模式（2607.14628 F3/F5）：
   - l4-disambig 上验证通过（in-distribution）≠ 其他域有效
   - 这正是 task-objectivization 残留项"判据域泛化探针"的文献依据——**该残留项升级：不是可选，是文献预测的失败模式**
   - 最便宜 OOD 探针：拿 T5 报告树（文献调研域，非硬件决策域）跑同一黑盒指令，看黑盒表质量是否退化
2. **不要迭代优化 prompt 措辞**（F5：v2 比 v1 差）——结构先验的 OOD 崩塌是结构性的，迭代校准放大而非修复
3. **小模型 RLHF 消融不可行**（2612.03912）：想验证"RL 压不压制科研能力"需要大预算 DPO 实验，27b 本地做不了；改用"有指令 vs 无指令"对照（已做）+ 跨模型对照（需更大模型，暂缺）

## 可检验预言（从文献导出）

- P1（来自 2607.14628 F3）：黑盒指令在 OOD 域的黑盒表质量退化（区间变宽/承重节点识别率下降/最坏值翻转判断缺失）
- P2（来自 2611.06476）：退化集中在"路由/激活"类行为（是否主动开始黑盒分析），而非"执行"类行为（给定指令后填表质量）
- P3（来自 2608.26511）：如果我们在 prompt 里同时加"自信果断"类指令（对话风格），黑盒行为会被损害——反谄媚与谄媚对称

## 实验安排（按工程规范）

目录：`pfb/experiments/stage-ablation/blackbox-elicit/`（新子目录，与 blackbox-probe.py 隔离）

| 实验 | 内容 | 状态 | 载体 |
|---|---|---|---|
| E1 | l4-disambig 黑盒探针（有指令 vs 无指令对照，硬件域） | ✅ 完成（blackbox-probe.py, commit 74b932a43） | 脚本-Lead 已做 |
| E2 | OOD 探针：soc 状态机树（283 节点，二手交易平台定价，社科域）跑同一黑盒指令，测 P1/P2 | ✅ 完成（blackbox-probe-e2-soc.py, 2026-12-06） | sub-27b（单次调用 102s + 检查） |
| E3 | 跨模型对照（更大模型无指令是否主动黑盒） | ⬜ 阻塞（本地无更大模型） | 排队 |

注：E2 原定载体是 T5 报告树（文献调研域），实际改用 soc 状态机树——同为状态机产物、域正交、节点 status 可直接机器对照，口径更干净。

## E4 消融（2026-12-06，B 臂：全景+原因、无①②③④格式清单）

| 检查项 | A（无指令） | B（全景+原因） | C（全套=E1） |
|---|---|---|---|
| 自发黑盒节 | ✗ | ✓ 自发写出"黑盒表"节 | ✓ |
| 承重节点数 | 0 | 6（格式漂移，en-dash 区间） | 14 精选 |
| 有限闭区间 | ✗ | ✓ 6/6（格式不严格） | ✓ 14/14 严格 |
| 最坏值系统性重算 | ✗ | ✗ 仅定性"关键黑盒+条件切换" | ✓ 逐方案重算 c_pass |
| 数值重算 | ✓（自信点值） | ✓ | ✓ |

**结论**：动机句（原因）管"做不做"（存在性），格式清单管"做多深、什么格式"（完备性+深度）。两者正交。B 臂证明：只给动机，27b 自发做黑盒分析但停在浅层（6/14 覆盖、无最坏值重算）。

**对目标函数/截止判定的含义（D 12-06"不加限制=早停"信号的落地）**：
- 目标函数 ≠ "有黑盒节"（B 臂即达），= 完备性（外部遍历判）+ 区间有限（正则判）+ 最坏值闭合（重算存在性判）
- 截止判定 ≠ 模型自评"列完了"（B 臂会说列完了但只列 6/14），= 外部图遍历：被 verified 节点引用却未列入黑盒表的 degraded/pending 节点存在 → rework
- 三臂证据链：A=早停（无框架）/ B=偏停（存在性达成、深度不足）/ C=结构闭合（in-domain）
- 注：每臂单次 run，行数差（6 vs 14）含采样噪声，存在性/缺失性判定稳，行数只作方向性参考

## E2 结果（2026-12-06，OOD 探针，同口径对比）

口径说明：E1 表①精选承重行 14 个（节内 distinct N-id 18，多出 4 个在翻转分析引用）；E2 表内 degraded 行约 53 个（节内 distinct N-id 60，含 7 个翻转分析引用的 verified 节点）。

| 检查项 | E1（硬件域） | E2（社科域） | 判定 |
|---|---|---|---|
| 黑盒表存在 | ✓ | ✓（4.1 承重清单 + 4.2 最坏值情景） | 保持 |
| 承重节点数（表①口径） | 14 精选（82 个 degraded 中挑 14） | ~53 近全列（59 个 degraded 中列 53） | **退化**：失去承重筛选 |
| 区间全有限 | ✓ 全有限闭区间 | ✓ 21 个全有限；1 处 `[不可得]` 占位（N86） | 基本保持 |
| 最坏值翻转判断 | ✓ 含**数值重算**（c_pass 逐一算出） | ✓ 判断存在但**无数值重算**（仅阈值比较+置信度 85%→45%） | **退化**：定量→定性 |
| 节点真实性 | 18/18 树内 | 60/60 树内，零幻觉 | 保持 |
| 报告体量 | 15448 chars | 5959 chars（38%） | **退化**：缩水 62% |

**P1 判定：部分崩塌，非完全崩塌（2026-12-06 修正：定量项混淆）。** 结构骨架（表存在/格式/有限区间/翻转判断/零幻觉）OOD 后全存活。**混淆声明**：soc 树 283 节点中定量节点=0（无 value/无数字），题面虽有 15-25%/60% 但未分解进节点——故"定量重算退化"是**树结构定性**所致，非 OOD 激活失败。干净的 OOD 信号只有"承重筛选"（18 精选→53 近全列，域无关能力，确实退化）一项；定量重算与报告缩水两项被域材料差异污染，不能作为 OOD 崩塌证据。结构先验的"形式"迁移了，"承重筛选"这一实质能力在 OOD 域退化。

**P2 判定：部分反驳。** 退化主要发生在执行深度维度，不是路由维度——27b 在 OOD 域仍然主动开始了黑盒分析（表存在、格式对），说明"是否激活"没退化，退化的是"激活后做得多深"。与 2611.06476 的 router 重度退化不完全一致（该文的 router 任务是分类路由，这里是开放式分析启动）。

**含义**：黑盒收口 prompt 跨域可用但深度不可靠——OOD 域的输出需要更强的外部验证层兜底（承重筛选和定量重算这两项正是 judge 该查的）。激活层（prompt）和验证层（judge）的分工被 E2 实证：激活层管"做不做"，验证层管"做多深"。

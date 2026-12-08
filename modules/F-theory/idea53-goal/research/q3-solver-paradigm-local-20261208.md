# Q3 求解范式对比轴 · 本地检索回执（2026-12-08）

> origin: ai · 纯本地只读检索（subagent，无网络）。
> 目的：判断「翻译目标函数 + 机械/数值求解 vs LLM 直接求解」这条对比轴，本地资料是否覆盖（尤其运筹学 OR 社区域，12-08 否决分析的检索域未覆盖 OR）。
> 纪律：负面存在断言带检索范围；只列命中，不编 arXiv 编号/文件名。

## 0. 检索范围（负面断言的依据）

**目录**（穷尽）：
1. `pfb/modules/IDEA-INDEX.md`
2. `pfb/litsurvey/`（**不存在**；实际等价物 = `pfb/litsurvey-index.md` + 各 `pfb/modules/*/litsurvey/` 与 `research/`）
3. `projects/*/research/`、`projects/*/memory/`
4. `memory/`（全局）
5. `knowledgebase/`（重点 `knowledgebase/pfb-research/`）
6. 附加：`pfb/bench/defgate/`、`paradigm-routing/research/`（命中所在，一并纳入）

**关键词（两组全跑，ripgrep 全工作区正则）**：
- 组1：`NL4OPT|OptiMUS`、`LLM.*optimiz|solver|operations.research|OR-tools|Gurobi|CPLEX`、`NLP4LP|NL2OPT|natural language.*formulat.*optimiz`、`Pyomo|linear.programming|MILP|mathematical.programming`、`Hyperparameter Optimization|HPO`
- 组2：`direct.*sol|LLM.*as.*optimizer|LLM.*solve|翻译.*目标|目标函数.*求解|直接求解|机械求解|数值求解`、`end.to.end.*(optimiz|solv)|求解器.*vs|vs.*solver`、`场论求解器`（排除物理域噪声后复核）
- 中文：`求解器`、`运筹`、`目标函数.*求解`、`形式化.*求解`

## 1. 本地命中清单（命中的才列）

| # | 文件 | 一句话相关性 |
|---|------|------------|
| 1 | `knowledgebase/pfb-research/longterm-vision-survey.md` §L2（L160/L169/L176/L283/L337） | **最接近 OR 社区的本地资料**：OptiMUS [2310.06116] / OptiMUS-0.3 [2407.19633]（NL→MILP 目标+约束模块化建模，NLP4LP 基准解题数≈2× 朴素 prompting）、PaMOP（IJCAI'25 树状分区建模）、Text2Reward [2309.11489]、Eureka [2310.12931]。域=数学规划/NL4OPT 谱系，但框架是「从任务描述推导目标函数」的 prior-art 梳理，**不是求解范式的成本/质量对比实验** |
| 2 | `pfb/modules/F-theory/agi-budget-paper/research/collision-check-thesis-20261203.md` + `report/refs.bib` + `report/_sec/07_related-work.tex` | **唯一直接的「LLM 直接优化 vs 经典数值优化算法」对比文献**：autoresearch [2603.24647v5]《Can LLMs Beat Classical Hyperparameter Optimization Algorithms?》——LLM agent vs 经典 HPO 算法（BO/grid/random）在固定 compute budget 下。但 domain=HPO（LLM 直接吐候选配置 vs 数值优化器），**不是「LLM 翻译目标函数→交求解器」范式**，且本地只有一手摘要级+全文 grep 级接触，未读实验数字 |
| 3 | `pfb/modules/F-theory/idea53-goal/research/prior-work-voi-llm-20261208.md` §验真表 #9/#10 | ReLoop [2602.15983]（LLM 翻译 NL→优化代码 + solver 参数扰动行为验证，明确 no GT）、Falsification [2607.16646]（对偶+敏感度 label-free 审计）——都是「LLM 建模 + 求解器/数值工具验证」一侧的成员，**用作 idea53 撞车证据，不是范式对比轴的研究** |
| 4 | `pfb/bench/defgate/translation-probe-20261208-{prompt.txt,judge.py,json}` + `-27b/-35b-r1.txt` | **本地自研探针，正是该对比轴的一臂实操**：小 LLM（27b/35b）把 T0 题翻译成参数化目标函数 → 数值交机械 judge（eval 求值+排名）。实测：排名 spearman=1.0 全对，但绝对值 rel_err≈0.67（27b）/0.88（35b）——**本地唯一「翻译+机械求解」质量数据点**（单题、单臂、无「LLM 直接求解」对照臂，不构成对比） |
| 5 | `pfb/modules/00-ops/data/cards/outreach/candidates.md` L651-654 | OptiMUS 出站联系卡片：「LLM 生成优化目标函数 + 求解器闭环验证——目标函数自动生成+真值闭环原型」——同 #1 的二手索引，无额外内容 |
| 6 | `projects/AI-计算科学/D1-persona-align/tasks/task-objectivization/collision-v2.md` L98-99/L127/L162/L230 | 查新台账：ReLoop/FLARE [2608.25220]（MILP 等价验证）条目；L230 明示「GitHub 开源代码库（Pyomo/Gurobi linter 等）：**未系统检索**」——本地已有的负面断言佐证 OR 工具域未覆盖 |
| 7 | `pfb/modules/F-theory/gradient-descent/litsurvey/2026-11-13-d35-realworld-vs-analytic-optimization-survey.md` + `2026-11-12-prior-art-prompt-optimization.md` | 相邻轴：prompt 优化「采样迭代 vs 解析先验」、BO vs random/grid search 的文献对比（26 源）——**优化范式对比的方法论样板**，但对象是 prompt/管线参数，不是「LLM 解优化题 vs 求解器解优化题」 |
| 8 | `pfb/modules/IDEA-INDEX.md` #57（L79）/ #31（L46） | #57 已否决（12-08）；#31「公式描述 vs 文字描述的目标函数差异」标 ❓空白——台账里**没有**「求解范式性价比」条目，即此前从未把该轴列为独立调研对象 |

**未命中（如实记录）**：`NL4OPT` 仅在 longterm-vision-survey 转述中出现一次；`Gurobi/CPLEX/OR-tools/Pyomo` 除 #6 的「未检索」自述外无实质文献覆盖；`operations.research` 无命中（仅 run 日志里 LLM 自述提及运筹学）；`LLM as optimizer` 仅 HPO 域命中（#2）；`memory/`（全局）与 `projects/*/memory/` 对该轴零命中。

## 2. 判定：本地是否覆盖「求解范式性价比/质量对比」

**不覆盖。本地该检索域空白**（范围见 §0）。

- 有 3 处**相邻**命中：① OR/NL4OPT 域有 OptiMUS/PaMOP 的 prior-art 梳理（#1），但只梳理「NL→目标函数」建模侧，NLP4LP 的 2× 数字是建模准确率对比，非「求解范式 A vs B」的质量/成本对比；② HPO 域有一篇直接的范式对比文献 autoresearch 2603.24647（#2），domain 错位（LLM 直接吐配置 vs 数值优化器，不含「翻译目标函数」环节），且本地只到摘要级；③ 本地 defgate 探针（#4）是该轴一臂的单点实操数据，无对照臂、单题、不构成文献意义上的对比。
- 没有任何本地文件以「LLM 直接求解 vs LLM+外部求解器（机械/数值）」为主张对象做过成本/质量/性价比的系统对比，OR 社区（INFORMS/OR 期刊、NL2OPT、Language Models for Operations Research 一线）在本地零覆盖。

## 3. 缺口判定：需 arena 联网检索

**是，需 arena 联网检索**（本地已穷尽，见 §0 范围）。

### arena 精确检索词（OR 社区 + LLM-as-optimizer 对比轴）

**域锚定（OR 社区）**：
1. `"natural language" "operations research" LLM benchmark`（OR 社区 NL 题求解基准）
2. `NL2OPT / NL4OPT / "language models" "mathematical programming" benchmark`（NL4OPT 谱系现状：OptiMUS 后继、NLP4LP/NL4OPT 数据集上的新方法）
3. `site:informs.org LLM optimization` + `"Journal of the Operational Research Society" OR "Management Science" large language model solver`（OR 期刊一线）
4. `"large language model" "Gurobi" OR "CPLEX" OR "SCIP" OR "OR-Tools" solve`（LLM 直接调用商业/开源求解器的工程线）

**对比轴（范式 A vs B）**：
5. `LLM "direct solving" vs "formulation" optimization` / `LLM formulate-then-solve vs end-to-end optimization`（核心对比轴表述）
6. `LLM as optimizer vs classical optimization algorithms`（HPO 域已有 2603.24647，查其后续 + 扩展到 MILP/combinatorial 域的同类对比）
7. `LLM "feasibility" "optimality" verification solver benchmark accuracy`（质量对比：解的正确性/最优性差距测量）
8. `cost-quality tradeoff LLM agent optimization solver tool use`（性价比：token/API 成本 vs 解质量的 tradeoff 测量）

**中文域（补 OR 中文圈）**：
9. `大语言模型 运筹学 优化 求解 对比` / `LLM 自然语言 数学规划 求解器 准确率`

**检索纪律（给 arena）**：每个命中编号逐个验真 arxiv.org/abs 或期刊页（HTTP 200 + 标题日期一致）；二手综述只当线索；重点摘出「对比设置（A 臂/B 臂定义）+ 评价指标（最优性差距/可行性率/成本）+ 结论方向」三要素，落盘 `pfb/modules/F-theory/idea53-goal/research/`。

## 4. 校验状态

- ⚠️ 本回执为单源（本地 ripgrep + 人工复核命中行）；命中行的内容均已 read_file 亲核（#1/#2/#3/#4/#6/#7/#8 均读了原文片段），非凭记忆。
- ❌ 未验证：autoresearch 2603.24647 的实验数字（本地无全文）；OR 社区是否存在本地未见的对比工作（本地检索无法回答，正是 §3 的缺口）。

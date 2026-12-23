# Meta-elicitation 调研回执

> # origin: ai · 2026-12-23 · 执行：zero（非 arena，arena 登录死结，改走 arXiv 一手源）
> 方法说明：所有 arXiv ID 经 `export.arxiv.org/api` 逐个核验真实存在（日期/标题/摘要与正文一致）。
> 跨模型数字从 ar5iv 全文抓一手，抓不到的标 [未核验]。
> **局限（诚实声明）**：任务卡原设计的"≥2 个不同 web LLM 交叉"未能执行——ego lite 里所有已登录
> web LLM 当轮探活全死（Google 账号会话整体掉线，arena/Gemini/AI Studio 全挂；Perplexity 404；
> GLM/DeepSeek/ChatGPT 未登录）。本回执的交叉验证 = arXiv API 元数据 + ar5iv 全文两条独立检索，
> 非跨 provider LLM 交叉。若 D 要求严格跨 LLM 交叉，需先恢复任一已登录 web LLM。

## Q1 术语与版图

文献里"让模型自己发现缺失维度/自己决定该问什么"没有单一统一术语，散在以下几条线。
我们场景 = 分解时主动枚举缺失正交维度（软性二阶指令，无域词汇）。

| 工作线 | 机制（一句话） | 与我们场景的距离 |
|---|---|---|
| **Higher-order / meta-instruction following** | 指令里嵌指令（"检查你是否满足了 X 约束"），模型要先理解再自查 | **最近**。IFEval 的 postscript/placeholder 类就是二阶可验证指令；但它们是**格式约束**，不是"枚举缺失维度"这种开放内容约束 |
| **Meta-prompting** | 把"如何生成 prompt"本身交给模型自动优化（prompt 的 prompt） | 中。优化的是 prompt 文本，不是让模型在答题时自查缺口 |
| **Self-verification / self-critique** | 模型对自己的输出给反馈再改（Self-Refine）或判对错（self-verify） | **近**。"回答前先自查缺了什么"正是 self-verification 的一种，但文献聚焦"改错"而非"补全缺失分量" |
| **Test-time compute / reasoning activation** | 用 CoT/ToT 让模型多想几步激活推理 | 中。激活的是**解题深度**，不是"枚举该考虑的轴"这种**广度/完整性** |
| **Agentic search over problem space** | 模型主动决定下一步搜什么/问什么 | 近但偏 agent 环境（有工具反馈），我们是纯文本分解无外部反馈 |

**关键判断**：我们的"主动枚举缺失正交维度"处于 **higher-order instruction following × self-verification** 的交叉地带，但文献里**没有一篇直接研究"枚举缺失维度"这个动作本身**——最接近的是 IFEval 的二阶指令（但是格式约束）和 self-verification（但是改错不是补全）。这是个真实的文献空白点，不是我没搜到。

## Q2 代表工作（全部 ID 已核验真实）

**(a) 二阶指令遵循的测量**

1. **IFEval** — `2311.07911`（Hou et al., 2023-11-14）
   https://arxiv.org/abs/2311.07911
   机制：一组"可程序化验证"的自然语言指令（字数/关键词次数/postscript/placeholder），
   绕开 LLM-as-judge 偏差。激活：二阶指令遵循能力。规模：测了多家商用模型。
   关键数字：分模型具体分数表 [未核验]（ar5iv 正文表格截断，只抓到指令组定义）。
   后续：M-IFEval `2502.04688`（多语）、CIFE `2512.17387`（代码域）、FIFE `2512.08965`（金融域）——
   说明这条线在被**按域扩展**，但核心仍是格式约束。

2. **On Meta-Prompting** — `2312.06562`（2023-12-11）
   https://arxiv.org/abs/2312.06562
   机制：形式化"prompt 的自动生成/优化"，把 prompt 当作可学习对象。
   激活：元层面的 prompt 操控。与我们距离：它优化 prompt 文本，不是答题时自查。

**(b) CoT/ToT 类"短 prompt 激活推理"的规模依赖**

3. **Chain-of-Thought Prompting** — `2201.11903`（Wei et al., 2022-01）
   https://arxiv.org/abs/2201.11903
   机制：few-shot 里塞 CoT 示范，激活推理。**这是 Q3 的核心锚点**。
   激活：多步推理能力。规模：GPT-3(350M-175B)/LaMDA(422M-137B)/PaLM(8B/62B/540B)/UL2 20B/Codex。
   关键数字（ar5iv 全文一手）：**"CoT 是模型规模的涌现能力……对中小模型不产生正向影响，
   仅在 ~100B 以上模型才有性能增益"**；小模型产生"流畅但不合逻辑"的 CoT，反而低于标准 prompting。
   另：PaLM 62B→540B 的 scaling 修复了大量"漏一步"和"语义理解"错误。

4. **Tree of Thoughts** — `2305.10601`（2023-05-17）
   https://arxiv.org/abs/2305.10601
   机制：把推理组织成树，显式搜索/前瞻/回溯。激活：deliberate problem solving。
   规模：测在 PaLM/ChatGPT 等大模型。与我们距离：ToT 的"枚举分支"在结构上像我们的"枚举正交维度"，
   但它是**解题路径**的枚举，不是**考虑轴**的枚举。

**(c) self-verification / self-critique 的有效性边界**

5. **Large LMs are Better Reasoners with Self-Verification** — `2212.09561`（2022-12-19）
   https://arxiv.org/abs/2212.09561
   机制：CoT 后让模型对中间步骤/最终答案做 self-verification。激活：纠错能力。
   关键：证明 self-verify 在**强模型**上提升推理（摘要一手）。

6. **Large LMs Cannot Self-Correct Reasoning Yet** — `2310.01798`（Huang et al., 2023-10-03）
   https://arxiv.org/abs/2310.01798
   机制：批判性检验 intrinsic self-correction（无外部反馈的自我纠错）。
   关键数字（摘要一手）：**LLM 在没有外部反馈时难以自我纠错，有时自我纠错后性能反而下降**。
   —— 这条直接支持我们的发现：27B 对软性二阶指令遵循率 0/3。

7. **Self-Refine** — `2303.17651`（2023-03-30）
   https://arxiv.org/abs/2303.17651
   机制：生成→自评→迭代精化，同一模型闭环。激活：迭代自我改进。
   规模：测在 GPT-4 等强模型（摘要一手）。

8. **A Closer Look at Self-Verification in Logical Reasoning** — `2311.07954`（2023-11-14）
   https://arxiv.org/abs/2311.07954
   机制：系统测 self-verification 在逻辑推理上的真实能力边界。
   关键：揭示 self-verify 的可扩展监督（scalable oversight）局限（摘要一手）。

## Q3 模型依赖（核心）

**结论：二阶/元指令效果对模型能力高度敏感，且敏感方向与我们实测一致。**

**跨模型对比数字（已核验部分）：**

| 现象 | 证据 | 来源（一手核验） |
|---|---|---|
| CoT 收益 ~100B 才出现，小模型反而更差 | "only yields performance gains when used with models of ∼100B parameters"；小模型 CoT 低于标准 prompting | `2201.11903` ar5iv 全文 §3.2 |
| 强模型 scaling 修复"漏一步"错误 | PaLM 62B→540B 修复大量 one-step-missing + 语义错误 | `2201.11903` ar5iv 全文 §3.2 |
| 无外部反馈的 self-correct 在弱/中等模型上失效甚至倒退 | "struggle to self-correct without external feedback, at times performance degrades" | `2310.01798` 摘要 |
| self-verify 在强模型上有效 | self-verification 提升推理 | `2212.09561` 摘要 |
| IFEval 分模型分数随能力单调上升 | [未核验具体分数表，正文截断；仅确认 benchmark 存在与可复现性主张] | `2311.07911` |

**transfer 先例（直接回应"同一 meta-prompt 跨模型 transfer 率"）：**

- **`2305.02897`**（2023-05-04）"An automatically discovered CoT prompt generalizes to novel models and datasets"
  https://arxiv.org/abs/2305.02897
  —— **这是最直接的先例**：一个为旧模型代发现的 CoT prompt 能否泛化到新模型代 + 新数据集。
  机制：比较 6 个近期模型上 zero-shot 诱导的不同推理策略。
  与我们距离：它测的是**推理策略 prompt** 的跨代 transfer，不是**元指令（自查缺口）**的跨模型 transfer。
  但证明了"prompt 在 A 模型 work ≠ 在 B 模型 work"这个现象是被研究过的，且结论偏向**弱 transfer**
  （不同模型代需要不同最优策略）。[具体 transfer 率数字未核验，需读全文]

**弱模型补偿机制（机械脚手架修复率）：**

- 我们实测"显式机械门禁 3/3 vs 软性二阶指令 0/3"，文献里对应的最强支持是 `2310.01798`
  （无外部反馈 self-correct 失效）+ `2311.07954`（self-verify 边界）。
- **机械脚手架的量化修复率**：[未核验]。arXiv 上"scaffolding for small LMs"有若干工作
  （`2504.09923` Guiding Reasoning in SLMs with LLM Assistance、`2509.23619` Reasoning Scaffolding），
  但它们多是**蒸馏/训练**脚手架，不是**推理时 format-forcing/checklist** 的修复率量化。
  这个具体的量化数字在文献里**没有干净的先例**——我们的"机械门禁 3/3"本身可能就是个小贡献点。

## Q4 反方与空白

**最强反方论点**：
"元指令/自查的收益其实是 **CoT 长度（额外 token）带来的**，不是真的'元能力'。"
- 支持证据：`2201.11903` 的 ablation 里 "variable compute only"（只让模型输出等长 dot 序列）
  表现约等于 baseline，**反驳了**纯长度解释——但那是 CoT 语境，元指令语境下这个 ablation 没被做过。
- 这正是我们要补的实验：控制 token 长度，看"自查缺口"指令是否仍有净收益。

**公认开放问题 top-3**：
1. **元指令收益的归因**：是元能力还是长度/格式副作用？（上面反方论点，无干净 ablation）
2. **跨模型 transfer 率**：同一 meta-prompt 强→弱模型的衰减曲线没有系统测量
   （`2305.02897` 只测了推理策略，没测元指令）。
3. **弱模型脚手架的量化修复率**：format-forcing/checklist/verifier-in-loop 对二阶指令失败
   的修复率没有公开 benchmark。

## 交叉验证记录

- **未能执行**：任务卡要求的"≥2 个不同 web LLM 对战轮次交叉"——所有已登录 web LLM 当轮探活全死
  （详见顶部局限声明）。
- **已执行的交叉**：每个 arXiv ID 经 `export.arxiv.org/api` 核验存在（12/12 通过）；
  负载数字（CoT ~100B 阈值、self-correct 倒退）从 ar5iv 全文/摘要独立抓取，与 API 元数据一致。
- **矛盾点**：无实质矛盾。`2212.09561`（self-verify 有效）vs `2310.01798`（self-correct 倒退）看似矛盾，
  裁决：两者**条件不同**——前者在强模型 + 有结构化的 verify 步骤，后者在无外部反馈的 intrinsic
  self-correction。不矛盾，是条件边界差异，正好刻画了我们的 27B 处境（弱模型 + 无外部反馈 → 倒向失效）。

## 检索日志（证明真检索）

| 查询 | 命中（采用） | 丢弃 |
|---|---|---|
| `ti:"Instruction-Following Evaluation"` | 2311.07911（IFEval） | 2307.10558（verbalizer，偏题） |
| `all:"meta-prompting" AND all:"large language model"` | 2312.06562 | 2403.11755/2412.10582（视觉/叙事，偏题） |
| `ti:"Self-Refine"` | 2303.17651 | 2403.18746（代码域） |
| `all:"self-verification" AND all:"language model"` | 2212.09561, 2311.07954 | 2605.02915（selective prediction，偏） |
| `all:"Cannot Self-Correct" AND all:"Reasoning"` | 2310.01798 | — |
| `ti:"Tree of Thoughts"` | 2305.10601 | 2311.08097（多语 ToT，次要） |
| `all:"nested" AND all:"instruction" AND all:"hierarchy"` | （空，换 higher-order） | — |
| `ti:"Test-Time Compute" AND all:"Scaling"` | 2408.03314 | 2506.12928（agent 域） |
| `all:"scaffolding" AND all:"small language models"` | 2504.09923, 2509.23619（标注为蒸馏类） | — |
| CoT 全文（ar5iv 2201.11903） | §3.2 规模阈值 + 62B→540B 修复 | — |

**未核验清单（诚实标注）**：IFEval 分模型具体分数表；`2305.02897` 具体 transfer 率数字；
机械脚手架量化修复率（文献无干净先例）。这三项若要坐实需读对应论文全文表格，
当前 ar5iv 抓取的正文截断未覆盖到表格区。

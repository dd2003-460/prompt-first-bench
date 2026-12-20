# D_crit 机制采访 + 文献调研（S58 · 2026-12-21）

# origin: ai

## 问题
v2 三次跑都漏 gold N-1.1.2.2.3（D(t)≥D_crit 累积损伤模型）。D 的直觉："模型认为它不重要？"
本调研回答：模型到底是怎么漏掉它的？这种机制有没有论文研究过？

## 采访探针（dcrit_interview.py，4 条件 × 2 trial，qwen3.8-27b-mtp）

| 条件 | 设计 | 结果 | 含义 |
|---|---|---|---|
| A base | 正常分解 | 0/2 无 D_crit | 复现基线 |
| B salience | 6 候选池（D_crit+3 已知子机制+1 干扰）排序打分 | **D_crit 两次都排 #1** | 它认为最重要 |
| C think-aloud | 出声思维：每个候选 考虑→决定→理由 | **两次都没进入候选空间** | 自由生成时没想到 |
| D post-hoc | 给 A 输出，问为何漏 + 自评 0-10 | **8/10、9/10**，承认该加 | 知道重要但没产出 |

### 结论：不是"认为不重要"，是"生成空间缺口 + 抽象层级正交启发式反噬"

- B 理由原文："累积损伤模型直接解释了为何失效率在特定时间点'跳变'……是连接物理退化与宏观失效率曲线形态的核心机制。"
- D 自述漏因（两次几乎一致）："之前的分解侧重**微观物理机制**（为什么坏），累积损伤属于**宏观可靠性模型**（何时坏），两者处于不同抽象层级，为避免混淆因果机制与统计规律，故未在同一层级列出。" 且主动提到 Miner 法则 / Coffin-Manson / Arrhenius——文献它都知道。
- 机制画像：**它把"微观机制层"和"宏观模型层"当正交层、刻意只在微观层分解**（层级正交是好习惯），但 D_crit 恰是**跨层桥接节点**，被这个习惯系统性排除。最值钱的恰是桥接节点。
- 诚实标注：D 条件的"层级分离"理由是事后自述，CoT 忠实性文献表明此类自述可能是合理化（conf 0.6）；但 B#1 + C 缺席是机械证据，"知道重要 ≠ 会生成"是硬的。

### 与 KB 探针的衔接
- 强制消费指令（"逐条对照参考事实，凡相关必须引用并展开"）恰好绕过生成空间缺口——它把候选池外移到了 prompt 里，模型只需"对照"不需"自发想出"。这与 kb_probe2 的 force 条件 1/2 命中一致。
- **对 v3 的含义**：D_crit 类跨层节点靠"框架级 KB + 强制消费"可救（候选池外移）；GEMV 类纯知识缺口靠框架级提示即可（模型有参数化知识）。两类 miss 的修法不同，v3 臂同时带上两个机制正好分别对症。

## 文献映射（arXiv API 查证，2026-12-21）

**直接命中的失败模式文献**：
| 论文 | arXiv | 映射 |
|---|---|---|
| Language Models Don't Always Say What They Think: Unfaithful Explanations in CoT Prompting (Turpin et al. 2023) | 2305.04388 | D 条件自述可能是合理化——CoT/自述不忠实，"层级分离"理由的 conf 要打折 |
| Reasoning Models Don't Always Say What They Think (2025) | 2505.05410 | 同上，推理模型版本 |
| LLMs Know More Than They Show (2024) | 2410.02707 | **最贴切**：内在表征里有、输出里没有——B#1+D 8/10 vs A 0/2 正是"know more than show"的行为层证据 |
| Faith and Fate: Limits of Transformers on Compositionality (Dziri et al. 2023) | 2305.18654 | 组合性极限：部件都在（电迁移/TDDB/热疲劳），组装成高层结构（ΣD_i≥D_crit）失败——"known-parts-missing-assembly"的形式化版本 |
| Lost in the Middle (Liu et al. 2023) | 2307.03172 | 候选池中 D_crit 排中间位置时的利用衰减——B 条件里 D_crit 是 id=4（中间位）却仍排 #1，说明本例不是位置效应 |
| Metacognitive Myopia in LLMs (2024) | 2408.05568 | 元认知近视：自评与实际能力的错位——D 条件 8/10 自评高但 A 条件产出 0，正是近视的表现（知道≠做到） |
| Why Do Multi-Agent LLM Systems Fail? (2025) | 2503.13657 | 失败分类学：本例可归入"信息未传递/未综合"类（information withholding/failed synthesis） |
| Abstraction-of-Thought (2024) | 2406.12442 | 反向证据：显式要求抽象层推理可提升——支持"强制消费/显式层级指令"作为修复方向 |

**未找到**：专门研究"分解任务中跨抽象层级桥接节点被系统性遗漏"的文献——这是一个具体的、尚未被命名的失败模式（至少 arXiv 标题层面无）。最近的邻居是 Faith and Fate 的组合性极限 + Metacognitive Myopia 的知行错位，两者交集恰好是本例。

## 边界声明
- 2 trial/条件，n 小，方向性证据非统计结论。
- B 条件的候选池是我给的（含 D_crit），"排 #1"证明的是"给到面前时它判重要"，不证明"自发时会想到"——C 条件补上了后者（不会想到）。
- 文献映射是我做的类比，非论文原文声称本场景；conf 0.7。

## 落盘
- 探针脚本：`data/sm-balanced-v2/scripts/dcrit_interview.py`
- 原始输出：`data/sm-balanced-v2/scripts/dcrit-interview-results.json`
- arXiv 检索原始结果：`~/.hermes/cache/scratch/arxiv-dcrit-survey{,2}.json`

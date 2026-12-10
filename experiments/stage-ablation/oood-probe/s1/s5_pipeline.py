#!/usr/bin/env python3
"""S5: 完整 pfb 多步管道臂 — 分解 → 逐节点[搜索→逻辑校验→外部核验] loop → 封闭推理。

设计 (2026-11-08 成璐指令): "pfb本来就应该完整跑，直接在无泄漏状态跑" +
"分解的时候也查-逻辑-外信息逐个校验" + "全查-校验-再查这样loop循环，
最后验证好事实之后的分解和封闭推理才是有效的"。

与现有臂的区别:
  S0/A3/A4/S3 = 单轮 one-shot (S3 的"交叉核验"是 prompt 指令, 模型自说自话)
  S5          = 真·多步管道: harness 层真实执行检索 (research_hook/ego-browser),
                每个关键事实节点独立发起 LLM 调用做逻辑校验+外部核验,
                未通过校验的节点回炉重查 (≤K 轮), 全部收敛后才做封闭推理。
                这是生产 stage 外包模式的 pfb 化: 文件接口改成 JSON 记录,
                每步留痕可审计。

无泄漏: 各阶段 prompt 只喂题面+上一阶段产物, judge/gold 不进任何生成 prompt;
最终打分用 s8b_pilot.judge (gold 要点覆盖), 与 S0-A4 同一口径可比。

管道 (per rep):
  P1 decompose : 拆出 ≤N 个关键事实/前提节点 (编号 N1..NK), 每个附支撑它的结论
  P2 search    : 对每个节点调 research_hook(节点查询词) → 来源包 (arXiv API via ego-browser)
  P3 verify    : 每节点一次 LLM 调用: 逻辑自洽检查 + 对照来源核验 → status ∈ {verified, degraded, failed}
                 failed → 重查 (换查询词, ≤K 轮); 仍失败 → [待核验] 降级
  P4 synthesize: 基于已验证事实集做封闭推理, 输出最终答案 (未验证节点显式标注)
  J  judge     : gold 要点覆盖打分 (与 S0-A4 同口径)

Usage:
    python3 s5_pipeline.py --qs nat,soc --reps 2 --out runs-s5 --dry-run
    python3 s5_pipeline.py --qs nat --reps 1 --out runs-s5   # 冒烟
    python3 s5_pipeline.py --qs nat,soc --reps 500 --out runs-prod-s5  # 量产 (接在主 run 后)
"""
import argparse, json, math, os, random, re, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ablation_harness import call_llm, LLM_MODEL
from s8b_pilot import build_prompt, judge, QUESTIONS
from judge_v2_depth import score_run
from research_hook import research_hook, ResearchHookUnavailable

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_NODES = 60  # safety valve only — real stopping rule is the objective function, not this cap
# BUDGET_RETRIEVAL removed 2026-11-08 (user: no cap on search). _budget_used is now a pure counter for diagnostics.
# breadth-vs-depth trade-off weight in the decomposition objective:
#   S_alpha(T) = sum_n [ n*ln(k_n) + alpha * k_n*ln(n) ]
# alpha=0 -> pure depth-mining; alpha=1 -> symmetric depth/breadth; default 0.5
ALPHA_BREADTH = 0.5
_budget_used = {"n": 0}

def _budget_reset():
    _budget_used["n"] = 0

def _budget_take():
    """Count retrieval calls (diagnostic only); NEVER blocks — user directive 2026-11-08: no budget cap on search/ego-browser."""
    _budget_used["n"] += 1
    return True
MAX_ROUNDS = 2     # 每节点最大重查轮数 (含首轮)
SEARCH_PER_NODE = 4  # 每节点注入的来源上限

# ── 阶段 prompt ────────────────────────────────────────────────────────
P1_L1_SKELETON = (
    "你是严谨的研究员。下面是一道待解问题。你的任务分两步，按顺序完成：\n\n"
    "【第一步：估计并形式化终点目标函数】先不要拆维度。基于你对这道题的理解，写出回答它所需的"
    "『终点目标函数』——即最终答案的好坏由哪些要素决定、各要素如何组合（合取/加权和/比值均可）。"
    "要求：(a) 每个要素必须可测或可判定（覆盖了多少方面 / 数值是否准确 / 口径是否齐全 / 代价多少…），"
    "不能是空泛形容词；(b) 组合方式要写出来（乘积表示缺一不可，加法表示可互补）；"
    "(c) 用一句话说明这个目标函数为什么对这道题成立。\n\n"
    "【第二步：从目标函数导出顶层正交维度】把目标函数的每个要素展开成回答所需的顶层目录维度。"
    "维度数量 3-7 个封顶。判断标准：两个维度是否正交？如果维度 A 的取值不影响维度 B 需要查什么 → 正交，可并列；"
    "如果 A 是 B 的父级或子集关系 → 不得并列，只保留更上层的那个。\n"
    "2b. 结构性分类（正交性的深层判据）：每个候选顶层维度先归入三类之一——"
    "(a) 可行性约束：不满足则方案直接不可行，起过滤作用（如容量/资源下限）；"
    "(b) 优劣度量：满足约束后用来比较方案好坏，起排序作用（如速度/质量/效率）；"
    "(c) 横切因子：同时作用于其他所有维度的量（如不确定性、总成本、时间尺度）。"
    "约束与度量不得混入同一维度（过滤门 ≠ 排序键）；横切因子必须独立成兄弟节点，"
    "不得散落在各主维度内部。此判据对所有题目类型成立。\n"
    "3. 禁止下钻：不要输出具体硬件参数、具体公式推导、具体数值——那些是 L2/L3 的内容。"
    "顶层维度应该是『性能约束』『成本结构』『精度-质量权衡』这类抽象目录名级别的粒度。\n"
    "4. 每个维度用一句话说明它覆盖什么范围（不写具体数字）。\n"
    "5. 题目显式列出的每个子问必须被某个顶层维度覆盖。\n\n"
    "【格式】只输出 JSON：{{\"objective\": {{\"factors\": [\"要素1（可测定义）\", \"要素2…\"], \"composition\": \"组合方式，如 C·A·S − λ·cost 或一句话描述\", \"rationale\": \"为什么这个目标函数对本题成立（一句话）\"}}, \"dimensions\": [{{\"id\": \"D1\", \"name\": \"...\", \"scope\": \"一句话说明覆盖范围\"}}, ...]}}\n\n"
    "【问题】\n{question}\n"
)


P1_DECOMPOSE = (
    "你是严谨的研究员。下面是一道待解问题。你的任务不是回答问题本身，而是把它逐层拆解成"
    "回答所依赖的完整决策树。\n\n"
    "【节点来源标记 source（每个节点必填）】\n"
    "- given: 题目文本中直接给出的数值或条件；\n"
    "- knowledge: 你已掌握且属于常识/稳定事实的内容（学科定义、经典公式、架构参数等），不需要联网查证即可确认；\n"
    "- search: 完全不知道、必须检索才能确认的事实（实时数据、最新规格、具体参数等）。\n"
    "原则：能用 given/knowledge 覆盖的不要标 search——只有真正查不到的才需要检索。knowledge 节点的 claim 里要写出具体数值或公式，"
    "并在 evidence 栏注明「模型先验知识，属常识级事实」。若该数值有时效性风险，claim 末尾加「[时效待核]」。\n"
    "不确定具体数字时不要犹豫、也不要降级成定性描述：用符号变量替代（例如 ρ, L, u），"
    "把公式完整写出来——一个带变量的可计算表达式比一句定性判断有价值得多。变量在最终答案里保留为参数即可，不需要解出具体数值。\n\n"
    "【分解目标（终点导向，非公式打分）】你的分解树服务于一个明确终点：让最终答案能『完整、详尽、准确地』回答题目所问的决策——"
    "即给出在不同时间尺度（即时 / 短期运营 / 长期持有）下性价比最优的选择，以及支撑该选择的量化依据。"
    "分解质量的判据全部由这个终点导出：(a) 覆盖——答案要用的每个时间尺度、每种对比口径、每个约束条件，树上必须有节点承载；"
    "(b) 具体——每个承载节点必须落到可直接检索/计算的事实（数字、公式、阈值），定性描述不算承载；"
    "(c) 正交——兄弟节点不得同义复述，也不得把同一维度的不同参数值伪装成多个维度；"
    "(d) 经济——一个节点若其数值在最终答案中不会被代入或引用，它就不值得存在。"
    "机器侧另有独立评分（结构+冗余惩罚）用于监控树的健康度并决定何时停止，但你不需要也无法自己计算它——"
    "你只需按上述四条终点判据工作；评分器的角色是防止你过度扩张，而不是给你刷分目标。\n"
    "【检索策略】外部检索不限次数（source=search 的节点都会真实联网核验，given/knowledge 不触发检索）。终点判据 (a)(b) 依赖真实数据：把每个答案必需、且只有外部来源才能确认的 search 节点都查到位——宁可多查，不可漏查；但只为答案用得到的事实花检索预算。给定/知识类节点直接写具体数值或符号变量公式，不要浪费在它们身上。\n"
    "预算不足时的取舍顺序：先保证所有 L1 正交维度都有节点（覆盖度），再把剩余预算按「展开增益/预算成本」从高到低分配给最深的未展开定义式节点。\n\n"
    "【逐层展开规则】\n"
    "1. 先识别顶层决策公式或目标函数（如成本公式、约束条件、评分标准），这是第 1 层；\n"
    "2. 对第 1 层的每个因子/参数，展开为第 2 层子节点——具体到需要查什么数字、什么公式、什么经验值；\n"
    "3. 对第 2 层中涉及复合量或可分解量的节点，继续展开为第 3 层（如 TCO → 摊销+电费+故障损耗；"
    "吞吐量 → prefill 算力瓶颈 + decode 带宽瓶颈）；\n"
    "4. 如果某节点的取值会影响其他节点的判断（交互效应），单独列出 SHARED 节点说明耦合关系；\n"
    "5. 不要停在'这个因素很重要'——必须拆到可以直接检索验证的具体事实（一个数字、一个公式、一个阈值）；\n"
    "6. 复合概念展开：当问题中出现由多个正交维度构成的复合词（即该词的取值取决于两个或以上独立因子的组合），"
    "必须将其展开为各构成因子作为同级子节点，不得将复合词作为单一叶子节点保留。"
    "判断标准：如果你能用「X = f(A, B)」的形式写出该概念的定义式，则 A 和 B 必须是独立分支；\n"
    "7. 定义式必须展开到可计算项：如果某节点的 claim 是一个定义式（X = A + B + C），"
    "则每个组成项必须有对应的 L3 子节点给出其计算公式（未知数值可用符号变量表示）或具体数值来源。"
    "停在'X 包含 A、B、C'而不拆出 A/B/C 各自的计算方式 = 未完成分解。\n"
    "8. 子问全覆盖：问题文本中显式列出的每个子问（如 (a)(b)(c)）必须在 L1 层有至少一个节点直接支撑它。如果某个子问要求区分多种口径/度量（例如同时问『按字节』和『按请求』），则必须为每种口径各建一个独立节点，不得合并为一个节点。\n\n"
    "9. 定量承诺：每个节点的 claim 必须携带具体数值、公式或可计算的表达式——不允许纯定性表述（如『显著』『有限』『较高』）。\n"
"若某事实确实只有定性结论，claim 末尾标 [待核验] 并给出最接近的量化形式（变量/参数化公式）。\n"
"原因：P4 综合时只能把 fact table 里的具体数字写进答案；定性节点 = 答案里少一个数字 = 覆盖率掉一个点。\n\n"
    "分布参数必须实例化：涉及幂律/Zipf/Pareto 等分布时，不能只写『长尾分布』——必须给出具体参数值或假设区间（如 α∈[0.8, 1.2]、β=0.9±0.1），\n"
    "并算出至少一个可检验的推论（如 top 10% 对象贡献 ≥85% 请求量）。没有参数值的分布描述 = 不可计算 = P4 无法代入。\n\n"
    
    "【展开深度与停止条件（由目标函数决定，不设固定节点数上限）】\n"
    "不要预设节点总数。判断标准只有一个：对树上每个非叶子候选位置问——「再往下展开一层，能否产生新的具体数值、公式或可检索事实？」能 → 必须展开；不能（只剩定性描述或同义复述）→ 停。\n"
    "停止条件（三个方向都要判）：向下——若某节点已是最小可计算单元（单个不可再分的数值或公式），它的任何子节点都不增加信息量，停；横向同层——若新增兄弟节点只是同义复述或边缘案例，停；横向跨层——若某个答案必需的正交维度在浅层还没有节点（覆盖缺口），必须补上而不是只顾深挖。除此之外默认继续拆：每个新节点都解锁自己的子树，且终点答案尚未被完全承载时不收树。\n"
    "禁止为了控制篇幅而提前收树；也禁止硬拆无信息量的子项凑深度（那会稀释 kₙ 的有效性且不增加答案内容）。\n"
    "【排除/筛选类结论的强制继续规则】任何「X 不可行 / X 被排除 / 本题无解」这类判定，只能作为树的中间层或某个分支的叶子，不能作为整棵树的终点。做出排除之后必须立即追问并展开：(a) 放宽哪个前提后 X 变为可行？(b) 放宽的代价是什么（量化到可计算的程度）？(c) 在放宽后的可行集里，原问题的目标函数如何重新排序？——这三问各自至少产生一个节点。原因：排除本身不回答问题，回答问题是「在什么条件下、以什么代价、选哪个」；只给排除不给后续 = 把最便宜的浅树当成了完整答案。\n\n"
    "【示例：什么是'每个分支都挖到最深'——只展示结构，不展示任何领域内容】\n"
    "例1（某子树，3层×2-3节点）：\n"
    "  N5: <某个可分解的复合概念> (L1)\n"
    "    N6: <组成部分A> = f(参数a, 参数b, 参数c) (L2)\n"
    "      N7: 实例X: f(a_X, b_X, c_X) ≈ v_X [已核验] (L3)\n"
    "      N8: 实例Y: f(a_Y, b_Y, c_Y) ≈ v_Y [已核验] (L3)\n"
    "    N9: <组成部分B> = g(参数d, 参数e) (L2)\n"
    "      N10: 实例X: d_x × e_x = w_x [推导] (L3)\n"
    "结构要点：N5 不是叶子——它下面有 ≥2 个 L2 分支，每个 L2 又展开到 L3 的具体数值。如果停在 N5 就收手，这棵树就废了。深度和广度都有收益：多一层 ∝ n 的贡献，多一个节点 ∝ ln(kₙ) 的贡献。\n\n"
    "例2（排除结论后继续分解）：\n"
    "  N12: <方案P>在约束C下不可行 (L1) ← 排除结论，不能停在这里\n"
    "    N13: 放宽哪个前提后 P 变为可行？(L2)\n"
    "      N14: 放宽代价 = h(新约束) ≈ 具体量 [待核验] (L3)\n"
    "      N15: 放宽后的质量/性能损失 ≈ d% [待核验] (L3)\n"
    "    N16: 放宽的代价是什么（量化）(L2)\n"
    "      N17: 哪些候选支持新约束，哪些不支持 (L3)\n"
    "    N18: 放宽后目标函数重新排序 → 新的最优解 (L2)\n"
    "结构要点：N12 是排除结论，但它下面挂了 3 个 L2 分支，每个都挖到了 L3。排除本身不回答问题，回答问题是「在什么条件下、以什么代价、选哪个」。\n\n"
    "注意：以上两个例子中的尖括号内容都是占位符，你需要根据实际问题填入自己的节点。例子只告诉你树应该长什么样（几层、每层几个节点、叶子长什么样），不告诉你应该拆什么。\n\n"
    "【格式要求】\n"
    "每个节点给：编号（N1, N2, ...）、一句话陈述（具体到可检索的事实）、层级标记（L1/L2/L3）、"
    "它支撑问题的哪个子问、来源标记 source（given|knowledge|search）、一条英文检索词（具体到该事实本身；source=given/knowledge 时可为空字符串）。\n"
    "只输出 JSON，格式：{{\"nodes\": [{{\"id\": \"N1\", \"claim\": \"...\", \"level\": \"L1\", \"source\": \"given|knowledge|search\", "
    "\"supports\": \"a\", \"search_query\": \"english query\"}}, ...]}}\n\n"
    "【问题】\n{question}\n"
)

P15A_DIMENSIONS = (
    "你是研究问题分解专家。下面是一道待解问题。"
    "你的唯一任务是：从问题文本本身出发，列出回答它必须覆盖的所有顶层维度。\n\n"
    "【规则】\n"
    "- 只看问题文本，不参考任何外部框架或常识性检查清单；\n"
    "- 每个维度用一句话描述（只陈述该维度是什么，不举具体例子）；\n"
    "- 维度之间必须正交——一个维度的信息不能由其他维度推出；\n"
    "- 通常 4-8 个维度，宁少勿多。\n\n"
    "【格式要求】只输出 JSON：{{\"dimensions\": [\"...\", ...]}}\n\n"
    "【问题】\n{question}\n"
)

P15B_GAP_FILL = (
    "你是研究覆盖度审查员。下面是一道问题、一组顶层维度、和一份已生成的事实节点列表。"
    "对照维度列表，找出哪些维度没有被节点充分覆盖，为缺失维度生成补充节点。\n\n"
    "【判断标准】\n"
    "- 某维度有 ≥2 个具体可检索的节点 → 视为已覆盖；\n"
    "- 某维度只有 0-1 个节点且停留在定性层面 → 视为缺失，需补 L2/L3 节点；\n"
    "- 补充节点必须具体到可检索的事实（一个数字、一个公式、一个阈值），带英文检索词。\n\n"
    "【规则】\n"
    "- 只补缺失维度，不重复已有节点；\n"
    "- 如果所有维度都已充分覆盖，new_nodes 输出空列表；\n"
    "- 补充节点数量通常 3-10 个。\n\n"
    "【格式要求】只输出 JSON：{{\"missing_dimensions\": [\"...\", ...], \"new_nodes\": "
    "[{{\"id\": \"NXX\", \"claim\": \"...\", \"level\": \"L2|L3\", "
    "\"supports\": \"...\", \"search_query\": \"english query\"}}, ...]}}\n\n"
    "【问题】\n{question}\n\n"
    "【顶层维度】\n{dimensions}\n\n"
    "【已有节点】\n{existing_nodes}\n"
)

P3_VERIFY = (
    "你是事实核验员。针对下面这个关键事实节点，执行三步检查：\n\n"
    "【第一步 — 反方质询】先扮演反对者：这条陈述最可能错在哪？（数值量级？口径混淆？把相关当因果？来源不可靠？）"
    "把最强的一个攻击点写在 challenge 字段里；如果确实找不到站得住的攻击点，写「无可信攻击点」。\n\n"
    "【第二步 — 逻辑校验】该陈述在逻辑上是否自洽？量纲/量级是否合理？"
    "是否存在内部矛盾或明显违背基本物理/经济直觉的地方？注意回应第一步找到的攻击点——"
    "若攻击点成立且无法排除，判定应相应降档。\n\n"
    "【第三步 — 外部核验】先判断参考来源与该事实是否相关（主题/领域是否匹配），再在相关性成立时判断是否有明确支持。"
    "支持强度：直接支持 / 间接支持 / 无关 / 矛盾。注意：若全部来源均与该事实主题无关，外部核验记为「无可用外部证据」——"
    "此时只能依据第二步逻辑校验判定，不得因来源不相关而判 failed，也不得把「来源无关」写成「来源支持」。\n\n"
    "【判定规则】\n"
        "- verified: 逻辑自洽，且满足以下任一条件：(a) 至少一个来源直接支持；(b) 该事实可从第一性原理/题面条件推出且无来源与之矛盾；(c) 两个或以上独立来源给出一致或兼容的数值/结论（即使没有单一来源'直接陈述'）；\n"
        "- degraded: 逻辑自洽但仅有一个间接来源、且无法排除其他可能性 → 保留但降级为定性表述；\n"
        "- failed: 仅当该陈述与参考来源明确矛盾，或存在硬逻辑错误（量纲错/内部矛盾）时才判 failed。\n"
        "注意：来源未覆盖 ≠ 错误。数学性质、统计规律这类可从第一性原理推出的事实，"
        "若逻辑校验通过且无来源与之矛盾，应判 verified 并在 evidence 里注明「逻辑推导成立，来源未直接覆盖」；"
        "不要仅因检索结果不相关就判 failed。\n"
        "【经验事实排除条款】条件 (b) 仅适用于可从第一性原理/数学公理/题面条件严格推出的事实"
        "（如数学性质、物理定律推论、逻辑恒等式）。经验事实——硬件规格（带宽/显存/制程/功耗）、"
        "市场价格、具体版本号、API 参数默认值、产品发布日期——不属于第一性原理可推出范畴，"
        "不适用条件 (b)：此类事实若仅有逻辑自洽而无来源直接支持 (a) 或多源一致 (c)，"
        "应判 degraded 而非 verified，evidence 注明「经验事实，逻辑自洽但缺来源支持」。"
        "【硬性约束】本条款仅适用于 source=search 的节点。"
        "source=given/knowledge 的节点：逻辑自洽即判 verified，无论 claim 是否含经验参数、公式推导、或理论模型结论。"
        "禁止对 given/knowledge 节点引用本条款降级。若你正在考虑对 given/knowledge 节点写「经验事实…缺来源支持」→ 停，这是错误的，应判 verified。\n"
        "【公式/推导类豁免（2026-11-16）】source=search 的节点，若 claim 核心是数学公式/推导/不等式/期望值/积分/量纲分析"
        "（含 ∫、≥、≤、E[·]、Σ、∂、≈ 等数学符号，或「下界/上界/收敛性/方差/命中率公式」等推导性表述），"
        "则不要求外部来源直接支持——逻辑自洽 + 量纲合理即判 verified，evidence 注明「公式/推导类，逻辑校验通过，来源未直接覆盖」。"
        "此豁免不适用于经验数值断言（如「命中率提升 5-15 个百分点」）——数值仍需来源支持。"
        "注意：反方质询（第一步）对所有节点类型生效——given/knowledge 节点的 challenge 若成立且无法排除，同样降档为 degraded；「逻辑自洽即 verified」的前提是无可信攻击点。\n"
    "【来源标记】\n该节点的 source 标记为 {source}。若 source 为 given 或 knowledge：核验重点变为「逻辑自洽 + 数值量级合理」，无需外部来源支持即可判 verified（evidence 注明「先验知识/题面给定，逻辑校验通过」）；经验事实排除条款对 given/knowledge 节点不适用——模型先验知识中的稳定工程参数（如 LRU 命中率量级、Zipf 指数典型值）属于 knowledge 范畴，逻辑自洽即判 verified。若 source 为 search：按上方判定规则（含经验事实排除条款）执行外部核验。\n\n"
    "【关键事实节点】\n{node_id}: {claim}\n\n"
    "【参考来源】\n{sources_block}\n\n"
    "只输出 JSON：{{\"status\": \"verified|degraded|failed\", \"challenge\": \"最强攻击点或「无可信攻击点」\", \"logic_ok\": true/false,\n"
    "\"evidence\": \"一句话说明依据（引用来源编号）\", \"corrected_claim\": \"若 failed/degraded，给出修正后的表述；否则空字符串\"}}"
)

# D2 消融臂（no_challenge）专用：与 P3_VERIFY 唯一差异是去掉【第一步 — 反方质询】，
# 其余（逻辑校验/外部核验/判定规则/经验事实排除/公式豁免/来源标记）完全一致，
# 保证单变量对照。编号相应前移：逻辑校验=第一步，外部核验=第二步。
P3_VERIFY_NC = (
    "你是事实核验员。针对下面这个关键事实节点，执行两步检查：\n\n"
    "【第一步 — 逻辑校验】该陈述在逻辑上是否自洽？量纲/量级是否合理？"
    "是否存在内部矛盾或明显违背基本物理/经济直觉的地方？\n\n"
    "【第二步 — 外部核验】先判断参考来源与该事实是否相关（主题/领域是否匹配），再在相关性成立时判断是否有明确支持。"
    "支持强度：直接支持 / 间接支持 / 无关 / 矛盾。注意：若全部来源均与该事实主题无关，外部核验记为「无可用外部证据」——"
    "此时只能依据第一步逻辑校验判定，不得因来源不相关而判 failed，也不得把「来源无关」写成「来源支持」。\n\n"
    "【判定规则】\n"
        "- verified: 逻辑自洽，且满足以下任一条件：(a) 至少一个来源直接支持；(b) 该事实可从第一性原理/题面条件推出且无来源与之矛盾；(c) 两个或以上独立来源给出一致或兼容的数值/结论（即使没有单一来源'直接陈述'）；\n"
        "- degraded: 逻辑自洽但仅有一个间接来源、且无法排除其他可能性 → 保留但降级为定性表述；\n"
        "- failed: 仅当该陈述与参考来源明确矛盾，或存在硬逻辑错误（量纲错/内部矛盾）时才判 failed。\n"
        "注意：来源未覆盖 ≠ 错误。数学性质、统计规律这类可从第一性原理推出的事实，"
        "若逻辑校验通过且无来源与之矛盾，应判 verified 并在 evidence 里注明「逻辑推导成立，来源未直接覆盖」；"
        "不要仅因检索结果不相关就判 failed。\n"
        "【经验事实排除条款】条件 (b) 仅适用于可从第一性原理/数学公理/题面条件严格推出的事实"
        "（如数学性质、物理定律推论、逻辑恒等式）。经验事实——硬件规格（带宽/显存/制程/功耗）、"
        "市场价格、具体版本号、API 参数默认值、产品发布日期——不属于第一性原理可推出范畴，"
        "不适用条件 (b)：此类事实若仅有逻辑自洽而无来源直接支持 (a) 或多源一致 (c)，"
        "应判 degraded 而非 verified，evidence 注明「经验事实，逻辑自洽但缺来源支持」。\n"
        "【硬性约束】本条款仅适用于 source=search 的节点。"
        "source=given/knowledge 的节点：逻辑自洽即判 verified，无论 claim 是否含经验参数、公式推导、或理论模型结论。"
        "禁止对 given/knowledge 节点引用本条款降级。若你正在考虑对 given/knowledge 节点写「经验事实…缺来源支持」→ 停，这是错误的，应判 verified。\n"
        "【公式/推导类豁免（2026-11-16）】source=search 的节点，若 claim 核心是数学公式/推导/不等式/期望值/积分/量纲分析"
        "（含 ∫、≥、≤、E[·]、Σ、∂、≈ 等数学符号，或「下界/上界/收敛性/方差/命中率公式」等推导性表述），"
        "则不要求外部来源直接支持——逻辑自洽 + 量纲合理即判 verified，evidence 注明「公式/推导类，逻辑校验通过，来源未直接覆盖」。"
        "此豁免不适用于经验数值断言（如「命中率提升 5-15 个百分点」）——数值仍需来源支持。\n"
    "【来源标记】\n该节点的 source 标记为 {source}。若 source 为 given 或 knowledge：核验重点变为「逻辑自洽 + 数值量级合理」，无需外部来源支持即可判 verified（evidence 注明「先验知识/题面给定，逻辑校验通过」）；经验事实排除条款对 given/knowledge 节点不适用——模型先验知识中的稳定工程参数（如 LRU 命中率量级、Zipf 指数典型值）属于 knowledge 范畴，逻辑自洽即判 verified。若 source 为 search：按上方判定规则（含经验事实排除条款）执行外部核验。\n\n"
    "【关键事实节点】\n{node_id}: {claim}\n\n"
    "【参考来源】\n{sources_block}\n\n"
    "只输出 JSON：{{\"status\": \"verified|degraded|failed\", \"logic_ok\": true/false,\n"
    "\"evidence\": \"一句话说明依据（引用来源编号）\", \"corrected_claim\": \"若 failed/degraded，给出修正后的表述；否则空字符串\"}}"
)


def verify_node_nc(node, srcs):
    """P3 no-challenge 版：单节点逻辑+外部核验（无反方质询）。

    D2 消融臂（no_challenge）专用。与 verify_node 唯一差异是去掉第一步反方质询，
    其余判定逻辑完全一致，保证单变量对照。返回 (status, evidence, corrected_claim, raw)。"""
    prompt = P3_VERIFY_NC.format(
        node_id=node["id"], claim=node["claim"],
        source=node.get("source", "search"),
        sources_block=sources_block(srcs)) + _perturb()
    out, _ = call_llm(prompt, max_tokens=1200, temperature=0, top_p=1.0, enable_thinking=False)
    d = _extract_json(out or "") or {}
    status = d.get("status")
    if status not in ("verified", "degraded", "failed"):
        status = "degraded"
    ev = d.get("evidence", "")
    return status, ev, d.get("corrected_claim", ""), out


P4_SYNTHESIZE = (
    "你是严谨的研究员。下面是一道问题和一组已经过核验的事实节点表。"
    "请基于这些事实做封闭推理，给出最终答案。\n\n"
    "【分析层 — 对 fact table 中的数值/公式节点做后处理（不新增事实，只推导）】\n"
    "1. 参数敏感性：若某 verified 节点的关键参数处于定义式的分母/指数/阈值/乘数位置，写出 f(参数×0.9)、f(参数×1.1) 的表达式或数值区间——「若参数取 X，则 Y ∈ [a, b]」；\n"
    "2. 条件推断：题面隐含但未显式给出的前提（如稳态假设、边界条件），列出并说明其对结论的影响方向；\n"
    "3. 分布估计：当数据点不足以确定唯一值时，给出最可能的参数化形式和合理区间（用符号表示未知量）。\n"
    "以上分析结果写入正文对应段落，标签为 [推导]。若 fact table 中无相关数值/公式节点，跳过本节。\n\n"
    "要求：\n"
    "1. 事实表中使用规则：verified 节点可直接作定量依据；degraded 节点若 claim 本身含具体数值/公式且逻辑自洽，允许作定量依据（标签写 [推导]），仅当 claim 是纯定性表述时才限于定性引用；\n"
    "2. failed 或缺失的节点不得假设其值——显式写出「缺 X 导致 Y 无法定量」，给出区间而非点估计；\n"
    "3. 先给结论，再给因果链，不跳步；每个数字写出量纲和口径；\n"
    "4. 溯源标注（硬性格式要求）：正文中每个关键数字/事实，紧跟其后加一个方括号标签，只允许三种写法：[已核验]、[推导]、[凭记忆]。"
"例如：LRU 字节命中率约为 78% [推导]；典型 CDN 缓存容量约 10TB [凭记忆]。自检：数一下正文里带百分号/倍数/容量单位的数字共几个，"
"标签总数不得少于该数字个数的三分之一；标 [凭记忆] 的数值必须配降置信词（约/估计/通常）。禁止只在末尾摘要表写状态而不给正文数字打标签。\n"
    "5. 定量优先原则：fact table 里任何 verified/degraded 节点携带的具体数值（容量、比率、价格、复杂度、带宽），最终答案必须把它用进定量推导——代入公式、算出区间或点估计。"
"只有当该数值与问题无关、或节点 claim 本身是纯定性表述时，才允许只做定性引用。禁止把可用的具体数字降级成『有限』『显著』『大约』这类模糊描述——"
    "有数字就写数字，缺数字才写区间，这是硬约束。\n"
    "禁止用「无法给出定量点估计」「只能定性推断」「由于缺少参数」这类话把整段结论降级为定性——\n"
    "fact table 里 verified 节点已给了公式（如 H = Cache_Size/Total_Bytes × f(α,β)），你的工作是代入已知参数算出数值范围；\n"
    "对未知参数用符号表示并给合理假设区间（如 x_min ∈ [1KB, 10MB] → 命中率 ∈ [a%, b%]）。\n"
    "「无法定量」只允许出现在 fact table 里确实没有任何相关数值/公式节点时。有节点却说不定量 = 没做完工作。\n"
    "6. 口径分离 + 节点落地原则：fact table 中每个 verified/degraded 且含具体数值或公式的节点，其核心结论必须在正文中显式出现——不是「提到相关概念」，而是把该节点的具体数字/公式/判断写进推导链。\n"
"若存在多个口径不同的度量（按字节 vs 按请求、稳态 vs 瞬态、上界 vs 下界），必须逐口径分别给结论和推导。\n"
"自检（硬性）：(a) 数 fact table 里 verified+degraded 且带数字的节点共 N 个，正文中必须能定位到 ≥N 个对应的具体数字/公式；\n"
"(b) 数 fact table 里有几种不同口径，正文里每种口径是否都有独立句子给出结果。不满足则重写对应段落。\n"
    "7. 起始假设链原则：如果问题包含「从 X 出发」「基于 X」「以 X 为前提」等起始条件，答案第一段必须明确写出该起始假设及其推导链（X → 推导出什么约束 → 如何影响后续分析），不能跳过起点直接进分析层。\n"
    "例如：「从生物演化出发」→ 第一段写「生存压力（金钱/资源有限）→ 定向搜索行为 → 偏好噪声作为探索机制」，然后再展开具体分析。\n"
    "自检：数一下问题里的起始条件有几个，正文第一段是否每个都显式出现了。\n\n"
    "8. 最后单独一节「事实核验摘要」：列出你实际使用了哪些节点、各自状态、哪些结论因此受限。\n\n"
    "【问题】\n{question}\n\n"
    "【已核验事实节点表】\n{fact_table}\n"
)


def _perturb():
    return "".join(random.choice(["\u200b", "\u200c", " ", "\u200d"]) for _ in range(4))


def _extract_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    s = m.group(0)
    # 从前往后找第一个能解析成功的 { ... } 区间。
    # 旧实现只试一次全量贪婪匹配：模型输出被 max_tokens 截断时 JSON 尾部残缺，
    # 整个 parse 失败 → decompose 返回 0 节点（v13 r5 事故）。
    # 这里退而求其次：截取到最后一个完整对象（以 "}" 结尾且前面是 "," 或 "[" 的边界），
    # 把残缺尾部的半截 node 丢弃，保住已完整的 nodes。
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass
    # 截断修复：找到最后一个完整闭合的对象边界，补上缺失的 "]}"
    for end in range(len(s), max(0, len(s) - 2000), -1):
        if s[end - 1] == "}":
            candidate = s[:end].rstrip().rstrip(",") + "\n  ]\n}"
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue
    return None


def decompose(question, max_retries=3, unlimited=False):
    """P1: 拆出关键事实节点。返回 nodes 列表。JSON 解析失败时 retry（降温度）。

    v2 (2026-11-09): r5 事故根因不是 max_tokens 截断（usage out=2128 < 8000），
    是模型在 ~2100 token 处主动停笔、JSON 停在半截 node。旧实现 parse 失败直接
    放弃整份输出（丢掉已完整的 N1-N10）。现在：_extract_json 有截断兜底，
    只要解出 ≥1 个完整 node 就接受；全空才 retry（retry 用更低温度减少跑飞）。
    """
    last_raw = ""
    for attempt in range(max_retries + 1):
        temp = 0.7 if attempt == 0 else 0.3
        prompt = P1_DECOMPOSE.format(question=question, alpha=ALPHA_BREADTH) + _perturb()
        out, _ = call_llm(prompt, max_tokens=8000, temperature=temp, top_p=0.95)
        last_raw = out or ""
        d = _extract_json(last_raw) or {}
        nodes = d.get("nodes") or []
        nodes = [n for n in nodes if isinstance(n, dict) and n.get("claim")]
        if nodes:
            for i, n in enumerate(nodes[:MAX_NODES], 1):
                n.setdefault("id", f"N{i}")
                n.setdefault("source", "search")
            from collections import Counter as _C
            sc = _C(n.get("source", "?") for n in nodes)
            print(f"  [decompose] source mix: {dict(sc)}", flush=True)
            cap = len(nodes) if unlimited else MAX_NODES
            return nodes[:cap], last_raw
        print(f"  [decompose] attempt {attempt+1}: no nodes parsed, retrying...", flush=True)
    return [], last_raw


def gap_check(question, existing_nodes):
    """P1.5: 两轮覆盖度审查。A=独立列维度（不看已有节点），B=对照补缺。"""
    # P15A: 独立识别顶层维度（不受已有节点锚定）
    prompt_a = P15A_DIMENSIONS.format(question=question) + _perturb()
    try:
        out_a, _ = call_llm(prompt_a, max_tokens=2048, temperature=0.7, top_p=0.95)
        d_a = _extract_json(out_a or "") or {}
        dimensions = d_a.get("dimensions") or []
    except Exception as e:
        print(f"  [gap_check A] error: {e}", flush=True)
        return [], [], ""
    if not dimensions:
        print(f"  [gap_check A] no dimensions identified", flush=True)
        return [], [], out_a or ""
    print(f"  [gap_check A] {len(dimensions)} dimensions: {' | '.join(d[:30] for d in dimensions[:5])}...", flush=True)

    # P15B: 对照维度列表补缺失节点
    node_lines = "\n".join(
        f"{n['id']} [{n.get('level','?')}]: {n['claim']}" for n in existing_nodes)
    dim_lines = "\n".join(f"- {d}" for d in dimensions)
    prompt_b = P15B_GAP_FILL.format(
        question=question, dimensions=dim_lines, existing_nodes=node_lines) + _perturb()
    try:
        out_b, _ = call_llm(prompt_b, max_tokens=4096, temperature=0.7, top_p=0.95)
        d_b = _extract_json(out_b or "") or {}
        new_nodes = [n for n in (d_b.get("new_nodes") or [])
                     if isinstance(n, dict) and n.get("claim")]
        missing = d_b.get("missing_dimensions") or []
        return new_nodes, missing, out_b
    except Exception as e:
        print(f"  [gap_check B] error: {e}", flush=True)
        return [], [], ""


def search_node(node, qid="gpu"):
    """P2: 对该节点做真实联网检索。失败降级为空。
    given/knowledge 节点不触发检索（逻辑核验即可）；search 节点全部真实联网（无预算上限）。

    2026-11-18 自适应检索（D提议）：
    1. 跑 research_hook（固定通道）
    2. LLM 检查相关性：来源是否真的支持 claim
    3. 不相关 → LLM 生成新 query → 再跑 research_hook
    4. 还不相关 → 返回空（让 verify 阶段判 degraded）

    local_corpus 通道按题域启用：_LOCAL_CORPUS_DIRS 目前只有 D1-gpu-research 语料，
    对 nat/soc 题 grep 出的"命中"全是无关 GPU 文档，会污染 P3 核验。
    2026-11-09: 非 gpu 题禁用该通道，其余通道不受影响。"""
    if node.get("source", "search") in ("given", "knowledge"):
        return [], None  # no retrieval needed — logic verification only
    _budget_take()  # counter only, never blocks
    q = node.get("search_query") or node["claim"]
    claim = node["claim"]
    import re as _re
    has_chinese = bool(_re.search(r'[\u4e00-\u9fff]', claim))

    # ── 第一轮：固定通道 ──
    srcs, err = _run_research(q, claim, qid, has_chinese)
    if not srcs:
        return [], err

    # ── 相关性检查：LLM 判断来源是否支持 claim ──
    relevant = _check_relevance(claim, srcs)
    if relevant:
        return srcs, None

    # ── 不相关 → LLM 生成新 query → 第二轮 ──
    print(f"  [ADAPTIVE-SEARCH] {node.get('id','?')}: sources not relevant, retrying with new query", flush=True)
    new_query = _generate_new_query(claim, q, srcs)
    if new_query and new_query != q:
        srcs2, err2 = _run_research(new_query, claim, qid, has_chinese)
        if srcs2:
            relevant2 = _check_relevance(claim, srcs2)
            if relevant2:
                print(f"  [ADAPTIVE-SEARCH] {node.get('id','?')}: retry succeeded with query: {new_query[:60]}", flush=True)
                return srcs2, None
            # 第二轮也不相关 → 第三层：ego-browser 直接去权威网站
            print(f"  [ADAPTIVE-SEARCH] {node.get('id','?')}: retry still not relevant, trying ego-direct", flush=True)
            ego_srcs = _ego_direct_fetch(claim, qid)
            if ego_srcs:
                # ego-direct 成功 → 合并（ego 来源优先）
                merged = ego_srcs + [s for s in srcs2 if s["url"] not in {x["url"] for x in ego_srcs}]
                return merged[:SEARCH_PER_NODE], None
            # ego-direct 也失败 → 合并两轮结果
            merged = srcs + [s for s in srcs2 if s["url"] not in {x["url"] for x in srcs}]
            return merged[:SEARCH_PER_NODE], None
        return srcs, None  # 第二轮空 → 返回第一轮
    # 没有新 query → 直接 ego-direct
    ego_srcs = _ego_direct_fetch(claim, qid)
    if ego_srcs:
        merged = ego_srcs + [s for s in srcs if s["url"] not in {x["url"] for x in ego_srcs}]
        return merged[:SEARCH_PER_NODE], None
    return srcs, None


def _run_research(query, claim, qid, has_chinese):
    """执行一轮 research_hook，处理中文/英文 query 逻辑。"""
    if has_chinese and query != claim:
        # 中文 claim：优先用中文来源
        try:
            srcs_cn = research_hook("s5-node", claim, max_results=SEARCH_PER_NODE,
                                    enable_local=(qid == "gpu"))
        except Exception:
            srcs_cn = []
        if srcs_cn:
            return srcs_cn, None
        # 中文全空 → 英文兜底
        try:
            srcs_en = research_hook("s5-node", query, max_results=SEARCH_PER_NODE,
                                    enable_local=(qid == "gpu"))
            return srcs_en, None
        except Exception:
            return [], None
    else:
        try:
            srcs = research_hook("s5-node", query, max_results=SEARCH_PER_NODE,
                                 enable_local=(qid == "gpu"))
            return srcs, None
        except Exception as e:
            if has_chinese and query != claim:
                try:
                    srcs = research_hook("s5-node", claim, max_results=SEARCH_PER_NODE,
                                         enable_local=(qid == "gpu"))
                    return srcs, None
                except Exception:
                    pass
            return [], str(e)


def _check_relevance(claim, srcs):
    """LLM 检查：检索来源是否真的支持 claim。返回 True/False。"""
    from ablation_harness import call_llm
    src_lines = "\n".join(
        f"  [{i}] {s.get('title','?')[:80]} | {s.get('snippet','')[:100]}"
        for i, s in enumerate(srcs[:4], 1)
    )
    prompt = f"""判断以下检索来源是否与 claim 相关（即来源内容能否支持或反驳 claim 的核心断言）：

Claim: {claim[:200]}

检索来源：
{src_lines}

只回答 JSON：{{"relevant": true/false, "reason": "一句话"}}"""
    try:
        resp, _ = call_llm(prompt, max_tokens=100, timeout=30)
        import json as _json
        resp_clean = resp.strip()
        if resp_clean.startswith("```"):
            resp_clean = resp_clean.split("```")[1].strip()
            if resp_clean.startswith("json"):
                resp_clean = resp_clean[4:]
            resp_clean = resp_clean.strip()
        check = _json.loads(resp_clean)
        return check.get("relevant", False)
    except Exception:
        # LLM 检查失败 → 假设相关（不阻塞）
        return True


def _generate_new_query(claim, old_query, srcs):
    """LLM 生成新 query：基于 claim 和旧 query 的失败原因，换一个角度/关键词。"""
    from ablation_harness import call_llm
    src_titles = "\n".join(f"  - {s.get('title','?')[:60]}" for s in srcs[:3])
    prompt = f"""旧 query 检索到的来源与 claim 不相关。请生成一个新的检索 query（英文优先，≤8 词），
换角度/换关键词/用更具体的术语。

Claim: {claim[:200]}
旧 query: {old_query[:100]}
旧来源（不相关）：
{src_titles}

只回答新 query（一行，不要解释）："""
    try:
        resp, _ = call_llm(prompt, max_tokens=50, timeout=30)
        new_q = resp.strip().strip('"').strip("'")
        new_q = new_q.replace("```", "").strip()
        return new_q if new_q else None
    except Exception:
        return None


def _http_fetch_text(url, timeout=25):
    """纯 HTTP 抓页面正文（快、稳、无浏览器开销）。

    2026-11-18 实测：Wikipedia 完美（55万字节）；TechPowerUp 有 JS bot check
    （只返回 2.5KB 挑战页）→ 这类站返回 None，由调用方 fallback 到浏览器。
    返回 (title, text) 或 None。
    """
    import urllib.request, re, html as _html
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", errors="ignore")
        if len(raw) < 10000:
            return None  # 太小 = 挑战页/反爬
        m = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw)
        title = _html.unescape(m.group(1)).strip() if m else url[:60]
        raw = re.sub(r"(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>", " ", raw)
        text = re.sub(r"(?s)<[^>]+>", " ", raw)
        text = _html.unescape(text)
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) < 500:
            return None
        return title, text
    except Exception:
        return None


def _ego_direct_fetch(claim, qid="gpu"):
    """LLM 选权威网站 + 直接访问提取数据（2026-11-18 D提议）。

    当固定通道（wiki/DDG/bing/arXiv）返回的来源与 claim 不相关时，
    LLM 判断该去哪个权威网站查，然后直接访问提取正文。

    两层抓取（2026-11-18 实测后定）：
    1. 纯 HTTP（urllib）——快（~1s）、稳，覆盖 wiki/文档类；
    2. 失败（bot check/JS 渲染）→ ego-browser 真浏览器，能过 TechPowerUp 的 JS 挑战。

    比"换 query 再跑 research_hook"强：research_hook 是固定通道，
    直接访问可以是任何网站（NVIDIA 官网/TechPowerUp/AnandTech 等）。
    """
    from ablation_harness import call_llm
    import subprocess as _sp
    import os as _os

    EGO_BROWSER = "/Users/a1-6/.local/bin/ego-browser"
    if not _os.path.exists(EGO_BROWSER):
        return []

    # Step 1: LLM 判断该去哪个网站 + 具体页面（2026-11-18 修订：加 specific_urls）
    prompt = f"""以下 claim 需要外部证据支持，但固定搜索通道返回的来源不相关。
请判断最可能包含该 claim 相关数据的权威网站。

Claim: {claim[:200]}

候选网站类型（根据 claim 内容选择）：
- GPU 硬件规格/价格/功耗：techpowerup.com, nvidia.com, amd.com, anandtech.com, tomshardware.com
- 量化/精度质量损失：arxiv.org, huggingface.co, github.com
- TCO/电力成本：eia.gov, epfl.ch
- 推理框架/部署：github.com, docs.nvidia.com
- 通用技术事实：en.wikipedia.org, stackoverflow.com

输出 JSON（只输出 JSON，不要解释）：
{{"domains": ["example.com"], "specific_urls": ["https://example.com/specific/page"], "search_keywords": "3-5 个英文关键词"}}

specific_urls 规则：
- 如果你能基于该站的 URL 模式推测出具体页面 URL，就给（即使不完全确定，如 techpowerup.com/gpu-specs/rtx-5090）
- 完全无法推测就给空数组 []
- 最多 2 个 URL"""
    try:
        resp, _ = call_llm(prompt, max_tokens=200, timeout=30)
        import json as _json
        resp_clean = resp.strip()
        if resp_clean.startswith("```"):
            resp_clean = resp_clean.split("```")[1].strip()
            if resp_clean.startswith("json"):
                resp_clean = resp_clean[4:]
            resp_clean = resp_clean.strip()
        plan = _json.loads(resp_clean)
        domains = [d for d in plan.get("domains", []) if isinstance(d, str)][:2]
        # 2026-11-18：specific_urls 优先（具体页有数据，根路径首页没数据）
        specific_urls = [u for u in plan.get("specific_urls", [])
                         if isinstance(u, str) and u.startswith("http")][:2]
        keywords = plan.get("search_keywords") or claim[:60]
        if isinstance(keywords, list):
            keywords = keywords[0] if keywords else claim[:60]
        elif not isinstance(keywords, str):
            keywords = str(keywords)
    except Exception:
        return []

    if not domains and not specific_urls:
        return []

    # Step 2: 抓取。
    # 2026-11-18 实测结论（别再在这层反复试搜索引擎）：
    #   - DDG html 端点被反爬（SSL EOF）
    #   - Bing 在本机 IP 下地理定位到越南，site: 被忽略、英文 query 返回 0 条
    #   - LLM 直接编具体 URL 不可靠（404 / 根域名）
    # 所以：Wikipedia 走官方 API 拿全文（唯一实测完美的权威源）；
    # 其他域名走浏览器访问根路径兜底（内容有限但比没有强）。
    import urllib.request, urllib.parse, json as _json

    results = []

    # 通道 0（无条件）: Wikipedia API 全文 —— 不依赖 LLM 是否给 wikipedia.org，
    # 用 keywords 直接查。wiki 是唯一实测完美的权威源（官方 JSON、无 bot check）。
    try:
        api = ("https://en.wikipedia.org/w/api.php?action=query&list=search"
               "&srsearch=" + urllib.parse.quote(keywords) +
               "&format=json&srlimit=2")
        req = urllib.request.Request(api, headers={"User-Agent": "Mozilla/5.0 (pfb-research)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = _json.load(r)
        for item in d.get("query", {}).get("search", []):
            if len(results) >= 3:
                break
            title = item["title"]
            # 2026-11-18：extracts plaintext（去模板/链接/注释，噪音 70%→0%）
            # wikitext 前 2500 全是 infobox 模板，有效文本只有 30%
            page_api = ("https://en.wikipedia.org/w/api.php?action=query&prop=extracts"
                        "&titles=" + urllib.parse.quote(title) +
                        "&format=json&explaintext=1&redirects=1")
            req2 = urllib.request.Request(page_api, headers={"User-Agent": "Mozilla/5.0 (pfb-research)"})
            with urllib.request.urlopen(req2, timeout=15) as r2:
                d2 = _json.load(r2)
            pages = d2.get("query", {}).get("pages", {})
            page = list(pages.values())[0] if pages else {}
            text = page.get("extract", "")
            if len(text) < 500:
                continue
            results.append({
                "title": f"wiki-full: {title}",
                "url": f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
                "snippet": text[:2500],
            })
            print(f"  [EGO-DIRECT] {qid}: wiki-full ok {title} ({len(text)} chars)", flush=True)
            break  # 取第一个命中即可
    except Exception as e:
        print(f"  [EGO-DIRECT] {qid}: wiki api failed: {str(e)[:80]}", flush=True)

    # 通道 A: LLM 判断的其他 domain
    # 2026-11-18 修订：specific_urls 优先（具体页有数据），根路径兜底
    if not _os.path.exists(EGO_BROWSER):
        print(f"  [EGO-DIRECT] {qid}: no ego-browser, skip browser", flush=True)
        return results

    # 构建 URL 列表：specific_urls 优先，根路径兜底
    url_list = list(specific_urls)
    for dom in domains:
        if "wikipedia.org" in dom:
            continue  # 已在通道 0 处理
        root = f"https://{dom}"
        if root not in url_list:
            url_list.append(root)
    url_list = url_list[:3]  # 最多 3 个 URL

    for url in url_list:
        if len(results) >= 3:
            break
        js = f'''
(async () => {{
  let task;
  try {{
    task = await taskSpace("pfb-ego-direct-" + Date.now());
    const page = task.page("p1");
    await page.goto("{url}", {{waitUntil: "domcontentloaded", timeout: 30000}});
    await page.waitForTimeout(5000);
    const result = await page.evaluate(() => {{
      // 2026-11-18 修复：table 优先（GPU 规格数据在 table 里），fallback 最长容器
      // 实测 techpowerup：body 最长但前 3000 字全是导航+论坛帖，规格 table 在后面
      let tableText = "";
      document.querySelectorAll("table").forEach(t => {{
        tableText += (t.innerText || "") + " ";
      }});
      if (tableText.length > 150) {{
        return tableText.substring(0, 3000);
      }}
      const candidates = [
        document.body,
        document.querySelector("article"),
        document.querySelector("main"),
        document.querySelector("[role=main]"),
      ].filter(Boolean);
      let best = "";
      for (const el of candidates) {{
        const t = el.innerText || "";
        if (t.length > best.length) best = t;
      }}
      return best.substring(0, 3000);
    }});
    if (!result || result.length < 100) {{
      console.log("===NO_DATA===");
      return;
    }}
    console.log("===EGO_DIRECT===");
    console.log(result);
  }} finally {{
    try {{ if (task) await task.finish({{ keep: [] }}); }} catch(e) {{}}
  }}
}})();
'''
        try:
            r = _sp.run(
                [EGO_BROWSER, "nodejs", "-e", js],
                capture_output=True, text=True, timeout=75,
            )
            out = r.stdout + r.stderr
            if "===EGO_DIRECT===" in out:
                text = out.split("===EGO_DIRECT===")[1].strip()[:2000]
                results.append({
                    "title": f"direct-browser: {url}",
                    "url": url,
                    "snippet": text,
                })
                print(f"  [EGO-DIRECT] {qid}: browser ok {url} ({len(text)} chars)", flush=True)
            else:
                print(f"  [EGO-DIRECT] {qid}: browser no-data {url}", flush=True)
        except Exception as e:
            print(f"  [EGO-DIRECT] {qid}: browser failed {url}: {str(e)[:80]}", flush=True)
    return results


def sources_block(srcs):
    if not srcs:
        return "(本轮检索无可用来源 — 全部通道失败)"
    lines = []
    for i, s in enumerate(srcs, 1):
        lines.append(f"[{i}] {s.get('title','?')}\n    URL: {s.get('url','?')}\n    摘要: {s.get('snippet','')[:800]}")
    return "\n".join(lines)


def verify_node(node, srcs):
    """P3: 单节点逻辑+外部核验。返回 (status, evidence, corrected_claim)。

    D-质询（2026-11-16）：prompt 第一步改为反方质询，模型必须先把最强攻击点
    写进 challenge 字段再判定——攻击点成立且无法排除时降档。challenge 随
    evidence 落盘（前缀 [质询]），verify 记录可审计。"""
    prompt = P3_VERIFY.format(
        node_id=node["id"], claim=node["claim"],
        source=node.get("source", "search"),
        sources_block=sources_block(srcs)) + _perturb()
    # verify 是短结构化任务（JSON 输出），不需要内部推理——thinking 会把
    # budget 烧在 reasoning_content 上导致 content 为空。关掉后单请求 ~3s vs 20s+。
    out, _ = call_llm(prompt, max_tokens=1200, temperature=0, top_p=1.0, enable_thinking=False)
    d = _extract_json(out or "") or {}
    status = d.get("status")
    if status not in ("verified", "degraded", "failed"):
        status = "degraded"  # 解析失败按保守档处理
    ev = d.get("evidence", "")
    ch = d.get("challenge", "")
    if ch and ch != "无可信攻击点":
        ev = f"[质询]{ch} | {ev}"
    return status, ev, d.get("corrected_claim", ""), out


_LABELS = ("[已核验]", "[推导]", "[凭记忆]")


def _label_stats(ans):
    """正文溯源标注统计：标签数 / 关键数字数 / 覆盖率。"""
    n_labels = sum(ans.count(p) for p in _LABELS)
    import re as _re
    n_nums = len(_re.findall(r'\d+\.?\d*\s*(%|个百分点|百分点|倍|ms|MB|GB|TB)', ans))
    return {"n_labels": n_labels, "n_numeric_claims": n_nums,
            "label_coverage": round(n_labels / max(n_nums, 1), 2)}





# #31 消融臂 B（文字版目标函数）：与 P1_L1_SKELETON 唯一差异是第一步的表述形式——
# 公式版要求"可测要素 + 组合方式（乘积/加权和/比值）"，文字版只要求"用一段话说明
# 好答案的标准"。两臂其余约束（维度正交性、三边分类、禁下钻、JSON 格式）完全一致，
# 保证单变量对照。指标 = verified 率 + quotient 率 + gain 序列（n≥3 同题）。
P1_L1_TEXT = (
    "你是严谨的研究员。下面是一道待解问题。你的任务分两步，按顺序完成：\n\n"
    "【第一步：描述终点标准】先不要拆维度。用一段话（不超过 80 字）说明：什么样的最终答案才算"
    "『完整、详尽、准确』地回答了这道题？把判断标准的各个侧面都写进这段话里（覆盖哪些方面、"
    "数值要准到什么程度、口径是否齐全、代价怎么权衡），但不要写成公式或符号表达式。\n\n"
    "【第二步：从这段标准导出顶层正交维度】把你刚才描述的每个侧面展开成回答所需的顶层目录维度。"
    "维度数量 3-7 个封顶。判断标准：两个维度是否正交？如果维度 A 的取值不影响维度 B 需要查什么 → 正交，可并列；"
    "如果 A 是 B 的父级或子集关系 → 不得并列，只保留更上层的那个。\n"
    "2b. 结构性分类（正交性的深层判据）：每个候选顶层维度先归入三类之一——"
    "(a) 可行性约束：不满足则方案直接不可行，起过滤作用（如容量/资源下限）；"
    "(b) 优劣度量：满足约束后用来比较方案好坏，起排序作用（如速度/质量/效率）；"
    "(c) 横切因子：同时作用于其他所有维度的量（如不确定性、总成本、时间尺度）。"
    "约束与度量不得混入同一维度（过滤门 ≠ 排序键）；横切因子必须独立成兄弟节点，"
    "不得散落在各主维度内部。此判据对所有题目类型成立。\n"
    "3. 禁止下钻：不要输出具体硬件参数、具体公式推导、具体数值——那些是 L2/L3 的内容。"
    "顶层维度应该是『性能约束』『成本结构』『精度-质量权衡』这类抽象目录名级别的粒度。\n"
    "4. 每个维度用一句话说明它覆盖什么范围（不写具体数字）。\n"
    "5. 题目显式列出的每个子问必须被某个顶层维度覆盖。\n\n"
    "【格式】只输出 JSON：{{\"dimensions\": [{{\"id\": \"D1\", \"name\": \"...\", \"scope\": \"一句话说明覆盖范围\"}}, ...]}}\n\n"
    "【问题】\n{question}\n"
)


# #31 消融臂 C（M 臂 · minimal，2026-11-13）：与 P1_L1_TEXT 唯一差异是第一步——
# M 臂不给任何要素提示（不要求写 80 字标准段），只给"完整、详尽、准确"三个字，
# 直接让模型导出顶层正交维度。其余约束（2b 三边分类、禁下钻、JSON 格式）与 F/T 完全一致。
# 意义：F→T 只测公式化程度；M 把信息量也降下来，才能分离形式效应 vs 信息量效应
# （见 tasks/B-pipeline-ablation/TASK-B08-t53-objective-form-ablation.md §3）。
P1_L1_MINIMAL = (
    "你是严谨的研究员。下面是一道待解问题。你的任务是把它拆成回答所需的顶层正交维度，"
    "使最终答案能够『完整、详尽、准确』地回答这道题。不要先写任何标准描述或目标函数，直接拆维度。\n\n"
    "维度数量 3-7 个封顶。判断标准：两个维度是否正交？如果维度 A 的取值不影响维度 B 需要查什么 → 正交，可并列；"
    "如果 A 是 B 的父级或子集关系 → 不得并列，只保留更上层的那个。\n"
    "2b. 结构性分类（正交性的深层判据）：每个候选顶层维度先归入三类之一——"
    "(a) 可行性约束：不满足则方案直接不可行，起过滤作用（如容量/资源下限）；"
    "(b) 优劣度量：满足约束后用来比较方案好坏，起排序作用（如速度/质量/效率）；"
    "(c) 横切因子：同时作用于其他所有维度的量（如不确定性、总成本、时间尺度）。"
    "约束与度量不得混入同一维度（过滤门 ≠ 排序键）；横切因子必须独立成兄弟节点，"
    "不得散落在各主维度内部。此判据对所有题目类型成立。\n"
    "3. 禁止下钻：不要输出具体硬件参数、具体公式推导、具体数值——那些是 L2/L3 的内容。"
    "顶层维度应该是『性能约束』『成本结构』『精度-质量权衡』这类抽象目录名级别的粒度。\n"
    "4. 每个维度用一句话说明它覆盖什么范围（不写具体数字）。\n"
    "5. 题目显式列出的每个子问必须被某个顶层维度覆盖。\n\n"
    "【格式】只输出 JSON：{{\"dimensions\": [{{\"id\": \"D1\", \"name\": \"...\", \"scope\": \"一句话说明覆盖范围\"}}, ...]}}\n\n"
    "【问题】\n{question}\n"
)


# #31 消融臂 D（M1 · method persona，2026-11-15）：在 P1_L1_MINIMAL 基础上加一句
# 元规则——"遇到任何论断都会质疑"。不展开成 7 条，保持核心信号不被稀释。
# 来源：成璐原话"其实我的习惯是遇到任何论断都会质疑"。
P1_L1_METHOD = (
    "你是严谨的研究员。下面是一道待解问题。你的任务是把它拆成回答所需的顶层正交维度，"
    "使最终答案能够『完整、详尽、准确』地回答这道题。不要先写任何标准描述或目标函数，直接拆维度。\n\n"
    "【你的习惯】遇到任何论断——包括你自己刚写的——先质疑再接受。"
    "一个维度如果只靠'看起来合理'支撑，它还没被质疑过，不算完成。\n\n"
    "维度数量 3-7 个封顶。判断标准：两个维度是否正交？如果维度 A 的取值不影响维度 B 需要查什么 → 正交，可并列；"
    "如果 A 是 B 的父级或子集关系 → 不得并列，只保留更上层的那个。\n"
    "2b. 结构性分类（正交性的深层判据）：每个候选顶层维度先归入三类之一——"
    "(a) 可行性约束：不满足则方案直接不可行，起过滤作用（如容量/资源下限）；"
    "(b) 优劣度量：满足约束后用来比较方案好坏，起排序作用（如速度/质量/效率）；"
    "(c) 横切因子：同时作用于其他所有维度的量（如不确定性、总成本、时间尺度）。"
    "约束与度量不得混入同一维度（过滤门 ≠ 排序键）；横切因子必须独立成兄弟节点，"
    "不得散落在各主维度内部。此判据对所有题目类型成立。\n"
    "3. 禁止下钻：不要输出具体硬件参数、具体公式推导、具体数值——那些是 L2/L3 的内容。"
    "顶层维度应该是『性能约束』『成本结构』『精度-质量权衡』这类抽象目录名级别的粒度。\n"
    "4. 每个维度用一句话说明它覆盖什么范围（不写具体数字）。\n"
    "5. 题目显式列出的每个子问必须被某个顶层维度覆盖。\n\n"
    "【格式】只输出 JSON：{{\"dimensions\": [{{\"id\": \"D1\", \"name\": \"...\", \"scope\": \"一句话说明覆盖范围\"}}, ...]}}\n\n"
    "【问题】\n{question}\n"
)

# #31 消融臂 E（M2 · method + 反方质询，2026-11-15）：M1 的一句元规则 + 一个结构步骤——
# 拆完维度后先列出"这个分解可能错在哪"（反方质询），再输出最终 JSON。
P1_L1_METHOD_CHALLENGE = (
    "你是严谨的研究员。下面是一道待解问题。你的任务是把它拆成回答所需的顶层正交维度，"
    "使最终答案能够『完整、详尽、准确』地回答这道题。不要先写任何标准描述或目标函数，直接拆维度。\n\n"
    "【你的习惯】遇到任何论断——包括你自己刚写的——先质疑再接受。"
    "一个维度如果只靠'看起来合理'支撑，它还没被质疑过，不算完成。\n\n"
    "【反方质询】拆完维度后，先回答以下三个问题（写在 JSON 的 challenge 字段里，不输出到 dimensions）：\n"
    "Q1: 这个分解最可能错在哪？（维度不够正交？遗漏了约束？目标函数选错了？）\n"
    "Q2: 如果我是反方，我会攻击哪个维度的存在必要性？\n"
    "Q3: 有没有一个更短的分解能覆盖同样的范围？\n"
    "回答完这三个问题后，根据答案修正你的维度列表，再输出最终 JSON。\n\n"
    "维度数量 3-7 个封顶。判断标准：两个维度是否正交？如果维度 A 的取值不影响维度 B 需要查什么 → 正交，可并列；"
    "如果 A 是 B 的父级或子集关系 → 不得并列，只保留更上层的那个。\n"
    "2b. 结构性分类（正交性的深层判据）：每个候选顶层维度先归入三类之一——"
    "(a) 可行性约束：不满足则方案直接不可行，起过滤作用（如容量/资源下限）；"
    "(b) 优劣度量：满足约束后用来比较方案好坏，起排序作用（如速度/质量/效率）；"
    "(c) 横切因子：同时作用于其他所有维度的量（如不确定性、总成本、时间尺度）。"
    "约束与度量不得混入同一维度（过滤门 ≠ 排序键）；横切因子必须独立成兄弟节点，"
    "不得散落在各主维度内部。此判据对所有题目类型成立。\n"
    "3. 禁止下钻：不要输出具体硬件参数、具体公式推导、具体数值——那些是 L2/L3 的内容。"
    "顶层维度应该是『性能约束』『成本结构』『精度-质量权衡』这类抽象目录名级别的粒度。\n"
    "4. 每个维度用一句话说明它覆盖什么范围（不写具体数字）。\n"
    "5. 题目显式列出的每个子问必须被某个顶层维度覆盖。\n\n"
    "【格式】只输出 JSON：{{\"challenge\": {{\"q1\": \"...\", \"q2\": \"...\", \"q3\": \"...\"}}, \"dimensions\": [{{\"id\": \"D1\", \"name\": \"...\", \"scope\": \"一句话说明覆盖范围\"}}, ...]}}\n\n"
    "【问题】\n{question}\n"
)


P1H_INDEX = (
    "你是严谨的研究员。下面是一道待解问题，正在被逐层分解成一棵目录树（结构同项目标准："
    "每个父节点是一个文件夹，它的子节点清单就是该文件夹的 INDEX.md——只列条目和一句话说明，"
    "不抄内容；每层的 INDEX 只描述下一层有哪些条目）。\n\n"
    "【最终用途锚定】这棵树不是目的，它是回答问题的原材料：树的终点必须能支撑一份『完整、详尽、准确』的最终答案——"
    "即对题目所问的决策/结论，给出在不同时间尺度（即时 / 短期运营 / 长期持有）下的最优选择及其量化依据。"
    "因此分解时始终朝这个终点服务：一个子维度如果最终答案里用不到它的具体数值或判断，它就不值得存在；"
    "反之，答案要覆盖的时间尺度和对比口径，树上必须有对应节点承载。这是通用判据，适用于任何题目类型。\n\n"
    "【本轮任务】只对给定的这些父节点做分解：对每个父节点，列出它的全部正交子维度作为子节点"
    "（即写出这个父节点文件夹的 INDEX）。不要碰其他分支，不要重复已确认事实里的内容。\n\n"
    "【子节点规则】\n"
    "1. 每个子节点必须携带具体数值、公式或可计算表达式——不允许纯定性表述；确实只有定性结论的标 [待核验] 并给出最接近的量化形式。\n"
    "2. 复合概念展开：若某子维度能写成 X = f(A, B)，则 A、B 必须是独立兄弟节点，不得合并。\n"
    "3. 定义式必须展开到可计算项：父节点是 X = A + B + C 时，A/B/C 各自必须有子节点给出计算方式。\n"
    "4. 子问全覆盖：问题文本显式列出的每个子问必须在 L1 有节点支撑；要求区分口径时为每种口径各建一个节点。\n"
    "5. 排除/筛选类结论不能当终点：「X 不可行」之后必须继续展开（放宽哪个前提/代价多少/重新排序），三问各至少一个节点。\n"
    "6. 正交性：同一父节点下的兄弟节点之间不得互相包含或同义复述；宁缺毋滥，但真正正交的维度不得漏。\n"
    "7. 深度判据（通用）：对每个叶子节点问——『一个该领域的专家看到这条 claim，会不会说'这还不够具体，还差一层'？』会 → 继续拆；"
    "不会（已是可直接检索/计算的最小事实单元）→ 停。判断标准是信息粒度而非主题：任何领域都有'表面描述 vs 一手机制参数'的层次差，"
    "停在表面描述层 = 分解未完成。此判据对所有题目类型成立，不依赖具体领域知识。\n"
    "8. 反参数展开（防 Goodhart）：把同一公式/同一信息维度套到 N 个不同实例上（如'实例A的X''实例B的X''实例C的X'各一个节点）"
    "不算深度——这是宽度伪装成深度，信息量只有一行参数表。"
    "合法的下层展开必须引入父节点没有的新信息维度：机制解释（为什么是这个值/什么约束导致）、"
    "交互效应（两个参数怎么耦合影响结果）、边界条件（什么情况下公式失效/需要修正项）。"
    "对比类题目：每个实例独立用同一套估计框架，"
    "修正项/约束项才是深度，不是把每个实例的参数各列一行。\n\n"
    "【何时停】逐条判，不是整批判：对本轮要分解的每个父节点单独问——再往下拆一层还能产生新的具体数值/公式/可检索事实吗？"
    "能 → 必须拆；不能（只剩同义复述或定性描述）→ 仅该父节点本轮不产生子节点，其他父节点照常输出。"
    "全部父节点都停 → 才允许输出空 nodes。禁止因为多数父节点已饱和就跳过仍有展开空间的少数父节点。\n\n"
    "【硬停门禁（违反即整轮作废）】满足以下任一条的父节点，本轮必须产出至少 1 个子节点，不得以'已足够具体'为由停止：\n"
    "(a) 其 claim 含定义式 X = f(A, B) 或 X = A + B + C，但 A/B/C 尚无对应子节点；\n"
    "(b) 其 claim 含待填参数（[待核验]、[时效待核]、符号变量未实例化），且该参数存在可检索的一手来源；\n"
    "(c) 其层级 ≤ L2 且 claim 仍是类别级描述（如'对比 X 与 Y''分析 Z 的影响'），未落到具体数值/公式/阈值；\n"
    "(d) 【标称→有效机制链（总门禁）】其 claim 给出速率/带宽/吞吐/效率/利用率/命中率/占空比/寿命/良率类量，或给出利用率/算力达成率类结论，且数值取自规格表/理论上限/标称值（峰值/理论/额定/rated/peak/theoretical）——标称值不等于有效值。\n"
    "必须沿该场景适用的物理退化轴分解，每条适用轴各产 1 个子节点，claim 显式写明量化系数（实际/标称）或可辩护的无退化论证；\n"
    "不适用的轴须在 claim 里显式声明不适用并给一句理由，不得默默跳过：\n"
    "轴1 访问模式：数据的实际读写形态（连续大块读/随机 gather/写后读/混合）与峰值假设的偏差、谁决定该形态；\n"
    "任何计算阶段都必须按算子类别分段（如矩阵乘类/逐元素类/归一化-softmax 类，类别按该阶段实际出现的算子划分）：每类算子各 1 节点，写明其算术强度与脊点的量级关系（≫/≈/≪）、推出的瓶颈类型、主要损失来源或优化机会；某类算子在该阶段确实不出现时，须在 claim 里显式声明缺席并给一句理由，不得默默省略；\n"
    "轴2 执行路径 dispatch：必须显式写出当前工作负载维度下硬件/库实际走的执行路径（如矩阵乘某维度为 1 或很小时，库实际路由到哪类执行单元、是否走标称的高性能单元），该路径的达成率须写成显式公式（哪个计算单元、什么算术强度量级）；与实际路径相同则显式声明相同并给一句理由，不得只给定性结论或默认相同；\n"
    "轴3 缓存驻留层级：必须对该阶段数据量最大的数据流各产 1 个驻留判定节点：估计该流的工作集大小/重用距离并与各级缓存容量定量比较（≫/≈/≪），写明命中走哪级、不命中时的直通代价；\n"
    "轴4 竞争条件：并发流/多设备/混合负载造成的竞争、共享或干扰，及其对标称值的量化影响。\n"
    "(e) 其 claim 涉及一次计算/一次推理/一个 step 的总开销或总流量，但其中流经同一硬件的不同数据流尚未各自独立成节点——不同数据流的访问模式、粒度与缓存行为通常不同，合并估算会掩盖各自的利用率差异：\n"
    "必须为每种数据流各产 1 个子节点；该子节点 claim 必须显式写明①该流的访问模式类别（顺序大块读/随机 gather/写后读/混合）及其成因（谁决定该模式），②该模式对有效带宽/利用率的方向性影响；\n"
    "只写流量公式或总带宽数字、不指明访问模式类别的节点不算满足本条。\n"
    "若主张某流可忽略，必须给出可辩护的量化忽略判据（估计该流字节量或能耗占总流量/总开销的比例，并说明该量级为何可忽略），定性一句话不算论证。\n"
    "(f) 其 claim 涉及资产/硬件/设备的持有成本或寿命，但只覆盖了单一价值路径——必须区分：连续路径（残值随时间的衰减/漂移，期末回收）与离散路径（故障/损坏/提前报废的概率与代价），两条路径各自成节点；\n"
    "连续路径节点给出残值率取值依据与期末回收方向，离散路径节点给出故障率区间与单次事件代价公式；只写折旧总额、不区分两条路径的节点不算满足本条。\n"
    "若 claim 还涉及购入价格的不确定性，须给出价格波动的统计刻画（区间宽度、影响方向、是否入确定性项）而非单点值。\n"
    "(g) 其 claim 给出利用率/吞吐/成本类结论，但结论的上游存在尚未量化的业务侧输入（请求到达节奏/忙闲占比/并发规模/负载分布）——必须为该业务输入产 1 个测量口径节点：\n"
    "该节点 claim 必须显式写明该业务量的名称、取值区间、导出方式（从哪类日志/计数器）、以及对最终结论的作用方向（是瓶颈因子还是次要修正）；把该量隐式吸收进吞吐/成本公式而不单独成节点的写法不算满足本条。\n"
    "只有七条都不满足的父节点才允许停。宁可多产 1-2 个窄子节点，也不要在门禁命中时收树。\n"    "【节点来源标记 source（必填）】given=题面直接给出 / knowledge=常识级稳定事实（claim 里写具体数值或公式，evidence 注明「模型先验知识」，有时效风险加 [时效待核]）/ search=必须联网查证的事实。能用 given/knowledge 覆盖的不要标 search。\n\n"
    "【格式】每个节点：编号 N{start} 起连续、claim（一句话，具体到可检索）、level（比父节点深 1 层）、"
    "source、supports（支撑哪个子问）、search_query（英文检索词；given/knowledge 可为空）、"
    "formula（定量结论的公式形式 `量 = 表达式` 或 `量 ∈ 区间`，与 T26 一致；纯定性节点留空字符串）、"
    "description（该节点的一句话文字描述，不含公式，供语义核验）、"
    "reasoning（得出该结论的推理链：依据什么、怎么算的，一句话，供语义核验）。"
    "只输出 JSON：{{\"nodes\": [{{\"id\": \"N{start}\", \"claim\": \"...\", \"level\": \"L2\", \"source\": \"knowledge\", \"supports\": \"b\", \"search_query\": \"\", \"formula\": \"\", \"description\": \"...\", \"reasoning\": \"...\"}}, ...]}}\n\n"
    "【问题】\n{question}\n\n"
    "【已确认事实（前几轮的结果，作为给定条件使用，不要重复拆解）】\n{confirmed_block}\n\n"
    "【本轮要分解的父节点】\n{parents_block}"
)


def _sa_tree(nodes):
    """S_α 树形得分（与 P1 prompt 中同一公式，harness 侧实现）：
    S = Σₙ [ n·ln(kₙ) + α·kₙ·ln(n) ]，kₙ = 第 n 层节点数。
    同时返回每层 kₙ 供状态机日志用。"""
    from collections import Counter as _C
    lv = _C(int((n.get("level") or "L?").lstrip("L")) for n in nodes
            if str(n.get("level") or "").startswith("L") and str(n.get("level")).lstrip("L").isdigit())
    s = 0.0
    per_layer = {}
    for n, k in sorted(lv.items()):
        contrib = n * math.log(k) + ALPHA_BREADTH * k * math.log(n)
        s += contrib
        per_layer[n] = {"k": k, "contrib": round(contrib, 3)}
    return round(s, 4), per_layer


def decompose_explore(question, max_rounds=8, budget_nodes=40, per_layer_cap=6, qid="gpu"):
    """P1e: 探索式分解 — 状态机主循环（无限回退，目标函数驱动停止）。

    每轮：decompose(整题 + 已确认事实) → gap_check(补广度) → 对未核验的 search
    节点做一轮 P2/P3 核验 → verified/degraded 节点作为【已确认事实】注入下一轮。
    回退是无限的——没有固定轮数上限；停止判据全部来自边际收益/行为证据：
      R1 饱和：本轮新增节点 = 0（模型找不到新东西可拆 = 定义级粒度自然停）
      R2 预算：累计节点 ≥ budget_nodes —— **软约束，不停止**。
         触发"该做层级压缩"信号（把深层叶子折叠成中间层摘要），树继续长。
         general 超级工程拆到定义级粒度节点数可达千级，硬上限会砍掉合法深度。
      R3 停滞：连续 2 轮 S_α 无增长（拆出来的都是同义复述）
    **层内限流（per-layer cap）**：每层每轮最多吸收 per_layer_cap 个新节点，
    超出的留到下一轮——防止深层同层数量爆炸导致单轮 token 溢出 / 注意力稀释。
    被截断的层会在日志里标记 capped=True，下一轮继续消化。
    返回 (nodes_all, rounds_log)，rounds_log 含每轮的 S_α、新增节点、停止原因。
    """
    confirmed = []          # [(id, claim, status)] 注入下一轮的已确认事实
    nodes_all = []
    seen_ids = set()
    rounds_log = []
    prev_sa = None
    stagnant = 0            # 连续无增长计数
    stop = None             # 停止原因（R1/R3/R4），循环内设置
    rnd = 0
    while True:
        rnd += 1
        # 防御性硬上限（v16.3 bug #5 修复）：R2 改软约束后循环真的无限了，
        # gpu 域 R1 迟迟不触发导致单 rep 失控。max_rounds 管"别失控"，
        # budget_nodes/compress_flag 管"该压缩了"，两者语义正交。
        if max_rounds and rnd > max_rounds:
            stop = "R4-max-rounds"
            break
        q_ext = question
        if confirmed:
            block = "\n".join(f"- {i}: {c} [{s}]" for i, c, s in confirmed[-budget_nodes:])
            q_ext += ("\n\n【已确认事实（前几轮分解+核验的结果，直接作为 given/knowledge 使用，"
                      "不要重复拆解它们；你的任务是找出尚未覆盖的维度并继续向深层展开）】\n" + block)
        nodes, raw = decompose(q_ext)
        new_nodes = [n for n in nodes if n["id"] not in seen_ids]
        seen_ids.update(n["id"] for n in nodes)
        # 广度审查只对新增部分跑（已有节点在上一轮已被审过）；无新增则跳过，省两次调用
        if new_nodes:
            new_nodes2, missing, _ = gap_check(question, new_nodes)
            candidates = new_nodes + new_nodes2[:max(0, MAX_NODES - len(nodes_all))]
        else:
            candidates, missing = [], []
        # 层内限流：每层每轮最多吸收 per_layer_cap 个新节点，超出的留到下一轮。
        # 深层同层数量大时（如 L3 一次出 15 个），单轮全吃下会导致 token 溢出
        # 和注意力稀释；截断后下一轮模型看到已确认事实块会继续消化剩余维度。
        from collections import Counter as _C2
        layer_counts = _C2(int(str(n.get("level") or "L?").lstrip("L")) for n in nodes_all
                           if str(n.get("level") or "").startswith("L") and str(n.get("level")).lstrip("L").isdigit())
        added, capped_layers = [], set()
        for n in candidates:
            lv = int(str(n.get("level") or "L?").lstrip("L")) if str(n.get("level") or "").startswith("L") and str(n.get("level")).lstrip("L").isdigit() else 0
            if lv > 0 and layer_counts[lv] >= per_layer_cap:
                capped_layers.add(lv)
                continue
            added.append(n)
            layer_counts[lv] += 1
        nodes_all.extend(added)
        sa, per_layer = _sa_tree(nodes_all)
        # 一轮 P2/P3 核验：只查 source=search 且未核验过的节点
        to_verify = [n for n in nodes_all if n.get("source", "search") == "search"
                     and n["id"] not in {c[0] for c in confirmed}]
        verified_now = []
        for node in to_verify[:12]:   # 每轮最多核验 12 个，控制 wall time
            srcs, err = search_node(node, qid=qid)
            if err:
                status, evidence, corrected, _raw = ("degraded", f"检索失败: {err}", node["claim"], "")
            else:
                status, evidence, corrected, _raw = verify_node(node, srcs)
            verified_now.append((node["id"], corrected or node["claim"], status))
        confirmed.extend(verified_now)
        stop = None
        # R1 饱和：本轮无任何新增节点（模型找不到新东西可拆 = 定义级粒度自然停）。
        # 注意口径是"所有层合计"——某一层被限流截断不算饱和，剩余维度下一轮继续消化；
        # 只有整棵树都长不出新节点才是真饱和。
        if len(added) == 0:
            stop = "R1-saturation"
        else:
            # R3 停滞：连续 2 轮 S_α 无增长（新增节点都是同义复述）
            if prev_sa is not None and sa <= prev_sa + 1e-6:
                stagnant += 1
            else:
                stagnant = 0
            if stagnant >= 2:
                stop = "R3-stagnant"
        # R2 预算阀：软约束，不停止循环。超过 budget_nodes 后在日志里标记
        # compress_triggered=True（提示该做层级压缩：把深层叶子折叠成中间层摘要），
        # 树继续长——general 超级工程拆到定义级粒度节点数可达千级，硬上限会砍掉合法深度。
        compress_flag = len(nodes_all) >= budget_nodes
        prev_sa = sa
        rounds_log.append({"round": rnd, "n_new": len(added), "n_total": len(nodes_all),
                           "S_alpha": sa, "per_layer": per_layer,
                           "capped_layers": sorted(capped_layers),
                           "compress_triggered": compress_flag,
                           "n_verified_this_round": len(verified_now), "stop": stop})
        print(f"  [state-machine] r{rnd}: +{len(added)} nodes (total {len(nodes_all)}), "
              f"S_α={sa}, verified +{len(verified_now)}, stop={stop}", flush=True)
        if stop:
            break
    return nodes_all, rounds_log


def _run_p1p2p3(rec, tag, question, qid="gpu"):
    """P1 decompose + P2 search + P3 verify. Sets stages.p2p3_nodes, n_verified, n_nodes."""
    t0 = time.time()
    # P1
    nodes, p1_raw = decompose(question)
    rec["stages"]["p1_decompose"] = {"nodes": len(nodes), "levels": {str(k): int(v) for k, v in Counter(n.get("level") or "?" for n in nodes).items()}, "raw": p1_raw}
    print(f"  [{tag}] P1: {len(nodes)} nodes", flush=True)
    if not nodes:
        rec["error"] = "decompose returned no nodes"
        rec["n_nodes"], rec["n_verified"] = 0, 0
        rec["stages"]["p2p3_nodes"] = []
        return rec
    # P1.5: gap check — 覆盖度审查，补缺失维度
    new_nodes, missing_dims, p15_raw = gap_check(question, nodes)
    if new_nodes:
        start_id = len(nodes) + 1
        for i, n in enumerate(new_nodes):
            n.setdefault("id", f"N{start_id + i}")
        nodes.extend(new_nodes[:MAX_NODES - len(nodes)])
        print(f"  [{tag}] P1.5: +{len(new_nodes)} nodes (missing: {', '.join(missing_dims[:4])}) → total {len(nodes)}", flush=True)
    else:
        print(f"  [{tag}] P1.5: no gaps found", flush=True)
    rec["stages"]["p15_gap_check"] = {"added": len(new_nodes), "missing": missing_dims, "raw": p15_raw[:2000]}
    # P2+P3 per node (with re-search loop)
    facts = []
    for node in nodes:
        node_rec = {"id": node["id"], "claim": node["claim"],
                    "level": node.get("level", "?"),
                    "source": node.get("source", "search"),
                    "search_query": node.get("search_query", "")}
        rounds = []
        for rnd in range(1, MAX_ROUNDS + 1):
            srcs, err = search_node(node, qid=qid)
            if err:
                status, evidence, corrected, raw = ("degraded", f"检索失败: {err}；claim 保留待后续补查", node["claim"], "")
            else:
                status, evidence, corrected, raw = verify_node(node, srcs)
            rounds.append({"round": rnd, "n_sources": len(srcs), "search_err": err,
                           "status": status, "evidence": evidence})
            node_rec.update(status=status, evidence=evidence,
                            corrected_claim=corrected or node["claim"])
            if status != "failed":
                break
            # failed → 用核验员给出的修正表述重查 (corrected_claim 是核验员对错误的具体定位,
            # 比拼接关键词更接近事实本身; 空则退回原 claim)
            new_q = corrected.strip() or node["claim"]
            node["search_query"] = new_q[:150]
            print(f"  [{tag}] {node['id']} round {rnd} FAILED → re-search with corrected claim", flush=True)
        node_rec["rounds"] = rounds
        if node_rec["status"] == "failed":
            node_rec["status"] = "unverified"  # 重查耗尽 → 降级 [待核验]
        facts.append(node_rec)
    rec["stages"]["p2p3_nodes"] = facts
    n_v = sum(1 for f in facts if f["status"] == "verified")
    rec["n_nodes"], rec["n_verified"] = len(facts), n_v
    rec["budget_used"] = _budget_used["n"]
    print(f"  [{tag}] P2/P3 done: {n_v}/{len(facts)} verified", flush=True)


def run_one(qid, rep, dry_run=False, rec_override=None):
    tag = f"S5-{qid}-r{rep}"
    question = QUESTIONS[qid]
    rec = rec_override or {"tag": tag, "arm": "S5", "qid": qid, "rep": rep,
           "model": LLM_MODEL, "ts": datetime.now(timezone.utc).isoformat(),
           "stages": {}}
    if dry_run:
        print(f"[dry] {tag}: pipeline ready (P1 decompose → P2 search×N → P3 verify×N → P4 synthesize)")
        return rec
    t0 = time.time()
    if rec.get("_fact_table_override") is not None:
        facts = rec["_fact_table_override"]
        n_v = sum(1 for f in facts if f["status"] == "verified")
        rec["stages"]["p2p3_nodes"] = facts
        rec["n_nodes"], rec["n_verified"] = len(facts), n_v
        rec["budget_used"] = 0
        print(f"  [{tag}] using pre-built fact table ({len(facts)} nodes, {n_v} verified)", flush=True)
    else:
        _budget_reset()
        if rec.get("_use_hierarchy"):
            # v17: 层级目录臂 — 逐层 INDEX 分解（成璐 2026-11-09 设计），无限预算。
            # decompose_hierarchy 内部已边拆边核验，直接返回 fact table。
            from s5_hierarchy import decompose_hierarchy
            nodes_all, rounds_log, facts = decompose_hierarchy(question, qid=qid)
            rec["stages"]["p1h_hierarchy"] = rounds_log
            n_v = sum(1 for f in facts if f["status"] == "verified")
            rec["n_nodes"], rec["n_verified"] = len(facts), n_v
            rec["stages"]["p2p3_nodes"] = facts
            rec["budget_used"] = 0
            print(f"  [{tag}] hierarchy P1H+P2/P3 done: {n_v}/{len(facts)} verified", flush=True)
        elif rec.get("_use_state_machine"):
            # v16: 状态机臂 — P1e 探索式分解（多轮回退 + 已确认事实注入）
            nodes_all, rounds_log = decompose_explore(question, qid=qid)
            rec["stages"]["p1e_state_machine"] = rounds_log
            facts = []
            for node in nodes_all:
                node_rec = {"id": node["id"], "claim": node["claim"],
                            "level": node.get("level", "?"),
                            "source": node.get("source", "search"),
                            "search_query": node.get("search_query", "")}
                if node.get("source") in ("given", "knowledge"):
                    node_rec.update(status="verified", evidence="模型先验/题面给定，未触发检索",
                                    corrected_claim=node["claim"])
                    facts.append(node_rec)
                    continue
                srcs, err = search_node(node, qid=qid)
                if err:
                    status, evidence, corrected, raw = ("degraded", f"检索失败: {err}", node["claim"], "")
                else:
                    status, evidence, corrected, raw = verify_node(node, srcs)
                node_rec.update(status=status, evidence=evidence,
                                corrected_claim=corrected or node["claim"])
                facts.append(node_rec)
            n_v = sum(1 for f in facts if f["status"] == "verified")
            rec["n_nodes"], rec["n_verified"] = len(facts), n_v
            rec["stages"]["p2p3_nodes"] = facts
            rec["budget_used"] = _budget_used["n"]
            print(f"  [{tag}] state-machine P2/P3 done: {n_v}/{len(facts)} verified", flush=True)
        else:
            _run_p1p2p3(rec, tag, question, qid=qid)
            facts = rec["stages"]["p2p3_nodes"]
            n_v = rec["n_verified"]
    # P0: 目录树落盘 — 成璐的项目标准：每个父节点一个文件夹，其子节点清单就是该文件夹的 INDEX.md
    if rec.get("_use_hierarchy"):
        try:
            import os as _os, json as _js
            base = _os.path.join(rec.get("out_path", ".") or ".", "tree", rec.get("tag", "?"))
            # id -> node; parent 关系靠 level 前缀无法恢复，这里用 supports/顺序近似：按 level 分层写
            from collections import defaultdict as _dd
            by_lv = _dd(list)
            for f in facts:
                by_lv[f.get("level", "?")].append(f)
            _os.makedirs(base, exist_ok=True)
            with open(_os.path.join(base, "INDEX.md"), "w") as fi:
                fi.write(f"# {rec.get('tag','?')} 目录树\n\n")
                for lv in sorted(by_lv, key=lambda x: str(x).lstrip("L")):
                    seg = by_lv[lv]
                    fi.write(f"## {lv}（{len(seg)} 条）\n")
                    for f in seg:
                        st = {"verified": "✅", "degraded": "⚠️", "failed": "❌"}.get(f["status"], "?")
                        fi.write(f"- [{f['id']}]{st} {f['corrected_claim']}\n")
            print(f"  [{rec.get('tag')}] tree written to {base}/INDEX.md ({len(facts)} entries)", flush=True)
        except Exception as e:
            print(f"  [{rec.get('tag')}] tree write failed: {e}", flush=True)
    # P4
    table = "\n".join(
        f"{f['id']}: {f['corrected_claim']}  [status={f['status']}; evidence: {f['evidence'][:120]}]"
        for f in facts)
    prompt = P4_SYNTHESIZE.format(question=question, fact_table=table) + _perturb()
    # v17 无限预算：fact table 巨大时单次 8000 token 输出不够，按层分段合成再合并
    if rec.get("_use_hierarchy") and len(facts) > 200:
        from collections import defaultdict as _dd
        by_lv = _dd(list)
        for f in facts:
            by_lv[f.get("level", "?")].append(f)
        parts = []
        for lv in sorted(by_lv, key=lambda x: str(x).lstrip("L")):
            seg = "\n".join(
                f"{f['id']} ({lv}): {f['corrected_claim']}  [status={f['status']}; evidence: {f['evidence'][:80]}]"
                for f in by_lv[lv])
            p = (f"你是研究员。基于下面第 {lv} 层的已核验事实，回答原问题中该层涉及的部分。"
                 f"只写结论+数值/公式，每条标来源条目 id，不要重复其他层的内容。\n\n"
                 f"【问题】\n{question}\n\n【第 {lv} 层事实】\n{seg}") + _perturb()
            out_l, _ = call_llm(p, max_tokens=4000, temperature=0.7, top_p=0.95)
            parts.append(f"=== 第 {lv} 层 ===\n{out_l or '(空)'}")
        merge_p = (f"你是研究员。下面是同一道问题按目录树分层得到的各层结论摘要。"
                   f"请把它们合并成一份完整最终答案：覆盖问题全部子问，保留所有具体数值/公式/排序，"
                   f"消除层间重复，最后给一个明确的推荐结论。\n\n【问题】\n{question}\n\n"
                   + "\n\n".join(parts)) + _perturb()
        answer, usage = call_llm(merge_p, max_tokens=8000, temperature=0.7, top_p=0.95)
        print(f"  [{rec.get('tag')}] hierarchy segmented synthesis: {len(facts)} facts, {len(parts)} layers", flush=True)
    else:
        answer, usage = call_llm(prompt, max_tokens=8000, temperature=0.7, top_p=0.95)
    rec["answer"] = answer or ""
    rec["label_stats"] = _label_stats(answer or "")
    rec["usage"] = usage
    rec["wall_s"] = round(time.time() - t0, 1)
    rec["n_verified"] = n_v
    rec["n_nodes"] = len(facts)
    # Judge (binary coverage, same rubric as S0-A4 — comparable across arms)
    j = judge(qid, answer)
    rec["judge"] = j
    cov = round(j.get("coverage") or 0, 3)
    # Depth-continuous score (judge_v2_depth, k·ln(k+1) weighting) — finer resolution
    try:
        dv = score_run(qid, answer)
        rec["depth_score"] = dv.get("overall")
    except Exception as e:
        rec["depth_score"] = None
        print(f"  [{tag}] depth-score failed: {e}", flush=True)
    print(f"  [{tag}] P4+J: cov={cov} depth={rec['depth_score']} labels={rec['label_stats']['n_labels']}/{rec['label_stats']['n_numeric_claims']} nums unverified={j.get('unverified_count')} wall={rec['wall_s']}s", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--qs", default="nat,soc")
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--out", default="runs-s5")
    ap.add_argument("--start-rep", type=int, default=1)
    ap.add_argument("--workers", type=int, default=1,
                    help="concurrent workers (default 1; use 2-3 for parallel)")
    ap.add_argument("--state-machine", action="store_true",
                    help="v16: P1e exploratory decomposition loop (multi-round backtracking + confirmed-fact injection)")
    ap.add_argument("--hierarchy", action="store_true",
                    help="v17: per-layer INDEX decomposition, unlimited budget (Chenglu 2026-11-09 design)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    qs = args.qs.split(",")
    os.makedirs(args.out, exist_ok=True)
    out_f = open(f"{args.out}/run.log", "a")
    t0 = time.time()

    # Build work list: (qid, rep, tag, fp)
    tasks = []
    for qid in qs:
        for rep in range(args.start_rep, args.reps + 1):
            tag = f"S5-{qid}-r{rep}"
            fp = f"{args.out}/{tag}.json"
            if os.path.exists(fp):
                continue  # skip completed
            tasks.append((qid, rep, tag, fp))

    total = len(tasks)
    print(f"S5 PIPELINE: {total} tasks, {args.workers} workers, qs={qs}", flush=True)
    if total == 0:
        print("S5 PIPELINE DONE (all cached)", flush=True)
        return

    done = 0
    lock = __import__("threading").Lock()

    def _worker(qid, rep, tag, fp):
        nonlocal done
        if getattr(args, "hierarchy", False) and not args.dry_run:
            # v17 hierarchical arm: per-layer INDEX decomposition (unlimited budget)
            rec2 = {"tag": tag, "arm": "S5-hier", "qid": qid, "rep": rep,
                    "model": LLM_MODEL, "ts": datetime.now(timezone.utc).isoformat(),
                    "stages": {}, "_use_hierarchy": True, "out_path": args.out}
            r = run_one(qid, rep, dry_run=False, rec_override=rec2)
        elif getattr(args, "state_machine", False) and not args.dry_run:
            # v16 state-machine arm: P1e loop (rec carries the flag)
            rec2 = {"tag": tag, "arm": "S5-sm", "qid": qid, "rep": rep,
                    "model": LLM_MODEL, "ts": datetime.now(timezone.utc).isoformat(),
                    "stages": {}, "_use_state_machine": True}
            r = run_one(qid, rep, dry_run=False, rec_override=rec2)
        else:
            r = run_one(qid, rep, args.dry_run)
        with open(fp, "w") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        with lock:
            done += 1
            line = {"tag": tag, "ok": "error" not in r,
                    "cov": round((r.get("judge") or {}).get("coverage") or 0, 3),
                    "depth": r.get("depth_score"),
                    "n_verified": r.get("n_verified"), "wall_s": r.get("wall_s")}
            print(f"[{done}/{total}] {line} ({time.time()-t0:.0f}s)", flush=True)
            out_f.write(json.dumps(line, ensure_ascii=False) + "\n"); out_f.flush()

    if args.workers <= 1:
        # serial path (original behavior)
        for qid, rep, tag, fp in tasks:
            _worker(qid, rep, tag, fp)
    else:
        # parallel path
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(_worker, qid, rep, tag, fp): tag
                       for qid, rep, tag, fp in tasks}
            for fut in as_completed(futures):
                try:
                    fut.result()
                except Exception as e:
                    tag = futures[fut]
                    print(f"ERROR {tag}: {e}", flush=True)
                    with lock:
                        done += 1
    print("S5 PIPELINE DONE", flush=True)


if __name__ == "__main__":
    random.seed()
    main()
# 分解停止判据（原子性）文献 + 本地机制映射（2026-12-24）
# origin: ai · 触发：D 问"gate 要求的原子化也没办法吗，定义没办法拆分成其余表达式或机制模型？有完整检索论文吗"

## 核心命题

"还能不能再拆"不是定义的内在属性，是**相对于领域基（basis）**的属性——不指定什么算基本量/可测量，"原子"无定义。
因此 gate 的 missing_def 只能查弱代理（有无定义），查不了最小性。但最小性有三种可机械化的判据，分别对应三种基：

| 判据 | 基（basis） | 停止条件 | 本地对应物 | 状态 |
|---|---|---|---|---|
| 计算闭包（HTN 原语判据） | 题面参数表 | 表达式沿引用链能算到题面给定参数 | consistency-check.py（G8 验证可行动） | ✅ 已实现 |
| MDL/压缩 | 描述长度 | 再拆不降总描述长度（拆出的符号 > 省下的） | 未实现；STITCH 系有先例 | ⬜ 可做 |
| 边际增益 | 期望信息增益 vs 成本 | 分支再展开的期望增益 < 展开成本 | S5 marginal_gain（embedding 口径） | ✅ 已实现（成本轴） |

## 文献（arXiv API 实查 + 本地撞车调研，conf 0.75）

- **ChatHTN / Online Learning of HTN Methods（arXiv 2511.12901, 2025）**：LLM+HTN 集成规划器。无适用 method 时 LLM 生成"任务→原语任务"分解；系统从 LLM 的分解中**学习泛化的 method**（类 memoization 但泛化）。直接命中：①LLM 时代的"拆到原语为止"操作化 ②分解经验入库=method 库，与我们 DreamCoder/LILO 库学习映射同构。
- **经典 HTN**：原语任务（primitive task）= 有直接可执行动作的任务；method 规定何时/如何分解。停止依据=执行接口。benchmark 里执行接口=题面参数表 → 计算闭包判据即 HTN 原语判据的对应物。
- **MADIL（2025）**：MDL 框架做 ARC 程序合成——压缩当停止判据的先例。
- 本地撞车调研（同目录）：idea1-collision-20261122（瓶颈+树+信息增益三合一未撞车）/ dreamcoder-lilo-stitch-collision-20261123（LLM 搜索+符号压缩分工已撞车，库学习应用映射 A-E）。
- arXiv 6 轮查询（decomposition+stopping / HTN+primitive / when to stop / MDL+decomposition / termination / marginal gain）：除上述命中外基本空——该角度新文献少，conf 0.75（检索词覆盖有限）。

## 两轴澄清（0.4 天花板归因）

- **纵向（原子性）**：有解。闭包判据可进环当硬门禁（现在 G8 是事后查）。
- **横向（覆盖）**：无 gold 无解。0.4 天花板全在这里——"该有一棵 roofline 子树"无任何无 gold 判据可发现。
- 推论：gate 升级为闭包检查强化纵向，对 0.4 天花板零贡献。

# TASK: OR 域联网查新 — LLM 直接求解 vs LLM+机械求解器 对比轴

> goal: idea57-pivot-translation-solver · 轨B2
> 派发时间: 2026-12-09
> 前置: B1 本地穷尽检索已确认 OR 域本地零覆盖（回执 `modules/F-theory/idea53-goal/research/q3-solver-paradigm-local-20261208.md`）

## 目标

查清"LLM 把优化题翻译成目标函数再交给数值/机械求解器" vs "LLM 直接求解优化题"这条对比轴在 OR（运筹学）/ 数值优化 / LLM-as-optimizer 领域的文献覆盖情况。

## 检索要求

### 必查检索词（≥3 组）

1. `NL4OPT OR "natural language optimization" LLM solver benchmark comparison`
2. `OptiMUS OR "LLM as optimizer" vs "classical solver" cost quality`
3. `"translate to objective function" LLM numerical solver vs direct solving`
4. `LLM operations research benchmark Gurobi CPLEX comparison 2024 2025 2026`
5. `autoresearch LLM HPO hyperparameter optimization vs classical 2603.24647`

### 必查来源

- arXiv（cs.AI / cs.LG / math.OC / cs.CL）
- INFORMS / Operations Research / Management Science 期刊
- NeurIPS / ICML / ICLR / AAAI 2024-2026
- GitHub（NL4OPT / OptiMUS / LLM-OR 相关 repo）

### 验真要求

每篇命中文献必须：
- 给 arXiv ID 或 DOI
- 访问 arxiv.org/abs/<id> 确认 HTTP 200 + 标题匹配
- 记录：标题 / 作者 / 年份 / 核心对比轴 / 是否正面比较"翻译+求解 vs 直接求解"

## 交付

落盘到 `modules/F-theory/idea53-goal/research/q3-solver-paradigm-arena-20261208.md`，格式：

```markdown
# OR 域查新回执（arena）

## 检索范围
- 检索词: [列出]
- 来源: [arXiv / INFORMS / GitHub / ...]
- 检索时间: [ISO 8601]

## 命中文献验真表

| # | arXiv ID / DOI | 标题 | 年份 | 核心对比轴 | 是否正面比较 | 验真(HTTP 200?) |
|---|---------------|------|------|-----------|-------------|----------------|

## 对比轴 novelty 判定

- "翻译目标函数+机械求解 vs LLM 直接求解" 这条对比轴是否已被正面研究？
- 如有：哪篇？覆盖了哪些子轴（成本/质量/速度/泛化）？
- 如无：最接近的工作是什么？缺口在哪？
- conf: [0-1] + 依据

## 与 B1 本地回执的交叉

- B1 命中的 8 处是否被本次联网查新覆盖？
- 有无 B1 未覆盖的新文献？
```

## 失败降级

- 若 arXiv 某 ID 404 → 标 [待核验]，不删行
- 若检索词全部无命中 → 换同义词重跑 ≥1 轮
- 若网络不通 → 标 [网络受限]，用本地已有资料做最佳推断

## 验收

- [ ] 验真表 ≥5 篇（含 0 命中也要列出查了什么）
- [ ] 每篇有 arXiv ID + HTTP 200 验真
- [ ] novelty 判定带 conf + 依据
- [ ] 落盘路径正确

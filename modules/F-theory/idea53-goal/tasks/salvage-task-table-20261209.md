# idea53 salvage 任务表（2026-12-09，Gemini4 判决后重建）

## 背景
claim B（精确性阶梯）作为新概率理论死亡（Gemini 4 + Lead MC 核验，见 adversarial-close-read-20261209.md）。
salvage 方向 = Disciplined Stochastic GP 编译器 + 边界识别 benchmark。本表是收口前的最后一道核验。

## 任务表

| # | 任务 | 依赖 | 读行 | 写行 | commits | 载体 | ROI |
|---|------|------|------|------|---------|------|-----|
| SV-1 | 二阶 delta vs Schwartz-Yeh vs MC 数值对比（tier2 各量纲：E[f]/E[log f]/CDF，σ∈{0.1,0.2,0.4}） | 无 | bench/defgate/translation-probe-20261208.json（T0 公式口径） | research/sv1-tier2-methods-comparison-20261209.{py,md} | 1 | sub-27b（写码+跑+贴数） | 高：benchmark ground truth 的量纲修正依赖此表 |
| SV-2 | Stark 1977 / Ellner-Stark 1980 / Dupačová 2010 精确定理表述提取（Δ=0 闭包定理原文措辞 + 适用条件） | 无 | （ego-browser 代查，结果写文件） | research/sv2-stochastic-gp-classics-20261209.md | 1 | Lead ego-browser（Gemini 4 带搜索）+ sub 落盘 | 高：防"重新发现 1977"的最后核验，决定论文 positioning 措辞 |

## 正交性
SV-1 = 数值（我们自己的方法学），SV-2 = 文献（前作的边界）。无共享物理量，可独立变化。

## 空缺清单
- [ ] SV-1/SV-2 汇合后的 positioning 措辞定稿（Lead 判断，不派）
- [ ] benchmark 题集 ground truth 按修正量纲重写（依赖 SV-1 表格，排在后面）

# idea53 salvage 任务表（2026-12-09，Gemini4 判决后重建）

## 背景
claim B（精确性阶梯）作为新概率理论死亡（Gemini 4 + Lead MC 核验，见 adversarial-close-read-20261209.md）。
salvage 方向 = Disciplined Stochastic GP 编译器 + 边界识别 benchmark。本表是收口前的最后一道核验。

## 任务表

| # | 任务 | 依赖 | 读行 | 写行 | commits | 载体 | ROI |
|---|------|------|------|------|---------|------|-----|
| SV-1 | 二阶 delta vs Schwartz-Yeh vs MC 数值对比 | ✅ DONE (12-09, Lead 独立核验：解析值 4/4 复算吻合 + MC 列从缓存独立复算一致；sub 自行修正任务书 v 公式错误并推导 Lien 闭式) | — | research/sv1-tier2-methods-comparison-20261209.{py,md} | 1 | sub-27b | — |
| SV-2 | 经典三篇精确定理提取 | ✅ DONE (12-09, Dupačová 2010 引述 Lead 独立核 open-access 原文逐字一致；Stark/ES80 paywalled 按 abstract 保守化) | — | research/sv2-stochastic-gp-classics-20261209.md | 1 | Lead ego-browser | — |

## 正交性
SV-1 = 数值（我们自己的方法学），SV-2 = 文献（前作的边界）。无共享物理量，可独立变化。

## 空缺清单
- [x] positioning 措辞定稿（research/positioning-draft-20261209.md, commit 6bfe331）
- [ ] SGP-1: 首批 6 题 ground truth 构建（sgp-001~006，schema 见 bench/sgp/sgp-ground-truth-schema-v2-20261209.md；sgp-001/004 直接填 SV-1 数字，sgp-002/003/005/006 需新 MC 基准）——top-1，依赖 SV-1 ✅

## 新增任务行
| # | 任务 | 依赖 | 读行 | 写行 | commits | 载体 | ROI |
|---|------|------|------|------|---------|------|-----|
| SGP-1 | 6 题 MC 基准 + ground truth JSON 构建（sgp-002 乘除树/003 max/005 混合树/006 flip 模型；sgp-001/004 从 SV-1 表搬运） | SV-1 ✅ | research/sv1-*.py（脚本骨架复用）+ bench/sgp/schema | bench/sgp/sgp-ground-truth-v2.json + research/sgp1-mc-baseline-20261209.md | 1 | sub-27b | 高：benchmark 本体 |

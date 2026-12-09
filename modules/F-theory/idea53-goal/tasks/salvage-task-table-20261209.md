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
- [x] SGP-1: 首批 6 题 ground truth 构建 ✅（bench/sgp/sgp-ground-truth-v2.json，6 entries 全量纲，Lead 独立核验：sgp-005 勘误属实 + 解析值全吻合 + SV-1 搬运 6 项 bias 复核 PASS）
- [x] SGP-2: 机械 judge 脚本 ✅（bench/sgp/judge-sgp-v1.py，Lead 独立核验：重跑 4 类 fixture 全吻合 + 真实形态完美作答 6/6=1.0；sub 自测 4/4 PASS 属实）
- [x] SGP-3: 首跑 27b 在 6 题上的表现（blind，考边界识别）✅ DONE (12-09, Lead 独立核验: 缓存 6 格全带 vLLM usage/timings/finish=stop 真调用指纹 + judge 独立重跑 6/6 分数吻合 mean=0.486111 + sgp-001 E_f 精细分解确认漏 μ=0.5 项 exp(σ²/2) 因子 |Δ|=0.0011 vs 其他假设 0.014-0.019)
- [x] SGP-3b: blind 臂高精度重跑（prompt 加"≥8 位有效数字"；judge 满分门槛 1e-6 被 4 位报告精度卡死，两臂同指令才保证 delta 纯归因路由器）
- [ ] SGP-4: 带路由器对照臂（同 6 题 + tier 路由规则 prompt + 同精度指令；delta = 论文核心表）——与 SGP-3b 同 runner 一次出两臂；判决前需环外校验（Gemini/arena，自指环预承诺）

## 新增任务行
| # | 任务 | 依赖 | 读行 | 写行 | commits | 载体 | ROI |
|---|------|------|------|------|---------|------|-----|
| SGP-1 | 6 题 MC 基准 + ground truth JSON | ✅ DONE (12-09, Lead 独立核验: sgp-005 勘误属实/解析值全吻合/SV-1 搬运 6 项 bias 复核 PASS) | — | bench/sgp/sgp-ground-truth-v2.json + research/sgp1-mc-baseline-20261209.{py,md} | 1 | sub-27b | — |
| SGP-2 | 机械 judge 脚本 | ✅ DONE (12-09, Lead 独立重跑核验: 4 类 fixture 全吻合 + 真实形态完美作答 6/6=1.0) | — | bench/sgp/judge-sgp-v1.py + judge-sgp-v1-selftest.md | 1 | sub-27b | — |
| SGP-3 | 首跑 27b 在 6 题上（blind，考边界识别） | SGP-2 ✅ | bench/sgp/ 全套 + judge 作答 schema | research/sgp3-first-run-27b.md | 1 | sub-27b | 高：首个模型表现数字 |
| SGP-4 | 带路由器对照臂（同 6 题 + tier 路由规则 prompt；delta=论文核心表；判决前环外校验） | SGP-3 | sgp3 产出 + positioning-draft 措辞纪律 | research/sgp4-router-arm-27b.md | 1 | sub-27b | 最高：论文核心表 |

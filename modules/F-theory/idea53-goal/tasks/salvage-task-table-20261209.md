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
- [x] SGP-3b: blind 臂高精度重跑 ✅（与 SGP-4 同 runner 一次出两臂）
- [x] SGP-4: 带路由器对照臂 ✅ DONE (12-09, Lead 独立核验: 12 格缓存全 usage 指纹 + judge 独立重跑两臂逐题吻合 + 2 格 MTP 预算陷阱 empty 经 3 次尝试恢复)。结果: blind 0.541667 / router 0.680556 / delta +0.1389（全 18 维）; 路由正确率 12/18→16/18; 首轮 delta=-0.056 是 empty 计 0 分伪影（router 规则诱发 reasoning 翻倍烧光 MTP 共享预算），修正后翻转
- [x] SGP-4b: 填充对照臂 ✅ DONE (12-09, Lead 独立核验: judge 三臂独立重跑吻合 + 6 格缓存全 usage 指纹 + commit bf0fb4b03)。filler 段 1047 字符 vs router 992 (+5.5%, 在 ±10% 带内)。结果: blind 0.541667 / filler 0.513889 / router 0.680556; Δrouter−blind=+0.1389, Δfiller−blind=−0.0278≈0, Δrouter−filler=+0.1667; 路由正确率 12/18 / 12/18 / 16/18。**混杂排除**: filler 臂同长度中性 prompt 无提升，delta 归因路由内容（非 prompt 更长/多想）。报告 research/sgp4b-filler-arm-27b.md
- [ ] SGP-5: 环外校验（Gemini/arena 审三臂 delta 归因 + 实验设计；自指环预承诺：被测 27b 与 Lead 同族，"路由器有效"判决落地前必须环外）——依赖 SGP-4b ✅ 已满足，top-1

## 新增任务行
| # | 任务 | 依赖 | 读行 | 写行 | commits | 载体 | ROI |
|---|------|------|------|------|---------|------|-----|
| SGP-1 | 6 题 MC 基准 + ground truth JSON | ✅ DONE (12-09, Lead 独立核验: sgp-005 勘误属实/解析值全吻合/SV-1 搬运 6 项 bias 复核 PASS) | — | bench/sgp/sgp-ground-truth-v2.json + research/sgp1-mc-baseline-20261209.{py,md} | 1 | sub-27b | — |
| SGP-2 | 机械 judge 脚本 | ✅ DONE (12-09, Lead 独立重跑核验: 4 类 fixture 全吻合 + 真实形态完美作答 6/6=1.0) | — | bench/sgp/judge-sgp-v1.py + judge-sgp-v1-selftest.md | 1 | sub-27b | — |
| SGP-3 | 首跑 27b 在 6 题上（blind，考边界识别） | SGP-2 ✅ | bench/sgp/ 全套 + judge 作答 schema | research/sgp3-first-run-27b.md | 1 | sub-27b | 高：首个模型表现数字 |
| SGP-4 | 带路由器对照臂（同 6 题 + tier 路由规则 prompt；delta=论文核心表） | SGP-3b | sgp34 双臂产出 | research/sgp34-two-arm-27b.md | 2 | sub-27b | 最高：论文核心表 ✅ DONE 12-09 (delta +0.1389, Lead 独立核验) |
| SGP-5 | 环外校验（Gemini/arena 审 delta 归因+实验设计；自指环预承诺） | SGP-4 | sgp34 报告 + positioning-draft | research/sgp5-out-of-ring-check-20261209.md | 1 | Lead ego-browser/arena | 判决落地前必须 |

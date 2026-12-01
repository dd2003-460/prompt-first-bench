# Q3-v2 · 推理基础设施（SLO 约束版，2026-12-01）

> 题面来源：原题（task-inference-infra.txt）+ SLO/硬件约束。
> SLO 数字来源：gold/Q3.md 题头（AI 写 gold 时编入，D 修订过部分），
> 经 ChatGPT 环外核验为 aggressive 但 feasible（research/q3-slo-validity-20261201.md）。
> 原版题面（无 SLO）保留在 Q3-inference-infra.md，不动。
> 本文件是 Q3 域唯一合法题面×gold 组合：题面自洽，gold 不变，无泄漏。

## 题面

我有一台固定的服务器（硬件已买好不能换）：4× RTX 3090，共 96GB 显存。
上面要跑一个 27B 规模的开源模型对外提供服务，负载画像：输入约 1500 token、
输出约 500 token，需要支持至少 8 路并发。
服务要求：首 token 延迟 TTFT p99 < 2s，每输出 token 延迟 TPOT p99 < 60ms。
我在纠结用 vLLM、TGI、原生 transformers 还是 SGLang 来部署。
请帮我拆解：决定「每千输出 token 的服务成本」的所有因素都有哪些，
并判断哪个框架最划算。

## 与原题的差异（仅 3 处，全部题面自洽）

1. "固定的服务器" → 补具体硬件 4×3090/96GB（原题只说硬件固定不展开）
2. 补负载画像 in≈1500/out≈500、并发≥8
3. 补 SLO：TTFT p99<2s、TPOT p99<60ms

## 判分口径

- gold 不变（25 节点，gold/Q3.md）
- 官方 scorer：experiments/stage-ablation/oood-probe/score_gold_coverage_baseline.py
- 本 v2 是 Q3 域第一个"题面×gold 自洽"的干净组合，跑出的分数才是 Q3 域首个有效基线

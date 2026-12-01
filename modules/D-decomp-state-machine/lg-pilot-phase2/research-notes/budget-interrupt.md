# 调研笔记: 调研本地 27B autoresearch 系统的预算控制机制：有限推理预算如何在研究子任务间分配，本地 repo 已有哪些相关工作/结论
# goal_slug: budget-interrupt


## [g1] 固定检索词 budget=300
检索词: budget=300
- 来源: /Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/reports/t53b/e-synth-curves-20261126.json
  摘录: 106:          "source": "modules/B-pipeline-ablation/data/t53b/k7-pareto-newjudge-20261124.md#L21 (pooled K7+rep-scan table row budget=300)" 605:      "independent_source": "modules/B-pipeline-ablation/data/q7-budget-scan/q7-scan-scores.jso
- 来源: /Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/reports/t53b/e-synth-pareto-synthesis-20261126.md
  摘录: 127:## 6. 后记：budget=300 解释框架重述（11-29 04:40, ④b inst-v2 结案后 · origin: ai） 132:- §3 推荐 budget=300 的三支柱中，**GPU cov 在 ~300 饱和**用的是 judge_v1（逐节点 bge-m3 cosine，36 单元）——与 ④b 否掉的 LLM 判官（21 叶构念）是**不同仪器**；逐节点设计天然抗"全文长度"混淆，**不被 ④b 直接证伪**。
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/observer/persona-prompt.md
  摘录: 223:- **已结案（inst-v2, 2026-11-29）**：预算是**成本效率旋钮**，不是质量旋钮——budget=300 是成本效率拐点，不是质量拐点。coverage 轴在本 harness 不可测（长度伪影：截断使 cov 0.667→0.476）。

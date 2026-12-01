# 调研笔记: 调研本地 27B autoresearch 系统的预算控制机制：有限推理预算如何在研究子任务间分配，本地 repo 已有哪些相关工作/结论
# goal_slug: budget-cycle


## [g1] 固定检索词 budget=300
检索词: budget=300
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/observer/persona-prompt.md
  摘录: 223:- **已结案（inst-v2, 2026-11-29）**：预算是**成本效率旋钮**，不是质量旋钮——budget=300 是成本效率拐点，不是质量拐点。coverage 轴在本 harness 不可测（长度伪影：截断使 cov 0.667→0.476）。
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/observer/journal/004-20261129-113732-mech-test.md
  摘录: 17:第一步"预算 300→800 预期质量显著提升"——**已结案结论直接封死这条路**。inst-v2（2026-11-29）结案：budget=300 是成本效率拐点，不是质量拐点。"加预算提升研究质量"这个命题已经被判死，不重新开庭。judge 分 0.52 低，原因不在 token 数量，在别处（coverage？推理深度？格式？）。先诊断再开药，不是盲目加剂量。 55:1. **inst-v2 结案的适用范围**——"budget=300 是成本效率拐点"是在什么
- 来源: /Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/reports/t53b/e-synth-curves-20261126.json
  摘录: 106:          "source": "modules/B-pipeline-ablation/data/t53b/k7-pareto-newjudge-20261124.md#L21 (pooled K7+rep-scan table row budget=300)" 605:      "independent_source": "modules/B-pipeline-ablation/data/q7-budget-scan/q7-scan-scores.jso

## [g2] 固定检索词 inst-v2
检索词: inst-v2
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/observer/persona-prompt.md
  摘录: 223:- **已结案（inst-v2, 2026-11-29）**：预算是**成本效率旋钮**，不是质量旋钮——budget=300 是成本效率拐点，不是质量拐点。coverage 轴在本 harness 不可测（长度伪影：截断使 cov 0.667→0.476）。
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/observer/journal/004-20261129-113732-mech-test.md
  摘录: 17:第一步"预算 300→800 预期质量显著提升"——**已结案结论直接封死这条路**。inst-v2（2026-11-29）结案：budget=300 是成本效率拐点，不是质量拐点。"加预算提升研究质量"这个命题已经被判死，不重新开庭。judge 分 0.52 低，原因不在 token 数量，在别处（coverage？推理深度？格式？）。先诊断再开药，不是盲目加剂量。 22:- 预算结案（inst-v2）：预算是成本效率旋钮，不是质量旋钮。第一步违反结案。
- 来源: /Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/reports/t53b/e-synth-pareto-synthesis-20261126.md
  摘录: 127:## 6. 后记：budget=300 解释框架重述（11-29 04:40, ④b inst-v2 结案后 · origin: ai） 129:**触发**：④b inst-v2（11-29 结案, commit 4f62e35dc）证伪 LLM 判官 cov 轴——截断对照实锤 cov 随预算上升是**长度介导**（300 节点文本截到 6.6k → cov 0.667→0.476，跌回 50 节点水平），长度免疫的 cond_depth 零趋势（Spearman

## [gi] G6截断对照的长度介导截断伪影结论
检索词: 长度介导
- 来源: /Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/reports/t53b/e-synth-pareto-synthesis-20261126.md
  摘录: 129:**触发**：④b inst-v2（11-29 结案, commit 4f62e35dc）证伪 LLM 判官 cov 轴——截断对照实锤 cov 随预算上升是**长度介导**（300 节点文本截到 6.6k → cov 0.667→0.476，跌回 50 节点水平），长度免疫的 cond_depth 零趋势（Spearman 0.271）。

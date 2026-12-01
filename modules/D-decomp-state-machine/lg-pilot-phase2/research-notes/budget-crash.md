# 调研笔记: 调研本地 27B autoresearch 系统的预算控制机制：有限推理预算如何在研究子任务间分配，本地 repo 已有哪些相关工作/结论
# goal_slug: budget-crash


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
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/memory/objfunc-signal-log.md
  摘录: 1433:- 触发: 我汇报 inst-v2 收口时末尾列了 a-d 四条候选让 D 拍板 + "你拍个板，或者我按这个顺序自己往下推"

## [g3] 固定检索词 拐点
检索词: 拐点
- 来源: /Users/a1-6/Desktop/workspace/knowledgebase/INDEX.md
  摘录: 31:- **[hardware/roofline-analysis.json](hardware/roofline-analysis.json)** —— 全硬件 roofline 拐点（ridge point = FP16 峰值算力 / 显存带宽，FLOP/byte），判断各系统在什么算术强度下从带宽瓶颈切换到算力瓶颈。
- 来源: /Users/a1-6/Desktop/workspace/knowledgebase/llm-architecture/06-ablation-findings.md
  摘录: 82:### [A06] GQA 相对 MHA 与 MQA 的推理吞吐—质量拐点消融 181:     到 MoE 模型经验上领跑前沿、小稠密模型可拿更长 CoT 换容量、且推理算力存在饱和拐点。
- 来源: /Users/a1-6/Desktop/workspace/knowledgebase/llm-architecture/README.md
  摘录: 52:   - 先算清 H100 GPU 的 **295 FLOPs/Byte 屋脊线拐点**，解释为什么解码期慢在搬运 KV 135:| **KV Cache & 屋脊线拐点** | 解码时缓存历史键值以空间换时间，却撞上 H100 `295 FLOPs/Byte` 显存带宽墙 | [02 §0](02-attention-variants.md) |

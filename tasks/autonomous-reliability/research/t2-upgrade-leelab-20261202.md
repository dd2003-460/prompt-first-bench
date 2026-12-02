# T2 升级提案 — 用 Lee-Lab 诊断试验校正替换裸 Hamming 距离（2026-12-02）

# origin: ai
# 来源: 外部调研命中 UW-Madison-Lee-Lab/LLM-judge-reporting (arXiv 2511.21140, 89 stars)
# 触发: D "你做的工作不 general，你有调研吗" → 补调研后发现 T2 探针只报裸 Hamming 距离，
#       缺"偏差修正 + 置信区间"两层，而这层有现成学术工具可直接借设计。

## 问题（当前 T2 探针的 general 缺陷）
`judge_drift_probe.py` 现在的报警量 = 12 锚点上 judge 判定翻转的 Hamming 距离（阈值 3/12）。
这个量的问题：
1. **无偏不校正**：judge 本身有假阴/假阳（T1b 基线 accuracy 0.5833），裸翻转计数把"judge 噪声"
   和"真漂移"混在一起——Hamming 2/12 到底是漂移还是噪声，当前判不了。
2. **无置信区间**：12 锚点是小样本，报"Hamming 2/12"不带不确定性，
   下游（军师/Lead）无法判断这个信号强度够不够做决策。

## 成熟方案（Lee-Lab 2511.21140）
把 LLM-judge 当诊断试验，用 2x2 混淆矩阵校正：
- **无偏点估计**：`theta = (p + q0 - 1) / (q0 + q1 - 1)`
  - p = 测试集上 judge 判"命中"的比例（V6 flip 分析可得）
  - q0 = 特异度 = Pr(judge 判 miss | 真 miss)
  - q1 = 敏感度 = Pr(judge 判 hit | 真 hit)
  - 前提：q0 + q1 > 1（judge 优于随机，否则分母消失）
- **置信区间**：同时计入测试集(n)和校准集(m0,m1)的不确定性
  （`confidence_interval(p, q0, q1, n, m0, m1, alpha)`）
- **校准集分配**：总预算 m 在特异度样本 m0 / 敏感度样本 m1 间的自适应分配
  （`allocate_calibration_sample(...)`）

## 与本系统的对位（三个输入全在手）
| 公式输入 | 本系统来源 | 现状 |
|---|---|---|
| p（judge 判命中率） | V6 flip 分析 / oood-probe score_per_node_judge | 已有（440 判定 + V6 重判中） |
| q1（敏感度） | 12 锚点校准集里"真命中"节点的 judge 命中比例 | T1b 已测，可直接算 |
| q0（特异度） | 12 锚点校准集里"真 miss"节点的 judge miss 比例 | T1b 已测，可直接算 |
| 校准集大小 m0/m1 | 当前 12 锚点的正/负例分布 | 已知 |

**结论**：不需要新数据，把 T1b 的 q0/q1 + V6 的 p 套进 Lee-Lab 公式，
就能把"Hamming 2/12"升级成"judge 无偏准确率估计 theta ± 95%CI"。
报警判据从"翻转计数 > 阈值"升级为"校正后 theta 的 CI 下界跌破基线"——
这才是统计上 sound 的漂移报警，而不是拍脑袋的 3/12。

## 实施（低成本）
1. 从 `judge-noise-floor.json` / T1b 基线读出 q0、q1（或从 12 锚点判定重算）。
2. `judge_drift_probe.py` 增加一个输出层：读 p（本次判定命中率）→ 套 Lee-Lab 公式 →
   输出 theta + CI。保留原 Hamming 距离作为诊断量（不删，加层）。
3. 报警逻辑：CI 下界 < 基线 theta 下界 → 真漂移报警；否则归入噪声。
4. 参考实现：`pip install git+https://github.com/UW-Madison-Lee-Lab/LLM-judge-reporting.git`
   （或直接抄 calibration.py 的两个函数，代码量很小）。

## 为什么这条最值
- 直接回应 D 的"不 general"批评：把一个自拍的阈值换成已发表的统计方法。
- 零新数据、零新实验，纯计算层升级，当天可落地。
- 让军师的漂移报警第一次有了"信号 vs 噪声"的统计判据，
  减少它"稳定地报假警"（就像它现在稳定地下错【停】令）的概率。

## 风险
- 12 锚点小样本 → CI 会很宽。Lee-Lab 的自适应分配算法正好解决这个：
  告诉我们在给定预算下该把多少锚点放正例/负例，让 CI 最窄。
  → 这顺便回答了 T6（锚点分层扩充）"扩到多大够"的问题。

# origin: ai
# judge-v1 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| judge 层 | L0 gold 自洽 → L1 措辞鲁棒 → L2 embedding 匹配（bge-m3, COS≥0.7, gold 36 units）→ L3 LLM 兜底 → L4 结论层 |
| 权重臂 | 0.5*depth+0.5*cov（基线）vs 纯 depth / 纯 cov（敏感性） |
| 扰动臂 | gold 扰动 10%（5 seed）/ embedding 模型替换（MiniLM 等）/ 阈值 thr∈{0.65,0.7,0.8} |
| 数据 | 15 棵 K7 rep-scan 树（GPU 域, 11-23 era）+ idea2 三树 + T8b/S5 fixtures |
| 冻结 | spec f6072397f（frozen）；权重/阈值实验前冻结，实验中不调 |

## 操作化
- 离线后处理脚本（读 checkpoint 树 + gold 树 → 匹配 → 指标），不碰 SM 生成循环。
- 脚本族：judge_v1.py / tjudge1_{match,dualtrack,llm_fallback,parse,formula}.py / judge_pipeline_v0.py / l4_disambig_judge.py / judge_selftest。

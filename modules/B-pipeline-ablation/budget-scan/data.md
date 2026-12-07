# origin: ai
# budget-scan 数据登记（登记代替搬迁）

| 位置 | 内容 |
|---|---|
| ../data/q6-budget-scan/（full/partial analysis 5 份 + b4-cross-judge.json） | 原批分析 |
| ../data/q6-budget-scan-rerun/（18 文件：300/719 各 3 rep + rerun 分析 + r3_verdict + rerun-notes） | 重跑批 |
| ../data/t53b/（metacog-budget-scan*.json / results-*.json / k7-*.md / anatomy/e-synth 曲线） | metacog 预算曲线 + K7 Pareto |
| ../data/gpu-30pt-breakpoint-recompute-20261124.json | 30pt 断点重算（rep-scan 30 runs era-matched） |
| ../data/threshold-shape-robustness-20261124.json / embedding-model-robustness-20261124.json / judge-perturbation-20261124.json | 稳健性三件套 |
| ../research/metacog-loop-design-20261122.md | 自我认识闭环断点诊断 + 改进设计（同数据线） |
| ../research/gap-retrieval-coupling.py / healthy-gap-rate-2class.py / gap-rate-anova-rep-scan.py / url-retention-gap.py / gap-retrieval-*-*.py（4 份） | gap-检索耦合存储计算 |
| ../research/breadth-depth-xaxis.py / finding2-*.py（2 份）/ vsr-overall.py / per-layer-anatomy-30trees.py / threshold_shape_robustness.py | 曲线/解剖分析 |
| ../data/arm-profiles-20261113.json | F/T 两臂终态档案（124n 一致） |
| ../data/q7-budget-scan/ / q9-budget-scan/ / q9-budget-scan-gated/ | q7/q9 预算扫描原始数据（原位目录） |
| ../data/rep-scan/ | rep 扫描 30 runs（era-matched 批次） |
| ../research/q6_719_{axis,nodepth_analysis,nodepth_analyze,r3_rescore}.py / q6_{full_analysis,full_curve,rescore}.py / q6_rerun_{shape_check,variance_check}.py / q7_{domain_gold_analyze,full_analysis}.py | 预算扫描分析脚本（q6/q7 族） |
| ../research/a3_cross_domain_metacog.py | metacog 跨域探针脚本（同数据线） |
| ../reports/t53b/（anatomy/e-synth 曲线/k7-pareto/stats/verification 共 7 件） | K7/metacog 预算曲线报告簇（原位目录） |

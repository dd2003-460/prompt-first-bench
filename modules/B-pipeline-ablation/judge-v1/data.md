# origin: ai
# judge-v1 数据登记（登记代替搬迁）

| 位置 | 内容 |
|---|---|
| ../research/judge-v1.0-spec.md | v1.0 规格（机械性/不变性/可复现/覆盖四层） |
| ../research/T-JUDGE-1-decomp.md | decomp（D 2026-11-22 拍板） |
| ../research/T-JUDGE-1-L0-20261122.md / T-JUDGE-1-L1-20261123.md / T-JUDGE-1-L2-20261123.md / T-JUDGE-1-L3-20261123.md / T-JUDGE-1-L4-20261123.md | L0-L4 逐层结论 |
| ../research/T-JUDGE-1-calibration-20261123.md | 自评 status vs 机械核验校准 |
| ../research/T-JUDGE-1-depth-axis-provenance-20261123.md | 深度轴溯源 |
| ../research/judge-v1-magnet-artifact-20261123.md | MAGNET 伪影根因 + 修复 |
| ../research/judge-v1-weight-ablation-20261123.md | 权重敏感性消融（含修复后重算） |
| ../research/judge-v1-cov-calibration.md / judge-selftest-finding-20261126.md | cov 校准 / selftest 红灯修复 |
| ../research/judge-pipeline-v0-20261125.json / 20261127.json / judge_objectivity_perturbation.py / inst_v2_judge.py / llm-vs-mech-depth-control-arm.py / verbosity-bias-control-arm.py | pipeline v0 + 对照臂 |
| ../research/audit_inst_axis.py / b4_cross_domain_judge.py / defensive-re-domain-bias.py / gap-detector-domain-bias.py / embedding_model_robustness.py / k7-dedup-cov-recompute.py | 域偏差/嵌入鲁棒性检查 |
| ../tjudge1_*.py（6 份）+ tjudge1-*.json（7 份） | 模块根散落脚本/数据（原位登记） |
| ../data/gold-{gpu,q6,q7,q9}-units.json | gold 单元定义（judge 输入） |
| ../data/judge-perturbation-20261124.json / threshold-shape-robustness-20261124.json / embedding-model-robustness-20261124.json / calibration-check.json | 扰动/阈值/嵌入/校准结果 |
| ../research/l2-k7-14tree-scan-20261123.json | L2/K7 14 树扫描（物理在 research/） |
| ../research/l4-disambig-judge.py / l4-zero-convergence.py | L4 消歧 judge / 零收敛分析 |
| ../scripts/（judge 相关） | 执行脚本 |

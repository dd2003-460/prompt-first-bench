# T11-r2 研究单元结构迁移 · 重命名映射表（2026-12-06）

> 唯一标准：`pfb/research-unit-spec.md`（module 唯一容器 + 单元五段）。
> 任务卡：`projects/AI-计算科学/D1-persona-align/tasks/understanding-d/T11-research-unit-migration.md`。
> 回滚：`git log --follow` 或按本表 `git mv new old`。
> 段判据（内容 head 判定，非文件名）：
> - idea.md ① 猜想/命题/可证伪预言（proposal/idea/goal）
> - research/ ② 调研/撞车/文献/外部证据/红队（带日期）
> - design.md ③ 实验设计/预注册/prereg/spec/分解树
> - data/ ④ 实验产物/raw run/回执/结果/中间件（只进不改）
> - report.md ⑤ 分析报告/结论/收口报告
> - 代码（.py/.sqlite 等）留原地不进五段。
> 单文件槽（idea/design/report）多候选时：取最权威者为 .md，其余历史版本进 data/（保留痕迹不删）。

## 范围 A：research/ 29 文件 → modules/<M>/<unit>/

### A1. F-theory/idea53-tree-score/（idea53 机械评分器效度线，17 文件 + 1 关联文献核查）
判据：全部围绕 idea53 评分器（树级分数=深度计数器）的效度/主导机制/泛化/拓扑桥接，属 F-theory 理论线（F 已有 idea53-goal 投稿线 + research/ 大量 idea53-*）。

| 源（research/） | 目标 | 段 | 判据 |
|---|---|---|---|
| idea53-tree-score-validity-proposal-20261202.md | F-theory/idea53-tree-score/idea.md | ① | 效度假设命题+可证伪预言 |
| idea53-tree-score-validity-prereg-20261202.md | F-theory/idea53-tree-score/design.md | ③ | 主预注册（先写后跑） |
| idea53-tree-score-validity-20261201.md | F-theory/idea53-tree-score/report.md | ⑤ | 一手效度发现报告（树分=深度计数器） |
| idea53-tree-score-positioning-20261202.md | F-theory/idea53-tree-score/research/ | ② | novelty 定位/撞车 |
| idea53-generalization-survey-20261125.md | F-theory/idea53-tree-score/research/ | ② | 泛化调研 |
| idea53-phase-transition-followup-20261125.md | F-theory/idea53-tree-score/research/ | ② | 相变跟进调研 |
| idea53-topology-info-crosscheck-20261201.md | F-theory/idea53-tree-score/research/ | ② | 拓扑-信息论双源交叉验证 |
| idea53-crossdomain-scope-20261201.md | F-theory/idea53-tree-score/research/ | ② | 跨域 scope 界定 |
| partial-info-harm-literature-check-20261201.md | F-theory/idea53-tree-score/research/ | ② | 由 idea53 depth-gradient 发现触发的文献核查 |
| idea53-tree-score-validity-batch2-prereg-20261202.md | F-theory/idea53-tree-score/data/ | ④ | 次级预注册（历史版本） |
| idea53-tree-score-validity-batch2-closure-report-20261202.md | F-theory/idea53-tree-score/data/ | ④ | batch2 收口（历史版本） |
| idea53-dominant-mechanism-stability-prereg-20261202.md | F-theory/idea53-tree-score/data/ | ④ | 主导机制预注册 |
| idea53-dominant-mechanism-scan-report-20261202.md | F-theory/idea53-tree-score/data/ | ④ | 主导机制扫描结果 |
| idea53-tree-score-crossdomain-prereg-20261202.md | F-theory/idea53-tree-score/data/ | ④ | 跨域预注册 |
| idea53-tree-score-crossdomain-proposal-20261202.md | F-theory/idea53-tree-score/data/ | ④ | 跨域提案（次级 idea 版本） |
| idea53-tree-score-gpu-deepdive-prereg-20261202.md | F-theory/idea53-tree-score/data/ | ④ | GPU 深挖预注册 |
| idea53-judge-noisefloor-prereg-20261201.md | F-theory/idea53-tree-score/data/ | ④ | judge 噪声地板预注册 |
| idea53-judge-noisefloor-result-20261201.md | F-theory/idea53-tree-score/data/ | ④ | judge 噪声地板结果 |

### A2. F-theory/agi-budget-paper/（AGI 预算论文收口线，research/ 7 文件 + tasks/research-agi-budget/paper/）
判据：thesis「预算=成本旋钮非质量旋钮」的理论命题+机制解释，论文投稿线（类比 F 的 idea53-goal）。论文本体（tex/bib/pdf）= report 段。

| 源 | 目标 | 段 | 判据 |
|---|---|---|---|
| research/agi-budget-paper-spec-20261203.md | F-theory/agi-budget-paper/design.md | ③ | 收口 spec（thesis+claim 清单+数据溯源） |
| research/citation-fill-07-20261203.md | F-theory/agi-budget-paper/research/ | ② | 引用补全外查台账 |
| research/collision-check-thesis-20261203.md | F-theory/agi-budget-paper/research/ | ② | thesis novelty 撞车检查 |
| research/redteam-paper-20261205.md | F-theory/agi-budget-paper/research/ | ② | 环外红队核验 |
| research/collision-recheck-20261205.md | F-theory/agi-budget-paper/research/ | ② | 投稿前撞车滚动复查 |
| research/gap1-cross-judge-audit-20261203.md | F-theory/agi-budget-paper/research/ | ② | 异族判官校准现状审计 |
| research/gap1-cross-judge-round1-20261203.md | F-theory/agi-budget-paper/data/ | ④ | 跨判官 round1 回执 |
| tasks/research-agi-budget/paper/paper.tex | F-theory/agi-budget-paper/report/ | ⑤ | 论文正文 |
| tasks/research-agi-budget/paper/refs.bib | F-theory/agi-budget-paper/report/ | ⑤ | 参考文献库 |
| tasks/research-agi-budget/paper/_sec/（整目录） | F-theory/agi-budget-paper/report/_sec/ | ⑤ | 论文章节 |
| tasks/research-agi-budget/paper/Makefile | F-theory/agi-budget-paper/report/ | ⑤ | 编译脚本 |
| tasks/research-agi-budget/paper/paper.pdf | F-theory/agi-budget-paper/report/ | ⑤ | 编译产物 |
| tasks/research-agi-budget/paper/paper.{aux,bbl,blg,fdb_latexmk,fls,log,out} | F-theory/agi-budget-paper/report/ | ⑤ | 编译中间件（tracked 才移） |
| tasks/research-agi-budget/paper/redteam-external-20261203.md | F-theory/agi-budget-paper/research/ | ② | 外部红队 |
| tasks/research-agi-budget/paper/verify-t18-integration-20261203.md | F-theory/agi-budget-paper/research/ | ② | T18 整合前后对照 |
| tasks/research-agi-budget/paper/t18-pernode-receipt-20261203.md | F-theory/agi-budget-paper/data/ | ④ | T18 per-node 重判回执 |
| tasks/research-agi-budget/paper/t18-pernode-verdict-20261203.md | F-theory/agi-budget-paper/data/ | ④ | T18 判决回执 |

缺段：idea.md（无独立猜想文件，thesis 内嵌于 design.md spec）。

### A3. F-theory/idea53-goal/research/（1 文件）
| 源 | 目标 | 段 | 判据 |
|---|---|---|---|
| research/arxiv-endorsement-policy-20261122.md | F-theory/idea53-goal/research/ | ② | arXiv 背书政策=投稿基建，挂 F 主投稿线 idea53-goal |

### A4. E-sota-benchmark/drb-bench/data/（1 文件）
| 源 | 目标 | 段 | 判据 |
|---|---|---|---|
| research/T53-B12-RECEIPT.json | E-sota-benchmark/drb-bench/data/ | ④ | T53-B12 deepresearch bench 回执（任务书在 B，bench 属 E 的 DRB 线） |

缺段：idea/design/report/research（仅 1 张回执）。

### A5. G-think-mechanism/harness-evolution/research/（1 文件）
| 源 | 目标 | 段 | 判据 |
|---|---|---|---|
| research/harness-evolution-survey-20261120.md | G-think-mechanism/harness-evolution/research/ | ② | D 问 hermes 进化/recall 触发的 harness 进化+记忆召回调研（agent 机制线） |

### A6. G-think-mechanism/sci-capacity/research/（1 文件）
| 源 | 目标 | 段 | 判据 |
|---|---|---|---|
| research/rlhf-scientific-capacity-survey-20261206.md | G-think-mechanism/sci-capacity/research/ | ② | D 12-06「27b 科研能力激活」假设的 RLHF/对齐税撞车调研（思考/能力机制线） |

范围 A 合计：research/ 29 文件全覆盖 = 18(A1) + 7(A2 research 部分) + 1(A3) + 1(A4) + 1(A5) + 1(A6)；另 tasks/research-agi-budget/paper/ 16 条目并入 A2（tex/bib/pdf/Makefile/_sec + 编译中间件 + 4 md）。A2 单元总条目 23。

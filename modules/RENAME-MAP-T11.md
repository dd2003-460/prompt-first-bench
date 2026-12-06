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

### A2 补充：论文本体（tracked 14 项，编译中间件 aux/bbl/blg/fdb/fls/log/out 未 tracked 不迁）
| 源（tasks/research-agi-budget/paper/） | 目标 | 段 |
|---|---|---|
| paper.tex | F-theory/agi-budget-paper/report/ | ⑤ |
| refs.bib | F-theory/agi-budget-paper/report/ | ⑤ |
| Makefile | F-theory/agi-budget-paper/report/ | ⑤ |
| paper.pdf | F-theory/agi-budget-paper/report/ | ⑤ |
| _sec/01_intro.tex … _sec/09_conclusion.tex（9 个） | F-theory/agi-budget-paper/report/_sec/ | ⑤ |

## 新建单元清单（范围 A/B/C 引入，原 21 单元之外）
| 单元 | 来源 | 一句话状态 |
|---|---|---|
| F-theory/idea53-tree-score/ | A1（18 文件） | active：idea53 评分器效度线 |
| F-theory/agi-budget-paper/ | A2+C（paper 本体+11 卡） | active：AGI 预算论文收口线 |
| E-sota-benchmark/drb-bench/ | A4+C（回执+10 卡） | active：DRB bench 线 |
| G-think-mechanism/harness-evolution/ | A5（1 调研） | active：harness 进化/记忆召回 |
| G-think-mechanism/sci-capacity/ | A6（1 调研） | active：27b 科研能力激活 |
| B-pipeline-ablation/optimize-T35/ | C（7 卡） | closed：T35 优化簇 |
| modules/00-ops/ | C（41 卡+RENAME-MAP） | active：运维/元任务容器 |

## 范围 B：modules/ 29 单元内部 → 五段落位（脚本分组+内容 head 核验）

> 方法：文件名关键词分类为主（design/research/data/report/idea 关键词），内容 head 兜底；单文件槽（idea/design/report）多候选取 PRIMARY（goal>/decomposition/hypothes/premise/proposal/prereg/spec/task 优先级），其余降级 data/ 保留痕迹。代码(.py/.sqlite/.json/.txt/.log 等)与非 md 留原地不进五段。INDEX.md 豁免（模块/单元索引，非五段产物）。
> 每单元槽位：①idea.md ②research/ ③design.md ④data/ ⑤report.md。缺段不强补。

### A-eval-infra/XREF-external-reference/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| TASK-XREF-Q1.md | data/TASK-XREF-Q1.md | ④ | name+slotfull(demoted,primary=TASK-XREF-Q2.md) |
| TASK-XREF-Q2.md | design.md | ③ | name |
| gptr-ddg-rootcause-20261125.md | report.md | ⑤ | override:head:根因分析=分析 |
| result-arena-q1.md | data/result-arena-q1.md | ④ | name |
| result-arena-q2.md | data/result-arena-q2.md | ④ | name |
| xref-q2-scoring.md | data/xref-q2-scoring.md | ④ | override:head:q2 打分=产物 |

### A-eval-infra/mechanical-judgment/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| TASK-m5-landed.md | data/TASK-m5-landed.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| cascade-strategy.md | data/cascade-strategy.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| decomposition.md | design.md | ③ | name |
| exclusion-list.md | data/exclusion-list.md | ④ | override:head:排除清单=产物 |
| feature-algebra.md | idea.md | ① | head |
| feature-coverage-v3.md | data/feature-coverage-v3.md | ④ | override:head:特征覆盖测量 |
| feature-coverage.md | data/feature-coverage.md | ④ | override:head:特征覆盖测量 |
| gold-rewrite.md | data/gold-rewrite.md | ④ | override:head:gold 改写建议=分析+slotfull(demoted,primary=rubric-v6-analysis.md) |
| l2-attribution.md | data/l2-attribution.md | ④ | name |
| reverse-22-attribution.md | data/reverse-22-attribution.md | ④ | name |
| ring-check-m1.md | data/ring-check-m1.md | ④ | head |
| rubric-v6-analysis.md | report.md | ⑤ | override:head:rubric 分析 |

### C-objective-goodhart/taste-boundary/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| decomposition.md | design.md | ③ | name |
| mi-budget-probe-result.md | data/mi-budget-probe-result.md | ④ | name |
| probe-extraction.md | data/probe-extraction.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| verdict-s2s3.md | data/verdict-s2s3.md | ④ | name |

### D-decomp-state-machine/10-decomposition/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| TASK.md | research/TASK.md | ② | head |
| verify-receipt.md | data/verify-receipt.md | ④ | name |

### D-decomp-state-machine/T53-bus/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| TASK-T53b-ablation-runs.md | data/TASK-T53b-ablation-runs.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| anomaly-watchlist.md | data/anomaly-watchlist.md | ④ | override:head:异常观察清单=产物 |
| cc-to-lead.md | data/cc-to-lead.md | ④ | override:head:cc 通信=产物 |
| checkpoints-and-tests.md | data/checkpoints-and-tests.md | ④ | override:head:检查点清单=产物 |
| decomposition.md | design.md | ③ | name |
| goal-T53b-verify.md | idea.md | ① | name |
| verify.md | report.md | ⑤ | override:head:前后对照验证=分析 |

### D-decomp-state-machine/lg-pilot-p2/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| 01-behavior-contract-20261203.md | data/01-behavior-contract-20261203.md | ④ | head+slotfull(demoted,primary=p9a-task-spec-20261203.md) |
| RESULT.md | data/RESULT.md | ④ | name |
| p6a-task-spec-20261203.md | data/p6a-task-spec-20261203.md | ④ | name+slotfull(demoted,primary=p9a-task-spec-20261203.md) |
| p6a2-task-spec-20261203.md | data/p6a2-task-spec-20261203.md | ④ | name+slotfull(demoted,primary=p9a-task-spec-20261203.md) |
| p9-task-spec-20261203.md | data/p9-task-spec-20261203.md | ④ | name+slotfull(demoted,primary=p9a-task-spec-20261203.md) |
| p9a-task-spec-20261203.md | design.md | ③ | name |

### D-decomp-state-machine/lg-pilot-p3/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| RESULT.md | data/RESULT.md | ④ | name |
| arena-cross-sop-20261203.md | data/arena-cross-sop-20261203.md | ④ | name+slotfull(demoted,primary=p7b-task-spec-20261203.md) |
| p5b-task-spec-20261203.md | data/p5b-task-spec-20261203.md | ④ | name+slotfull(demoted,primary=p7b-task-spec-20261203.md) |
| p6b-fix-task-spec-20261203.md | data/p6b-fix-task-spec-20261203.md | ④ | name+slotfull(demoted,primary=p7b-task-spec-20261203.md) |
| p6b-task-spec-20261203.md | data/p6b-task-spec-20261203.md | ④ | name+slotfull(demoted,primary=p7b-task-spec-20261203.md) |
| p7-task-spec-20261203.md | data/p7-task-spec-20261203.md | ④ | name+slotfull(demoted,primary=p7b-task-spec-20261203.md) |
| p7b-task-spec-20261203.md | design.md | ③ | name |

### D-decomp-state-machine/lg-pilot-phase2/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| RESULT.md | data/RESULT.md | ④ | name |

### D-decomp-state-machine/tasks/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| convergence-criterion-crosscheck-20261203.md | research/convergence-criterion-crosscheck-20261203.md | ② | name |
| t0-task-table-20261203.md | data/t0-task-table-20261203.md | ④ | name+slotfull(demoted,primary=t32-symbolic-spec-20261205.md) |
| t1-judge-calibration-pack.md | data/t1-judge-calibration-pack.md | ④ | name |
| t19-acceptance-protocol-20261203.md | data/t19-acceptance-protocol-20261203.md | ④ | name+slotfull(demoted,primary=t32-symbolic-spec-20261205.md) |
| t19-task-spec-20261203.md | data/t19-task-spec-20261203.md | ④ | name+slotfull(demoted,primary=t32-symbolic-spec-20261205.md) |
| t20-filter-fix-design-20261203.md | data/t20-filter-fix-design-20261203.md | ④ | name+slotfull(demoted,primary=t32-symbolic-spec-20261205.md) |
| t20b-receipt-20261203.md | data/t20b-receipt-20261203.md | ④ | name |
| t20c-workpoint-fix-design-20261204.md | data/t20c-workpoint-fix-design-20261204.md | ④ | name+slotfull(demoted,primary=t32-symbolic-spec-20261205.md) |
| t20d-acceptance-receipt-20261204.md | data/t20d-acceptance-receipt-20261204.md | ④ | name |
| t32-judge-premise-probe-20261205.md | idea.md | ① | name |
| t32-symbolic-spec-20261205.md | design.md | ③ | name |

### E-sota-benchmark/gpu-gold-tree-completion/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| decomposition.md | design.md | ③ | name |

### F-theory/idea53-goal/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| GOAL.md | idea.md | ① | name |
| T9-tmlr-manuscript-conversion.md | data/T9-tmlr-manuscript-conversion.md | ④ | override:head:手稿转换任务书+slotfull(demoted,primary=decomposition.md) |
| arena-review-brief-20261125.md | data/arena-review-brief-20261125.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| arena-review-receipt-20261125.md | data/arena-review-receipt-20261125.md | ④ | name |
| arena-review-report-raw-20261125.md | data/arena-review-report-raw-20261125.md | ④ | name |
| arena-venue-brief-20261125.md | data/arena-venue-brief-20261125.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| arena-venue-receipt-20261125.md | data/arena-venue-receipt-20261125.md | ④ | name |
| arena-venue-report-raw-20261125.md | data/arena-venue-report-raw-20261125.md | ④ | name |
| audit-final-20261125.md | data/audit-final-20261125.md | ④ | name+slotfull(demoted,primary=venue-economics-and-reuse-decision-20261125.md) |
| collision-final-paper-firstpass-20261125.md | research/collision-final-paper-firstpass-20261125.md | ② | name |
| decomposition-resistor.md | data/decomposition-resistor.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| decomposition.md | design.md | ③ | name |
| idea53-study-note-20261125.md | data/idea53-study-note-20261125.md | ④ | name+slotfull(demoted,primary=GOAL.md) |
| minimal-zero-cost-publication-decision-20261125.md | data/minimal-zero-cost-publication-decision-20261125.md | ④ | override:head:发布决策=结论+slotfull(demoted,primary=venue-economics-and-reuse-decision-20261125.md) |
| outline.md | data/outline.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| paper.md | data/paper.md | ④ | override:head:论文正文=报告+slotfull(demoted,primary=venue-economics-and-reuse-decision-20261125.md) |
| spotcheck-closedform-flip-20261125.md | data/spotcheck-closedform-flip-20261125.md | ④ | override:head:抽查结果=产物 |
| venue-decision-derivation-20261126.md | data/venue-decision-derivation-20261126.md | ④ | override:head:venue 决策推导=结论+slotfull(demoted,primary=venue-economics-and-reuse-decision-20261125.md) |
| venue-economics-and-reuse-decision-20261125.md | report.md | ⑤ | override:head:venue 经济学决策=结论 |
| venue-metrics-arxiv-tmlr-20261125.md | research/venue-metrics-arxiv-tmlr-20261125.md | ② | override:head:venue 指标调研 |

### G-think-mechanism/autonomous-reliability/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| C13-C16-judge-quickref.md | data/C13-C16-judge-quickref.md | ④ | override:head:判官快参=产物 |
| battle-materials-ready.md | data/battle-materials-ready.md | ④ | name |
| calibration-baseline.md | data/calibration-baseline.md | ④ | name |
| crossfamily-baseline.md | data/crossfamily-baseline.md | ④ | name |
| decomposition.md | design.md | ③ | name |
| drift-probe-receipt-v2.md | data/drift-probe-receipt-v2.md | ④ | name |
| drift-probe-receipt-v3.md | data/drift-probe-receipt-v3.md | ④ | name |
| drift-probe-receipt-v4.md | data/drift-probe-receipt-v4.md | ④ | name |
| drift-probe-receipt.md | data/drift-probe-receipt.md | ④ | name |
| external-crossval-agent-reliability-20261202.md | data/external-crossval-agent-reliability-20261202.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| g07-merge-proposal-20261203.md | idea.md | ① | name |
| g08-miss-stratification.md | data/g08-miss-stratification.md | ④ | override:head:miss 分层=产物 |
| judge-calibration-candidates.md | data/judge-calibration-candidates.md | ④ | name |
| layer-coverage-receipt.md | data/layer-coverage-receipt.md | ④ | name |
| mechanical-baseline.md | data/mechanical-baseline.md | ④ | name |
| t5-contract-receipt.md | data/t5-contract-receipt.md | ④ | name |

### G-think-mechanism/autoresearch-sm/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| SM-PROPOSAL.md | idea.md | ① | name |
| decomposition.md | design.md | ③ | name |

### G-think-mechanism/d-general-judgment/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| d-style-questioning-mechanism.md | data/d-style-questioning-mechanism.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| decomposition.md | design.md | ③ | name |
| questioning-state-machine.md | data/questioning-state-machine.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| s1-rubric.md | data/s1-rubric.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| s2-local-survey.md | research/s2-local-survey.md | ② | name |
| s3-baseline-score.md | data/s3-baseline-score.md | ④ | name |
| s4-neutral-probe-score.md | data/s4-neutral-probe-score.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| s4b-n3-distribution.md | data/s4b-n3-distribution.md | ④ | override:head:分布测量=产物 |
| s5-intervention-design.md | data/s5-intervention-design.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| s5-intervention-scores.md | data/s5-intervention-scores.md | ④ | override:head:干预分数=产物 |

### G-think-mechanism/learn-to-think/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| decomposition.md | data/decomposition.md | ④ | name+slotfull(demoted,primary=design.md) |
| design.md | design.md | ③ | name |
| exp03-armc-prereg-20261125.md | data/exp03-armc-prereg-20261125.md | ④ | name+slotfull(demoted,primary=design.md) |
| lossless-criterion-operationalization.md | data/lossless-criterion-operationalization.md | ④ | override:spec:操作化=design 段+slotfull(demoted,primary=design.md) |
| verify.md | report.md | ⑤ | override:head:前后对照验证=分析 |

### G-think-mechanism/oood-general-probe/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| INDEX.md | （留原地） | — | INDEX 豁免 |
| core-purity-audit.md | data/core-purity-audit.md | ④ | name+slotfull(demoted,primary=oood-column-status.md) |
| decomposition.md | design.md | ③ | name |
| instrument-artifact-s0.md | data/instrument-artifact-s0.md | ④ | override:head:仪器伪影记录=产物 |
| kernel-config-split.md | data/kernel-config-split.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| oood-battery-spec.md | data/oood-battery-spec.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| oood-column-status.md | report.md | ⑤ | name |
| premise-audit-validation-spec.md | data/premise-audit-validation-spec.md | ④ | override:name:正式验证预注册规格+slotfull(demoted,primary=decomposition.md) |
| taskcard-d4-landmine.md | data/taskcard-d4-landmine.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-d4r2-aluminum.md | data/taskcard-d4r2-aluminum.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-d4r3-audit.md | data/taskcard-d4r3-audit.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-k1-strip.md | data/taskcard-k1-strip.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-k2-s1-meteorology.md | data/taskcard-k2-s1-meteorology.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-k3-hw3.md | data/taskcard-k3-hw3.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-k4a-score2x2.md | data/taskcard-k4a-score2x2.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-k4b-verdict.md | data/taskcard-k4b-verdict.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-k5-promote.md | data/taskcard-k5-promote.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-p1-run-arms.md | data/taskcard-p1-run-arms.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-p2-score.md | data/taskcard-p2-score.md | ④ | name+slotfull(demoted,primary=decomposition.md) |

### G-think-mechanism/persona-advisor/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| OPERATIONS.md | data/OPERATIONS.md | ④ | head+slotfull(demoted,primary=standing-directives.md) |
| README.md | data/README.md | ④ | head+slotfull(demoted,primary=standing-directives.md) |
| charter.md | data/charter.md | ④ | override:head:章程=设计+slotfull(demoted,primary=standing-directives.md) |
| observation-log.md | data/observation-log.md | ④ | override:head:观察日志=产物 |
| standing-directives.md | design.md | ③ | head |

### G-think-mechanism/rsi-pilot/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| INDEX.md | （留原地） | — | INDEX 豁免 |
| decomposition.md | design.md | ③ | name |
| r3b-scores.md | data/r3b-scores.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| sm-run2-pfb-goal.md | research/sm-run2-pfb-goal.md | ② | head |
| sm-run3-g5-taskcard.md | data/sm-run3-g5-taskcard.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| sm-run3-g5-verdict.md | data/sm-run3-g5-verdict.md | ④ | name |
| sm-run4-ab-preregistration.md | data/sm-run4-ab-preregistration.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| sm-run4-run-1.md | data/sm-run4-run-1.md | ④ | override:head:run 记录 |
| sm-run4-run-2.md | data/sm-run4-run-2.md | ④ | override:head:run 记录 |
| sm-run4-run-3.md | data/sm-run4-run-3.md | ④ | override:head:run 记录 |
| sm-run4-run-4.md | data/sm-run4-run-4.md | ④ | override:head:run 记录 |
| sm-run4-run-5.md | data/sm-run4-run-5.md | ④ | override:head:run 记录 |
| sm-run4-run-6.md | data/sm-run4-run-6.md | ④ | override:head:run 记录 |
| sm-run4-scoring.md | data/sm-run4-scoring.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| sm-run5-ab-preregistration.md | data/sm-run5-ab-preregistration.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| sm-run5-ref-status.md | report.md | ⑤ | name |
| sm-run5-run-10.md | data/sm-run5-run-10.md | ④ | override:head:run 记录 |
| sm-run5-run-11.md | data/sm-run5-run-11.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| sm-run5-run-12.md | data/sm-run5-run-12.md | ④ | override:head:run 记录 |
| sm-run5-run-7.md | data/sm-run5-run-7.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| sm-run5-run-8.md | data/sm-run5-run-8.md | ④ | override:head:run 记录 |
| sm-run5-run-9.md | data/sm-run5-run-9.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| sm-run5-scoring.md | data/sm-run5-scoring.md | ④ | head+slotfull(demoted,primary=decomposition.md) |

### G-think-mechanism/think-mechanism-paper/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| GOAL.md | idea.md | ① | name |
| TASK-T4a-revision.md | data/TASK-T4a-revision.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| TASK-T4b-pilot.md | data/TASK-T4b-pilot.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| TASK-arena-review.md | data/TASK-arena-review.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| arena-review-report-raw-20261126.md | data/arena-review-report-raw-20261126.md | ④ | name |
| decomposition.md | design.md | ③ | name |

### G-think-mechanism/think-trigger/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| LEAD-COORD.md | data/LEAD-COORD.md | ④ | override:head:协调记录=产物 |
| TASK-J3a-S1-extract.md | data/TASK-J3a-S1-extract.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| TASK-J3a-S2-checks.md | data/TASK-J3a-S2-checks.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| TASK-J3a-hierarchy.md | data/TASK-J3a-hierarchy.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| TASK-T8c-ARENA-v4.md | data/TASK-T8c-ARENA-v4.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| TASK-T8c-FORMAL-RERUN-v3.md | data/TASK-T8c-FORMAL-RERUN-v3.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| TASK-T8c-FORMAL-RERUN.md | data/TASK-T8c-FORMAL-RERUN.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| TASK-T8c-FORMAL.md | data/TASK-T8c-FORMAL.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| cc-design-review-20261128.md | data/cc-design-review-20261128.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| cc-review2-injection-type-20261128.md | data/cc-review2-injection-type-20261128.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| decomposition.md | design.md | ③ | name |
| discussion-m2-design-20261128.md | data/discussion-m2-design-20261128.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| discussion-m2b-injection-type-20261128.md | data/discussion-m2b-injection-type-20261128.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| global-retrospective-20261127.md | data/global-retrospective-20261127.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| m0-general-reasoning-survey.md | research/m0-general-reasoning-survey.md | ② | name |
| m2-injection-design-20261128.md | data/m2-injection-design-20261128.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| m4-redteam-27b-20261128.md | research/m4-redteam-27b-20261128.md | ② | name |
| prediction-ledger.md | data/prediction-ledger.md | ④ | override:head:预测台账=产物 |
| preregistration.md | data/preregistration.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| stophook-experiment-observation.md | data/stophook-experiment-observation.md | ④ | head |
| task-card-grounding-audit.md | data/task-card-grounding-audit.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-gated-mech-rescan.md | data/taskcard-gated-mech-rescan.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-m2a-variance-probe.md | data/taskcard-m2a-variance-probe.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-mech-level-scan.md | data/taskcard-mech-level-scan.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-relevance-gate-150.md | data/taskcard-relevance-gate-150.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| taskcard-trigger-probe-v2.md | data/taskcard-trigger-probe-v2.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| thinking-quality-analysis-20261126.md | data/thinking-quality-analysis-20261126.md | ④ | head+slotfull(demoted,primary=decomposition.md) |
| trigger-layer-bottleneck-20261128.md | report.md | ⑤ | override:head:瓶颈诊断=分析 |
| trigger-layer-verdict-20261128.md | data/trigger-layer-verdict-20261128.md | ④ | name |
| trigger-probe-v2-design-20261128.md | data/trigger-probe-v2-design-20261128.md | ④ | name+slotfull(demoted,primary=decomposition.md) |
| trigger-probe-v2-verdict-20261128.md | data/trigger-probe-v2-verdict-20261128.md | ④ | name |

### H-spell-key/compare/

| 源（单元根） | 目标 | 段 | 判据 |
|---|---|---|---|
| CRITERIA.md | design.md | ③ | name |
| GATE-INVENTORY.md | data/GATE-INVENTORY.md | ④ | override:head:gate 清单=产物 |
| RESULT-025-v2.md | data/RESULT-025-v2.md | ④ | name |
| RESULT-025-v3-gate.md | data/RESULT-025-v3-gate.md | ④ | name |
| RESULT-025-v4-n13.md | data/RESULT-025-v4-n13.md | ④ | name |
| RESULT-025-v5-n15.md | data/RESULT-025-v5-n15.md | ④ | name |
| RESULT-025-v6-n12-calibration.md | data/RESULT-025-v6-n12-calibration.md | ④ | name |
| RESULT-025.md | data/RESULT-025.md | ④ | name |
| RESULT-03.md | data/RESULT-03.md | ④ | name |
| RESULT-n16-01.md | data/RESULT-n16-01.md | ④ | name |
| RESULT-n16-025.md | data/RESULT-n16-025.md | ④ | name |
| RESULT-n16-03.md | data/RESULT-n16-03.md | ④ | name |
| RESULT-n16-integration.md | data/RESULT-n16-integration.md | ④ | name |
| RESULT-n16-verdict.md | data/RESULT-n16-verdict.md | ④ | name |
| RESULT.md | data/RESULT.md | ④ | name |


## 范围 C：tasks/ 234 任务卡 → 所属单元 data/（脚本分组 + 抽样核验）

> 任务卡=执行指令/回执历史记录，按规格规则 4 归 data/ 段。module 归属沿用 tasks/<M>/ 天然分组；单元归属按卡内容/文件名关键词判（T53→T53-bus、t53c/deepresearch/drb→E/drb-bench、gold-replication→E/gpu-gold-tree-completion、research-agi-budget→F/agi-budget-paper、paper-t17/metacog→F/idea53-goal、taste→C/taste-boundary、think-mechanism-paper/think-trigger/autoresearch→G 对应单元）。
> 无法精确到单元的卡归 `modules/<M>/data/tasks-legacy/`（模块级 data 兜底，保留 module 归属）。00-ops 运维/元任务卡 → `modules/00-ops/data/`（新建 00-ops 单元容器）。已完成卡同样迁，不另建 archive。
> 抽样核验：D06-file-bus 12 卡→T53-bus（bus 总线线，内容核）；E02-E10 gold-replication 9 卡→gpu-gold-tree（gold 树复现线）；B09-B13 t53-drb 5 卡→E/drb-bench（DRB bench 线）；F04-F06+F12 metacog paper 线→idea53-goal。


### → modules/00-ops/data/（41 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| 00-ops/APPROVALS.md | rule |
| 00-ops/BIGDIR-review/TASK.md | rule |
| 00-ops/IDEA-review/TASK.md | rule |
| 00-ops/T-retrieval-fix-20261117.md | rule |
| 00-ops/agent-orchestration/decomposition.md | rule |
| 00-ops/agent-orchestration/executor-protocol.md | rule |
| 00-ops/agent-orchestration/receipts/T8c-Drill-plan.md | rule |
| 00-ops/agent-orchestration/s2-architecture.md | rule |
| 00-ops/agent-orchestration/s4-retro-t8c-pilot-20261126.md | rule |
| 00-ops/agent-orchestration/taskcard-realbeat-d4b.md | rule |
| 00-ops/agent-orchestration/taskcard-simbeat-d4a-r2.md | rule |
| 00-ops/agent-orchestration/taskcard-simbeat-d4a-r3.md | rule |
| 00-ops/agent-orchestration/taskcard-simbeat-d4a.md | rule |
| 00-ops/agent-orchestration/taskcard-trigger-detector-d1a.md | rule |
| 00-ops/agent-orchestration/taskcard-trigger-drill-d3.md | rule |
| 00-ops/agent-orchestration/taskcard-trigger-selftest-d1b.md | rule |
| 00-ops/agent-orchestration/taskcard-trigger-thinkround-d2.md | rule |
| 00-ops/agent-orchestration/trigger-impl-design-20261128.md | rule |
| 00-ops/agent-orchestration/verify-trigger-layer-20261128.md | rule |
| 00-ops/archive/2026-11-07-d-nine-points.md | rule |
| 00-ops/archive/bridge-report-r200.md | rule |
| 00-ops/archive/pfb-apply-midterm-plan.md | rule |
| 00-ops/archive/pfb-apply-subagent-discussion.md | rule |
| 00-ops/archive/pfb-apply-subagent-opinion.md | rule |
| 00-ops/archive/t53-night-autonomy-upgrade.md | rule |
| 00-ops/archive/t53-night-autonomy.md | rule |
| 00-ops/archive/t53-repo-restructure-plan.md | rule |
| 00-ops/archive/unattended-longrun-framework.md | rule |
| 00-ops/current-goal.md | rule |
| 00-ops/gateway-capacity-probe-r48.md | rule |
| 00-ops/goal-map-20261125.md | rule |
| 00-ops/goal-queue.md | rule |
| 00-ops/numbering-discipline-v2.md | rule |
| 00-ops/outreach/candidates.md | rule |
| 00-ops/queue-format-contract.md | rule |
| 00-ops/ralph-loop-runner.md | rule |
| 00-ops/sop-arena-review-light.md | rule |
| 00-ops/subagent-injection-protocol.md | rule |
| 00-ops/template-arena-task-brief.md | rule |
| 00-ops/workshop-automation/decomposition.md | rule |
| RENAME-MAP.md | explicit |

### → modules/A-eval-infra/data/（7 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| A-eval-infra/T-PUB-1-task.md | explicit |
| A-eval-infra/T-WKS-BENCH-task.md | explicit |
| A-eval-infra/TASK-A20-t36-hetero-q2q5.md | explicit |
| archive/receipts/arena-lit-survey-r51-failed.md | explicit |
| archive/receipts/assert-baseline-audit-r76.md | explicit |
| archive/receipts/c3-adversarial-r49.md | explicit |
| archive/receipts/lit-survey-url-audit-r76.md | explicit |

### → modules/A-eval-infra/XREF-external-reference/data/（1 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| A-eval-infra/TASK-A13-cross-judge-arena-blind.md | explicit |

### → modules/A-eval-infra/mechanical-judgment/data/（19 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| A-eval-infra/TASK-A01-rubric-judge-calibration-align.md | rule |
| A-eval-infra/TASK-A02-r5-run5-chain-replay.md | rule |
| A-eval-infra/TASK-A03-r5-second-scorer.md | rule |
| A-eval-infra/TASK-A04-judge-blindtest.md | rule |
| A-eval-infra/TASK-A05-r5audit-c4-arena-export.md | rule |
| A-eval-infra/TASK-A06-rubric-v3-full-audit.md | rule |
| A-eval-infra/TASK-A07-rv3g1-semantic-rejudge.md | rule |
| A-eval-infra/TASK-A08-g1b-family-upgrade-dual-rater.md | rule |
| A-eval-infra/TASK-A09-judge-calibration-v2.md | rule |
| A-eval-infra/TASK-A10-e3-dual-track-scoring.md | rule |
| A-eval-infra/TASK-A11-judge-dual-pilot.md | rule |
| A-eval-infra/TASK-A12-judge-dual-pilot-selfcontained.md | rule |
| A-eval-infra/TASK-A14-t8-c3v3-hetero-judge.md | rule |
| A-eval-infra/TASK-A15-t8-c3v3-hetero-judge-r270-dispatch.md | rule |
| A-eval-infra/TASK-A16-t8-c3v3-rubric-v32-replay.md | rule |
| A-eval-infra/TASK-A17-t8-c3-adversarial-check.md | rule |
| A-eval-infra/TASK-A18-t8-c3v3-adversarial-check.md | rule |
| A-eval-infra/TASK-A19-t23-stage-ablation-hetero-judge.md | rule |
| A-eval-infra/TASK-A21-t38-fullloop-hetero-judge.md | rule |

### → modules/B-pipeline-ablation/data/（1 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| archive/receipts/t8-partb-acceptance-r238.md | explicit |

### → modules/B-pipeline-ablation/optimize-T35/data/（7 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| B-pipeline-ablation/stage-ablation/optimize-T35/01-research.md | explicit |
| B-pipeline-ablation/stage-ablation/optimize-T35/02-experiment.md | explicit |
| B-pipeline-ablation/stage-ablation/optimize-T35/03-iteration.md | explicit |
| B-pipeline-ablation/stage-ablation/optimize-T35/04-review.md | explicit |
| B-pipeline-ablation/stage-ablation/optimize-T35/FINAL.md | explicit |
| B-pipeline-ablation/stage-ablation/optimize-T35/S8E-pilot-results.md | explicit |
| B-pipeline-ablation/stage-ablation/optimize-T35/goal.md | explicit |

### → modules/B-pipeline-ablation/stage-ablation/data/（61 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| B-pipeline-ablation/TASK-B01-s10-combination-arm-ablation.md | rule |
| B-pipeline-ablation/TASK-B02-s8g-generalization.md | rule |
| B-pipeline-ablation/TASK-B03-s9h-hybrid-review-loop.md | rule |
| B-pipeline-ablation/TASK-B04-t8-prompt-ablation-matrix.md | rule |
| B-pipeline-ablation/TASK-B05-t8-matrix-run-r1.md | rule |
| B-pipeline-ablation/TASK-B06-t27-n-expansion-r4r6.md | rule |
| B-pipeline-ablation/TASK-B07-t26-prompt-style-research.md | rule |
| B-pipeline-ablation/TASK-B07-t52-prompt-decomp-collision.md | rule |
| B-pipeline-ablation/TASK-B08-t28-criteria-implementation.md | rule |
| B-pipeline-ablation/TASK-B08-t53-objective-form-ablation.md | rule |
| B-pipeline-ablation/TASK-B09-t29-blank-nopua-validation.md | rule |
| B-pipeline-ablation/TASK-B10-t30-emotion-manipulation-research.md | rule |
| B-pipeline-ablation/stage-ablation/D2-judge-audit.md | rule |
| B-pipeline-ablation/stage-ablation/T-PR-17-decomp.md | rule |
| B-pipeline-ablation/stage-ablation/T-PR-17-result.md | rule |
| B-pipeline-ablation/stage-ablation/T-PR-17-task.md | rule |
| B-pipeline-ablation/stage-ablation/T26-hetero-judge-s6s7-task.md | rule |
| B-pipeline-ablation/stage-ablation/T27-paper-finalize-decomposition.md | rule |
| B-pipeline-ablation/stage-ablation/T29-report-sync-decomposition.md | rule |
| B-pipeline-ablation/stage-ablation/T30-tool-access-decomposition.md | rule |
| B-pipeline-ablation/stage-ablation/T31-source-filtering-decomposition.md | rule |
| B-pipeline-ablation/stage-ablation/T32-claim-verification-decomposition.md | rule |
| B-pipeline-ablation/stage-ablation/T38-task-card.md | rule |
| B-pipeline-ablation/stage-ablation/T54-reasoning-activation-survey.md | rule |
| B-pipeline-ablation/stage-ablation/TASK-A2A3-matched-batch.md | rule |
| B-pipeline-ablation/stage-ablation/TASK-D2-gold-skeleton-arena.md | rule |
| B-pipeline-ablation/stage-ablation/TASK-E-SYNTH-S1-curves.md | rule |
| B-pipeline-ablation/stage-ablation/TASK-E-SYNTH-S2-synthesis.md | rule |
| B-pipeline-ablation/stage-ablation/TASK-E-SYNTH-pareto.md | rule |
| B-pipeline-ablation/stage-ablation/ai-dialogue-chatgpt-l4-challenge-20261125.md | rule |
| B-pipeline-ablation/stage-ablation/budget-control-experiment-design-20261128.md | rule |
| B-pipeline-ablation/stage-ablation/claim-inventory-20261124.md | rule |
| B-pipeline-ablation/stage-ablation/compression-plan-20261124.md | rule |
| B-pipeline-ablation/stage-ablation/decomposition-T37.md | rule |
| B-pipeline-ablation/stage-ablation/decomposition-T38.md | rule |
| B-pipeline-ablation/stage-ablation/decomposition-goal-v3.md | rule |
| B-pipeline-ablation/stage-ablation/e-synth-salvage-20261126.md | rule |
| B-pipeline-ablation/stage-ablation/fix-719-r2r3-verdict.md | rule |
| B-pipeline-ablation/stage-ablation/goal-pfb-full-run.md | rule |
| B-pipeline-ablation/stage-ablation/goal-pfb-hardening-v2.md | rule |
| B-pipeline-ablation/stage-ablation/l4-audit-design-20261125.md | rule |
| B-pipeline-ablation/stage-ablation/l4-audit-regex-coverage.md | rule |
| B-pipeline-ablation/stage-ablation/l4-disambig-judgement-20261125.md | rule |
| B-pipeline-ablation/stage-ablation/l4-disambig-prereg-20261125.md | rule |
| B-pipeline-ablation/stage-ablation/new-goal-criteria-2026-11-06.md | rule |
| B-pipeline-ablation/stage-ablation/pipeline-checklist.md | rule |
| B-pipeline-ablation/stage-ablation/q9-agi-question-d1-lead-derivation-20261126.md | rule |
| B-pipeline-ablation/stage-ablation/q9-agi-question-v0.md | rule |
| B-pipeline-ablation/stage-ablation/q9-e-experiment-design-20261124.md | rule |
| B-pipeline-ablation/stage-ablation/q9-gold-skeleton-A.md | rule |
| B-pipeline-ablation/stage-ablation/q9-gold-skeleton-AB-comparison.md | rule |
| B-pipeline-ablation/stage-ablation/q9-gold-skeleton-B.md | rule |
| B-pipeline-ablation/stage-ablation/q9-gold-skeleton-arena-taskcard.md | rule |
| B-pipeline-ablation/stage-ablation/repair-loop-design-20261124.md | rule |
| B-pipeline-ablation/stage-ablation/repair-loop-diff-prep-20261124.md | rule |
| B-pipeline-ablation/stage-ablation/s0-gpu-baseline.md | rule |
| B-pipeline-ablation/stage-ablation/soc-cov-metric-discrepancy-20261116.md | rule |
| B-pipeline-ablation/stage-ablation/symbolization-prompt-draft.md | rule |
| B-pipeline-ablation/stage-ablation/v15-smoke-result.md | rule |
| B-pipeline-ablation/stage-ablation/v16-smoke-result.md | rule |
| B-pipeline-ablation/stage-ablation/v16-state-machine-design.md | rule |

### → modules/C-objective-goodhart/data/（2 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| C-objective-goodhart/TASK-C03-t52-c1c3-paired-test.md | explicit |
| C-objective-goodhart/TASK-C04-c1c3-decomposition.md | explicit |

### → modules/C-objective-goodhart/taste-boundary/data/（3 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| C-objective-goodhart/TASK-C01-tp15-text-objective-goodhart.md | explicit |
| C-objective-goodhart/TASK-C02-tp16-collision-backlog.md | explicit |
| C-objective-goodhart/TASK-C05-t53-taste-sop-decomp.md | explicit |

### → modules/D-decomp-state-machine/data/（14 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| D-decomp-state-machine/T-nat-synth-verify-20261116.md | explicit |
| D-decomp-state-machine/T-soc-arena-20261116.md | explicit |
| D-decomp-state-machine/T-soc-ckpt-team-20261116.md | explicit |
| D-decomp-state-machine/T-soc-pending77-team-20261116.md | explicit |
| D-decomp-state-machine/T-soc-upperbound-thinking-20261116.md | explicit |
| D-decomp-state-machine/decomposition.md | explicit |
| D-decomp-state-machine/fullrun-remeasure-20261126.md | explicit |
| D-decomp-state-machine/obj-inject-probe-20261126.md | explicit |
| D-decomp-state-machine/objective-inject-fix-20261126.md | explicit |
| D-decomp-state-machine/p4-caliber-fix-20261126.md | explicit |
| D-decomp-state-machine/p4-recall-fix-20261126.md | explicit |
| D-decomp-state-machine/p4-synth-probe-20261126.md | explicit |
| D-decomp-state-machine/q5-scoring-sm-mechanism-20261126.md | explicit |
| D-decomp-state-machine/variable-substitution-probe-20261126.md | explicit |

### → modules/D-decomp-state-machine/T53-bus/data/（17 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| D-decomp-state-machine/TASK-D01-t53-decomp-state-machine-main.md | explicit |
| D-decomp-state-machine/TASK-D02-t53-teamer-goal-brief.md | explicit |
| D-decomp-state-machine/TASK-D03-t53-r8-monitor-loop.md | explicit |
| D-decomp-state-machine/TASK-D04-t53-icl-mechanism-decomp.md | explicit |
| D-decomp-state-machine/TASK-D05-t53-cc-subagent-audit.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/CC-EXPERIMENTALIST-BRIEF.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/HANDOFF-2026-11-12.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/NIGHT-PROTOCOL.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/PROTOCOL.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/arena-drb-taskcard.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/cc-to-lead.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/lead-to-cc.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/lead-to-teamer.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/lead-todo.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/taste-audit-log.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/taste-audit-prompt.md | explicit |
| D-decomp-state-machine/TASK-D06-t53-file-bus/teamer-to-lead.md | explicit |

### → modules/D-decomp-state-machine/lg-pilot/data/（1 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| D-decomp-state-machine/lg-gap-retrieve-loop-20261203.md | explicit |

### → modules/E-sota-benchmark/data/（5 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| E-sota-benchmark/TASK-E11-t37-related-work-research.md | explicit |
| E-sota-benchmark/TASK-E12-t44-related-work-update.md | explicit |
| E-sota-benchmark/TASK-E13-t8-lit-research-interpretability.md | explicit |
| E-sota-benchmark/TASK-E14-t8-partb-pipeline-lit-survey.md | explicit |
| E-sota-benchmark/TASK-E15-t24-decomp-prereq-lit-survey.md | explicit |

### → modules/E-sota-benchmark/drb-bench/data/（9 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| B-pipeline-ablation/TASK-B09-t53-drb-three-arm.md | explicit |
| B-pipeline-ablation/TASK-B10-t53-drb-c-arm-design.md | explicit |
| B-pipeline-ablation/TASK-B11-t53-drb-arena-run.md | explicit |
| B-pipeline-ablation/TASK-B12-t53-deepresearch-bench-spec.md | explicit |
| B-pipeline-ablation/TASK-B13-t53c-bench-dispatch.md | explicit |
| E-sota-benchmark/TASK-E01-t53c-dr-sota-research.md | explicit |
| E-sota-benchmark/TASK-E16-t53d35-realworld-vs-analytic-arena.md | explicit |
| E-sota-benchmark/TASK-E17-t53d35-realworld-vs-analytic-decomp.md | explicit |
| E-sota-benchmark/TASK-E18-t53-longterm-vision-survey.md | explicit |

### → modules/E-sota-benchmark/gpu-gold-tree-completion/data/（9 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| E-sota-benchmark/TASK-E02-t39-gold-replication-method.md | explicit |
| E-sota-benchmark/TASK-E03-t40-gold-replication-arena.md | explicit |
| E-sota-benchmark/TASK-E04-t41-gold-replication-generalize.md | explicit |
| E-sota-benchmark/TASK-E05-t42-gold-replication-q4q5.md | explicit |
| E-sota-benchmark/TASK-E06-t43-pricing-enhanced-q3.md | explicit |
| E-sota-benchmark/TASK-E07-t48-dual-gold-construction.md | explicit |
| E-sota-benchmark/TASK-E08-t49-new-question-gold-trees.md | explicit |
| E-sota-benchmark/TASK-E09-t50-b1-gold-trees.md | explicit |
| E-sota-benchmark/TASK-E10-b1-new-questions-selection.md | explicit |

### → modules/F-theory/data/（10 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| F-theory/T-PR-16-task.md | explicit |
| F-theory/TASK-F01-v3-hardening.md | explicit |
| F-theory/TASK-F02-v3-gold-gap.md | explicit |
| F-theory/TASK-F03-v3-gold-gap-decomposition.md | explicit |
| F-theory/TASK-F07-t6-effect-verify-r1.md | explicit |
| F-theory/TASK-F08-t6-sync-verify-r1.md | explicit |
| F-theory/TASK-F09-t71-meeting-system-r1.md | explicit |
| F-theory/TASK-F10-27b-hw-costperf-stage02.md | explicit |
| F-theory/TASK-F11-r6-arena-token-optimization.md | explicit |
| F-theory/TASK-F12-r7-rule-compression.md | explicit |

### → modules/F-theory/agi-budget-paper/data/（6 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| B-pipeline-ablation/stage-ablation/decomposition-research-agi-budget.md | explicit |
| B-pipeline-ablation/stage-ablation/design-research-agi-budget.md | explicit |
| B-pipeline-ablation/stage-ablation/gpu-mainline-status-20261127.md | explicit |
| B-pipeline-ablation/stage-ablation/morning-collection-checklist-20261126.md | explicit |
| research-agi-budget/paper/t18-pernode-receipt-20261203.md | explicit |
| research-agi-budget/paper/t18-pernode-verdict-20261203.md | explicit |

### → modules/F-theory/agi-budget-paper/research/redteam-external-20261203.md/data/（1 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| research-agi-budget/paper/redteam-external-20261203.md | explicit |

### → modules/F-theory/agi-budget-paper/research/verify-t18-integration-20261203.md/data/（1 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| research-agi-budget/paper/verify-t18-integration-20261203.md | explicit |

### → modules/F-theory/idea53-goal/data/（4 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| F-theory/TASK-F04-paper-t17-section-decomposition.md | explicit |
| F-theory/TASK-F05-paper-t17-section-stage01.md | explicit |
| F-theory/TASK-F06-t46-paper-t17-section-exec.md | explicit |
| F-theory/metacog-main-conference-skeleton-20261123.md | explicit |

### → modules/G-think-mechanism/autoresearch-sm/data/（1 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| G-think-mechanism/T-arena-autoresearch-20261117.md | explicit |

### → modules/G-think-mechanism/think-mechanism-paper/data/（12 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| G-think-mechanism/think-mechanism-paper/GOAL.md | explicit |
| G-think-mechanism/think-mechanism-paper/TASK-T4a-revision.md | explicit |
| G-think-mechanism/think-mechanism-paper/TASK-T4b-pilot.md | explicit |
| G-think-mechanism/think-mechanism-paper/TASK-arena-review.md | explicit |
| G-think-mechanism/think-mechanism-paper/arena-review-report-raw-20261126.md | explicit |
| G-think-mechanism/think-mechanism-paper/decomposition.md | explicit |
| G-think-mechanism/think-mechanism-paper/draft/number-trace.md | explicit |
| G-think-mechanism/think-mechanism-paper/draft/revision-log.md | explicit |
| G-think-mechanism/think-mechanism-paper/draft/titles.md | explicit |
| G-think-mechanism/think-mechanism-paper/pilot/audit-rubric.md | explicit |
| G-think-mechanism/think-mechanism-paper/pilot/mechanism-note.md | explicit |
| G-think-mechanism/think-mechanism-paper/pilot/results.md | explicit |

### → modules/G-think-mechanism/think-trigger/data/（2 卡）

| 源（tasks/ 下） | 判据 |
|---|---|
| G-think-mechanism/think-trigger/decomposition.md | explicit |
| G-think-mechanism/think-trigger/trigger-coverage/cc-to-lead.md | explicit |


# stage-ablation 索引（T17/T22-T25）

> **数据地图（2026-12-01 起以此为准）**：实验数据产生/存放/格式/有效性全景见 `DATA-INVENTORY.md`；派发前对齐检查见 `PREFLIGHT.md`（回执 `preflight-*.md`）；仪器登记见 `oood-probe/INSTRUMENTS.md`。下方"层 1-4"为 11 月旧布局遗留，仅作历史参考。

> 1-loop 阶段消融实验：prompt 各阶段（调研/分解/核验...）对最终产出质量的影响。
> 本目录 = 单一实验项目，文件按「设计→数据→评分→报告」分层。

## 文件迁移（2026-11-19）

**所有 note/报告/调研 .md 已按主题归入 `pfb/modules/{A-F}*/research/`**（各 module 有 INDEX.md）。
本目录顶层只留导航类：DESIGN.md / README.md / INDEX.md / VERSION.md。
下方各层引用的 .md 文件新位置：

| 旧位置（本目录） | 新位置 |
|---|---|
| scoring*.md / RESCORE-V3-NOTES.md / RUBRIC-V3.3-NOTES.md / judge-v2-* / m4-anchor / rubric-v2-hardening / T23-hetero-judge-* / T23-semihetero / M7-design / competitor-survey / cellcog-max / hardware-survey / s5-sm-bench-report | `modules/A-eval-infra/research/` |
| T17-*/T22-*/G1/G5/S8B/S8E/S10-*/RESULTS-FINAL / production-final / ablation-matrix-full / ablation-prior-work-mapping / collision-snowball / novelty-scan / design-critique / gap-to-gold / scientisttwo / farm-163 / ftm-bench / nat-mc-v3 / gpu-rerun* / r14-results / t26-t30 / optimize-T35/ | `modules/B-pipeline-ablation/research/` |
| v17-hier-blowup / text-objective-goodhart / T-PR-15 / T51-priorart / s-alpha-audit / e-objective-variance | `modules/C-objective-goodhart/research/` |
| s5-pipeline-spec / s5-code-review / state-machine-comparison / t53b-test-plan / T23-gold-gap / T25 / research-hook-sop / TODO-ego-direct / qc-node-conditions / r14-* / exploration-history / sm-* / t53-milestones / longterm-vision | `modules/D-decomp-state-machine/research/` |
| paper-draft / arxiv-submission / visualization-options / SOTA 调研与榜单 | `modules/E-sota-benchmark/research/` |
| 理论调研（T54/T55/压缩-智能/激活子图） | `modules/F-theory/research/` |

版本线（v1→v19 连续）见 `VERSION.md`；编号→含义权威映射见 `modules/D-decomp-state-machine/research/exploration-history.md`。

## 层 1：设计与问题
| 文件 | 内容 |
|---|---|
| DESIGN.md | 实验总设计（臂定义 S0-S5、假设 H1-H3） |
| README.md | 快速上手（怎么跑 score.py） |
| questions/ | Q1-Q5 完整题目（Q3 已删 2026-12-01，见 oood-probe/Q3-DEPRECATED-20261201.md） |
| gold/ | Q1-Q5 gold 锚点文档（定性：规格表+常见误读+正确结论，非数值目标） |
| PREFLIGHT.md | **派发 run 前三轴对齐检查**（题面↔gold↔判官变量轴一致，Q3 事故最小修复） |

## 层 2：原始数据
| 文件 | 内容 |
|---|---|
| **raw-data-full-perdim.json** | **全量汇编（137KB）**：90 run × 6 维同源分 + arena M1 90 run + 半异源 7B 18 artifact × 6 维 + T23-v2 arm 汇总。meta 里标了每个 judge 的覆盖范围和已知缺口 |
| runs/S{0-5}-Q{1-5}-r{1-3}.json | 120 份模型产出原文（含 output_text/sources/tokens/wall_s） |
| runs/arena-judge-results.jsonl | arena 异源 judge 的 M1 逐 run 评分（90 行） |
| hetero-scores-semihetero.jsonl | Qwen2.5-7B 半异源逐维度评分（108 行 = 18 artifact × 6 维） |
| runs/hetero-judge-v2-results.json | T23-v2 arena 异源 arm-level 汇总（per-dim 69KB 明细仍在 arena workspace，push 403 未落盘） |
| runs/local-rerun-aligned.jsonl | 本地对齐重跑的 M1 |

## 层 3：评分引擎与轮次
| 文件 | 内容 |
|---|---|
| score.py | 6 维评分器（M1-M6，权重见内） |
| gates.py | 保守后检查（数字锚点/冲突/限制声明；@582ba7e 修 claim-level anchor） |
| test_gates.py | gates 单测 |
| scoring.md → scoring-v2.md → scoring-v3-gatefixed.md | 三轮评分结果迭代（v3 = gate 修复后全量 90-run） |
| cross_judge.py / cross-judge-results.json | 跨 judge 对比脚本与结果 |

## 层 4：诊断与报告
| 文件 | 内容 |
|---|---|
| **T17-stage-ablation-final-report.md** | 最终报告（设计/逐臂表/H1 判定/跨 judge 对比/局限） |
| T23-gold-gap-diagnosis.md | gold 差距诊断（为什么最高臂只有 0.58） |
| T23-hetero-judge-prompt-v2.md / T23-hetero-judge-blocker.md | 异源 judge 任务书与阻塞记录 |
| T23-semihetero-analysis.md | 半异源 7B 分析 |
| T22-r2-result.md | T22 第二轮结果 |
| T25-research-hook-v2-validation.md | 调研 hook v2.2 五题验证 |
| lit-survey/（已迁） | T24 文献调研回执（65 篇，论文 related work 底稿）→ `modules/B-pipeline-ablation/archive/legacy-lit-survey/t24-receipt.md` |
| competitor-survey.md | 竞品/bench 对标 |
| paper-draft.md | 论文草稿 |

## 当前瓶颈（2026-11-05 数据说话）
1. **M1 事实准确率（均分 0.60，拖累最大 0.100）**：27B 知识天花板——硬件细节（HBM 带宽/PCIe 代数）记错，gold 核心矛盾点（PCIe vs SXM 带宽比 1.68x）系统性漏掉。prompt 工程解决不了，换更强模型或强制查 datasheet 才有出路。
2. **M2/M5 是度量口径问题不是能力问题**：M5≈0 因为 65/90 产物正文行内无有效 URL（来源在独立 sources 字段且多为 bing 跳转链接）；M2≈0.1 因为 fact/inference 标签覆盖率≈0（模型不写标签）。gates.py 的行级锚点检测对这种输出形态天然失明，需要改成"sources 字段关联"口径再评。
3. **judge 依赖性（论文核心证据）**：同源 27B 判 H1 CONFIRMED (+0.129)，arena 异源判 REFUTED (-0.187, Q1)。同一份产物两个 judge 结论相反。
4. **数据缺口**：T23-v2 的 69KB per-dim 明细卡在 arena workspace（GitHub App token 只读），只有 arm-level 汇总落盘。
# experiments/stage-ablation 索引（2026-11-27 迁移后）
> 1-loop 阶段消融实验。2026-11-27 布局迁移（LAYOUT-Reorg）后本目录只保留：
> 状态机核心脚本（排除清单，原地不动）+ gold/ + questions/（Q9G-V1 依赖）。
> 迁移映射：`tasks/layout-reorg-mapping.json`；迁移结果：`tasks/layout-reorg-migrate-result.json`。
## 留在本目录的
| 条目 | 说明 |
| s5_state_machine.py | 状态机主脚本（--anchor-file flag, @2409c88c5） |
| ablation_harness.py / research_hook.py / q9_budget_scan_queue.sh | 核心 harness / hook / 队列脚本 |
| gold/ | Q1-Q5 + Q9 gold 骨架（Q9G-V1 依赖，不动） |
| questions/ | Q1-Q5 + Q9 题面（Q9G-V1 依赖，不动） |
| ablation-runs/runs-s5-sm-*.json（40 个） | 历史 run 产物（臂×题命名），2026-12-09 从顶层迁入；原位置留 git 跟踪 symlink 兼容层，~70 个脚本的字符串引用零改动仍解析 |
## 迁出的（指针）
| 去处 | 内容 |
| modules/D-decomp-state-machine/data/legacy-* | checkpoints/、runs-*/ 全部历史 run 数据 + spec/ + web-llm/ |
| modules/D-decomp-state-machine/scripts/ | 状态机相关 .py/.sh |
| modules/D-decomp-state-machine/reports/ | 状态机相关报告 |
| modules/A-eval-infra/{scripts,data,reports,research}/ | judge/rubric/scoring 相关（含原 INDEX.md legacy 版） |
| modules/B-pipeline-ablation/{scripts,data,reports,research,misc,legacy-*}/ | B 管线脚本/数据 + repro/ drb-pilot/ bench/ arms_new/ optimize-T35/ lit-survey/ loop-artifacts/ research/ social/ |
| modules/E-sota-benchmark/{scripts,data,reports,research,misc}/ | DRB/s10/SOTA 相关 |
| modules/F-theory/reports/ | production-final-report.md |
| archive/logs/ | 全部 .log（含原 logs/ 目录 7 文件） |
| archive/runtime-cache/ | .research-cache* 两个缓存目录 |
| tasks/B-pipeline-ablation/stage-ablation/（已解散） | 原 tasks/ 子目录（59 文件）→ 2026-12-07 归位 `modules/B-pipeline-ablation/` 五段（commit 093953ae4） |

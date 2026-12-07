# origin: ai

# A-eval-infra · module 级未归属文件登记（_shared-data）

> 2026-12-08 单元化重构：遍历本 module 全部单元 data.md 注册池（含跨 module 引用、目录级登记）后仍未被登记的 module 级原位文件。登记代替搬迁，文件不动。
> 疑似归属 = 启发式推断（单元 data.md 点名 > stem 匹配 > 文件名模式），供 Lead 裁定，非定论。

## 散文件（50 项）

| 路径 | 内容（首行摘录） | 疑似归属 |
|---|---|---|
| `research/2026-11-12-prior-art-eval-bench.md` |  评测基准与 Prompt 消融先例调研（Prior Art: Eval Benchmarks） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `research/INDEX.md` |  A-eval-infra · research 索引 | 待 Lead 裁 |
| `research/cellcog-max-survey.md` |  CellCog Max — DRB 1 Harness 结构调研（idea 46） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `research/competitor-survey.md` |  Deep Research 竞品与基准调研（对标最高水平） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `research/d26-number-provenance-proposal.md` |  Decision 26: 数字溯源检查（number-provenance check） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `research/hardware-survey-qwen-deploy.md` |  Qwen3.8-Flash-Next 部署性价比硬件调研（2026-11-03 · Lead 代查 v3） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `research/humor-contrast-metric-design.md` |  幽默反差度量与生成方案（note · 2026-11-07） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `research/multi-model-verification-survey.md` |  多模型/多 prompt 校验的独立提升效果 — 调研（2026-11-07） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `research/s5-sm-bench-report.md` |  S5 SM Bench Report — DRB Pilot（骨架，随 drb-1/2/16 出分逐题填充） | E/smt-bench-sota 或 A/s8-pilots（物理在本 module） |
| `research/scoring-v3-gatefixed.md` |  Scoring v3 — Gate-Fixed (2026-11-05) | scoring-engine（单元 data.md 已点名，扫描器漏多文件格） |
| `research/scoring-v4-m2m5fixed.md` |  Scoring v4 — M2/M5 口径修正版（2026-11-05） | scoring-engine（单元 data.md 已点名，扫描器漏多文件格） |
| `research/scoring-v4-m7.md` |  Scoring v4 — M7 建模/矛盾推理维度（全量 90-run, 2026-11-05） | scoring-engine（单元 data.md 已点名，扫描器漏多文件格） |
| `research/self-judge-noise-penalty-survey.md` |  Self-Judge "噪声惩罚"现象：文献对照与机制假设 | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `reports/INDEX.md` |  stage-ablation 索引（T17/T22-T25） | 待 Lead 裁 |
| `reports/RESCORE-V3-NOTES.md` |  V3 Full Rescore — All 61 Runs (2026-11-06) | A/scoring-engine |
| `reports/RUBRIC-V3.3-NOTES.md` |  Rubric v3.3: M1 评分逻辑修正 | A/scoring-engine |
| `reports/T0T1T2-phrasing-gradient.md` |  T0/T1/T2 措辞梯度实验设计 | B/stage-ablation（另一 sub 管辖，仅登记） |
| `reports/T17-stage-ablation-final-report.md` |  T17-Stage-Ablation 最终报告（Gate-Fixed · 2026-11-05） | B/stage-ablation（另一 sub 管辖，仅登记） |
| `reports/arxiv-submission.md` |  arXiv Submission Checklist | A/workshop-publication |
| `reports/design-critique-2026-11-08.md` |  Design Critique — G1 生产实验的设计缺陷与修正方向 | 待 Lead 裁 |
| `reports/judge-v2-preliminary.md` |  Judge v2: 深度梯度评分 — 初步结果 (2026-11-08) | judge-v2（单元 data.md 已点名，扫描器漏多文件格） |
| `reports/m4-anchor-examples.md` |  M4 (Gap Coverage) Anchor Examples — Judge Calibration | judge-v2（单元 data.md 已点名，扫描器漏多文件格） |
| `reports/phase3-comparison-report-20261119.md` |  Phase 3 完成报告 — S5 管线超过 S0（可发表消融报告） | 待 Lead 裁 |
| `reports/scoring-v4-m7.md` |  Scoring v4 — M7 建模/矛盾推理维度（全量 90-run, 2026-11-05） | scoring-engine（单元 data.md 已点名，扫描器漏多文件格） |
| `reports/scoring.md` |  Stage-Ablation Scoring | XREF-external-reference（单元 data.md 已点名，扫描器漏多文件格） |
| `data/arena-judge-s6s7-pack.json` | {"runs": {"S6-Q1-r1": {"prompt": "", "output_text": "这是一个非常经 | 待 Lead 裁 |
| `data/raw-data-full-perdim.json` | { | 待 Lead 裁 |
| `data/runs-s5-sm-gpu.json` | { | E/smt-bench-sota 或 A/s8-pilots（物理在本 module） |
| `data/s5-scores.json` | [ | E/smt-bench-sota 或 A/s8-pilots（物理在本 module） |
| `scripts/bface_score.py` |  !/usr/bin/env python3 | 待 Lead 裁 |
| `scripts/cross_judge.py` |  !/usr/bin/env python3 | 待 Lead 裁 |
| `scripts/eps-judge-discrim.sh` |  !/bin/bash | 待 Lead 裁 |
| `scripts/fixb-r3-rerun.sh` |  !/bin/bash | 待 Lead 裁 |
| `scripts/jaccard_coverage.py` |  !/usr/bin/env python3 | g9-gold-independence（单元 data.md 已点名，扫描器漏多文件格） |
| `scripts/k6k7_serial_launcher.sh` |  !/bin/zsh | 待 Lead 裁 |
| `scripts/m7_llm_judge.py` | """M7 LLM judge: 二次判定 Q3/Q4 全零是真实还是正则 miss。 | 待 Lead 裁 |
| `scripts/prod_run.py` |  !/usr/bin/env python3 | 待 Lead 裁 |
| `scripts/q6_r2_score_watch.sh` |  !/bin/bash | B/budget-scan |
| `scripts/q6_r3_final.sh` |  !/bin/bash | B/budget-scan |
| `scripts/q7_budget_scan_queue.sh` |  !/bin/bash | B/budget-scan |
| `scripts/queue-postcheck.sh` |  !/bin/bash | 待 Lead 裁 |
| `scripts/queue-verify.py` |  !/usr/bin/env python3 | 待 Lead 裁 |
| `scripts/rerun_local_aligned.py` |  !/usr/bin/env python3 | 待 Lead 裁 |
| `scripts/s3_supplement.py` | """G1 supplement: S3 arm (cross-verification) × nat,soc × 30 | s8-pilots（单元 data.md 已点名，扫描器漏多文件格） |
| `scripts/score_arena_v33.py` |  !/usr/bin/env python3 | scoring-engine（单元 data.md 已点名，扫描器漏多文件格） |
| `scripts/score_m7.py` | """M7 建模/矛盾推理维度 — 纯规则判分（不需 LLM judge） | scoring-engine（单元 data.md 已点名，扫描器漏多文件格） |
| `scripts/score_single.py` |  !/usr/bin/env python3 | scoring-engine（单元 data.md 已点名，扫描器漏多文件格） |
| `scripts/test_webllm.py` | import subprocess, json | 待 Lead 裁 |
| `scripts/tpr17_analysis.py` |  !/usr/bin/env python3 | B/tpr17 |
| `scripts/vllm-catchup.sh` |  !/bin/bash | 待 Lead 裁 |

## 未归属目录（3 项，按目录整体登记）

| 路径 | 规模 | 疑似归属 |
|---|---|---|
| `research/web-llm/` | 2 文件 | 待 Lead 裁 |
| `data/tasks-legacy/` | 9 文件 | 遗留任务卡/回执（历史派发记录，建议 Lead 裁是否整体归档） |
| `scripts/__pycache__/` | 1 文件 | 缓存垃圾（可删，未动） |

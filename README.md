# pfb (prompt-first-bench)

**Research question**: Does a structured 1-loop research pipeline (decompose → research → cross-check → plan → verify → review) improve LLM answer quality, and by how much per stage?

This repo contains the full experimental apparatus, raw data, scoring harness, and paper draft for a systematic stage-ablation study on a 27B open-weight model (Qwen3.8-27B) with no tool access.

**New here?** Start with [`demo/`](demo/) — a scoring walkthrough on one question, two arms: `python3 demo/run_demo.py` (no model needed; aggregates pre-computed scores).

## Key Results (TL;DR)

| Finding | Evidence |
|---------|----------|
| Full pipeline (S5) > bare (S0): +0.182 mean total | §4.1 of paper |
| Largest single-stage gain: decomposition (S1): +0.129 | §4.1 |
| Fuzzy prompt (S6) > bare (S0) with zero structure: +0.065 | §4.3 |
| Hybrid prompt (S7) best on data-intensive Qs: Q1=0.717, Q2=0.700 | §4.2 |
| Contradiction reasoning (M7) *degraded* by mechanical prompts | §4.4 |
| Hetero-judge confirms all orderings; local bias ≈0.15 conservative | §4.5 |

## Directory Structure

```
pfb/
├── README.md                    ← you are here
├── CLAUDE.md                    ← agent instructions (for arena/Claude sessions)
├── APPROVALS.md                 ← pending human decisions
├── litsurvey-index.md           ← 文献覆盖索引(各领域被做过多少/剩什么)
├── gap-registry.yaml            ← 全局缺口注册表(跨轮持久化)
├── loop-state.json / loop-events.md / loop-artifacts/  ← RALPH 运行时状态
│
├── modules/                     ← ★ 研究模块(按字母域 A-H 分层, 有 INDEX.md)
│   ├── IDEA-INDEX.md            ← ★ D 的 idea 全量登记(59条, 查 idea 从这进)
│   └── A-eval-infra/ B-pipeline-ablation/ C-objective-goodhart/
│       D-decomp-state-machine/ E-sota-benchmark/ F-theory/
│       G-think-mechanism/ H-spell-key/ 00-ops/
│
├── experiments/                 ← ★ 实验数据(有 INDEX.md + README)
│   ├── stage-ablation/          ← ★ MAIN EXPERIMENT (T17, 2.4G 大头)
│   │   ├── paper-draft.md       ← paper v2.0 (submission-ready draft)
│   │   ├── T17-stage-ablation-final-report.md  ← full internal report
│   │   ├── ablation_harness.py  ← experiment runner (S0-S7 arms × Q1-Q5 × r1-r3)
│   │   ├── score.py / score_m7.py  ← LLM judge / rule-based scorers
│   │   ├── gold/                ← gold answers (Q1-Q5, assertion-annotated)
│   │   └── runs/                ← raw run artifacts (JSON per arm×Q×rep)
│   └── T8-audit/ T8-lit/ T8-matrix/ rule-injection-bench/ ...
│
├── bench/                       ← benchmark 装置(非 stage-ablation)
│   ├── questions/               ← 题卡 (Q6-Q10 等)
│   ├── personal/                ← ★ 个人决策电池 (8域 gold 树+相图+脚本)
│   ├── defgate/                 ← 定义闸门机械化 (counter.py 等)
│   └── rubric-v3/               ← rubric v3.1 (frozen @ a843890)
│
├── loop/                        ← 1-loop stage definitions (00..04.5)
├── sop/                         ← operational SOPs (arena pipeline, etc.)
├── scripts/                     ← 工具脚本 (atlas 建库等)
├── tools/                       ← 辅助工具
├── tasks/                       ← 任务卡 (TASK-*.md)
├── memory/insights/             ← 探索记录
├── receipts/                    ← 验证回执 (adversarial check 等)
├── checkpoints/                 ← 状态机 checkpoint
├── knowledge-base/              ← 概念讲解 (idea53 等)
├── docs/                        ← episodes/status/style 文档
├── demo/                        ← 评分演示 (Quick Start, 离线可跑)
├── arena-prompts/               ← arena 任务卡 (batches 9-11)
├── outputs/                     ← 交付物 (idea53/outreach/T7.1 报告)
└── archive/                     ← 归档 (含 legacy-video-rendering-20261209)
```

**三个最常找的入口**：idea → `modules/IDEA-INDEX.md`；实验数据 → `experiments/INDEX.md`；个人决策电池 → `bench/personal/`。

## Quick Start: Reproduce Core Experiment

### Prerequisites

- Python 3.10+
- A 27B model served via vLLM at `localhost:8787` (or modify endpoint in harness)
- ~10 GB VRAM minimum for inference

### Run the Ablation

```bash
cd experiments/stage-ablation

# Run all arms (S0-S7) × 5 questions × 3 reps = 120 runs (~45 min)
python ablation_harness.py --all

# Or run a single arm
python ablation_harness.py --arm S7 --questions Q1,Q2

# Score results (requires judge endpoint)
python score.py --input runs/ --output /tmp/scores.json

# Score M7 (rule-based, no API needed)
python score_m7.py --input runs/
```

### Read the Results

- **Paper**: `experiments/stage-ablation/paper-draft.md` (v2.0, 28KB)
- **Internal report**: `experiments/stage-ablation/T17-stage-ablation-final-report.md` (341 lines, includes all intermediate findings)
- **Raw data**: `experiments/stage-ablation/raw-data-full-perdim.json` (90 runs, per-dimension scores)

## Experimental Design Summary

**8 arms** (cumulative S0-S5 + non-cumulative S6/S7) × **5 questions** (GPU, distributed systems, SLO, memory hierarchy, epistemology) × **3 reps** = 120 runs.

**7 scoring dimensions**: M1 fact accuracy (0.25), M2 self-assessment calibration (0.10), M3 structure (0.10), M4 gap identification (0.20), M5 source quality (0.10), M6 citation verifiability (0.10), M7 contradiction reasoning (0.15).

**Judges**: Primary = same-model (27B, confidence-capped 0.7). Hetero = arena-hosted frontier model (T26 validation).

## Status

| Component | State |
|-----------|-------|
| Paper draft | ✅ v2.0 ready (needs submission) |
| Rubric | ✅ v3.1 frozen |
| S0-S5 data | ✅ 90 runs complete |
| S6-S7 data | ✅ 30 runs complete |
| M7 scoring | ✅ rule-based, validated |
| Hetero validation | ✅ T26 complete (arena GPT-5.5) |
| arXiv upload | ⏳ pending manual login |

## Legacy Content

The legacy pixel-art video rendering code (Clawd story series, 2026-10) has been archived to `archive/legacy-video-rendering-20261209/` (2026-12-09 reorg). It is a completed deliverable preserved for reference; it is not part of the current research line. The `arena-prompts/batch{9,10,11}/` directories contain episode task cards from the same period.

## License

MIT (research use). Data and code released for reproducibility.
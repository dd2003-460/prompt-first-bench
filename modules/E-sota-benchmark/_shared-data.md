# origin: ai

# E-sota-benchmark · module 级未归属文件登记（_shared-data）

> 2026-12-08 单元化重构：遍历本 module 全部单元 data.md 注册池（含跨 module 引用、目录级登记）后仍未被登记的 module 级原位文件。登记代替搬迁，文件不动。
> 疑似归属 = 启发式推断（单元 data.md 点名 > stem 匹配 > 文件名模式），供 Lead 裁定，非定论。

## 散文件（38 项）

| 路径 | 内容（首行摘录） | 疑似归属 |
|---|---|---|
| `research/2026-11-12-prior-art-sota-systems.md` |  SOTA Deep-Research 系统调研（prior-art · 2026-11-12） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `research/INDEX.md` |  E-sota-benchmark · research 索引 | 待 Lead 裁 |
| `research/T53C-RECEIPT.md` |  T53C 回执：DeepResearch 类 agent 的 SOTA 分数表 | 待 Lead 裁 |
| `research/build-sm-bench-sota-table.py` |  !/usr/bin/env python3 | 待 Lead 裁 |
| `research/drb-leaderboard-gpt55.csv` | model,overall_score,comprehensiveness,insight,instruction_fo | 待 Lead 裁 |
| `research/drb-leaderboard-legacy.csv` | model,overall_score,comprehensiveness,insight,instruction_fo | 待 Lead 裁 |
| `research/e-block-prior-pack.md` |  E 块先验包 — 目标函数设计 + 方差感知（D 2026-11-12 指令） | C/salpha-objective（跨 module 原件在 E） |
| `research/sm-bench-sota-table.json` | { | sm-bench-sota（stem 匹配） |
| `reports/cellcog-max-survey.md` |  CellCog Max — DRB 1 Harness 结构调研（idea 46） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `reports/competitor-survey.md` |  Deep Research 竞品与基准调研（对标最高水平） | 调研线（对应单元未建，待 Lead 裁是否立单元） |
| `reports/gpu-rerun-results.md` |  gpu 新题面 run 结果落盘（无 3s/token 硬约束版，DONE @14:30） | E 侧早期 run 结果（归档线） |
| `reports/gpu-rerun2-results.md` |  gpu 新题面 run 2 结果落盘（DONE @~15:40，supersedes `gpu-rerun-resul | E 侧早期 run 结果（归档线） |
| `reports/r14-results.md` |  r14 结果落盘（structural test + 信息量语义，commit d230a64d） | E 侧早期 run 结果（归档线） |
| `reports/rubric-v2-hardening.md` |  S10 Rubric v2 — 硬指标化修订（2026-11-07） | A/s10-rubric-hardening（跨 module 副本） |
| `reports/scientisttwo-comparison.md` |  ScientistTwo vs pfb — 对比调研（2026-11-05） | E 侧早期 run 结果（归档线） |
| `data/runs-s5-sm-drb-1.json` | { | E/drb-bench |
| `data/runs-s5-sm-drb-2-reverified.json` | { | E/drb-bench |
| `data/runs-s5-sm-drb-2.json` | { | E/drb-bench |
| `data/s10-batch-1.json` | {"batch": 1, "total_batches": 5, "instructions": "You are an | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `data/s10-batch-2.json` | {"batch": 2, "total_batches": 5, "instructions": "You are an | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `data/s10-batch-3.json` | {"batch": 3, "total_batches": 5, "instructions": "You are an | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `data/s10-batch-4.json` | {"batch": 4, "total_batches": 5, "instructions": "You are an | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `data/s10-batch-5.json` | {"batch": 5, "total_batches": 5, "instructions": "You are an | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `data/s10-blind-packet-v2.json` | { | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `data/s10-blind-packet.json` | { | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `data/s10-hetero-scores-raw.json` | [ | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `data/s10-hetero-scores-v2-raw.json` | { | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `data/s10-run-summary.json` | [ | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `scripts/drb_race_judge.py` |  !/usr/bin/env python3 | E/drb-bench |
| `scripts/reverify_drb2.py` |  !/usr/bin/env python3 | E/drb-bench |
| `scripts/s10_runner.py` |  !/usr/bin/env python3 | 待 Lead 裁 |
| `scripts/score_s10.py` |  !/usr/bin/env python3 | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `scripts/score_s10_v2.py` |  !/usr/bin/env python3 | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |
| `misc/s10-battle-batch-1.txt` | You are an independent research quality evaluator. Score eac | 杂项 |
| `misc/s10-battle-batch-2.txt` | You are an independent research quality evaluator. Score eac | 杂项 |
| `misc/s10-battle-batch-3.txt` | You are an independent research quality evaluator. Score eac | 杂项 |
| `misc/s10-battle-prompt-v2.txt` |  评分任务：对 15 份 AI 调研回答打分 | 杂项 |
| `misc/s10-battle-prompt.txt` | You are an independent research quality evaluator. Score eac | 杂项 |

## 未归属目录（4 项，按目录整体登记）

| 路径 | 规模 | 疑似归属 |
|---|---|---|
| `research/deepresearch-bench/` | 2 文件 | 待 Lead 裁 |
| `data/tasks-legacy/` | 5 文件 | 遗留任务卡/回执（历史派发记录，建议 Lead 裁是否整体归档） |
| `archive/legacy-hetero-q2q5-payload/` | 4 文件 | A/t23-hetero-judge |
| `archive/legacy-s10-runs/` | 97 文件 | E 侧 S10 异族 judge 线（legacy-s10-runs 归档同源） |

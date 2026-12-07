# data · think-mechanism-paper（物理位置登记，不搬迁）
# origin: ai · 2026-12-08

## 稿件（单元根，工作正本）
- `draft/paper.tex` + `draft/paper.pdf` — 英文 LaTeX 稿件（476 行 / 8pp，commit e7c901ddc 后 0 err）
- `draft/number-trace.md` — 24 条数字→落盘文件映射表
- `draft/titles.md` — 标题候选

## 核验回执（单元根 receipts/）
- `receipts/citations-verify-20261125{,-r2,-r3}.json` — 引用核验回执（6 条实查，1 条记忆伪造风险已替换）
- `receipts/arena-review-receipt-verify-20261126.json` — arena review 回执核验（任务书 sha256/blob sha1/ID 抽验 6/6）

## 任务书与评审（单元根 data/）
- `data/TASK-T4a-revision.md` / `TASK-T4b-pilot.md` / `TASK-arena-review.md` — 任务书
- `data/arena-review-report-raw-20261126.md` — arena 评审报告原文（Q1-Q5）

## 最小 pilot（单元根 pilot/，T4b）
- `pilot/results.md` — T1-T5 模板 before/after 得分表（机械 rubric，A 3/5 vs B 5/5）
- `pilot/runs.json` / `scores.json` / `runner.log` — 原始数据与机械分
- `pilot/run_pilot.py` / `score_rubric.py` / `verify_t4b.py` / `gen_results.py` — 脚本
- `pilot/audit-rubric.md` — 机械审计 rubric（checklist 出自模板本身）
- `pilot/raw/` — 27b 原始响应

## 卡片镜像
- `data/cards/think-mechanism-paper/{draft,pilot,receipts}` — 上述文件的卡片副本（与正本同源，
  正本以上述单元根路径为准）。`data/draft/cards/`、`data/pilot/cards/` 下亦有嵌套卡片。

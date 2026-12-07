# data · think-trigger（物理位置登记，不搬迁）
# origin: ai · 2026-12-08

## 预注册与判决
- `data/preregistration.md` — T2 实验预注册（先 commit 后跑数据）
- `data/prediction-ledger.md` — 预言台账（rsi-pilot sm-run4/5 判决 #25/#26 也登在此）
- `data/trigger-layer-verdict-20261128.md` — 触发层判决
- `data/trigger-probe-v2-design-20261128.md` / `trigger-probe-v2-verdict-20261128.md` — 触发探针 v2
- `data/m2-injection-design-20261128.md` + discussion-m2/m2b 系列 — M2 注入设计讨论

## 实验产物（exp-results/，T 系列 T2b/T2c/T6/T8/T8b/T8c + J3a/J3b）
- 预注册：`prereg_{t2b,t2c,t6,t8,t8b}.md`、`t8c-preregistration.md`
- 原始输出：`raw_outputs*.json`（含 .pre-rerun/.pre-brerun 历史版本，未清理）
- 评分：`scores*.md`、`*_mech_scores.json`
- 判决：`t8c-n9-verdict-20261127.md`、`t8c-brerun-verdict-20261127.md`、`t8c-smoke-rerun-report-20261126.md` 等
- 无效 run 留痕：`invalid-runs/`（ambiguity4，含 NOTE 说明为何作废）
- 脚本：`run_exp*.py`、`eval_t8c_*.py`、`judge_gpu_mech.py`、`rubric_gpu_mech.md`

## 调研与评审
- `research/m0-general-reasoning-survey.md` — M0 调研
- `research/m4-redteam-27b-20261128.md` — M4 红队（三探针之一）
- `data/cc-design-review-20261128.md` / `cc-review2-injection-type-20261128.md` — CC 评审
- `web-llm/t4-metric-crosscheck-20261126.json` — 网页 LLM 交叉核验回执
- `data/cards/think-trigger/` — 卡片副本（decomposition + trigger-coverage）

## 注意
`exp-results/` 体量最大（T8c stages B1-B9 × 多版本），是本单元数据主体；
`raw_outputs_t8c.json.pre-*` 为重跑前备份，属正常留痕非垃圾。

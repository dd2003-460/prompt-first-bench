# data · autoresearch-sm（物理位置登记，不搬迁）
# origin: ai · 2026-12-08

## 提案与分解
- `SM-PROPOSAL.md` — 认知层状态机 v0.1 提案（commit 43c3897a4，备选 B1 的依据）
- `design.md` — 分解树 + 任务表（R1/A/C1-C4/B1/U1，全状态可查）
- `idea.md` — 一句话 + 现状盘点（三层：流程/实验执行/认知）

## 试跑（trial/，run: idea53-repro，2026-11-25）
- `trial/TRIAL-RECEIPT.md` — C3a executor 回执（重算数字表 4 平台，ALL_MATCH）
- `trial/acceptance-request.md` — 零上下文验收请求（材料清单：raw+脚本+回执）
- `trial/C3b-verdict.md` — C3b 验收判决（deterministic:lead-verify，两 phase accepted）
- `trial/idea53-theory-{flip,mi,reorder}.{py,json}` — 原理论脚本与结果
- `trial/independent_recompute.{py,json}` — 独立重写复算脚本与结果
- `trial/verify_checks.py` / `verify_results.json` — flat 对照核验（9/9 configs）
- `trial/c4/C4-THREE-DISEASES.md` — C4 三病验收（各一个可测数字）
- `trial/c4/kill-argument-verdict.md` — 核心 claim 对抗审查判决
- `trial/c4/state-copy` — 状态机状态副本（sha256 前后一致证据）

## 运行时（仓内其他位置，不在本单元）
- `pfb/tools/aris/` — C1 移植的 4 脚本 + C2 的 6 批判 prompt 模板（prompts/）
- `.aris/runs/idea53-repro{,.iterations}.json{,l}` — 状态机 run 状态 + 7 条 finding 日志

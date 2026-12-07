# data · oood-general-probe（物理位置登记，不搬迁）
# origin: ai · 2026-12-08

## ⚠️ 缺口
INDEX.md 声明 `decomposition.md` 是唯一权威时间线（立项 11-27 → R6 最终判决 12-02 →
载体错位纠正 12-03），**该文件在仓内不存在**（全仓 find 无果）。
R5a/R5e/R6 判决原文丢失，现存判决只能从 report.md（S0/S1 半判决）+ 各 taskcard 间接复原。

## 规格与审计
- `data/oood-battery-spec.md` — 6 域迁移电池规格（Q10-Q15，预注册四必要条件）
- `data/core-purity-audit.md` — 核纯度审计（域味剥离判据）
- `data/premise-audit-validation-spec.md` — 前提审计验证规格
- `data/kernel-config-split.md` — 核/config 层拆分判决（格1 负资产）
- `data/instrument-artifact-s0.md` — S0 仪器伪影记录

## 任务卡（K 系列 + P/D 系列）
- `data/taskcard-k1-strip.md`（剥离域味）/ `taskcard-k2-s1-meteorology.md`（气象域 S1）
- `data/taskcard-k3-hw3.md` / `taskcard-k4a-score2x2.md` / `taskcard-k4b-verdict.md` / `taskcard-k5-promote.md`
- `data/taskcard-p1-run-arms.md` / `taskcard-p2-score.md`
- `data/taskcard-d4-landmine.md` / `taskcard-d4r2-aluminum.md` / `taskcard-d4r3-audit.md`

## 交叉核验
- `web-llm/chatgpt-general-def.md` / `gemini-general-def.md` / `cross-check-general-def.json` — "general 定义"双 LLM 交叉
- `web-llm/glm-kernel-split.md` / `kimi-kernel-split.md` — 核/config 拆分双 LLM 交叉
- `web-llm/premise-audit-precedent-20261130.json` — 前提审计先例回执

## 判决
- `report.md` — OOD 列（气象域）三臂机械记分 + S1 vs S0 半判决

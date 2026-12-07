# data · H-spell-key（物理位置登记，不搬迁）
# origin: ai · 2026-12-08

## runs/（48 项，不含 __pycache__）
- **臂输出目录 34 个**：`arm-{spell,baseline,bare}{,-n16,-s025,-s025-n12{-gate,-newspell},-s025-n13-gate,-s025-n14,-s025-n15,-s025-n16,-s03,-s03-n16}/`
  共 116 个 run .md（find 实测）。命名 = 臂 × 阶段 × 节点 × 变体。
- **prompt 生成脚本 11 个**：`gen_stage025_prompts{,_n12{,_gate,_newspell},_n13_gate,_n14,_n15,_n16}.py`、
  `gen_stage03_prompts{,_n16}.py`、`gen_n16_opopt_prompts.py`
- **运行时 3 个**：`run_arm.py`（跑臂脚本）、`meta.json`（run 台账：时间/token/输出路径）、
  `meta.json.lock`

## 判据与结果（compare/）
- 判据实现：`compare/design.md`、`extract_signals{,_025{,_v2}}.py`、`validity_gate.py`、`apply_gate.py`
- 机械信号：`compare/signals-result{,-025{,-025-v2}}.json`、`gate-result{,-n13-gate}.json`
- **判决序列（compare/data/）**：
  - 原型：`RESULT.md`（stage01）/ `RESULT-025{,-v2,-v3-gate,-v4-n13,-v5-n15,-v6-n12-calibration}.md` / `RESULT-03.md`
  - N16：`RESULT-n16-01.md`（stage01）/ `RESULT-n16-025.md`（stage02.5）/ `RESULT-n16-03.md`（stage03）
    / `RESULT-n16-integration.md`（三关合成）/ `RESULT-n16-verdict.md`（终判）
  - 盘点：`GATE-INVENTORY.md`（PFB 全 prompt 可机械化硬规则盘点）

## 咒语与节点（key-prompts/ + nodes/ + arms/）
- `key-prompts/stage01-decompose/spell.txt` — 4 句咒语正本
- `key-prompts/stage02.5-verify/spell.txt`、`stage03-synthesize/spell{,_calibrated}.txt` — 后续阶段咒语
- `nodes/n16-opopt/` — N16 开放难题测试床（question.md 题面 / anchors.py 确定性锚点 / PLAN-n16.md 计划）
- `arms/arm-{spell,baseline,bare}/` — 各臂 prompt 成品（prompt*.txt，含 stage025/03/n16 各变体）

## 前置调研
- `research/drift-perturbation-sensitivity-20261201.md` — 表观漂移敏感性（判决=条件敏感，决定判据设计）

## ⚠️ 缺口
- `CRITERIA.md` 被 compare/data/RESULT.md 引用（"判据来源：CRITERIA.md（两轴）"）但**仓内不存在**
  （find 无果）。两轴判据实际载体 = compare/design.md + research/drift 文件，CRITERIA.md 疑似
  早期草稿未落盘或被 design.md 吸收后未更新引用。

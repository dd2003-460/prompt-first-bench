# data · autonomous-reliability（物理位置登记，不搬迁）
# origin: ai · 2026-12-08

## 机械判定层基线（T1 系列）
- `data/calibration-baseline.md` — judge 校准集 L1 机械锚点层基线（T1a+T1b，12-02）
- `data/mechanical-baseline.md` + `judge-mechanical-checks.json` — T1d judge 机械层基线（10/10 合成探针全对，FP=FN=0）
- `data/judge-calibration-candidates.md` — 校准候选短名单（v5 per-node，机械挖掘不判对错）
- `data/C13-C16-judge-quickref.md` — C13-C16 人判速览（供 D 判真值）
- `data/g08-miss-stratification.md` — T13 G08 miss 分层分析（37 节点按层级）
- `data/layer-coverage-receipt.md` — T16 阶梯计数筛查回执（含关键词表人工提取弱点声明）

## 漂移报警（T2 系列）
- `data/drift-probe-receipt{,-v2,-v3,-v4}.md` — T2/T2b 漂移探针 v1→v4（Lee-Lab 诊断试验校正层，逐字公式升级）
- `data/drift-probe-v2/` / `drift-probe-v3/` — 各版本 run 产物（judge-drift-probe-v*.py + json）

## 异族交叉核验
- `data/crossfamily-baseline.md` — C1-C12 异族独立判定（arena battle + ChatGPT + Perplexity 双通道）
- `data/battle-materials-ready.md` — battle 盲打材料
- `data/external-crossval-agent-reliability-20261202.md` — ChatGPT 外部交叉验证（长时程 agent 可靠性架构审视）

## 基础设施回执
- `data/t5-contract-receipt.md` — T5 Goal Contract 变更接受判据（schema + 回归检查薄封装 126 行）
- `data/t5-contract/` — contract-schema.json + contract_regression_check.py + 自测输出
- `data/t6-anchor-expand/` — T6 锚点扩展（judge-calibration-set-v2.json + 回执）

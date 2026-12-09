# bench/ 索引

> 评测资产层：题面 / gold / 判分尺 / 专项 bench。纯索引，内容不抄。

## 题面（统一收口）

| 目录 | 说明 |
|------|------|
| `questions/` | **全部题面唯一收口处**：Q6–Q10（硬件域）+ personal-01~08（个人决策电池） |

## gold（权威源登记 · 2026-12-09 盘点）

| 位置 | 覆盖 | 地位 |
|------|------|------|
| `rubric-v3/ablation/gold-Q{6..10}.md` | Q6–Q10 | **现行权威**：`rubric-v3/ablation/prompt-version-gold-map.json` 登记的题面↔gold 权威源，冻结 @ ed552c4（搬家会破坏冻结锚点，勿移） |
| `personal/gold/personal-0X/` | personal-01~08 | **现行权威**（个人电池，与题同目录） |
| `../experiments/stage-ablation/gold/Q{1,2,4,5,9*}.md` | Q1/Q2/Q4/Q5/Q9 旧版 | 历史实验产物（stage-ablation 时代），归档不删 |
| `../demo/gold/Q1-gold.md` | Q1 | 与 stage-ablation/gold/Q1.md 逐字节相同（2026-12-09 diff 验），demo 用拷贝 |
| `../modules/B-pipeline-ablation/gold-gpu-{formulas,units}.json` | GPU 题机器可读 gold | B 模块实验用 |
| decomp 仓 `bench/gold/`（projects/decomp） | GPU T0 | **T0 唯一 canonical GPU gold（D 12-09）**，跨仓不在 pfb 内 |

## 判分尺与专项

| 目录 | 说明 |
|------|------|
| `rubric-v3/` | 现行判分尺 v3（gold-Q* + prompt-version-gold-map.json + ablation 实验） |
| `defgate/` | 定义闸门计数器 + 校准集（defgate-mechanization goal 载体） |
| `personal/` | 个人决策电池（gold / phasediagrams / receipts / reports / scripts） |
| `r3/` | r3 批次资产 |
| `self-opt-tester/` | 自优化 tester |

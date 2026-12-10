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
| `personal/gold/` | personal-01~08（各独立子目录） | **现行权威**（个人电池，与题同目录） |
| `../experiments/stage-ablation/gold/Q{1,2,4,5,9*}.md` | Q1/Q2/Q4/Q5/Q9 旧版 | 历史实验产物（stage-ablation 时代），归档不删；Q1 此处为 canonical（demo 拷贝 2026-12-09 已删，run_demo.py 指向此处） |
| `../modules/B-pipeline-ablation/gold-gpu-{formulas,units}.json` | GPU 题机器可读 gold | B 模块实验用 |
| `gold/`（本仓 bench/gold/） | GPU T0 | **T0 唯一 canonical GPU gold**。原在 decomp 仓 bench/gold/（D 12-09 定跨仓），2026-12-10 D 指令统一迁入 pfb；decomp 侧留指针 |

## run 结果落点（2026-12-09 盘点 · 回答"跑的结果在哪"）

| 落点 | 内容 | 组织方式 |
|------|------|----------|
| `../modules/<M>/<unit>/data/` | **按 idea 组织的 run 产物**（五段之 data 段；B 模块 2.3 万 json 为主力） | idea → 五段 |
| `../experiments/stage-ablation/ablation-runs/` | 实验项目 run 产物：R01-R05 系列 + `runs-s5-sm-*.json`（40 个，命名=臂-题，如 s5-sm-q6 = S5 臂 Q6 题；2026-12-09 从顶层迁入，原位置留 symlink 兼容层，~70 个脚本引用零改动） | 臂 × 题 |
| `personal/receipts/` + `personal/gold/` | 个人电池回执与 gold | 题号 |
| `rubric-v3/ablation/` | 现行判分尺的 ablation 产物 + kappa 回执 | 尺版本 |
| `self-opt-tester/runs/` | 自优化 tester run | 批次 |
| `../outputs/` + `../checkpoints/` | 杂项输出 + 长跑 checkpoint（各 <1MB） | 扁平 |

## 判分尺与专项

| 目录 | 说明 |
|------|------|
| `rubric-v3/` | 现行判分尺 v3（gold-Q* + prompt-version-gold-map.json + ablation 实验） |
| `defgate/` | 定义闸门计数器 + 校准集（defgate-mechanization goal 载体） |
| `personal/` | 个人决策电池（gold / phasediagrams / receipts / reports / scripts） |
| `r3/` | r3 批次资产 |
| `self-opt-tester/` | 自优化 tester |

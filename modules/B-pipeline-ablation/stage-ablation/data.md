# origin: ai · 2026-12-08 · 五段补全
# data — stage-ablation（物理位置登记；脚本/历史引用硬编码，登记代替搬迁）

## 原位数据（不搬，2.4G 主实验总线）

| 位置 | 内容 | 规模/状态 |
|---|---|---|
| `experiments/stage-ablation/` | 主实验总线：harness/状态机脚本、gold/、questions/、ablation-notes/、checkpoints/、logs/ | 活跃（2.4G） |
| `experiments/stage-ablation/runs/` | 主 harness run 输出 `{ARM}-{QID}-r{N}.json`（约 999M 是 d1-gpt-researcher 克隆仓库，非实验数据） | 1.0G |
| `experiments/stage-ablation/oood-probe/` | OOD 探针全家桶：sm-*.json run 输出 + 判分输出 + mech-judge-T35(.fixed).json + INSTRUMENTS.md | 7.2M |
| `experiments/stage-ablation/ablation-notes/` | 逐 run 观察笔记（gpu_formula_r01..r08 等） | 小 |
| `experiments/stage-ablation/{INDEX.md,DATA-INVENTORY.md,VERSION.md,PREFLIGHT.md}` | 数据地图/版本线权威映射/派发前检查 | 导航 |
| `modules/D-decomp-state-machine/data/legacy-*` | checkpoints/、runs-*/ 全部历史 run 数据（11-27 布局迁移迁出） | 377M（archive 大头） |
| `modules/B-pipeline-ablation/{scripts,data,reports,research,misc}` | 11-27 布局迁移迁出的 B 管线脚本/数据/报告 | — |
| `modules/A-eval-infra/{scripts,data,reports,research}` | judge/rubric/scoring 相关 | — |
| `modules/B-pipeline-ablation/stage-ablation/data/cards/` | 本单元任务卡/回执（含 stage-ablation/ 子目录历史卡） | 只读 |

## 关键 run 锚点（T22/T24/T26/T27/T35 r1-r3）

- T35 机械 judge 收口：`experiments/stage-ablation/oood-probe/mech-judge-T35.json`（127 节点 parseable 0.9685，mech-formula-judge-v1 确定性，12-05 收口）；修正版 `mech-judge-T35-fixed.json`。
- 逐 run 笔记：`experiments/stage-ablation/ablation-notes/gpu_formula_r{01..08}.md`。
- 11-30~12-05 十几轮 run 的完整清单以 `experiments/stage-ablation/DATA-INVENTORY.md` 为准（本文件不复制清单，避免双源漂移）。

## 不搬的原因

- 脚本内路径硬编码（ablation_driver.sh / ablation_harness.py / oood-probe 判分脚本均引用 `experiments/stage-ablation/` 原位）；
- 2.4G 数据 + 215 个顶层条目，搬迁=大面积引用断裂；
- 五段约定允许 data/ 只登记物理位置（本单元 data/ 既存卡片，原位数据在此登记）。

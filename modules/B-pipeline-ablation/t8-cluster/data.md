# origin: ai · 2026-12-08 · 五段注册
# data — t8-cluster（物理位置登记；脚本/历史引用硬编码，登记代替搬迁）

## 合并判据（为何 T8 三线 + fullloop-judge-payload 归一个单元）

- 同一母任务书：TASK-B04-t8-prompt-ablation-matrix.md（Part A/B/C/D 四部分 = 四条线），已在 `modules/B-pipeline-ablation/stage-ablation/data/cards/` 注册；
- 同一指标体系（M8 三测口径从 T8-audit 传到 T8-matrix）；
- fullloop-judge-payload 是 T8-C3 fullloop 矩阵（c3-v3 runs-fullloop 生成）的判分载荷（TASK-A21），实验程序同源 ⇒ 不单独立薄单元（单文件 payload，独立五段=过度工程）。
- 若日后 fullloop 异族判分结果落盘并形成独立结论线，再从本单元拆出。

## 原位数据（不搬）

| 位置 | 内容 | 规模/状态 |
|---|---|---|
| `experiments/T8-audit/` | Part A 三卷：intermediate-rounds-audit.md（主卷，pfb 仓 loop-artifacts/stages/ 全量）+ decomp-bench-volume-B.md（decomp 仓 ablation-L1 review 审计）+ t71-meeting-volume-C.md（T7.1 会议室域） | 小，done |
| `experiments/T8-lit/` | Part B：lit-survey-pipeline-prompts.md（7 源文献，Q1-Q3）+ receipt-t8-partb.json | 小，done |
| `experiments/T8-matrix/` | Part C：design.md + runs/tselect-vfull-filecollab/（M8=1.00 scorecard）+ runs/c3-v3/（9cfg 析因全量：design/ calibration/ runs-r4..r6/ runs-fullloop/ reports/ + 30+ receipts） | 中（<100M），c3-v3 已收口（r277） |
| `experiments/fullloop-judge-payload/` | T38 载荷：fullloop-s04-payload.txt（26 份有效 4-stage S04 终稿，9 configs × 2 domains × 2 seeds，degenerate cells 剔除） | 单文件 ~100KB，pending 异族判分 |
| `modules/B-pipeline-ablation/stage-ablation/data/cards/TASK-B04-t8-prompt-ablation-matrix.md` | 母任务书 | 只读 |
| `modules/A-eval-infra/mechanical-judgment/data/cards/TASK-A{14,15,16,21}-t8-c3v3-*.md` | c3-v3/T38 派生任务卡（judge 侧） | 只读 |
| `loop-artifacts/stages/` | 各域全流程工件（T6/T7.1/T8r1/c3-v3 runs 的被审计对象） | 原位（本单元只引用不搬） |

## 不搬的原因

- c3-v3 receipts/runs 内部互相引用相对路径（design↔calibration↔runs-r*），且 loop-artifacts/stages/ 工件名被审计报告逐条点名；
- 历史叙述（audit 三卷）以 `experiments/T8-*/` 为被审计坐标，搬迁会使审计指针失效。

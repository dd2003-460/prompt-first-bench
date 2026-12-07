# origin: ai
# agi-budget-paper 单元 · data（补写 2026-12-08）

## 原位产物（本单元目录下，不搬迁）
| 组 | 文件 | 角色 |
|---|---|---|
| 收口 spec | `design.md` | claim 清单 C1-C6 + 数据溯源 + 论文结构 + 诚实边界（2026-12-03 战略拐点） |
| 论文成品 | `report/paper.tex` / `report/paper.pdf` / `report/refs.bib` / `report/Makefile` | 顶会格式论文（已编译出 PDF） |
| 分节源 | `report/_sec/01_intro..09_conclusion.tex` | 九节正文（intro/setup/3 实验/analysis/related/limitations/conclusion） |
| 判官校准 | `data/gap1-cross-judge-round1-20261203.md` | 异族判官首轮：Q9 21 叶 rubric 0/1/2 打分矩阵 + QWK |
| 任务卡 | `data/cards/`（T-PUB-1 / TASK-DECOMP-METHOD / stage-ablation） | 论文分节写作任务卡 |
| 研究卡 | `research/cards/paper/` | 论文线研究卡 |

## 外部数据源（module 级原位，硬编码路径，不搬迁）
- 预算扫描 run：`modules/B-pipeline-ablation/data/q9-budget-scan/q9-{50,150,300}-r{1,2,3}-*.json`
- 判官分数/prompt：`modules/D-decomp-state-machine/T53-bus/budget-inst-v2/web-llm/g5-{chatgpt,gemini}-q9-*.json` + `g5-prompt-q9-*.txt`
- OOD 判决：`pfb-thinkmech/tasks/oood-general-probe/`

## 素材缺口
- C1 引的 ④b inst-v2 结案（4f62e35dc）+ G6 截断对照、C4 的 E-SYNTH 后记（c4f472803）、C5 的 K4b 判决（7ac9382a5+a07f0c620）均为 commit 锚点，未逐 commit 复核，标 [待核验]。

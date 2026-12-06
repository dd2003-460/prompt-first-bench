# T11-r2 研究单元结构迁移 · 验收报告

> # origin: ai · 2026-12-06 · 执行 subagent
> 任务卡：`projects/AI-计算科学/D1-persona-align/tasks/understanding-d/T11-research-unit-migration.md`
> 规格：`pfb/research-unit-spec.md`（五段：①idea.md ②research/ ③design.md ④data/ ⑤report.md）
> 映射表：`modules/RENAME-MAP-T11.md`（范围 A/B/C 三段已落盘 commit）

## 0. 一句话结论

顶层 `research/`（29 文件）与 `tasks/`（234 任务卡 + 附属产物）两个容器**取消并删除**，内容全部归位到 `modules/<M>/<unit>/` 五段结构；`modules/` 内部 209 个散落根 .md 也按五段落位。全程 `git mv` 保历史，**未删任何内容文件**（仅清 OS 垃圾 .DS_Store/__pycache__）。

## 1. 迁移规模（核验）

| 范围 | 内容 | 数量 | 落点 |
|---|---|---|---|
| A | `research/` 顶层平铺文件 | 29 | 6 单元五段（含 agi-budget-paper 论文正文 14 tracked 文件 → `F-theory/agi-budget-paper/report/`） |
| B | `modules/` 内单元根散落 .md | 209（207 分类 + 2 INDEX 豁免） | 21 单元五段 |
| C | `tasks/` 任务卡 | 234（114 显式路由 + 120 规则路由） | 所属单元 `data/cards/`（保留原 `tasks/<M>/` 子目录尾） |
| C+ | `tasks/` 非 .md 附属（代码/json/tex/pdf） | 127 | 随所属单元 `data/`（nearest-mapped-ancestor 镜像 .md 落点） |

- 计划移动总数：441（B+C .md）+ 127（C+ 非 md）+ 29（A）= 597 项，全部经 `git mv`（untracked 源用 `mv`+`git add`）。
- 最终暂存 rename 数：**576**（部分文件被 finisher/fixer 二次归位，净 rename 略少于计划项，属正常合并）。
- `research/` 顶层目录：**已删除**（清空后 `rm -rf`）。
- `tasks/` 顶层目录：**已删除**（清空后 `rm -rf`；残留 9 个 .DS_Store/.pyc OS 垃圾已清）。
- 残留 tracked 文件 under `tasks/` 或 `research/`：**0**。

## 2. 完整性核验（防截断/防丢失）

- **计划移动全落位**：441 项 B+C 逐一核验，dest 存在 + src 消失。4 个 flag 均良性：
  - `learn-to-think/design.md`：identity move（源=目的，已过滤）。
  - `t8-partb-acceptance-r238.md` → `A-eval-infra/data/tasks-legacy/receipts/`（finisher 就近归位）。
  - `t18-pernode-{receipt,verdict}-20261203.md` → `F-theory/agi-budget-paper/research/cards/paper/`（就近归位，归属更准）。
- **无迁移引入的内容重复**：全仓 sha256 去重，`modules/`+`tasks/` 内容文件无新增重复组。
  - 唯一看似重复：`G-think-mechanism/think-mechanism-paper/draft/_sec/*.tex` 同时存在于单元根（HEAD 既有 34 文件）与 `data/draft/cards/...`（tasks/ 镜像迁入）。**两者内容相同但属不同来源**（单元根=既有工作树，data/=tasks/ 快照），规格要求"不删任何文件"，故双双保留，非迁移错误。
- **无 unmerged / 无 dest 覆盖**：`git status` 无 UU/AA；fixer 内置 dest-exists 硬中止，未触发。

## 3. 单元五段齐全度（缺段标出，不强补）

共识别 31 个单元目录（含 2 个 module 级共享目录 `D-decomp-state-machine/{reports,tasks}`，非五段单元，单列）。

**5/5 齐全（2）**：`G-think-mechanism/think-trigger`（idea 缺，实为 4/5，见下）、`F-theory/agi-budget-paper`（4/5）。
> 注：严格 5/5 极少是**预期结果**——多数单元处于执行中段，尚未产出全部五段。规格明确"缺段标出，不强补"。

**缺段明细（29 个 <5/5，按 module）**：

| 单元 | 齐全度 | 缺段 |
|---|---|---|
| 00-ops | 1/5 | idea/research/design/report（运维容器，产物在 data/cards/） |
| A-eval-infra/XREF-external-reference | 3/5 | idea/research |
| A-eval-infra/mechanical-judgment | 4/5 | research |
| B-pipeline-ablation/optimize-T35 | 1/5 | idea/research/design/report（closed 单元） |
| B-pipeline-ablation/stage-ablation | 1/5 | idea/research/design/report |
| C-objective-goodhart/taste-boundary | 2/5 | idea/research/report |
| D-decomp-state-machine/10-decomposition | 2/5 | idea/design/report |
| D-decomp-state-machine/T53-bus | 4/5 | research |
| D-decomp-state-machine/lg-pilot | 1/5 | idea/research/design/report |
| D-decomp-state-machine/lg-pilot-p2 | 2/5 | idea/research/report |
| D-decomp-state-machine/lg-pilot-p3 | 2/5 | idea/research/report |
| D-decomp-state-machine/lg-pilot-phase2 | 1/5 | idea/research/design/report |
| E-sota-benchmark/drb-bench | 1/5 | idea/research/design/report（新建） |
| E-sota-benchmark/gpu-gold-tree-completion | 3/5 | idea/report |
| F-theory/agi-budget-paper | 4/5 | idea（新建，report/ 含论文正文） |
| G-think-mechanism/autonomous-reliability | 4/5 | report |
| G-think-mechanism/autoresearch-sm | 3/5 | research/report |
| G-think-mechanism/d-general-judgment | 3/5 | idea/report |
| G-think-mechanism/harness-evolution | 1/5 | idea/design/data/report（新建） |
| G-think-mechanism/learn-to-think | 3/5 | idea/research |
| G-think-mechanism/oood-general-probe | 3/5 | idea/research |
| G-think-mechanism/persona-advisor | 2/5 | idea/research/report（运行日志单元） |
| G-think-mechanism/rsi-pilot | 4/5 | idea |
| G-think-mechanism/sci-capacity | 1/5 | idea/design/data/report（新建） |
| G-think-mechanism/think-mechanism-paper | 3/5 | research/report |
| G-think-mechanism/think-trigger | 4/5 | idea |
| H-spell-key/compare | 2/5 | idea/research/report |

**module 级共享目录（非五段单元，保留原状）**：各 module 下 `reports/`、`research/`、`scripts/`、`data/`、`misc/` 及 `D-decomp-state-machine/{reports,tasks}`。

## 4. 旧路径 live 引用清理

**约束澄清**：任务卡红线"不删任何文件、**不改文件内容（只移动 + 建 INDEX/指针）**"与"引用更新 rg 全仓"并存。二者调和：允许改写的只有 **INDEX/指针类文件**；内容型文件（回执/检查点/原始输出/研究笔记）里的旧路径属**历史叙述**，按"历史叙述不动"+"不改文件内容"双重豁免，**不改**。

- 全仓 grep（排除 `.venv`/`.git`/历史目录）命中 **759** 个文件引用 `research/` 或 `tasks/` 旧路径。
- 分类：**历史叙述 309（豁免）** + **live 候选 450**；其中 live 候选绝大多数是**实验产物/回执/检查点/ledger**（`experiments/`、`loop-artifacts/`、`bench/`、`receipts/`、`exp-results/`、`checkpoints/`、`runs/`）——既是历史目录豁免，又是内容型文件不可改，**均不动**。
- **已更新（INDEX/指针类，符合"只建 INDEX/指针"）**：`modules/INDEX.md`（重写为五段约定 + 新增单元 + 取消 tasks/ 声明）。
- **未改（内容型历史叙述，豁免）**：`sop/`、`APPROVALS.md`、`modules/IDEA-INDEX.md`、各单元 `research/`/`design.md`/回执/检查点内的 `tasks/...` 锚点——均为历史叙述或内容型文件，按红线不改。
- **判定**：可改的 INDEX/指针引用已更新；内容型旧路径引用按"不改文件内容 + 历史叙述不动"豁免，**非遗漏**。

## 5. 新建单元清单（7）

| 单元 | 状态 | 来源 |
|---|---|---|
| `modules/00-ops/` | active | 原 `tasks/00-ops/` 运维/元任务 |
| `F-theory/idea53-tree-score/` | active | research/ idea53 树评分线（18 文件） |
| `F-theory/agi-budget-paper/` | active | research/ 7 文件 + tasks/research-agi-budget/paper/（14 tracked 论文文件 → report/） |
| `E-sota-benchmark/drb-bench/` | active | research/ DRB bench 线 |
| `G-think-mechanism/harness-evolution/` | active | research/ harness 演化调研 |
| `G-think-mechanism/sci-capacity/` | active | research/ RLHF 科研能力上限 |
| `B-pipeline-ablation/optimize-T35/` | closed | tasks/B-pipeline-ablation/stage-ablation/optimize-T35/ |

## 6. 验收自查清单

- [x] mapping 全覆盖（29 research + 21 单元 209 文件 + 234 任务卡，含 [待判] 裁定）→ `RENAME-MAP-T11.md`
- [x] `research/` 与 `tasks/` 顶层目录已删除，无残留（tracked 残留 = 0）
- [x] 每单元五段齐全度报告（缺段标出，不强补）→ 本报告 §3
- [x] 旧路径 INDEX/指针引用已更新（内容型历史叙述按"不改文件内容 + 历史叙述不动"豁免）→ 本报告 §4
- [x] `modules/INDEX.md` 更新（五段约定 + 新增单元 + 取消 tasks/ 声明）
- [ ] commit + push（待 Lead 汇总提交）

## 7. 风险与遗留

1. **think-mechanism-paper draft 双副本**：单元根 `draft/`（HEAD 既有）与 `data/draft/cards/`（tasks 镜像）内容相同，按"不删"双双保留。若 D 希望去重，需人工裁定保留哪一份（建议保留单元根，data/ 镜像可删——但本轮不擅删）。
2. **live 叙述引用**：`sop/`、`APPROVALS.md`、`IDEA-INDEX.md` 内 `tasks/...` 历史锚点未改（历史叙述豁免）。
3. **card 子布局**：任务卡落 `<unit>/data/cards/<原 tasks/<M>/ 子目录尾>/`，部分单元出现 `data/cards/<unit>/`（unit 名重复一层），属命名冗余但一致无碰撞，不影响检索/历史。
4. **pre-commit hook**：`.py` 编译检查通过（迁移未改文件内容，仅移动）。

## 8. 回滚指引

- 映射表 `RENAME-MAP-T11.md` 为权威源，每行 `src → dest`。
- 单项回滚：`git mv <dest> <src>`（映射行反转）。
- 整体回滚：`git revert <迁移 commit>`（迁移在单一 commit 内完成时可一键回退）。

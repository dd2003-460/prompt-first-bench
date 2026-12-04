# Bench 实验目录结构规范（五槽位）

> origin: ai · 2026-12-04 · D 指令："按照模块-idea-时间线版本-包含（题目-gold-judge-产物-产物的判分报告）这个结构，适合所有这种实验吗"
> 回答：适合**判别型 bench**（有标准答案锚的实验）。探针/可靠性类实验无 gold 槽，用四元组骨架（条件→过程→观测→判据），不强套五槽位。

## 为什么有五槽位

bench 实验的判据被拆成正交的两部件：**gold（不变的答案锚）+ judge（可变的尺子）**。
这俩独立演进、独立校准（judge 校准 = 单独把 judge 这一格拎出来对人判真值，见 `judge-calibration.md`）。
所以 bench 的"判据"一格天然是两格，加上题目/产物/判分报告共五格。探针/可靠性实验的判据是单一整体
（一个测量脚本、一个一致性阈值），不用拆，自然四格。

## 层级结构（模块 → idea → 时间线版本 → 五槽位）

```
projects/<域>/<项目>/bench/          # 或 pfb/modules/<M>/ 下，一个 bench 实验一个目录
├── INDEX.md                         # 纯索引：本实验五槽位各在哪 + 当前有效版本
├── <T编号>-<题面slug>/              # 一个 bench 题一个目录（T 编号全局唯一）
│   ├── task.md                      # ① 题目（题面 + 数字真源，如 reference/calc.py）
│   ├── gold/                        # ② gold 树（tree.md + L0..Ln 逐层 + alt/）
│   ├── judge/                       # ③ judge（判分脚本 + 版本号 + 校准回执）
│   ├── runs/                        # ④ 产物（各臂×各 rep 的模型输出，文件名带臂+rep）
│   └── reports/                     # ⑤ 判分报告（judge 对 runs 的输出 + 聚合结论）
```

## 硬性规则

1. **五槽位并置**：一题的五个槽位在同一题目录树下，不跨仓/跨目录分裂。
   - 反例（现存结构债）：T0 题面+gold 在 `projects/decomp/bench/`，judge+runs+判分报告在
     `pfb/experiments/stage-ablation/oood-probe/`。gold 一改就要跨仓同步引用 = 每次重拆都疼。
   - 存量实验不强制搬迁（迁移走 `repo-reorg` skill），**新建 bench 题必须并置**。
2. **gold 目录命名**：多题共存时用 `gold-<topic>/`（如 `gold-model-selection/`），不用裸 `gold/`
   ——裸名第二棵 gold 进来就撞名。单题独占 bench 目录时可用 `gold/`。
3. **版本在文件名里**：runs/判分报告带臂名+rep 号+日期（`sm-t0-r5e-r1.json`、
   `mech-judge-T27-20261204.json`）。judge 多代并存时登记 `INSTRUMENTS.md`
   （VALID/DEPRECATED + 被谁取代 + 日期），不靠文件名猜辈分。
4. **INDEX.md 一行一槽位**：每槽位"当前有效版本 + 路径"，判分报告必须写明用的是哪版 judge + 哪版 gold。
   判分报告不标 judge/gold 版本 = 数字不可追溯 = 无效报告。

## 适用性判据（新实验立项时过一遍）

| 实验类型 | 有 gold 吗 | 用哪个骨架 |
|---|---|---|
| 判别型 bench（模型解题 vs 标准答案树） | 有 | 五槽位（本规范） |
| 探针（量某指标随参数档位变化） | 无 | 四元组：条件→过程→观测→判据 |
| 可靠性/校准（被测对象是 judge 本身） | 无（答案是 judge 自己的一致性） | 四元组 + 校准集 |

## 与相邻 SOP 的边界

- 本文件 = 新建 bench 实验的目录模板（事前）。
- `workspace-tidy-audit` skill = 审计现有实验是否合规（事后体检，只读）。
- `gold-tree.md` = gold 树怎么建（② 槽位内部规范）。
- `judge-calibration.md` = judge 怎么校准（③ 槽位内部规范）。
- `scoring.md` = 判分怎么跑（④→⑤ 的流程）。

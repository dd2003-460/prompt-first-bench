# origin: ai · 2026-12-01 · 实验数据产生与存放盘点

D 2026-12-01 指令："实验数据等等产生和存放也给我整理盘点一下"。
本文件 = 数据地图：哪里产生、存哪、什么格式、哪些还活着。

## 顶层平铺区清理（2026-12-15）

D 指令"按模块-idea-design-result-analysis 整理区分所有文件"。stage-ablation 顶层原 142 真实文件 + 41 个 12-09 symlink 兼容层。
本次把**数据/文档/日志/run 产物**移出平铺区（脚本保留为 design 核心，见下）：

| 类别 | 数量 | 落点 | 兼容 |
|---|---|---|---|
| 文档 .md | 27 | `docs/` | 顶层 symlink-back（脚本按 basename 引用不断） |
| run 产物 .json | 8 | `ablation-runs/` | 被脚本引用者 symlink-back |
| 原始/中间数据 .json/.txt | 42 | `data/` | 被脚本引用者 symlink-back（17 个） |
| 日志 .log | 3 | `logs/` | — |

- **脚本（62 个 .py/.sh）留在顶层** = 本实验区的 design 层核心。理由：23 个脚本裸 import 互引、28 个用 HERE 相对数据路径、4 个硬编码 stage-ablation 绝对路径、.sh driver 引用 `s5_state_machine.py`（不在平铺区）。移动会断 live q9/t53 runner + 23 条 import 链，违反最小执行。hook R3 规则本身也只拦"run 产物/散件"，不拦脚本。
- 顶层现为 62 脚本 + 3 索引（INDEX/DATA-INVENTORY/PREFLIGHT）+ 85 symlink（0 断链）。
- 回归：50 .py 全编译通过；HERE 相对数据引用经 symlink 全 resolve。

## 总览（按数据流：跑 → 判 → 汇总）

```
题面 questions/*.txt ──► harness/状态机 ──► run 输出 (*.json)
                                              │
                                              ▼
                                    判分器 ──► 判分输出 (*-pernode-v2.json 等)
                                              │
                                              ▼
                                    汇总/判决 (metrics-*.json, verdict)
```

## 一、数据存放点（6 个，按规模）

| 存放点 | 规模 | 内容 | 状态 |
|---|---|---|---|
| `pfb/experiments/stage-ablation/runs/` | 1.0G | 主 harness run 输出 `{ARM}-{QID}-r{N}.json`（output_text/sources/wall_s/tokens）。**注意：1.0G 里约 999M 是 `d1-gpt-researcher/` 克隆仓库（第三方 eval 素材），不是实验数据** | 活跃 |
| `pfb/modules/D-decomp-state-machine/` | 377M | 状态机（decomp 生产线）：`archive/legacy-checkpoints/` 331M 旧 ckpt 是大头；`lg-pilot-p2/p3/` 现役 ckpt.sqlite + journal；`research/official-rescore-20261201/` 重打分 | 活跃（archive 是历史） |
| `pfb/experiments/stage-ablation/oood-probe/` | 7.2M | OOD 探针全家桶：`sm-*.json` run 输出（结构化 nodes 格式）+ 判分输出 + 25 个 jsonl + 28 个 log + 判分/汇总脚本 + INSTRUMENTS.md | 活跃 |
| `pfb/bench/rubric-v3/ablation/` | 3.1M | rubric-v3 消融：`formal-matrix/`（正式矩阵 n=21，corr-matrix/stats/attribution）+ `pilot-matrix/`（kappa 标定）+ `gold-Q6..Q10.md` + hit-matrix + blind-eval | 已结案（正式矩阵 n21 完成） |
| `projects/decomp/bench/runs/` | 2.4M | decomp 侧：`ablation-L1/`（C0-C7 条件臂）+ `t17-generalization/` + `_arena-battle/` + `σ-baseline/` | 已结案 |
| `pfb/modules/G-think-mechanism/oood-general-probe/` | 228K | OOD 6 域电池（Q10-Q15）规划+任务卡+判决（decomposition/spec/taskcard-k1..k5/verdict）；**run 输出不在这里**，在 oood-probe/（sm-*.json）和 runs/ | 活跃 |

## 二、两种 run 输出格式（判分器吃哪种是关键）

| 格式 | 产生者 | 关键字段 | 判分器适配 |
|---|---|---|---|
| **结构化** | 状态机 runner（`run_*_sm.py`，oood-probe/） | `nodes[]`（id/level/claim/source）+ n_nodes + rounds_log | per-node judge 原生 |
| **纯文本** | `ablation_harness.py`（S0-S8 臂） | `output_text` + sources + tokens | per-node judge 2026-12-01 加了纯文本兜底（render_model_nodes fallback） |

**格式约定**：run 文件 = 单次运行全量落盘（模型原文+检索来源+耗时+token），判分输出 = 独立文件不覆盖 run。命名：run `{tag}.json`，判分 `{tag}-pernode-v2.json`。

## 三、判分/汇总输出

| 类型 | 文件模式 | 说明 |
|---|---|---|
| 逐节点判分 | `*-pernode-v2.json` | 每 gold 节点 {hit, matched_node_id, reason}，reason 落盘可诊断（当前有效仪器） |
| 扰动敏感性汇总 | `aggregate-n5-hitrates-v2.py` → json | h=5 STABLE_HIT / h=0 STABLE_MISS / 中间 FLIPPER |
| 正式矩阵统计 | `formal-matrix/formal-stats-results.json` + `corr-matrix-formal-n21.json` | rubric-v3 结案数据 |
| OOD 判决 | `oood-general-probe/` 内 verdict json + metrics-2x2.json | K4a/K4b 判决数据 |

## 四、产生链路与当前有效管线（2026-12-01 后）

```
PREFLIGHT.md 三轴检查（派发前，回执落盘）
  → ablation_harness.py run（裸臂/检索臂，纯文本 run）
   或 run_*_sm.py（状态机臂，结构化 run）
  → score_per_node_judge.py --run X --out X-pernode-v2.json（gold 默认=Q1 树）
  → aggregate-n5-hitrates-v2.py（n≥5 时扰动敏感性分类）
```

## 五、卫生问题（已识别，待 D 裁或下次顺手清）

1. `runs/d1-gpt-researcher/` 999M 第三方仓库混在实验数据目录里——应移走或 gitignore（它占满了"runs 目录"的名义）。
2. `archive/legacy-checkpoints/` 331M 旧 ckpt：历史留底，不删（红线），但可考虑压缩。
3. ckpt.sqlite 的 -wal/-shm 运行时文件：gitignore 已覆盖主路径，archive 子目录曾漏（Q3 事故同款），git 状态需定期体检（project-tidy 每日 09:00 覆盖）。
4. oood-probe/ 下 28 个 log + 25 个 jsonl 是一次性探针过程件，无索引——INSTRUMENTS.md 只登记脚本不登记数据，数据侧无对应登记表（本文件是第一个）。

## 六、与题目的对应（题 → 数据 → 判分）

| 题 | run 数据 | 判分 | 备注 |
|---|---|---|---|
| Q1 GPU | `runs/S0-Q1-r1.json`（pilot 新跑） | `oood-probe/S0-Q1-r1-pernode-v2.json`（2026-12-01 新树首判） | 唯一"可用"原题，gold 已树化 |
| Q2/Q4/Q5 | 状态机 sm-* 系列（oood-probe/） | pernode-v2 | gold 树在 decomp/bench/gold-*/ |
| Q6-Q10 | rubric-v3 formal-matrix（n=21 结案） | 结案统计 | OOD 域 |
| Q10-Q15 | sm-*（oood-probe/）+ oood-general-probe 判决 | metrics-2x2 | 6 域电池，K4b 判决已落 |
| Q3 | **无**（2026-12-01 全删，git 历史留底） | — | 域不匹配作废 |

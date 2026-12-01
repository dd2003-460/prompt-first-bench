# 仪器登记表（INSTRUMENTS）

> origin: ai · 2026-12-01
> **为什么有这张表**：本目录 58 个脚本、判分器四代并存，没有任何"哪个版本当前有效"的单一事实来源。
> 每次迭代靠文件名猜辈分，记忆一压缩就丢 → 下一轮起个新名字再写一个 = 重复造轮子。
> **规则**：新建任何判分/聚合/评分仪器前，先查本表。若目的已有 VALID 版本 → 原地改（加版本注释），不新起孪生文件。
> 废弃 = 标 DEPRECATED + 写明被谁取代 + 日期，文件保留（探索过程不删）。

## 判分器（judge / scorer）

| 目的 | 当前有效 | 状态 | 备注 |
|---|---|---|---|
| gold 覆盖判分（节点级） | `score_per_node_judge.py` | **VALID** | per-node 独立调用，噪声 8→1 节点（r4 A/B 实证）。取代 batch 判分。**2026-12-01 修三处**：①节点正则 `(?:\.\d+)?`→`(?:\.\d+)*`，三层节点（N-1.1.1）不再丢失（T0 树 16→31 节点全解析）；②纯文本 run 兜底（harness 裸臂 output_text 适配，口径=文本覆盖，与结构化口径分数不可比，重复性核验中）；③JSON 解析失败重试 3 次（此前 JUDGE_ERROR 无重试直接计 miss，Q1 实证 2/20=10% 污染覆盖率；聚合端 `aggregate-t0-v4.py` 配套剔除 JUDGE_ERROR 节点出分母）。**2026-12-01 修 no-proxy**：urllib 默认读 macOS 系统代理（ClashX 7890），localhost:8787 请求被转发到代理后挂起（CPU 0% 无数据流，v5 批 bare-r1/r2 实证卡死 7min）；改 `_NO_PROXY_OPENER=build_opener(ProxyHandler({}))` 绕过系统代理。**凡调 localhost 服务的 judge/scorer 都必须 no-proxy，否则 ClashX 开着时整批静默挂起。** |
| gold 覆盖判分（batch） | `score_gold_coverage_baseline.py` | DEPRECATED | 单遍 batch 匹配，噪声带 8 节点/27pp，节点级结论无效。历史参考。 |
| 早期覆盖判分 | `score_gold_coverage.py` | DEPRECATED | 被 _baseline 取代。 |
| 逐题判分（Q2/Q17 等） | `score_q2_bare.py` / `score_q17_bare.py` 等 | VALID（各题独立） | 按题隔离，非同一仪器代际。 |
| O3 surprisal 加权 | `o3-surprisal-weighted.py` | VALID | 依赖 per-node judge 的 p̃。 |

## 聚合器（aggregator）

| 目的 | 当前有效 | 状态 | 备注 |
|---|---|---|---|
| n=5 命中率聚合 | `aggregate-n5-hitrates-v2.py` | **VALID（通用逻辑）/ Q3 部分 DEPRECATED** | 分类逻辑（h=5/0/中间=扰动敏感性）通用；P-coverage-dilution 判决+sm-q3v2 输入随 Q3 作废（2026-12-01）。`aggregate-n5-hitrates.py`(v1, batch 格式) 已 DEPRECATED。 |

## 版本演化纪律（防再次造轮子）

1. **原地改优先**：同目的的仪器迭代，在原文件改 + 顶部加 `# vN: <date> <change>` 注释，不新起 `-v2` 孪生文件。
   （实证：judge 的 batch→per-node 是**新架构**，起新文件合理；aggregate v1→v2 只是格式适配，本应原地改却起了孪生 = 反例。）
2. **新起文件的判据**：只有"目的变了"或"架构变了"才新起文件；"格式/参数/bugfix"一律原地改。
3. **废弃必登记**：DEPRECATED 文件在本表标状态 + 被谁取代 + 日期。文件本体保留（红线：探索过程不删）。
4. **新建前查表**：写任何 score_/aggregate_/o3_ 前，先 grep 本表目的列。

## Q3 域作废（2026-12-01 D 指令）

Q3（推理基础设施/选框架）题面+gold+run 全作废，不修）。
根因：题面="选框架"(GPU 固定) vs gold 半数节点=硬件物理量 → 域不匹配，不可修。
- 作废清单：`Q3-DEPRECATED-20261201.md`
- gold 归档：`projects/decomp/bench/archive/gold-inference-infra-domain-mismatch-20261201/`
- **通用仪器（score_per_node_judge.py 等）不随 Q3 作废**，仍 VALID。

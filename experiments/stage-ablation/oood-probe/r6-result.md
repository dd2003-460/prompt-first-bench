# origin: ai · R6 结果：rework 检索环接线 + 负载函数表达对照（三臂）

日期: 2026-12-02 · 执行: sub（任务卡 `scratch/rework-retrieval-taskcard.md`）
judge: qwen3.8-27b-mtp @8787, temp=0 · 同族判官，仅相对有效

## 1. 设计（按任务卡）

同题 Q2（`q2-question.txt`，模型选型成本分解，gold 24 节点），官方 scorer
`score_gold_coverage_baseline.py --qid q2`（G13 预注册 gold_total=24，到 gold =
coverage ≥19/24 且 3 标志性节点全覆盖）。三臂：

| 臂 | 干预 | 检索口径 |
|---|---|---|
| A 基线 | 现行 rework（无检索），**复用已有 bare 产物不重跑** | webllm 关（bare 原口径） |
| B rework+检索 | rework 触发的重核验里，把 `_local_corpus_search(qid='gpu')` 命中 snippet 并入 evidence 段（srcs） | webllm 关 + 本地 corpus（term-density 重排 571317dc9） |
| C 函数表达 | 题面追加函数形式引导（roofline 式 + 参数标 assumed/measured 来源） | webllm 关，无检索（与 A 同口径） |

接线方式（卡允许实验脚本层接线，不动生产 graph025.py）：
- B: `run_q2_r6_b.py` monkeypatch `s5_state_machine.verify_node`（仅 rework 进行中
  时，用 node.search_query/claim 调 `_local_corpus_search(max_results=2, qid='gpu')`，
  命中 srcs 追加到原 srcs 尾部）+ 门控 `_rework_angle/_rework_directed`。
- C: `run_q2_r6_c.py` 仅改题面（追加 FUNC_GUIDANCE 段），SM 配置与 A 完全一致。

**卡内不一致（如实记录）**：任务卡判据行写"N-7 微架构分支 4 叶子:
Roofline/SM-TC/量化物理/多卡通信"——这是 Q3（inference-infra，2026-12-01 已作废）
的 gold 结构残留；Q2 gold（gold-model-selection，24 节点）无 N-7 微架构分支。
操作性规格（同题 Q2 + G13 Q2=24 + 官方 scorer + 三臂定义）无歧义，按 Q2 G13
口径执行，判据对照表用 Q2 的三个标志性节点（transfer_B1 / breakeven_u / license）。

## 2. 执行记录

每臂 2 reps（A 复用已有 r1/r2；B/C 各跑 r1+r2——因 A 自身 run 间方差 20.8pp
远超 ±8pp 噪声带，单 rep 无法分离信号）。

| run | 节点 | wall | rework 检索步（B） | 本地命中/空 |
|---|---|---|---|---|
| A r1 | 40 | 807.9s（历史） | — | — |
| A r2 | 40 | 416.4s（历史） | — | — |
| B r1 | 40 | 446.5s | 38 | 14 / 24 |
| B r2 | 40 | 623.6s | 52 | 20 / 32 |
| C r1 | 40 | 451.8s | — | — |
| C r2 | 40 | ~450s | — | — |

B 检索命中画像（诚实边界，与卡预期一致）：
- **命中**：硬件/部署/成本类 rework 节点 → L4 概念词典 `l4-metrics-concepts.md`、
  `roofline_verify.py`、卡规格表（h100/a100/rtx-3090/v100 等）。
- **空（degraded 步）**：per-model 基准分（HumanEval/MBPP pass@1）、API 单价——
  本地 corpus 无此内容（corpus = 硬件知识库 + D1-gpu 调研，不含模型评测/定价）。
  共 24/38（r1）、32/52（r2）步空。fallback（webllm）按卡约定本 run 不启用。

判分仪器事故（已处理，留痕）：
1. B r1 首次判分 judge 输出退化（30 条 covered 仅 9 个唯一 gold_id，N-2.2.1 被
   映射到 14 个模型节点）→ 检出后重判，得干净 14/24（无重复 gold_id）。
2. C r2 判分 thinking 链截断（16000 与 40000 max_tokens 均未出 JSON，content 空）
   → 用 `enable_thinking=False` 重判（结构化 JSON 任务不需 thinking，与
   verify_node 同款处理）。**注记：C r2 的判分设置与其他 5 个不同
   （关 thinking），跨臂绝对值比较时 C r2 仅相对有效。**

## 3. 结果（官方 scorer，G13 Q2=24）

| 臂 | rep | coverage | landmarks | to_gold | bonus |
|---|---|---|---|---|---|
| A | r1 | 18/24 = 75.0% | 1/3（license） | ✗ | 6 |
| A | r2 | 23/24 = 95.8% | 0/3 | ✗ | 2 |
| **A mean** | | **85.4%** | | | |
| B | r1 | 14/24 = 58.3% | 0/3 | ✗ | 5 |
| B | r2 | 18/24 = 75.0% | 0/3 | ✗ | 3 |
| **B mean** | | **66.7%** | | | |
| C | r1 | 19/24 = 79.2% | 0/3 | ✗ | 8 |
| C | r2 | 22/24 = 91.7% | 1/3（license） | ✗ | 3 |
| **C mean** | | **85.4%** | | | |

配对差（同 rep 序号）：B r1−A r1 = −16.7pp，B r2−A r2 = −20.8pp；
C r1−A r1 = +4.2pp，C r2−A r2 = −4.2pp。
标志性节点：transfer_B1(N-1.2) 与 breakeven_u(N-2.3) **6/6 run 全未覆盖**；
license 偶发覆盖（A r1、C r2）。

## 4. 预注册判据对照表

| 预注册判据 | 实测 | 判决 |
|---|---|---|
| B vs A Δ > ±8pp 噪声带 → 检索环有效，固化进生产 | mean Δ = **−18.8pp**（方向为负）；两配对 rep 均负（−16.7/−20.8pp） | **不成立**。检索环未带来正向增益；幅度虽超带但为负向，且落在 A 自身 run 间方差（20.8pp）之内 → 不能断言"检索有害"，只能断言"无证据表明检索改善 L4 覆盖"。**不固化进生产。** |
| C 显著高于 A → gold 口径需修 | mean Δ = **0.0pp**（配对 +4.2/−4.2 对称抵消），在噪声带内 | **被否**。"允许假设参数+来源标注"的答案形态没有换来更高覆盖分——gold 口径过严假设不成立（至少对 Q2 不成立）。 |
| 全部 ≤ 噪声带 → 负结果（L4 悬崖非检索缺失） | B 超带（负向）、C 在带内；无任何臂超 A | **实质成立（负结果）**：L4 覆盖悬崖既非检索缺失、也非答案形态问题，指向模型应用能力层（见 §5）。严格措辞：B 的负向超带使"全部≤带"的字面条件不满足，但三判据的实质结论一致——没有臂跑出正向信号。 |

## 5. 机制观察（假设级，n=2 不足以定因）

- **degraded 膨胀**：A 15/14 → B 19/26、C 25/25（degraded 节点数）。B 与 C
  都高于 A，而 C 无检索 → 不是检索特有的干净机制。两个候选解释：
  (a) B：低相关硬件 snippet（rtx-3090/v100/mac-studio，非题面候选卡）注入
  rework 重核验 evidence，验证器按"来源不支持"降档；
  (b) C：函数形式 claim 带 [assumed] 参数，验证器对无来源假设值降档。
  两者都提示：**rework 环注入的信息/形态改变了核验判定，方向偏负**——检索环
  若要转正，snippet 相关性过滤（题面候选卡白名单）是必要前置。
- **两个最决定性节点（transfer 迁移系数、breakeven u）6/6 全漏**：与 11-29
  附带信号一致（规格密度高但题特定规格定向生成缺失）——L4 悬崖的瓶颈在
  "生成题特定定量规格"，不在"有没有硬件概念可用"。

## 6. 诚实边界

- n=2 reps/臂；A 自身 run 间方差 20.8pp > 预注册 ±8pp 带（12-01 noisefloor 实测
  的 8pp 是 judge-only 噪声；本 harness 混合方差 0.000–0.208，见
  `research/idea53-judge-noisefloor-prereg-20261201.md`）→ **预注册带对本
  harness 标定偏窄**，判决为方向性结论，非统计显著结论。
- 同族判官（judge=runner 同模型），仅相对有效。
- C r2 判分用 enable_thinking=False（其余 5 个为默认 thinking），见 §2 注记。
- B 的本地检索空步（24–32/臂）= corpus 域边界（无模型评测/定价数据），按卡
  约定记 degraded 不阻塞。

## 7. 结论

> **[2026-12-03 纠正注记（D 反问: "为什么又是q2，为什么又是24个节点，之前说的30+节点的题目呢"）]**
> 本报告的载体错位：Q2（模型选型, gold 24 节点, **0 个 L4 微架构节点**）不承载 L4 悬崖现象——
> L4 悬崖在 T0（GPU 硬件成本, gold 37 节点, 6 个 L4 叶子）上测得。decomposition.md §R5 自述
> "Q2/Q3 的 24 节点 gold 无 L4 微架构层, 判据不匹配不能用", 但 R6 设计行写"判 L4 五维覆盖率"。
> 因此结论 1/3 中"L4 覆盖/ L4 悬崖非检索缺失"的表述**无效**（在未承载 L4 现象的题上测得）。
> 有效残留：rework 期注入检索 snippet 对 Q2 **整体**覆盖率无正向增益（方向负, 方差内, 仅方向性）。
> 另：R5e 已在 T0 上无检索修掉 L4 悬崖（12%→6/6 双 rep）, "L4 悬崖=检索缺失"前提本身已被削弱。
> 正确载体 = T0 × L4 五维口径的检索 vs 无检索对照（未做）。

1. **检索环无效（无正向证据，限 Q2 整体覆盖率口径）**：rework 触发时注入本地硬件 corpus snippet 不提升
   Q2 覆盖率，均值反而 −18.8pp（方差内）。不固化进生产 graph025.py。
2. **gold 口径不需要修**：函数表达+假设参数+来源标注的答案形态不改变覆盖分。
3. ~~负结果落盘：L4 悬崖非检索缺失、非答案形态问题 → 指向模型应用能力层~~
   **[作废, 见上方纠正注记]** 原表述在 Q2 上测得, 而 L4 悬崖现象在 T0; 且与 R5e 无检索修复 L4
   （12%→6/6）矛盾。与 11-29 附带信号、12-01 noisefloor 判决的"互证"关系同样作废。
4. 若后续要再攻检索环：前置条件是 snippet 相关性过滤（题面候选卡白名单）+
   ≥3 reps/臂 + 判分走多 judge 投票（noisefloor 判决），否则信号淹没在
   20.8pp 的 run 间方差里。**且载体必须是承载目标现象的题（L4 悬崖→T0, 非 Q2）。**

## 产物清单

- 脚本: `run_q2_r6_b.py`（臂 B 接线）, `run_q2_r6_c.py`（臂 C 题面）
- 臂产物: `sm-q2-r6b-r{1,2}.json`, `sm-q2-r6c-r{1,2}.json`
- 判分: `sm-q2-r6b-r{1,2}-goldcov.json`, `sm-q2-r6c-r{1,2}-goldcov.json`
  （A 基线复用 `sm-q2-bare-r{1,2}-goldcov-baseline.json`，未重跑）
- 日志: `r6b-run.log`, `r6b-run-r2.log`, `r6c-run.log`(在 r6b-run.log 尾),
  `r6c-run-r2.log`, `r6b-score.log`, `r6b-score-r2.log`, `r6c-score.log`,
  `r6c-score-r2c.log`（C r2 重判）

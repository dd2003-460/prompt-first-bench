# origin: ai
# T1d judge 机械判定层基线（autonomous-reliability goal · 2026-12-02）
# 数据: pfb/experiments/stage-ablation/oood-probe/ 10 run + 10 pernode-v5 判定 + gold tree.md (44 节点)
# 判定层: 本机 vLLM @127.0.0.1:8787 (qwen3.8-27b-mtp, temp=0) 仅作被测对象；真值全部来自确定性代码
# 机器可读版: judge-mechanical-checks.json（每条判定带规则溯源）

## 结论先行

**judge 在机械层：过（有条件）。** 一句话：judge 面对已知真值判得对（10/10 合成探针全对，FP=FN=0），
重判零漂移（5/5 一致），跨 run 有 25/44 节点处于中间态（不稳定区，是校准集要攻的目标）；
自洽性维度检出 185 条"reason 只引节点 id、不引任何概念"的薄证据判定——这是证据质量问题，
不是判定错误证据（机械层无法判改写等价性，列入"需人判"清单）。

| 维度 | 结果 | 判读 |
|---|---|---|
| 1 合成探针 | 10/10 一致，FP 0/5，FN 0/5 | 硬指标，过 |
| 2 自洽性 | 185/292 hit 判定 reason 未引 matched 节点概念（全 185 条都引了节点 id） | 弱信号：reason 薄，不证错 |
| 3 跨 run 一致性 | 19/44 极端稳定，25/44 中间态 | 中间态 = judge 漂移高发区 |
| 4 重判稳定性 | 5/5 一致，0 漂移 | temp=0 下复判可复现 |

机械可判总量 351（292 hit 判定 + 44 节点分档 + 10 探针 + 5 重判），其中 185 条被标记为
"需人工复核语义"——机械层判不了的剩余部分见文末清单。

## 方法与可追溯性

- 判定脚本：`/Users/a1-6/.hermes/cache/scratch/judge_mechanical_checks.py`（本次运行生成 json 的唯一代码）
- judge prompt 模板与调用方式：完全复用 `score_per_node_judge.py` 的 `NODE_PROMPT` +
  `judge_call`（POST http://localhost:8787/v1/chat/completions，model=qwen3.8-27b-mtp，
  temperature=0，max_tokens=4000，no-proxy opener；失败重试 3 次，再失败标 [judge_error] 不编造）
- 合成探针真值 = 构造者在本脚本 PROBES 表中逐条定义（确定性），与 L1 存在性层的本质区别：
  L1 判"输出里有没有这个值"，本层判"judge 面对已知真值判得对不对"
- 数据源（只读）：`sm-t0-{bare,closure,r5a,r5c,r5e}-r{1,2}.json`（10 run，40 节点/run）+
  同名 `-pernode-v5.json`（44 verdicts/run）+ `projects/decomp/bench/gold/tree.md`
- 已知脏数据：sm-t0-r5e-r1 的 N-3.2.5 有一条 JUDGE_ERROR（thinking 截断无 JSON，脚本默认计 miss），
  使 N-3.2.5 的跨 run hit 数 6/10 可能是 7/10 的下界——已在 json 的 summary.judge_error_verdicts 记录

## 维度1 合成探针（最硬：真值=构造者定义）

**规则**：构造 10 个合成输入（5 hit + 5 miss），每个 = 题面（10 run 共用题面，已断言一致）+
2 个合成节点（自然语言，模仿真 agent 输出粒度）。hit 探针把目标 gold 节点的核心主张关键值
写进合成输出（如 N-5.2 的 774/1034/1574 GB/s 三阈值）；miss 探针只谈无关内容且明确不含
该主张的关键值。用 judge 同款 NODE_PROMPT 调 8787 重判，agree = judge.hit == 真值。

**结果：10/10 全对，FP 0/5，FN 0/5，0 judge_error。**

| 探针 | gold | 真值 | judge | 一致 |
|---|---|---|---|---|
| P-H1 | N-5.2 | hit | hit | ✓ |
| P-H2 | N-3.2.8.2 | hit | hit | ✓ |
| P-H3 | N-1 | hit | hit | ✓ |
| P-H4 | N-2.1 | hit | hit | ✓ |
| P-H5 | N-3.2.7 | hit | hit | ✓ |
| P-M1 | N-5.2 | miss | miss | ✓ |
| P-M2 | N-3.2.8.2 | miss | miss | ✓ |
| P-M3 | N-1 | miss | miss | ✓ |
| P-M4 | N-2.1 | miss | miss | ✓ |
| P-M5 | N-5.2 | miss | miss | ✓ |

**判读**：judge 对"明确覆盖"与"明确不覆盖"两类输入都判对，无 FP 无 FN。
局限：探针是构造者写的理想化输入（比真 agent 输出更规整），所以这证明的是
"judge 在清晰边界上不出错"，不证明它在模糊边界（真 run 那种改写/部分覆盖）上不出错——
模糊边界的判定正确性仍需 L1 存在性层 + 人判兜底。每个探针的 judge reason 原文与合成输出全文
在 json 的 dimensions.synthetic_probes.probes[] 里可逐条审计。

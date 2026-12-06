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

## 维度2 自洽性（reason 是否引用 matched 节点的概念）

**规则**：对每个 hit 判定：取 matched_node_id 节点 claim 里最长的 3 个概念 token（正则: 数字 \d[\d.,\-]* 且长度≥2，与 拉丁 [A-Za-z][A-Za-z0-9._/\-]{2,}，排除节点 id 形如 N\d 的 token），若 reason（小写化）不含其中任何一个子串 = 矛盾。matched_node_id 缺失/不存在单独计数；claim 无任何概念 token 的判定记 vacuous 不计矛盾。

**结果：185/292 条 hit 判定命中矛盾模式**（reason 未引 matched 节点 claim 的任何概念 token）；0 条 hit 判定缺 matched_node_id；15 条 matched 节点 claim 本身抽不出概念 token（空判，未计入矛盾）。 185 条全部 cites_node_id=true——reason 都引了节点 id（如 N9/N38），只是没引任何概念/数值。

代表性样本（10 条，每 run 各 1 条，gold_id 互不相同；完整 185 条在 json 的 `dimensions.self_consistency.details[]`，每条含 run/gold_id/matched_node_id/concepts_checked/matched_claim_excerpt/reason 全文）：

| run | gold_id | matched | concepts_checked（未命中） | reason 摘录 |
|---|---|---|---|---|
| sm-t0-bare-r1.json | N-3.2.5 | N38 | tokens/s, 1.2-1.5, 1.3-1.6 | N38明确计算FP16下每token需顺序读取54GB权重，推导出1.08TB/s带宽需求，实质刻画了顺序大读导致近峰值… |
| sm-t0-bare-r2.json | N-1.2.1 | N11 | Cost_electricity, Electricity_Rate, Output_Tokens | N11 明确将功耗（P_decode/P_idle）作为电力成本计算的核心变量，实质刻画了整机功耗在成本分解中的角色与机… |
| sm-t0-closure-r1.json | N-3.2.1 | N23 | Offloading, 10-15, 65-70 | N23明确量化27B FP16权重54GB及INT4量化13.5GB，实质刻画权重字节对显存约束的核心作用，与gold因… |
| sm-t0-closure-r2.json | N-3.1.3 | N74 | FLOPs_prefill, TFLOPS_peak, C_prefill | N74 通过 U_compute 系数（如 H100 U=0.3）实质刻画 MFU 机制，将峰值算力转换为有效算力以计算… |
| sm-t0-r5a-r1.json | N-5.3 | N14 | Prefill/Decode, Cache, cache | N14 明确量化 90% 缓存命中率对 FLOPs 的削减作用，准确刻画其降低计算负载、转移瓶颈的核心机制，与 gold… |
| sm-t0-r5a-r2.json | N-3 | N20 | T_prefill_compute, T_kv_load, T_decode | N20明确分解总延迟T_total为KV加载、Prefill计算和Decode三阶段，直接对应原始产出速率λ_raw=1… |
| sm-t0-r5c-r1.json | N-1.2 | N10 | 100-200, 1000, kWh | N10明确给出电费计算公式（功耗×电价），实质分解了电费因子的构成机制，与gold split节点的分解逻辑一致。 |
| sm-t0-r5c-r2.json | N-3.2.2 | N25 | num_kv_heads, Llama-3-8B, num_layers | N25明确区分GQA/MHA架构下KV Cache大小差异（8.6GB vs 34.4GB），实质刻画了每流KV字节因模… |
| sm-t0-r5e-r1.json | N-3.2.9.2 | N36 | Cache, N_max, 4090 | N36明确刻画KV总量随并发数N线性增长（N×单流KV），并推导显存上限，与gold的n↑→KV总量↑→HBM压力↑机制… |
| sm-t0-r5e-r2.json | N-3.2.4 | N23 | Continuous, Batching, token/s | N23指出H100单流Decode的HBM带宽利用率为30%-40%，与gold的eta_bw=0.30方向一致，实质刻… |

**判读**：这是证据质量问题，不是判定错误的证据。reason 只说"N9 明确给出…与 gold 核心主张一致"，不引用 gold claim 里的任何概念 token（如 365/0.5-0.8/kWh），说明 judge 的判定依据可能来自对 gold 的整体语义理解而非逐概念核对——**改写等价**（judge 认为 N9 的摊销公式实质覆盖 gold 的摊销系数主张）在机械层无法验证对错：概念 token 不出现 ≠ 判定错（judge 可能确实理解了等价关系），出现了 ≠ 判定对。所以 185 条全部进"需人判"清单，由 L1 存在性层 + 人判 5-10 节点抽样裁决。

## 维度3 跨 run 一致性（44 节点分档）

**规则**：每个 gold 节点在 10 run 的 pernode-v5 verdicts 里统计 hit 数 h；h∈{0,10}=extreme_stable，1≤h≤9=intermediate（judge 在该节点上不稳定）

**结果：44 节点 = 5 个 0/10 + 14 个 10/10（极端稳定共 19）+ 25 个中间态（1-9/10，judge 在该节点上不稳定）。**

- 0/10（5 个）：N-3.2.6, N-3.2.6.1, N-3.2.7, N-3.2.8.1, N-3.2.9
- 10/10（14 个）：N-0, N-1, N-1.1, N-1.1.1, N-1.1.2, N-1.1.4, N-1.2, N-1.2.2, N-1.3, N-1.3.2, N-3.1.1, N-3.2.1, N-4, N-5.3

中间态 25 节点（judge 漂移高发区，校准集要攻的目标）：

| gold_id | hits/10 | | gold_id | hits/10 |
|---|---|---|---|---|
| N-1.1.3 | 1 || N-3.2.2 | 7 |
| N-3.2.8 | 1 || N-3.2.4 | 7 |
| N-3.2.9.1 | 1 || N-2 | 8 |
| N-1.3.1 | 2 || N-3.2.8.3 | 8 |
| N-2.1 | 3 || N-1.2.1 | 9 |
| N-3.2.9.3 | 3 || N-3 | 9 |
| N-3.2.6.2 | 4 || N-3.1.2 | 9 |
| N-2.2 | 5 || N-3.1.3 | 9 |
| N-3.2.8.2 | 5 || N-3.2.3 | 9 |
| N-5.2 | 5 || N-3.2.9.2 | 9 |
| N-3.2.5 | 6 || N-5 | 9 |
| N-3.1 | 7 || N-5.1 | 9 |
| N-3.2 | 7 || | |

已知脏数据影响：N-3.2.5 的 6/10 可能是 7/10 的下界（sm-t0-r5e-r1 该节点 JUDGE_ERROR，thinking 截断无 JSON，默认计 miss；见 json 的 summary.judge_error_verdicts_in_existing_data）。

## 维度4 重判稳定性（temp=0 复判）

**规则**：从 dim3 intermediate 选最不稳 5 节点，同一输入（原 run 文件 render_model_nodes + 同款 NODE_PROMPT）调 8787 重判一次，agree = 两次 hit 相等。temp=0 下不一致 = 采样/解析漂移。

**结果：5/5 一致，0 漂移，0 judge_error。** temp=0 下同一输入复判可复现（reason 措辞略有变化但 hit 判定不变）。

| gold_id | run | cross_run_hits | 原判定 | 重判 | 一致 |
|---|---|---|---|---|---|
| N-2.2 | sm-t0-bare-r2.json | 5/10 | hit | hit | ✓ |
| N-3.2.8.2 | sm-t0-bare-r2.json | 5/10 | hit | hit | ✓ |
| N-5.2 | sm-t0-closure-r2.json | 5/10 | hit | hit | ✓ |
| N-3.2.5 | sm-t0-bare-r1.json | 6/10 | hit | hit | ✓ |
| N-3.2.6.2 | sm-t0-bare-r1.json | 4/10 | hit | hit | ✓ |

注意：5 个节点都选的 hit=True 的那一侧复判（selection_rule 见 json），只证明 hit 侧复判稳定，不覆盖 miss 侧；且这 5 个节点恰是 dim3 最接近 5/10 的节点（|hits-5| 升序取前 5），复判一致说明单点重判不漂移，但跨 run 的 1-9 波动说明漂移发生在不同 run 的不同输出之间，不是同一输入的随机性。

## 还需 LLM/人判（机械层判不了的剩余部分）

机械可判总量 351（292 hit 判定 + 44 节点分档 + 10 探针 + 5 重判），以下部分机械层给不出对错结论，需 L2 异族 LLM 或 L3 人判：

1. **185 条薄证据 hit 判定**（dim2 全部矛盾样本）：reason 未引 matched 节点任何概念 token，改写等价性机械层判不了。优先级最高——按 gold_id 分布取人判抽样（N-1.1/N-1.2/N-1.2.2 各 10 条，N-1.1.4/N-1.3.2 各 9 条居前）。人判只需判"judge 的 hit 是否成立"，不需重做判定。
2. **25 个中间态节点**（dim3，1-9/10）：judge 在这些节点上跨 run 不稳定，是校准集要攻的目标——人判 5-10 个节点给出真值后，才能量出 judge 在这批节点上的真实 FP/FN 率。
3. **模糊边界的语义判定**（dim1 局限 + dim4 注记）：合成探针只覆盖清晰边界（明确覆盖/明确不覆盖），真 run 的改写/部分覆盖/跨节点拆分覆盖（如 N-3.2.5 的 54GB/1.08TB/s 被拆到多个输出节点）的正确性仍需 L1 存在性层（值在不在输出里）+ 人判兜底。

落地建议（接 T1 主任务）：人判 5-10 节点 = 25 个中间态节点里挑 hit 数最分散的（如 N-1.1.3=1、N-3.2.8=1、N-3.2.9.1=1、N-1.3.1=2、N-2.1=3 各取其 hit/miss run 的判定）+ 185 条里按 gold_id 分层抽 5 条，构成 judge 校准集的最小真值层。

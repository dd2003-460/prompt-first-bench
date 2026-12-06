# T16 机械层：阶梯计数筛查（layer coverage probe）— 一致性回执
# origin: ai

> **已知弱点（必须声明）**：`keyword-table.json` 的 37 条关键词由 sub（本 agent）从 gold claim 文本**人工提取**，未经 D 审。
> 选词偏差直接决定假阳性/假阴性清单——**FP 清单就是这张表的审计面**（泛词污染证据），FN 清单是关键词选窄的证据。
> 本回执所有数字均由 `layer_coverage_probe.py` 跑 3 臂 stdout/JSON 实取，**无手写数字**。

## 方法（3 行）
1. 机械在场判定：对每个 gold 节点，其任一关键词在 run 全文（所有节点 claim+evidence 拼接，大小写不敏感；ASCII 词用词边界）出现 → present。
2. 真值：goldcov per-node 判分归一化成 `{gold_id: bool}`（bare/r5e 取 `covered_nodes` 集合；prod 取 `verdicts[].hit`）。
3. 混淆矩阵以 goldcov 为基准（positive=hit），机械在场为预测（positive=present）；一致率=(TP+TN)/37。

**判据（预注册）**：L3/L4 一致率 ≥ 75% **且** 假阳性率(FP/37) < 20% → 筛查可用（低分升级 per-node 复核）；否则回退全 per-node。

## ① 每臂每层机械在场覆盖率

| 层 | 节点数 | bare | r5e | prod |
|---|---|---|---|---|
| L1 | 6 | 5/6 (83.3%) | 5/6 (83.3%) | 5/6 (83.3%) |
| L2 | 10 | 9/10 (90.0%) | 10/10 (100.0%) | 9/10 (90.0%) |
| L3 | 15 | 10/15 (66.7%) | 11/15 (73.3%) | 11/15 (73.3%) |
| L4 | 6 | 0/6 (0.0%) | 5/6 (83.3%) | 6/6 (100.0%) |
| ALL | 37 | 24/37 (64.9%) | 31/37 (83.8%) | 31/37 (83.8%) |

> 机械在场覆盖率 ≠ 判分一致率：前者只数"关键词在不在"，后者还要和 per-node 判分对齐。

## ② 每臂混淆矩阵 + 一致率（机械在场 vs goldcov per-node）

**总体**

| 臂 | TP | FP | FN | TN | 一致率 | L3/L4 一致率 | 假阳性率 |
|---|---|---|---|---|---|---|---|
| bare | 21 | 3 | 3 | 10 | 83.8% (31/37) | 81.0% (17/21) | 8.1% |
| r5e | 28 | 3 | 3 | 3 | 83.8% (31/37) | 85.7% (18/21) | 8.1% |
| prod | 20 | 11 | 5 | 1 | 56.8% (21/37) | 61.9% (13/21) | 29.7% |

**分层一致率**（每层 TP/FP/FN/TN 与一致率）

| 层 | 节点数 | bare 一致率 | r5e 一致率 | prod 一致率 |
|---|---|---|---|---|
| L1 | 6 | 83.3% (5/6) | 83.3% (5/6) | 50.0% (3/6) |
| L2 | 10 | 90.0% (9/10) | 80.0% (8/10) | 50.0% (5/10) |
| L3 | 15 | 73.3% (11/15) | 86.7% (13/15) | 60.0% (9/15) |
| L4 | 6 | 100.0% (6/6) | 83.3% (5/6) | 66.7% (4/6) |

**分层混淆矩阵明细**

*bare*：

| 层 | TP | FP | FN | TN | 一致率 |
|---|---|---|---|---|---|
| L1 | 5 | 0 | 1 | 0 | 83.3% |
| L2 | 8 | 1 | 0 | 1 | 90.0% |
| L3 | 8 | 2 | 2 | 3 | 73.3% |
| L4 | 0 | 0 | 0 | 6 | 100.0% |

*r5e*：

| 层 | TP | FP | FN | TN | 一致率 |
|---|---|---|---|---|---|
| L1 | 5 | 0 | 1 | 0 | 83.3% |
| L2 | 8 | 2 | 0 | 0 | 80.0% |
| L3 | 10 | 1 | 1 | 3 | 86.7% |
| L4 | 5 | 0 | 1 | 0 | 83.3% |

*prod*：

| 层 | TP | FP | FN | TN | 一致率 |
|---|---|---|---|---|---|
| L1 | 3 | 2 | 1 | 0 | 50.0% |
| L2 | 5 | 4 | 1 | 0 | 50.0% |
| L3 | 8 | 3 | 3 | 1 | 60.0% |
| L4 | 4 | 2 | 0 | 0 | 66.7% |

## ③ 假阳性清单（机械判 hit / per-node 判 miss = 泛词污染证据）

这些是关键词表过宽、被泛词污染的节点——审计面。

| 臂 | 节点 | 层 | 命中关键词(表中) |
|---|---|---|---|
| bare | N-1.3.2 | L3 | 卡价, gpu price, 设备单价 |
| bare | N-2.2 | L2 | 调度效率, scheduling, 调度开销, 调度气泡 |
| bare | N-3.1.3 | L3 | MFU, 算力利用效率, model FLOPs utilization, 算力利用率 |
| r5e | N-1.3 | L2 | 故障损耗, 硬件故障, failure, 故障成本 |
| r5e | N-1.3.2 | L3 | 卡价, gpu price, 设备单价 |
| r5e | N-2.2 | L2 | 调度效率, scheduling, 调度开销, 调度气泡 |
| prod | N-2 | L1 | 时间利用率, 有效利用率, utilization |
| prod | N-2.1 | L2 | 占空比, duty cycle, 业务负载, 负载曲线 |
| prod | N-2.2 | L2 | 调度效率, scheduling, 调度开销, 调度气泡 |
| prod | N-3 | L1 | 原始吞吐率, 产出速率, throughput, task/h |
| prod | N-3.1 | L2 | prefill 时间, prefill 耗时, prefill 阶段, prefill time |
| prod | N-3.1.3 | L3 | MFU, 算力利用效率, model FLOPs utilization, 算力利用率 |
| prod | N-3.1.3.1 | L4 | occupancy, sm occupancy, active warps, warps_active |
| prod | N-3.2 | L2 | decode 时间, decode 耗时, decode 阶段, decode time |
| prod | N-3.2.2 | L3 | 单流 KV, kv per stream, 每流 KV, kv 字节 |
| prod | N-3.2.4 | L3 | 有效带宽, effective bandwidth, eta_bw, η_bw |
| prod | N-3.2.4.2 | L4 | l2 命中, l2 hit, l2 cache, l2 缓存 |

## ④ 假阴性清单（机械判 miss / per-node 判 hit = 关键词选窄证据）

| 臂 | 节点 | 层 | 表中关键词(均漏) |
|---|---|---|---|
| bare | N-1 | L1 | 每小时成本, hourly cost, c_hour, 持有成本 |
| bare | N-1.1.2 | L3 | 主机价, host price, 整机价格, 服务器价格 |
| bare | N-3.1.1 | L3 | prefill 计算量, prefill flops, prefill FLOPs, 594 TFLOP |
| r5e | N-1 | L1 | 每小时成本, hourly cost, c_hour, 持有成本 |
| r5e | N-3.1.1 | L3 | prefill 计算量, prefill flops, prefill FLOPs, 594 TFLOP |
| r5e | N-3.2.4.1 | L4 | hbm 带宽利用, hbm sol, hbm read/write, dram__bytes |
| prod | N-1 | L1 | 每小时成本, hourly cost, c_hour, 持有成本 |
| prod | N-1.1.2 | L3 | 主机价, host price, 整机价格, 服务器价格 |
| prod | N-1.3 | L2 | 故障损耗, 硬件故障, failure, 故障成本 |
| prod | N-1.3.1 | L3 | 三年故障, 硬件故障概率, 故障概率, failure probability |
| prod | N-3.1.1 | L3 | prefill 计算量, prefill flops, prefill FLOPs, 594 TFLOP |

## ⑤ 判决

| 臂 | L3/L4 一致率 (≥75%?) | 假阳性率 (<20%?) | 判决 |
|---|---|---|---|
| bare | 81.0% | 8.1% | ✅ 可用 |
| r5e | 85.7% | 8.1% | ✅ 可用 |
| prod | 61.9% | 29.7% | ❌ 回退 |

**结论**：
- 通过判据的臂：bare, r5e
- 未通过判据的臂：prod

**机械筛查在 L3/L4 的结构性盲区（FP 模式分析，数字取自 ③）**：

- **"点名 counter 无机制"型 FP（prod 臂集中爆发）**：prod 的 11 个 FP 里，L3/L4 节点（如 N-3.1.3 MFU、N-3.1.3.1 SM occupancy、N-3.2.4.2 L2 命中）的关键词在 run 里**确实出现**（r5e/prod 两臂都点名了这些 NCU counter 名），但 prod 的严格 per-node 判官判它们 miss（"点名无机制刻画=无效覆盖"）。机械在场只测"概念在场"，测不出"有没有机制刻画"——这正是 T13 判决里 prod 的 4 个 C-miss 证明的差异。
- **泛词污染型 FP**：跨 ≥2 臂反复出现的 FP 节点：N-2.2(3臂), N-1.3.2(2臂), N-3.1.3(2臂)。这些是关键词表选宽的直接证据。
- **关键词选窄型 FN（三臂共同）**：N-1（每小时持有成本）、N-3.1.1（prefill 计算量）在三臂都被机械漏判——run 用了"全生命周期成本结构""计算特征"等措辞，没出现表中关键词的字面形式。

**判决落地**：
混合结果：bare, r5e 臂机械筛查可用；prod 臂未过判据，该臂 L3/L4 回退全 per-node。
根因：prod 臂的严格判官对"点名无机制"一律拒，而机械在场把"点名"也算 present → 系统性 FP。这不是关键词表能修的（词是对的，是判分口径差异），需要把机械筛查限定在"宽松判官臂"，或在严格臂对 L4 仍走 per-node。

**需要修的词（若要让机械筛查在严格臂也过判据）**：
- 无法靠加词解决"点名无机制"型 FP（那是判分口径，不是词汇问题）——机械筛查天然只能区分"有没有 B/C 概念"，区分不了"点名 vs 机制刻画"。
- 可修的 FN 词：N-1 加"全生命周期成本""成本结构"；N-3.1.1 加"计算特征""FLOPs 需求"。但加宽 N-1/N-3.1.1 的词会进一步抬高 FP，需权衡。

---
*脚本：`layer_coverage_probe.py`（零 LLM、零联网、stdlib only）；关键词表：`keyword-table.json`（37 条，sub 人工提取，未经 D 审）。*
*复现：`python3 layer_coverage_probe.py --run <run.json> --goldcov <goldcov.json> --keywords keyword-table.json --gold-tree <gold-tree.md> --label <arm> --json <out.json>`*

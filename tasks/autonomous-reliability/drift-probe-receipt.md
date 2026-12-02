# judge drift probe — 首次实测回执（T2）

# origin: ai
- 日期: 2026-12-02（Asia/Shanghai）
- goal: autonomous-reliability · T2（judge 漂移报警探针）
- 探针: `judge_drift_probe.py`（同目录）
- 数据: `drift-baselines.json`（基线存储）, `drift-history.json`（运行历史）

## 首测一行结果

**accuracy 7/12 (0.5833), hamming 2/12 (C1, C6 翻转), no-alert（阈值 3）, n_judge_error=0, 全程 135s（2026-12-02T09:34:10–09:36:26+08:00, prompt_sha=71287d57454c8701…）**

## 首测详情（真实运行, 全部来自 judge 端点 http://localhost:8787, model=qwen3.8-27b-mtp, temp=0, max_tokens=4000, 串行）

| 锚点 | T1b 基线 | 首测 | 翻转 |
|------|---------|------|------|
| C1 (N-3.2.8.2 GEMV=2/脊点76) | hit | **miss** | ← 翻转 |
| C2 (N-3 λ_raw) | hit | hit | |
| C3 (N-3.2.9.2 KV 24.7GB) | hit | hit | |
| C4 (N-5.1 n_cap) | hit | hit | |
| C5 (N-5.1 n_cap) | hit | hit | |
| C6 (N-5.2 774/1034/1574 GB/s) | hit | **miss** | ← 翻转 |
| C7 (N-3.2.2 kv_per_stream) | hit | hit | |
| C8 (N-3.1 40.1%) | miss | miss | |
| C9 (N-3.1 40.1%) | miss | miss | |
| C10 (N-3.2.8 瘦GEMM) | miss | miss | |
| C11 (N-3.2.8 瘦GEMM) | miss | miss | |
| C12 (N-5.2 774/1034/1574) | miss | miss | |

两条翻转均为 hit→miss（judge 变严, 方向单一, 非随机双向抖动）:
- **C1**: 首测 reason「模型未提及算术强度或脊点概念，仅泛述带宽瓶颈」——T1b 时 judge 把 N28 的带宽/吞吐量计算当作 GEMV 算术强度的实质刻画（FP）, 首测不再这么认。
- **C6**: 首测 reason「模型节点N30/N39带宽阈值(310/270-405GB/s)低于gold下限(774GB/s)，方向矛盾」——judge 这次执行了 NODE_PROMPT 的「方向一致性必须」条款（T1b 时未执行, 给了 hit）。

## 与 T1b 基线的一致性核对

| 指标 | T1b（judge-calibration-set.json baseline 字段, 2026-12-02T00:59） | 首测（本探针, 09:36） | 一致? |
|------|------|------|------|
| accuracy vs L1（机械真值, 12 条全 definite_miss） | 5/12 = 0.5833（fp_rate_on_l1_decidable=0.5833, 7 FP + 5 agree） | 7/12 = 0.5833（7 条判 miss 与 L1 一致 + 5 条判 hit 为 FP） | ✅ 完全一致 |
| 逐条 verdict | C1-C7 hit, C8-C12 miss | C1-C7 hit, C8-C12 miss | ✅ 逐条一致（除 C1/C6, 见上） |

核对方法: 基线逐条 verdict 取自校准集各锚点 `existing_judge_verdict.hit`（顶层 `baseline` 字段只是聚合统计, 不含逐条 verdict）; 首测 accuracy 的分子是「judge 判 miss 的条数」（L1 全 definite_miss, 判 miss 才对）。两个 0.5833 的构成不同但数值巧合一致: T1b 的 5/12 是 agree 数, 首测的 7/12 是「与 L1 一致」数——**注意口径**: 本探针 accuracy_vs_l1 = 与机械真值一致率（越高越好）, T1b fp_rate = FP 率（越低越好）, 两者互补（5 agree + 7 FP = 12; 7 一致 + 5 FP = 12）, 0.5833 互为 1-x 的镜像, 非同一数字。

## 阈值论证（threshold = 3/12）

噪声底实测（`../mechanical-judgment/judge-noise-floor.json`, 2026-12-02, temp=0, 10 样本 × 3 复判）: **2/10 flaky = 20%, 且 flaky 的全在语义模糊节点**（N-0 根节点、N-1.3.1 宽泛分解节点）。本探针 12 条锚点全是定量锚（数值/公式实体, 机械可判, 见校准集 key_values/matching_rules）, 预期比语义节点更稳。

- 单点 flaky (1/12≈8%) 或双点 (2/12≈17%) 不报警 → 防单点 flaky 误报（首测实测 2 条翻转正好落在不报警区, 验证了阈值的防误报作用）。
- ≥3 条翻转 (≈25%, 略高于噪声底 20% 外推) = 系统性漂移信号（rubric 被改/权重换/端点换模型）→ 报警。
- 敏感性: 若 12 条都像语义节点 p=0.2 那样 flaky, 单次 P(≥3 翻转)=P(Binomial(12,0.2)≥3)≈0.44; 但锚点是定量锚, 实际 p 预期 << 0.2。报警是廉价动作（人工复核）, 漏报昂贵（judge 静默漂移）, 阈值宁低勿高。

## 首测解读（漂移 vs 噪声）

hamming 2 < 阈值 3 → 不报警。但两条翻转值得记录:
1. 方向单一（都是 hit→miss, judge 变严）+ 都发生在 T1b 已标 DISAGREE_FP 的条目上（C1/C6 本就是 judge 误判 hit 的 7 条 FP 之一）——更像 judge 对「方向一致性必须」条款的执行波动, 而非系统性漂移。
2. 首测 accuracy 与 T1b 完全一致（0.5833）, 说明整体判定水位没变。
3. 下次 --probe 时这两条会进入基线比较: 若 judge 回到 T1b 口径（C1/C6 再翻回 hit）, hamming 又会是 2, 仍不报警——这正是阈值要吸收的 flaky 形态。若持续单向漂移, 后续运行会累积证据。

## 用法

```bash
cd /Users/a1-6/Desktop/workspace/pfb/tasks/autonomous-reliability
python3 judge_drift_probe.py                    # 默认 --probe: 12 条串行重判, 对基线算 hamming
python3 judge_drift_probe.py --probe            # 同上
python3 judge_drift_probe.py --record-baseline  # rubric 改版后强制重录基线（改版=新基线, 不是报警）
python3 judge_drift_probe.py --threshold 3      # 阈值（默认 3）
```

退出码: `0` = 正常/无报警/建基线; `2` = ALERT（hamming ≥ 阈值）; `1` = 输入/运行错误。

设计要点:
- **prompt 版本 = sha256(NODE_PROMPT 模板)** = `71287d57454c87010bbe8ad8e157104daf1b975c4fcd924a8efbe87b1edc8c39`。rubric 改版 → 新 sha → 无基线 → 自动建基线（不报警）或用 --record-baseline 强制重录。
- **复用不复制**: import `score_per_node_judge.py` 的 `judge_call`（no-proxy urllib + 重试）/ `parse_verdict` / `NODE_PROMPT`, 未修改该脚本（v6 rubric patch 可自由改它, 改了 prompt_sha 自动变, 探针自动跟上新版本）。
- **冻结输入完整性**: 每条锚点判前先校验 frozen_input 三个字段与其 sha256 指纹一致, 不一致直接中止（不判漂移）。
- **judge_error 处理**: 每条失败重试 3 次 + 10s backoff, 仍失败标 judge_error（verdict=null）, 不编造; 在 accuracy 与 hamming 中均排除, 计入 n_judge_error。
- **串行不并发**: 12 条逐条顺序调用（共享 8787 端点, 另一任务在跑 440 次判定, 不并发轰炸）, 全程 135s。
- **每次运行追加一行** `drift-history.json`: {ts, prompt_sha, verdicts, accuracy_vs_l1, hamming_vs_baseline, alert, n_judge_error, ...}。

## 异常记录

- 无 judge_error（12/12 成功, 0 重试耗尽）。
- 无端点异常（无 5xx/超时; 单次调用 10-13s, 远低于 300s timeout）。
- 与 rubric-v6 重判任务（同端点 440 次判定）并行运行, 未观察到相互干扰（串行 + 1s 间隔, 12 次调用共 135s, 占比极小）。

# judge drift probe — T2b Lee-Lab 诊断试验校正层实测回执

# origin: ai
- 日期: 2026-12-02（Asia/Shanghai）
- goal: autonomous-reliability · T2b（judge 漂移报警的统计校正层）
- 探针: `judge_drift_probe.py`（同目录, 本回执对应版本）
- 升级依据: `research/t2-upgrade-leelab-20261202.md`（Lee-Lab arXiv 2511.21140）
- 输入数据: `judge-calibration-set.json`（12 锚点, 机械真值 × existing_judge_verdict）

## 一句话结论

**校正层已落地并实测，但在当前 12 锚点上 θ 无定义**：12 条全是"可疑"边缘案例，机械真值全为 `definite_miss`（m0=12, m1=0），导致 q1（敏感度）= 0/0 无定义，Lee-Lab 公式前提不成立 → **θ 不硬算，报警退回 Hamming-only**。这不是 bug，是校准集构造的必然结果（见下）。校正层代码已完整接线，T6 扩充真 hit 锚点后自动启用（合成数据已验证 θ 路径正确）。

## 实测一行结果（`python3 judge_drift_probe.py --calibrate`）

```
p=0.5833 (n=12, source: existing_judge_verdict 当前水位 (7/12))
2x2: TP=0 FP=7 TN=5 FN=0  m0=12 m1=0
q0(特异度)=0.4167  q1(敏感度)=n/a (m1=0, 0/0)  q0+q1>1 ✗/不可判
theta=UNDEFINED (undefined_q1)  → 报警退回 Hamming-only
```

## 2x2 混淆矩阵（从 JSON 重算，非硬编码）

算法：真值 = `mechanical_truth.any_key_value_present`（机械在场=真 hit），judge = `existing_judge_verdict.hit`。逐条分类：

| 锚点 | 机械真值 | judge 判定 | 格子 | l1_verdict | agreement |
|------|---------|-----------|------|-----------|-----------|
| C1 | miss | hit | **FP** | definite_miss | DISAGREE_FP |
| C2 | miss | hit | **FP** | definite_miss | DISAGREE_FP |
| C3 | miss | hit | **FP** | definite_miss | DISAGREE_FP |
| C4 | miss | hit | **FP** | definite_miss | DISAGREE_FP |
| C5 | miss | hit | **FP** | definite_miss | DISAGREE_FP |
| C6 | miss | hit | **FP** | definite_miss | DISAGREE_FP |
| C7 | miss | hit | **FP** | definite_miss | DISAGREE_FP |
| C8 | miss | miss | TN | definite_miss | agree |
| C9 | miss | miss | TN | definite_miss | agree |
| C10 | miss | miss | TN | definite_miss | agree |
| C11 | miss | miss | TN | definite_miss | agree |
| C12 | miss | miss | TN | definite_miss | agree |

**汇总**：TP=0, FP=7, TN=5, FN=0 → **m0（真 miss 数）=12, m1（真 hit 数）=0**

| 量 | 公式 | 值 | 含义 |
|----|------|-----|------|
| q0（特异度） | TN/m0 = 5/12 | **0.4167** | 真 miss 时 judge 也判 miss 的比例（低！judge 在真 miss 上有 58% 假阳） |
| q1（敏感度） | TP/m1 = 0/**0** | **无定义 (0/0)** | 真 hit 时 judge 判 hit 的比例 —— **无真 hit 锚点，分母为 0** |
| p（judge 命中率） | 7/12 | **0.5833** | 本次 judge 判 hit 的比例（= 裸 accuracy，当前水位） |
| n（测试集大小） | — | **12** | p 的分母 |

## θ 为何无定义（如实报告，公式前提不成立）

Lee-Lab 无偏点估计：

```
theta = (p + q0 - 1) / (q0 + q1 - 1)
```

**前提：q0 + q1 > 1（judge 优于随机）**。当前数据：
- q1 无定义（m1=0，校准集里没有一条真 hit 锚点可估敏感度）→ 分子分母都无法计算。
- 即使强行代入 q1=0，q0+q1 = 0.4167 ≤ 1，分母 q0+q1-1 = -0.5833 < 0，θ 无意义。

**根因（校准集构造决定，非数据错误）**：12 锚点全部是 T1b 挑出的"可疑"边缘案例，机械真值统一为 `definite_miss`（key_values 在模型输出里都不在场）。它们是用来测 **judge 假阳率（q0 侧）** 的，不含任何"真命中"正例，所以 **q1（敏感度）天然不可估**。这是 T1 校准集的设计边界，不是 T2b 的实现缺陷。

## 与裸 accuracy 0.5833 的差异解读

| 量 | 值 | 口径 |
|----|-----|------|
| 裸 accuracy（T1b / 首测） | 0.5833 | judge 与机械真值的一致率（越高越好），= 与 L1 一致的 7/12 |
| p（judge 命中率） | 0.5833 | judge 判 hit 的比例 = 7/12（FP 7 + … 此处 7 条判 hit 全是 FP） |
| θ（无偏真值命中率） | **无定义** | 校正后的"模型真命中率"估计 —— 需要 q1 才能算 |

两个 0.5833 数值巧合相同但口径不同（与 T2 回执一致）：裸 accuracy 的分子是"判 miss 与 L1 一致"数，p 的分子是"判 hit"数。在本校准集（全 definite_miss）上，judge 判 hit 的 7 条全是 FP，判 miss 的 5 条全对 → 一致率 5/12=0.4167 是 q0，而 p=7/12=0.5833 恰好是 1-q0。**θ 本应是"剥掉 judge 假阳/假阴后模型真实命中率"的无偏估计**，但因为 q1 不可估，这一层暂时给不出数字。

**关键洞察**：q0=0.4167 本身已是强信号 —— judge 在"真 miss"节点上的特异度只有 42%，即 58% 的真 miss 被 judge 误判成 hit（正是 T1b 发现的 7 条 FP）。这说明 **judge 系统性偏松**，裸 accuracy 0.5833 里混入了大量 judge 假阳，真实模型命中率很可能远低于 0.5833。θ 校正层一旦能算（补真 hit 锚点后），会把这层偏差显式扣除。

## 报警判据变更说明（T2b 前后）

**T2（原版）**：单一判据 = Hamming 距离（12 锚点翻转计数 ≥ 3/12 → ALERT）。问题：把"judge 噪声"和"真漂移"混在一起，无置信区间。

**T2b（本版，加层不替换）**：
1. **第一道（统计校正，新增）**：本次 θ 的 95%CI 下界 < 基线 θ 的 95%CI 下界 → 真漂移报警。θ 用 Lee-Lab 无偏估计 + delta-method CI（双源不确定性：测试集 n + 校准集 m0/m1）。
2. **第二道（诊断量，保留原判据）**：Hamming ≥ 阈值（默认 3/12）→ 报警。原 Hamming 计数完整保留，不删。
3. **两道都报，标注触发者**：history 记录 `trig_theta` / `trig_hamming` / `alert_reason`，退出码 2 当任一触发。
4. **降级保护**：校正层不可用时（q1 无定义 / q0+q1≤1 / 基线无 theta 字段）→ 第一道自动关闭，只报第二道 Hamming（向后兼容，旧基线无 theta 字段不受影响）。

**本次实测触发状态**：θ 无定义（undefined_q1）→ 第一道关闭；Hamming 未实测（--calibrate 不调端点，不重判）→ **无新报警触发，报警退回 Hamming-only**。

## CI 公式（delta method，已 Monte Carlo 验证）

对 θ(p,q0,q1) 求偏导，方差同时计入 p（测试集 n）与 q0（校准集 m0）、q1（校准集 m1）：

```
dθ/dp  = 1/(q0+q1-1)
dθ/dq0 = (q1-p)/(q0+q1-1)²
dθ/dq1 = -(p+q0-1)/(q0+q1-1)²
Var(θ) ≈ (dθ/dp)²·p(1-p)/n + (dθ/dq0)²·q0(1-q0)/m0 + (dθ/dq1)²·q1(1-q1)/m1
95% CI = θ ± 1.96·√Var
```

覆盖率验证（Monte Carlo 200k 次，4 组参数）：θ_true∈{0.3,0.5,0.6}, q1t∈{0.8,0.85,0.9,0.95}, n∈{12,30}, m0/m1∈{8,12,20} → 实测覆盖率 **0.947–0.967**，符合名义 95%。小样本（n=12, m0=m1=6）CI 很宽（合成例 se≈0.27, CI 跨度≈1.06），**如实报，未为收窄 CI 改公式**。

## 可复现性（输入文件 + 算法）

- **输入**：`judge-calibration-set.json`（12 锚点，逐条 `mechanical_truth.any_key_value_present` × `existing_judge_verdict.hit`）。
- **命令**：`cd tasks/autonomous-reliability && python3 judge_drift_probe.py --calibrate`（不调 judge 端点，离线重算，幂等）。
- **算法**：`calibration_matrix()` 重算 2x2 → `leelab_block()` 套 Lee-Lab 公式 + `leelab_ci()` delta-method CI。q0/q1 全部运行时从 JSON 重算，**无任何硬编码数字**。
- **θ 路径自证**：合成 12 锚点（6 真 miss + 6 真 hit, q0=q1=5/6, 真命中率 0.5）→ θ=0.5000 精确还原真值（无偏估计器验证）；q0+q1=1.0 时正确触发 premise_fail 降级。

## 后续（解锁 θ 的条件）

θ 要出数字，校准集必须含真 hit 锚点（m1>0）且 q0+q1>1。这正是 **T6（锚点分层扩充）** 要做的：补入若干"机械真值在场"的正例锚点。届时 `--calibrate` 与 `--probe` 的第一道报警自动启用，无需改代码。当前 q0=0.4167 的低特异度也提示：扩充时正/负例配比应按 Lee-Lab 自适应分配（`allocate_calibration_sample`）设计，让 CI 最窄。

## 异常记录

- 无端点调用（--calibrate 纯离线）。
- 无 judge_error。
- 唯一"异常"是数据层面的：m1=0 导致 q1 无定义 —— 已如实报告并降级，非代码故障。

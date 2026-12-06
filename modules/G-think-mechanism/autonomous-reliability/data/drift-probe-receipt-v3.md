# judge drift probe — T2b Lee-Lab 诊断试验校正层 v3 回执（逐字公式升级）

# origin: ai
- 日期: 2026-12-03（Asia/Shanghai）
- goal: autonomous-reliability · T2b（judge 漂移报警的统计校正层）
- 探针: `judge_drift_probe.py`（同目录, 本回执对应版本）
- 升级依据: UW-Madison-Lee-Lab/LLM-judge-reporting (arXiv 2511.21140)
- 唯一指令来源: `t2b-leelab-taskcard.md`（scratch, 已读完, 卡外不做）
- 本版与 v2 的差异: **校正层从手推 delta-method CI 换成逐字抄入的 Lee-Lab `point_estimator` + `confidence_interval`（48 行, 不自己改公式）**; p 默认来源从"校准集 existing_judge_verdict 水位"改为**输入 2（rubric-v6-analysis.json 的 hits_v6/n_judgments）**; 报警第一道判据从"CI 下界 < 基线 CI 下界"改为**"CI 下界 < 基线 theta（锚定值）"**; `--calibrate` 新增 0-LLM Hamming 诊断量（不重判, 只读已有判定 vs 最新基线）。

## 一句话结论

**校正层已升级为逐字 Lee-Lab 公式并实测, 但在当前 12 锚点上 θ 仍无定义**：12 条全是"可疑"边缘案例, 机械真值全为 `definite_miss`（m0=12, m1=0）→ q1（敏感度）= 0/0 无定义, q0+q1 无法验证 >1 → **θ 不硬算, 报警退回 Hamming-only**。这与 v2 结论一致（数据层面无变化, 校准集仍是单边）, 但本版**公式是逐字 Lee-Lab 而非手推 delta-method**, 且 p 已接输入 2（n=440 全量口径, 不再是 12 锚点小样本）。Hamming 诊断量（0-LLM）本次实测 **ham=3（= 阈值, 触发）, 翻转 C1/C7/C12**。

## 实测一行结果（`python3 judge_drift_probe.py --calibrate`, 0 LLM 调用）

```
p=0.4750 (n=440, source: rubric-v6-analysis.json hits_v6/n_judgments = 209/440)
2x2: TP=0 FP=7 TN=5 FN=0  m0=12 m1=0
q0(特异度)=0.4167  q1(敏感度)=n/a (m1=0, 0/0)  q0+q1>1 ✗/不可判
theta=UNDEFINED (undefined_q1)  → 报警退回 Hamming-only
Hamming 诊断量 (0-LLM, vs 最新基线 2026-12-02T12:29:13+08:00): ham=3 (threshold=3, compared=12)
flipped: C1, C7, C12
```

## 输入取值 + 来源行（全部只读, 未改）

| 量 | 取值 | 来源行 | 口径 |
|----|------|--------|------|
| **q0**（特异度） | **0.4167**（5/12） | `judge-calibration-set.json` 12 锚点逐条 `mechanical_truth.any_key_value_present`（真值）× `existing_judge_verdict.hit`（judge）, 运行时 `calibration_matrix()` 重算 | 真 miss 锚点里 judge 判 miss 的比例 = TN/m0 = 5/12 |
| **q1**（敏感度） | **无定义 (0/0)** | 同上 | 真 hit 锚点里 judge 判 hit 的比例 = TP/m1 = 0/**0** —— **m1=0, 无真 hit 锚点, 分母为 0** |
| **m0**（真 miss 锚点数） | **12** | 同上 | 12 锚点 `any_key_value_present` 全为 false |
| **m1**（真 hit 锚点数） | **0** | 同上 | 无一条 `any_key_value_present`=true |
| **p**（judge 判命中率） | **0.4750**（209/440） | `modules/A-eval-infra/mechanical-judgment/rubric-v6-analysis.json` 的 `hits_v6`/`n_judgments`（只读） | 输入 2 全量 440 判定的 hit 比例 |
| **n**（测试集大小） | **440** | 同上 `n_judgments` | p 的分母 |

## 2x2 混淆矩阵（从 JSON 运行时重算, 非硬编码）

| 锚点 | 机械真值 | judge 判定 | 格子 | l1_verdict |
|------|---------|-----------|------|-----------|
| C1 | miss | hit | **FP** | definite_miss |
| C2 | miss | hit | **FP** | definite_miss |
| C3 | miss | hit | **FP** | definite_miss |
| C4 | miss | hit | **FP** | definite_miss |
| C5 | miss | hit | **FP** | definite_miss |
| C6 | miss | hit | **FP** | definite_miss |
| C7 | miss | hit | **FP** | definite_miss |
| C8 | miss | miss | TN | definite_miss |
| C9 | miss | miss | TN | definite_miss |
| C10 | miss | miss | TN | definite_miss |
| C11 | miss | miss | TN | definite_miss |
| C12 | miss | miss | TN | definite_miss |

**汇总**：TP=0, FP=7, TN=5, FN=0 → **m0=12, m1=0**。

## 前提检查结果（任务卡第 3 条）

- **q0+q1>1 是否成立**：**不可判 / 不成立** —— q1 无定义（m1=0）, 无法计算 q0+q1；即使强行代入 q1=0, q0+q1=0.4167 ≤ 1, 分母 q0+q1-1=-0.5833<0, θ 无意义。
- **处置（不静默）**：脚本 `leelab_block()` 检测到 `m1=0` → 置 `status=undefined_q1`, 打印 `theta=UNDEFINED (undefined_q1) → 报警退回 Hamming-only` + 根因说明, **不硬算 θ, 不静默**。
- **任务卡边界条款命中**："若 12 锚点里真 hit 或真 miss 为 0（q1 或 q0 不可算）, 回执报'锚点集单边, 校正不可算'" → 本回执如实报 **锚点集单边（m1=0, 全 definite_miss）, 校正不可算, 退回 Hamming**。任务卡验收明确"若不成立, 回执如实报'校正失效退回 Hamming', 这本身也是有效结果, 不算失败" → **本结果有效, 非失败**。

## θ 与 CI（本次实测）

- **θ（无偏真值命中率）= UNDEFINED**（undefined_q1, q1 无定义, 不硬算）。
- **95% CI = 不可算**（θ 无定义, `confidence_interval` 的前置不成立）。
- **基线 θ 锚定值**：本次无法给出数字（θ 无定义）→ **锚定值待 T6 扩充真 hit 锚点（m1>0）且 q0+q1>1 后, 由首次可算的 θ 写入并作为锚定值**。后续 run 的 CI 下界跌破该锚定值才触发第一道报警。
- **报警判据（T2b 本版, 两道都报并标注触发者）**：
  1. **第一道（统计校正, 真漂移）**：本次 θ 的 95%CI 下界 < 基线 θ（锚定值）。θ 用逐字 Lee-Lab `point_estimator` + `confidence_interval`。
  2. **第二道（诊断量, 保留原判据, 不删不改）**：Hamming ≥ 阈值（默认 3/12）。
  3. 校正层不可用（q1 无定义 / q0 无定义 / q0+q1≤1 / scipy 缺失 / 基线无 theta 字段）→ 第一道自动关闭, 只报第二道 Hamming（向后兼容）。
- **本次触发状态**：θ 无定义（undefined_q1）→ 第一道关闭；**Hamming 实测 ham=3 ≥ 阈值 3 → 第二道触发（诊断量报警）**。翻转锚点 C1/C7/C12（vs 最新基线 2026-12-02T12:29:13, 该基线为 `--record-baseline` 强录, 非 T1b 种子）。

## 逐字 Lee-Lab 公式（v3 升级核心, 不自己改）

两函数**逐字抄自** `leelab-calibration.py`（48 行, scratch 落盘, 不联网）, 内联进 `judge_drift_probe.py`（函数名加 `leelab_` 前缀避免命名冲突, 公式体一字未改）：

```python
def leelab_point_estimator(p, q0, q1):
    th = (p + q0 - 1) / (q0 + q1 - 1)
    return clip(th)                      # clip 到 [0,1]

def leelab_confidence_interval(p, q0, q1, n, m0, m1, alpha=0.05):
    z = norm.ppf(1 - alpha / 2)
    p, q0, q1 = (n*p + z**2/2)/(n + z**2), (m0*q0 + 1)/(m0 + 2), (m1*q1 + 1)/(m1 + 2)
    n, m0, m1 = n+z**2, m0+2, m1+2
    th = (p + q0 - 1)/(q0 + q1 - 1)
    dth = 2*z**2 * (-(1-th)*q0*(1-q0)/m0 + th*q1*(1-q1)/m1)
    se = sqrt(p*(1-p)/n + (1-th)**2*q0*(1-q0)/m0 + th**2*q1*(1-q1)/m1) / (q0+q1-1)
    return clip(th + dth - z*se), clip(th + dth + z*se)
```

**与 v2 的差异**：v2 用手推 delta-method（对 θ 求三个偏导 + 一阶方差, `θ±1.96·SE`, 无平滑/无二阶修正项 dth）；v3 换成 Lee-Lab 原文（对 p/q0/q1 各加平滑, 含二阶修正项 `dth`, 依赖 `scipy.stats.norm`）。`confidence_interval` 只返回 `(lo, hi)`, 不暴露 `se` —— 本版**不硬造 se**（v2 的 `se` 字段已移除）。scipy 缺失时校正层降级（`point_estimator` 仍可算, CI 不可算, 退回 Hamming, 不硬算）。

## θ 路径自证（合成数据, 证明逐字公式接线正确）

校准集当前单边（m1=0）, 真实数据走不到 θ 计算路径。用合成 12 锚点（6 真 miss + 6 真 hit, q0=q1=5/6, p=0.475, n=440）走通 `ok` 路径：

```
status=ok  q0=0.8333 q1=0.8333 m0=6 m1=6 premise_ok=True
p=0.475 n=440
theta=0.4625  CI=[0.0, 0.869]
手工验证 theta=(p+5/6-1)/(5/6+5/6-1)=0.4625  match=True
```

- θ=0.4625 ∈ [0,1] ✓; CI 下界 0.0 < θ 0.4625 < 上界 0.869 ✓
- 逐字 `point_estimator` 与手工 `(p+q0-1)/(q0+q1-1)` 逐位一致（match=True）✓
- 其余路径实测：`premise_fail`（q0=q1=0.5 → q0+q1=1.0）正确拒绝 ✓；`undefined_q0`（m0=0）正确拒绝 ✓；`undefined_q1`（真实数据 m1=0）正确拒绝 ✓。
- 注：合成例 CI 下界被 clip 到 0（n=440 时 p 项 SE 很小, 但 q0/q1 各只有 m=6 个校准样本, SE 主导, 区间很宽）—— **如实报, 未为收窄 CI 改公式**。

## Hamming 诊断量（保留, 不删不改）

- 原 Hamming 翻转计数逻辑（`hamming()` 函数, 阈值 3/12）**完整保留, 未删未改**。
- 本版 `--calibrate` 额外加了 0-LLM 诊断输出：用校准集 `existing_judge_verdict.hit`（已有判定, 不重判）vs 最新基线 `drift-baselines.json` 的 verdicts, 算翻转数。**本次实测 ham=3（= 阈值, 触发）, 翻转 C1/C7/C12, compared=12**。
- 该 ham=3 是"校准集 T1b 冻结判定 vs 最新强录基线"的差异, 属诊断量（提示基线在两次记录间有漂移）, **非 judge 端点重判结果**（--calibrate 全程 0 LLM 调用）。

## 验收自检（任务卡 §验收）

| 验收项 | 结果 | 证据 |
|--------|------|------|
| py_compile 通过 | ✅ | `python3 -m py_compile judge_drift_probe.py` → COMPILE_OK |
| θ ∈ [0,1]; CI 下界<θ<上界 | ✅（θ 可算路径） | 合成例 θ=0.4625∈[0,1], CI=[0.0,0.869], 0.0<0.4625<0.869。真实数据 θ 无定义（m1=0）, 该项在可算路径上成立 |
| q0+q1>1 前提成立 | ❌（如实报） | q1 无定义（m1=0）, 前提不可判/不成立 → 回执如实报"锚点集单边, 校正不可算, 退回 Hamming"。**任务卡明确此为有效结果, 非失败** |
| Hamming 输出仍在 | ✅ | `--calibrate` 输出含 `Hamming 诊断量 ... ham=3 (threshold=3, compared=12)` + `flipped: C1, C7, C12`; `hamming()` 函数未删 |
| commit 成功且只含 2 个文件 | （见下, 由父 agent 核 `git show --stat HEAD`） | 本回执落盘后 commit, 只 add `judge_drift_probe.py` + `drift-probe-receipt-v3.md` |

## 可复现性

- **输入**：`judge-calibration-set.json`（12 锚点, 逐条 `mechanical_truth.any_key_value_present` × `existing_judge_verdict.hit`）+ `rubric-v6-analysis.json`（p=hits_v6/n_judgments）+ `drift-baselines.json`（Hamming 对比基线）。三者均只读。
- **命令**：`cd modules/G-think-mechanism/autonomous-reliability && python3 judge_drift_probe.py --calibrate`（不调 judge 端点, 0 LLM, 离线重算, 幂等）。
- **算法**：`calibration_matrix()` 重算 2x2 → `leelab_block()` 套逐字 Lee-Lab `point_estimator`/`confidence_interval`。q0/q1/p 全部运行时从 JSON 重算, **无任何硬编码数字**。

## 后续（解锁 θ 的条件）

θ 要出数字, 校准集必须含真 hit 锚点（m1>0）且 q0+q1>1。这正是 **T6（锚点分层扩充）** 要做的：补入若干"机械真值在场"的正例锚点。届时 `--calibrate` 与 `--probe` 的第一道报警自动启用, 首次可算的 θ 写入回执作为锚定值, 无需改代码。当前 q0=0.4167 的低特异度（judge 在真 miss 上有 58% 假阳）也提示：扩充时正/负例配比应按 Lee-Lab 自适应分配设计, 让 CI 最窄。

## 异常记录

- 无端点调用（--calibrate 纯离线, 0 LLM）。
- 无 judge_error。
- 唯一"异常"是数据层面的：m1=0 导致 q1 无定义 —— 已如实报告并降级, 非代码故障。
- 边界遵守：未改 `calibration-baseline.md` / `rubric-v6-analysis.json`（只读）；未重跑 judge、未调 LLM、未跑实验；公式逐字抄入未自改；未 `git add -A`。

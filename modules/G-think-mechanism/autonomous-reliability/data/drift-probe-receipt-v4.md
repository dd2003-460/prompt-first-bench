# T6 回执：judge 校准集 v2 补真 hit 锚点 + θ 激活 + 锚点移除检验

- **日期**：2026-12-03（CST）
- **任务卡**：`/Users/a1-6/.hermes/cache/scratch/t6-anchor-expand-taskcard.md`
- **候选池**：**v6 判分产物**（`modules/A-eval-infra/mechanical-judgment/rubric-v6/sm-t0-*-pernode-v6.json`，10 文件 / 440 判定 / hits_v6=209）。⚠️ 方向修正：生产 judge 已从 v5 切到 v6（v5 已下线，T2c 已录 v6 基线 sha `5069192b`），校准对象必须是 v6。v5 挖的候选作废，本回执全部基于 v6。
- **机械核验**：复用 `modules/A-eval-infra/mechanical-judgment/verify_v3.py` 的 `verdict()` / `feat_present()` / `num_present()` over `v3_rules.json` D3（44 节点，与 v6 n_gold=44 一致）。**未重写判定逻辑**，仅把脚本内 `MJ` 常量指向已失效的 `pfb/tasks/mechanical-judgment/` 重定向到 `modules/A-eval-infra/mechanical-judgment/`（数据文件搬家，谓词逐字不动）。
- **在场判定范围**：仅 agent 节点行（`render_model_nodes` 输出的第 2 行起），**不含题面行**（题面非 agent 产出，沿用 T1a 规则）。`verify_v3` 的 T 由 `' '.join(n['claim'])` 构造，天然排除题面。

## 1. 扫候选 + 机械核验（全量 209 hit）

对 v6 全部 209 个 judge-hit 候选跑机械在场核验：

| 机械判定 | 数量 |
|---|---|
| **definite_hit** | **159** |
| definite_miss | 40 |
| inconclusive | 10 |

**候选池未枯竭**（159 ≫ 5）。分布：10 个 run 全覆盖（bare-r1 13 / bare-r2 13 / closure-r1 14 / closure-r2 18 / r5a-r1 17 / r5a-r2 15 / r5c-r1 21 / r5c-r2 16 / r5e-r1 15 / r5e-r2 17），24 个不同 gold_id。

## 2. 选锚点（8 个，C13–C20）

选取标准：definite_hit + 数值/公式强锚点优先 + run/gold_id 最大化分散 + reason 实质性（非仅点名）。**8 个跨 8 个不同 run、8 个不同 gold_id**（远超"跨 ≥3 run"要求）。

| id | run | gold_id | 强锚点（在场证据） | judge matched |
|---|---|---|---|---|
| C13 | sm-t0-bare-r1 | N-3.2.1 | 权重字节 54/27/13.5GB（numeric+literal） | N6 |
| C14 | sm-t0-bare-r2 | N-3.2.4 | η_bw 带宽利用率 30–40% | N23 |
| C15 | sm-t0-closure-r1 | N-1.1.1 | gpu_price 折旧摊销（numeric） | N21 |
| C16 | sm-t0-closure-r2 | N-1.2.1 | 整机功耗 450W/0.5kW | N16 |
| C17 | sm-t0-r5a-r2 | N-3.1.3 | MFU 0.4–0.6 | N36 |
| C18 | sm-t0-r5c-r1 | N-3.2.9.2 | KV 随并发线性增长 | N36 |
| C19 | sm-t0-r5e-r1 | N-4 | 通过率 总成本=基础成本/通过率 | N11 |
| C20 | sm-t0-r5e-r2 | N-5.1 | 显存容量门槛 n_cap | N21 |

每条锚点按现有 schema 构造：`frozen_input`（run/arm/gold_id/question/agent_output_text/gold_claim/gold_card + 3 个 sha256，由 `score_per_node_judge.render_model_nodes`/`parse_gold_nodes` 原样复现，与 v6 judge prompt 输入一致，44 节点树 `projects/decomp/bench/gold/tree.md`）/ `key_values`（从 D3 特征派生，`present=true` + `evidence`=实际匹配文本）/ `mechanical_truth.any_key_value_present=true` / `l1_verdict=definite_hit` / `existing_judge_verdict.hit=true` / `agreement=agree`。

**完整性核验（通过）**：旧 12 锚点逐字节不变；新 8 锚点 l1_verdict 全=definite_hit、agreement 全=agree、3 个 sha256 全部与内容一致、key_values 全 present、distinct run=8、distinct gold_id=8。

## 3. 写 v2

`judge-calibration-set.json` 原地更新：`version 1→2`，`anchors 12→20`（旧 12 一条不删），`baseline` 重算。
- MISS 侧（m0）块沿用 v1 口径，值与不变式 `n_disagree_fp+n_agree+n_pending_l3=n_l1_decidable`（7+5+0=12）保持不变。
- 新增 `detail.n_definite_hit=8`（m1 侧）——这是让 θ 可算的新维度。
- `fp_rate_on_l1_decidable` 维持 v1 口径 = 7/12 = 0.5833（MISS 侧假阳率）。
- 注：θ 的 2×2 由 `calibration_matrix()` 直接从 anchors 重算（不从 baseline 读），故 baseline 的文档性选择不影响 θ。

## 4. 跑 θ（`python3 judge_drift_probe.py --calibrate`，0 LLM）

θ **已可算、校正层激活**（此前 T2b 因 m1=0 休眠）。实测输出：

```
p=0.4750 (n=440, source: rubric-v6-analysis.json hits_v6/n_judgments = 209/440)
2x2: TP=8 FP=7 TN=5 FN=0   m0=12 m1=8
q0(特异度)=0.4167  q1(敏感度)=1.0000  q0+q1>1 ✓
theta=0.0000  95%CI[0.0000,0.5562]  (Lee-Lab point_estimator + confidence_interval, 逐字公式)
```

| 量 | 值 |
|---|---|
| p（judge 判 hit 率） | 0.4750（209/440） |
| q0（特异度，m0 侧） | 0.4167（5/12） |
| q1（敏感度，m1 侧） | 1.0000（8/8） |
| q0+q1 | 1.4167 > 1 ✓（judge 优于随机，前提成立） |
| **θ（校正后真 hit 率，点估计）** | **0.0000**（Lee-Lab 原始值 −0.2600，clip 到 [0,1]） |
| **θ 95% CI** | **[0.0000, 0.5562]** |

**解读（诚实标注）**：θ 点估计落在下界 0，是因为 Lee-Lab 原始估计为负（−0.26）后被 clip。机制：judge 在本校准集上**敏感度远高于特异度**（q1=1.0 vs q0=0.4167），校正公式 `(p+q0−1)/(q0+q1−1)` 把裸命中率 p=0.475 向下修正到 ≤0。统计含义：judge 的裸 hit 率 p 不能作为真 hit 率的可靠估计——它假阳太多（特异度仅 0.42），校正后无偏真 hit 率下界为 0、上界 0.556。**这是有效结果，不是失败**：校正层从"休眠"变为"激活且给出保守下界"，后续漂移探测的第一道判据（θ CI 下界 < 基线 θ）现在有定义可用。

**结构性 caveat（必须披露）**：q1=1.0 是**选择构造的产物**——候选池只取 judge-hit 的节点，故每个真 hit 锚点必然也是 judge-hit（全落 TP），敏感度被乐观地钉在 8/8=1.0。这使 θ 点估计偏保守（偏向 0）。要得到无偏的 q1，需要补充"真 hit 但 judge 判 miss"（FN）的锚点——那需要从 judge-miss 池反向挖真 hit，超出本任务边界（本任务只补 definite_hit）。**当前 θ 应理解为"在 q1 上界=1.0 假设下的保守下界估计"，上界 0.556 是更稳健的读数。**

## 5. 锚点移除检验（RSI 要求）

去掉 1 个真 hit 锚点（C13）重算 θ：

| | 2×2 | q0 | q1 | θ 点估计 | θ 原始 | 95% CI |
|---|---|---|---|---|---|---|
| 全量（20 锚点） | TP=8 FP=7 TN=5 FN=0 | 0.4167 | 1.0000 | 0.0000 | −0.2600 | [0.0000, 0.5562] |
| 移除 C13（19 锚点） | TP=7 FP=7 TN=5 FN=0 | 0.4167 | 1.0000 | 0.0000 | −0.2600 | [0.0000, 0.5880] |

**结论（一行）**：移除单个真 hit 锚点 C13 后 θ 点估计与原始值**零变化**（Δθ=0.0000），CI 仅从宽 0.5562 略展到 0.5880——**无单锚点支配**，锚点集稳健。（对照：移除 1 个 miss 锚点 C1 使 q0 从 0.4167→0.4545，θ 仍 0.0000、CI[0,0.5349]，同样稳健。）

## 6. commit

只加指定文件（worktree 有 persona-advisor 脏文件，**绝不 `git add -A`**）：
```
git add modules/G-think-mechanism/autonomous-reliability/judge-calibration-set.json \
        modules/G-think-mechanism/autonomous-reliability/drift-probe-receipt-v4.md \
        modules/G-think-mechanism/autonomous-reliability/judge_drift_probe.py
git commit -m "T6: 校准集 v2 补真 hit 锚点(m1>0), θ 激活, 锚点移除检验"
```
`judge_drift_probe.py` 有一处必要小改：原 `if len(anchors) != 12: die()` 硬校验在 `--calibrate` 分支**之前**执行，v2（20 锚点）会在任何模式下中止；放宽为 `>= 12`（12 仍是 v1 下限，少于 12 仍 die）。任务卡明确"若改了 judge_drift_probe.py 也加"。

## 7. 验收自检

- [x] v2 锚点数 = 12 + 8 = **20**（≥17）；新增锚点 l1_verdict 全 = definite_hit
- [x] 新增锚点跨 **8** 个 run（≥3）
- [x] θ 可算（m1=8>0 且 q0+q1=1.4167>1）：θ∈[0,1]=**0.0000**，CI 下界 0.0000 < 上界 0.5562（点估计=下界，因原始值负被 clip，见 §4 解读）
- [x] 锚点移除检验一行结论：移除 C13 → Δθ=0.0000，无单锚点支配（§5）
- [x] commit 只含指定文件（`git show --stat` 核）

## 边界遵守

- 未删/未改旧 12 锚点（逐字节核验）；未重跑 judge、未调 LLM、未跑实验
- 机械核验用现成脚本（verify_v3 谓词），未自造判定逻辑
- 题面行不计入 agent 产出
- 候选池充足（159 definite_hit），无"候选池枯竭"情形

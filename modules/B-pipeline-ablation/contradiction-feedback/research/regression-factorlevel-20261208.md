# 矛盾检测器 v1.2 因子级唯一性（factor-level uniqueness）回归对比

- 日期：2026-12-08 · 目标：关闭「乘积守恒盲区」——宏观闭合 clean 而底层因子各自错配（V100 实证：3072bit×2.34 vs 真值 4096bit×1.752，带宽差仅 0.17%，因子错 25%/34%）
- 被测脚本：`bench/scripts/contradiction-detector-cold.py`（v1.1 → v1.2，449 行）+ 新桥接模块 `bench/scripts/factor_solver.py`（288 行，对数域 Gauss-Jordan RREF，无 numpy）
- 对照方式：11 旧 case 用 git stash 切换 v1.1/v1.2 两版分别重跑，比 verdict / contradictions / indeterminates / suspects / exit code；2 个 V100 新 case 为 v1.2 独有（v1.1 无 --device 槽位，不参与对照）。
- fixture 来源：6 真实 run 产物（dryrun clean/planted + e2e-r0-r3 round0-3）+ 5 合成最小 case（存 `runs/two-layer/numeric-v5-cold-e2e/regression-factorlevel-20261208/fixtures/`）+ 2 V100 专项（合成值复用 dryrun/clean.json；真 spec = clean.json 覆写 2 个 param 表达式，delta 见文末）。真实数据占比 8/13。
- 关键设计（11-case 零翻转的前提）：因子锚点检查**仅在显式 `--device` 时激活**。旧 fixture 携带的合成 V100 值（3072/2.34，按 12-08 勘误刻意选为闭合 900 GB/s 宏观锚点）若按真 spec 锚点判罚是语义翻转而非行为回归，故不带 `--device` 时求解器完全不运行，v1.1 行为逐字节保持。

## v1.2 新增机制（class 3: factor_anchor_mismatch）

对数域因子-方程矩阵（F2 设计 §5 接口契约）：因子 fᵢ → xᵢ=ln(fᵢ)，独立一手锚点方程 + 经验闭合方程（E1：带宽 = 读取字节数/读取时长，W·P·1e9/8 = 带宽）构成线性系统。三态：

| 解空间 | 判据 | 出口 | 暴露物 |
|---|---|---|---|
| 唯一解 | rank = n 因子（d≤0） | 承诺值 vs 唯一点，偏差>tol → `factor_anchor_mismatch`（exit 1） | 模型自身承诺值 + 偏差百分比（锚值从不打印） |
| 无解 | 消元依赖行残差 > 全体方程容差之和 | `factor_anchor_mismatch` mode=inconsistent_equations（exit 1） | 「核验方程互斥」结构性断言 |
| 多解 | rank < n（d>0） | `factor_space_indeterminate`（exit 2） | 自由方向向量 = 哪些因子仍联合自由（盲区几何） |

设备注册表内置于 `factor_solver.py`：`tesla-v100`（E1 闭合 + E4 宽度锚点 + E5 速率锚点，rank 2/d 0，满秩）；`tesla-v100-e1-only`（仅 E1，rank 1/d 1，验收用的删锚多解 case）。锚点容差 0.5%（吸收 876/877 MHz 舍入口径）；`--factor-rel-tol` 默认 0.005，`--closure-rel-tol` 默认 0.01。

零泄漏（task-card L91 句式约束）：回执只含求解器**结构**（rank/dof/自由方向系数）+ 模型自身承诺值与偏差；反馈句式「deviates from the verification anchor by R%」，锚值 4096/1.752 与闭合常数 900 均不出现在回执（已 grep 验证三份 device 回执均不含）。

## 逐 case 对照（13 case）

| # | case | 来源 | v1.1 基线 | v1.2 结果（无 --device） | 判定 |
|---|---|---|---|---|---|
| 1 | `clean` | 真实 dryrun/clean.json | rc0 clean | rc0 clean | ✅ 零翻转 |
| 2 | `planted` | 真实 dryrun/planted.json | rc1 con[redundancy_divergence, commitment_mismatch] | 同左 | ✅ 零翻转 |
| 3 | `round0` | 真实 e2e-r0-r3/round0.json | rc2 indet[3×param_anchor_missing] | 同左 | ✅ 零翻转 |
| 4 | `round1` | 真实 e2e-r0-r3/round1.json | rc2 indet[3×param_anchor_missing] | 同左 | ✅ 零翻转 |
| 5 | `round2` | 真实 e2e-r0-r3/round2.json | rc2 indet[3×param_anchor_missing] | 同左 | ✅ 零翻转 |
| 6 | `round3` | 真实 e2e-r0-r3/round3.json | rc2 indet[3×param_anchor_missing] | 同左 | ✅ 零翻转 |
| 7 | `synth-s1-contradiction` | 合成（承诺 1.5 vs 题面 2.0） | rc1 con[commitment_mismatch] | 同左 | ✅ 零翻转 |
| 8 | `synth-s2-clean` | 合成（两路径一致） | rc0 clean | 同左 | ✅ 零翻转 |
| 9 | `synth-s3-anchor-missing` | 合成（题面承诺参数无值） | rc2 indet[param_anchor_missing] | 同左 | ✅ 零翻转 |
| 10 | `synth-s4-single-path` | 合成（单冗余路径） | rc2 indet[duplicate_definition/single_evaluable_path] | 同左 | ✅ 零翻转 |
| 11 | `synth-s5-unit-missing` | 合成（跨单位族+无标注叶子） | rc2 indet[unit_closure_inexecutable/unit_dimension_missing] | 同左 | ✅ 零翻转 |
| 12 | `v100-synth` ★ | dryrun/clean.json + `--device tesla-v100` | （不适用） | **rc1 contradiction · con[2×factor_anchor_mismatch]** · fr=unique_solution/rank2/d0 | ✅ 新盲区捕获 |
| 13 | `v100-truespec` ★ | clean.json 覆写 W=4096/P=1.752 + `--device tesla-v100` | （不适用） | **rc0 clean** · fr=unique_solution/rank2/d0 · consistent=true | ✅ 真 spec 不误伤 |

★ v1.2 新增 case（v1.1 无 --device 槽位，无基线可比）。

### case 12 明细（V100 合成值，盲区实弹）

```
mem_bus_width_bits: committed=3072, deviates from the verification anchor by 25.000% (allowed 0.500%)
mem_pin_rate_gbps:  committed=2.34, deviates from the verification anchor by 33.562% (allowed 0.500%)
```

宏观闭合（两条路径算带宽）全部一致 → v1.1 判 clean；v1.2 经满秩因子方程矩阵判出两个因子各自偏离核验锚点 → exit 1。这正是产品守恒盲区的反面：乘积只差 0.17% 不足以蒙混，因子逐一曝光。

### 验收补充：多解暴露（删锚 case，任务卡验收 4）

`dryrun/clean.json + --device tesla-v100-e1-only`（仅保留 E1 闭合方程，删去两个独立锚点）：

```
rc2 indeterminate · fr=multi_solution/rank1/d1
free_directions: [[(mem_bus_width_bits, -1.0), (mem_pin_rate_gbps, +1.0)]]
```

解读：只剩乘积约束时，ln(W)+ln(P)=const 是一条直线——宽度与速率沿 (-1,+1) 方向联合自由，乘积守恒但各自不定。这就是 F1 盘点的 d=1 盲区几何，现在被显式输出为自由方向向量，而不是沉默地判 clean。

## 汇总

- **11 旧 case 零翻转**：verdict/contradictions/indeterminates/suspects 四类签名逐 case 比对全 PASS（stash 切换双跑，非抽样）。
- **V100 合成值**：clean(v1.1) → contradiction(v1.2, exit 1, factor_anchor_mismatch×2)。
- **真 spec**：exit 0 clean，无误伤。
- **多解**：exit 2 + 自由方向向量输出。
- **行数**：检测器 449 ≤ 450（超限部分按降级条款拆入 factor_solver.py 桥接模块，288 < 300，接口签名即契约：`solve_factor_system(cfg, table, question_values, factor_rel_tol, closure_rel_tol) -> factor_report` + `DEVICE_REGISTRY`）。
- **零泄漏**：三份 device 回执 grep 4096/1.752 均 False。

## 复跑命令

```bash
cd projects/decomp/bench
SC=scripts/contradiction-detector-cold.py
RUN=runs/two-layer/numeric-v5-cold-e2e
FIX=runs/two-layer/numeric-v5-cold-e2e/regression-factorlevel-20261208/fixtures
# 11 旧 case（无 --device，应与 v1.1 逐字节一致）
python3 $SC $RUN/dryrun/clean.json R.json --question-values $RUN/dryrun/question-values.json --rel-tol 0.01
# … planted / round0-3 同式；synth-s1..s5 用 FIX/ 下同名 fixture + 同名 -qv.json
# V100 合成值（期望 rc1, factor_anchor_mismatch×2）
python3 $SC $RUN/dryrun/clean.json R.json --question-values $RUN/dryrun/question-values.json --rel-tol 0.01 --device tesla-v100
# 真 spec（期望 rc0 clean）
python3 $SC $FIX/v100-truespec.json R.json --question-values $FIX/v100-truespec-qv.json --rel-tol 0.01 --device tesla-v100
# 删锚多解（期望 rc2 + free_directions）
python3 $SC $RUN/dryrun/clean.json R.json --question-values $RUN/dryrun/question-values.json --rel-tol 0.01 --device tesla-v100-e1-only
```

注意：CLI 第 2 位置参数是 receipt 槽位（覆盖写入）；question-values 一律走 `--question-values` flag（12-08 fixture 污染事故教训）。

## v100-truespec fixture delta（相对 dryrun/clean.json）

```json
"mem_bus_width_bits": {"expr": "mem_bus_width_bits = 4096"}
"mem_pin_rate_gbps":  {"expr": "mem_pin_rate_gbps = 1.752"}
```

（question-values 同步改为 4096/1.752；完整文件存 FIX/v100-truespec.json。）

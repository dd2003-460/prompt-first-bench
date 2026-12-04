# T28 回执：L4 值绑定增强（链式符号求值，单特征卡）

日期 2026-12-04 · 分支 main · 状态 ⚠️ 实现正确+零回归，但覆盖未达 40%（残余归因见 §5）

## 改动点（1 文件，最小化）

`mech_formula_judge.py`（+69/-1 行，仅 L4 `l4_value_consistency` 内）：

1. **pass 1.5 链式符号求值**（插在纯数值 pass 1 与 pass 2 之间）：
   - 除纯数值定义外，把 `<var> = <含其他变量的表达式>` 也收集为符号定义（`sym_defs`）。
   - 迭代定点求解：表达式里所有变量都已入 `gmap` 时求出该 var 值加入 `gmap`，
     反复到不动点（≤50 轮，超限打 stderr 日志停止）。
   - 纯数值定义优先（已在 `gmap` 的变量不被符号定义覆盖）。
2. **多源冲突**：符号定义对同一变量解出多个值 → 记入现有 `conflicts`（`src:'symbolic'`）
   且不进 `gmap`；后轮新解值与已采纳值不一致 → 撤出 `gmap`，下游检查点走现有
   `missing` 机制标 unverifiable（不用错值强判）。
3. `value_map` 序列化补 `src` 字段（numeric/symbolic），修 `n_sources` 对符号变量的 KeyError。

明确未做（遵任务书）：节点局部值优先（N170 状态见 §6）、5% 阈值（`L4_REL_TOL=0.05` 未动）、
L1/L2/L3/L5 未动、零 LLM、未改 s5_state_machine.py / 树文件、无 eval()。

## 验收（T27 树 sm-t0-r5e-conv-nobudget-T27.json 重跑）

| # | 指标 | before(T27-4) | after | 判定 |
|---|------|--------------|-------|------|
| 1 | L4 覆盖 | 15.7% (15p/4f/102u) | **15.7% (15p/4f/102u)** | ❌ 未达 ≥40%，归因见 §5 |
| 2 | N75/N76/N171 保持 fail | fail | **fail**（N75 14.48%/N76 7.77%/N171 5.16%） | ✅ 未吞真错 |
| 3 | L1/L2/L3 零回归 | L1 0.954 / L2 .6918/.7568/.7453 | **逐字段相同**（vs T27-4 同树） | ✅ |
| 4 | l4_injection_selftest | passed=True | **passed=True**（perturb V_weights） | ✅ |

**逐检查点 verdict 翻转 = 0**（before/after 121 检查点逐一比对 FLIPS={}）——本改动对 T27 树
纯增量（仅 R_max 新解出符号值），无任何既有判定被改变。

## 5. 残余 102 unverifiable 分类归因（覆盖为何未达 40%）

链式符号求值**机制正确**（R_max=BW_eff/V_weights 已由符号通道解出并验证），但 T27 树的
符号依赖图是**开放图**——19 个符号定义里绝大多数 RHS 引用了上游未定义或冲突变量，定点迭代
无种子可解。这是**树属性（信息缺失），非算法 bug**，故不调阈值掩盖。分类：

| 类别 | 数量 | 归因 |
|------|-----|------|
| decl-chain 分段不可解析 | 51 | 等式链含单位词/注释/多段（`{13.5 GB}{400 GB/s}` 等），clean 后仍含 CJK 残句或分式边界，非符号求值可解 |
| missing 操作数（上游变量无值） | 26 | RHS 引用的根变量在全树无纯数值/符号定义（BW_nominal/BW_mem/c_hour/P_dynamic/Lifetime_hours/Price_A/A_dequant/BW_ideal/compute_overlap/P_decode/T_prefill 等）——**树真缺信息** |
| value missing（actual 求不出） | 15 | 同上，表达式含未定义变量（FLOPS_base/BW_per_channel/N_nodes/E_total/c_hour/MFU 等） |
| 条件分支 LHS 多值 | 9 | 同节点 LHS 被互斥场景分支赋多值（FP16/INT8/INT4），分支条件不可判定 |
| 恒等式变量抵消 | 1 | RHS 变量成对抵消恒等于 1，无信息量 |

**结论**：要突破 15.7% 需树本身补全上游变量定义（missing 26+15=41 个）或放宽 decl-chain
分段解析（51 个）——二者均属树/抽取边界范畴，超出本任务「仅链式符号求值」边界。
符号求值通道已通电（R_max 实证），一旦上游变量补齐即可自动受益。

## 6. N170 状态说明

N170 `E_exp = E_prefill × 1.0526 × 1.0 + E_decode × 1.0526` 仍 **fail**（rel 22.47%）。
机制：E_prefill/E_decode 经全局 `gmap` 取众数（E_decode 冲突 67.4/1280 Ws 取众数），
RHS 代入求值后与声明值偏差 >5% → fail。任务书「明确不做节点局部值优先」，故 N170 维持
fail 不变（其状态变化若发生只会因上游众数改变，本次未动 gmap 众数逻辑）。

## conflicts 变化

纯数值 conflicts 20 个（A_prefill/BW_eff/BW_min/BW_req/BW_theoretical/C_amort/C_power/
E_decode/FLOPS_used/F_eff/M_comp/N_max/N_streams/P_success/R_dec/R_decode/R_overhead/R_th/
V_avail/V_weights）**完全不变**；符号通道新增 0 个符号 conflict（T27 树符号定义无同变量
多解）。R_max 由符号通道解出（src=symbolic）。

## 产物

- `mech_formula_judge.py`（改动，+69/-1）
- `/tmp/t28-after-T27.json`（after 机判输出）
- 本回执

# origin: ai
# T28 L5 数值维度判定回执（sub 实现, 2026-12-04）

## 判定规则（数值参与判据, 替代取值个数启发式）
- **数值维度(numeric_dim)** = 该维度**至少一个绑定**的 RHS 含算术运算符（`+ - * / ^ × ÷`）。
  - 数值定义：变量以数值参与公式运算（如 `M_comp = E[R] × (1+0.3×0.5) ≈ 1.587`、`BW_req = ... × ...`）。
  - 纯字面量赋值 = 条件分支/场景标签（如 `P_success = 0.8`、`R_overhead = 0.5`、精度 FP16/INT4 这类互斥场景取值），**无运算符 → 非数值维度**。
- 防误判：RHS 剥掉单个前导符号（`-5` 是场景标签不是运算）。
- **完备 gap 检测只对数值维度生效**；非数值维度跳过 gap 检测。
- **正交冗余检查不变**（同父兄弟 + 同 LHS + claim 数值集相同 = 冗余），对所有维度照常运行。
- 维度记录新增字段 `numeric_dim: true/false`（判定依据=是否存在数值定义绑定）。

## 实现（只改 mech_formula_judge.py L5 段, 28 行新增/10 行删除）
- `_l5_collect` 返回值新增 `numeric_bind: (var,nid)->bool`（该绑定 RHS 含算术运算符）。
- `l5_dimensional`：`numeric_dim = any(numeric_bind.get((var,nid)) for nid in binders)`；gap 检测条件 `if discrete` → `if numeric_dim`；`dim_records` 增 `numeric_dim` 字段；method 字符串更新。
- 未动 L1/L2/L3/L4；未改 s5_state_machine.py；未改任何树文件。

## M_comp 状态（按实际数据如实报告）
- **M_comp 是数值维度（numeric_dim=true）**：6 个绑定中 5 个为数值定义（N67/N68/N69/N70/N156 的 RHS 含 `×`/`+`，如 `M_comp = E[R] × (1+0.30×0.5) ≈ 1.587`），仅 N141 为纯字面量。
- 因此 **gap flag 保持 1 个**：2.33 → 8.99（gap 6.66 > 3×中位间隔 0.3715），语义=「部分保留 vs 完全失效」两档计算量放大倍数的天然断层。

## 排除出完备检测的维度清单（T27, 28 个非数值维度）
纯场景/条件标签赋值（LHS 多值或单点字面量, 无算术运算）：
`A_dec, A_decode, A_pre, A_prefill, B_kv, C_amort, C_power, E_base, E_prefill, MFU_sat, N_eff, N_new, N_out, N_prefix, P_price, P_residual, P_success, R_overhead, R_th, T_dep, U_util, b_dtype, block_size, d_head, group_size, n_heads, n_layers, tp_eff`
- 其中 `P_success`(27 绑定, 0.5–0.98 工作点取值)、`R_overhead`(12 绑定, 0.0/0.5/1.0 场景)、`A_prefill`(9 绑定, 1.0/11.0 场景)、精度类 `b_dtype/group_size` 等均为典型场景标签，符合 D 纠正（2026-12-04 S-20261204-05）预期。
- 数值维度 36 个（如 BW_*/E_*/N_*/M_comp/V_* 等以数值代入公式的量）保留 gap 检测。

## 正负对照
- **正对照（T27 原树）**：L5 冗余 = **0** ✅（正交检查不受影响）；gap = **1**（M_comp, 数值维度, 保持）。
- **负对照（N7_dup 注入, 仅内存构造）**：verbatim 复制 N7（id→N7_dup, 保留 parent_ids=['N1'] 为 N7 兄弟）→ **抓到冗余** ✅：`pair=[N7, N7_dup], variable=V_weights, shared_values=[13.5]`。正交检查未受影响。

## 回归证据（逐字段零回归）
- T27（重跑 vs `mech-judge-T27-4.json`）：L1_parseable / L1_per_node / L2_closure / L3_engine_self_test / L3_model_alignment / L3_derivation_consistency 全部 **SAME** ✅。
- T26（重跑 vs `mech-judge-T26.json`）：同上六层全部 **SAME** ✅。
- L4 stats（T27）：checkpoints=121, pass=15, fail=4, unverifiable=102 ✅（与基线一致, fail={N75,N76,N170,N171} 不变）。
- 改动仅 L5 段（+28/-10 行）, 纯增量字段 `numeric_dim` + gap 门控收紧, L1-L4 行为零变化。

## 产物
- 机判输出（含 numeric_dim 字段）：`/tmp/t28nd-T27.json` / `/tmp/t28nd-T26.json`
- 改动文件：`mech_formula_judge.py`（L5 段, +28/-10 行）

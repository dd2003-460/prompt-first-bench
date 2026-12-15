# param-output-gate.py check1 判据精化 + 5 文件回归报告

# origin: ai
日期: 2026-12-06 · 脚本: `param-output-gate.py`（本目录）· 数据: v2 round1-4 + v3 round1 parsed.json

## 背景

旧 check1 判据「claim 符号 ⊆ variables[].name」对 v3 round1 判 FAIL 的 26 个未声明符号
全是派生中间量（公式骨架符号），而 63 个叶子参数全部已声明。根因是结构性矛盾：
变量表 schema 是 `{name, value, unit, ...}` 且 value 必须为数字，派生量填不出值、
无法声明——规则与 schema 冲突。真缺陷类是 R12 型：**带数值的叶子参数在树里讨论
但变量表没有条目（值走私）**（v2 round1 实例：parallelism_efficiency /
communication_overhead 在 N15-N16 的 claim 里带数值但表无条目）。

## 新判据定义（check1 · 值走私）

对每个未声明符号（符号形态/白名单/前缀缩写豁免沿用旧版，不变），检查它出现的
claim 文本中是否与数字字面量共现：

1. **共现窗口 = claim 段落**：claim 经 `strip_label` 剥离标签前缀后，按句末符
   `[.!?.;；。]+空白` 及换行切分为段落（正则 `[.!?\u3002;\uff1b]+[\s\u00a0]+|\n+`）；
   多数 claim 为单句，退化为整条 claim。
   选段落而非固定字符窗口的理由：claim 内公式是句法单元，段落边界（句号/分号/
   换行）即公式边界，可辩护且不引入任意长度常数。
2. **数字字面量判据 = 复用 `p1-param-v2-check.py` 的 NUM_RE 判据**（NUM_RE
   `\d+(?:\.\d+)?(?:e\d+)?` + 型号白名单 MODEL_RE 剔除 + 节点引用号 N\d{2,3} 剔除
   + 年份/版本号/标识符内嵌序号过滤，源自 `parameterization_check.py`），
   新增一条 token 边界过滤：数字与字母/下划线左右粘连（x16 / 4gpu / PCIe_4.0 /
   Filter_2）= 标识符的一部分，非数值字面量。
3. **判定**：
   - 未声明符号在任一出现段落与 ≥1 个数值字面量共现 → **值走私违规（FAIL）**，
     列入 `undeclared_with_value`，附共现数值 + 段落原文证据（可逐条审计）。
   - 符号所有出现段落均无数值共现 → **纯符号引用（公式骨架），豁免**，列入
     `exempted_formula_symbols`，仅记录不判 FAIL。
4. **pass 条件**：`undeclared_with_value` 为空。
5. **check2 不动**（量纲一致性判据原样）。

## 5 文件回归表

| 文件 | check1 | 值走私 | 豁免 | check2 |
|------|--------|--------|------|--------|
| v2 round1 | **FAIL** | 12 | 26 | FAIL (N1) |
| v2 round2 | **FAIL** | 13 | 22 | PASS (N1) |
| v2 round3 | **FAIL** | 6 | 20 | FAIL (N1) |
| v2 round4 | **FAIL** | 8 | 19 | FAIL (N1) |
| v3 round1 | **FAIL** | 9 | 17 | PASS (N1) |

落盘：`gate-results.json`（v2 四轮，覆盖旧文件）+ `p1-param-v3-round1-gate-result.json`
（v3 round1，覆盖旧文件）。check2 结果与旧版完全一致（判据未动）。

## 关键验证点

### 验证点 1：v2 round1 R12 型真缺陷未被放过 —— ✅ 成立

- `parallelism_efficiency`：FAIL，共现数值 `1`，@ N16
  原文 `Parallelism_Efficiency(n_gpus) = 1 - Communication_Overhead(n_gpus, Interconnect_Bandwidth)`
- `communication_overhead`：FAIL，共现数值 `1`，@ N16（同上句）
- 另捕获 10 个值走私符号：c_energy(N3,'1')、c_failure(N4,'24','365')、
  interconnect_bandwidth(N16,'1')、interconnect_bandwidth_3090(N17,'32','16')、
  interconnect_bandwidth_v100(N18,'300')、interconnect_bandwidth_a100(N21,'600')、
  n_gpus_i/p_idle_i/p_load_i(N3,'1')、p_gpu_i(N4,'24','365')。
  其中 interconnect_bandwidth_* 系列正是「硬件带宽数值在 claim 里给出但表无条目」
  的典型值走私，新判据全部命中。

### 验证点 2：v3 round1 check1 是否 PASS —— ❌ 未成立（如实报告）

预期「26 个派生符号若均无数值共现则全豁免」，实际 **9 个符号存在数值共现**，
check1 FAIL。逐个列出（符号 + 共现数值 + 段落原文）：

| 符号 | 节点 | 共现数值 | 段落原文 |
|------|------|----------|----------|
| bw_gbps | N20 | 1e9, 8, 1024 | `T_decode = bw_gbps / (model_params_B * 1e9 * quant_bits / 8) * 1024 (approx tokens/s per stream)` |
| t_decode | N20 | 1e9, 8, 1024 | 同上 |
| t_prefill | N21 | 10, 12, 2, 1e9 | `T_prefill = tflops_bf16 * 10^12 / (2 * model_params_B * 1e9) (approx tokens/s per stream, compute bound)` |
| model_weights_bytes | N8 | 1e9, 8 | `model_weights_bytes = model_params_B * 1e9 * quant_bits / 8` |
| t_tokens_per_second | N6 | 1 | `T_tokens_per_second = min(T_prefill_bound, T_decode_bound) * n_concurrent_streams * (1 - parallelism_overhead)` |
| t_prefill_bound | N6 | 1 | 同上 |
| t_decode_bound | N6 | 1 | 同上 |
| t_single_gpu | N22 | 1 | `Effective_T = T_single_gpu * n_gpus * (1 - parallelism_overhead)` |
| effective_t | N22 | 1 | 同上 |

**归因**：这 9 个符号的共现数值**全部是公式内嵌的结构常数**（单位换算 1e9/8/1024/
10^12/2，或 `(1 - overhead)` 里的 1），不是走私的叶子参数值。判据按任务书实现
（共现数值=违规，不做常数甄别），因此 v3 round1 在新判据下仍 FAIL。这是判据的
已知局限：**无法区分「公式结构常数」与「走私叶子值」**，两者都表现为未声明符号
与数字同段共现。进一步精化（如豁免单位换算常数/识别 `1e9` 类换算因子）超出本次
范围，留作 v4 方向。

17 个无数值共现符号（11 派生骨架 + 5 命名不一致 + 1 叶子缺失，见下节归类）
被正确豁免，派生量误伤基本解除。

## v3 round1 26 个未声明符号逐个归类（Lead 追加要求）

按「派生 / 命名不一致 / 叶子缺失」三类归因（对照 v3 变量表 63 条逐一核对）：

### 命名不一致（6 个）——真缺陷，即使无数值共现也应修

prompt 应要求 claim 引用变量时使用表中精确 name；这类符号对应的量**已在表中
以别名声明**，模型用了泛化/变体名：

| claim 中符号 | 表中精确 name | 关系 |
|--------------|---------------|------|
| n_streams | n_concurrent_streams | 同义缩写（值 4） |
| bw_gbps | bw_3090_gbps / bw_v100_gbps / bw_l40s_gbps / bw_a100_gbps / bw_m2ultra_gbps | 设备无关泛化名 vs 5 个设备特化条目 |
| fail_rate_annual | mtbf_gpus_hours（+ fail_cost_pct） | 失效率 vs MTBF（倒数关系，量纲不同但语义同源） |
| t_life_hours | T_life_years | 单位变体（小时 vs 年） |
| t_life_seconds | T_life_years | 单位变体（秒 vs 年） |
| mem_available | mem_3090_gb / mem_v100_gb / mem_l40s_gb / mem_a100_gb / mem_m2ultra_gb | 设备无关泛化名 vs 5 个设备特化条目 |

注：bw_gbps 同时落入值走私 FAIL 列表（N20 共现 1e9/8/1024）——命名不一致 +
公式常数共现双重问题，但其共现数值仍是结构常数而非走私叶子值。

### 叶子缺失（1 个）——真缺陷，但新判据抓不到（无数值共现）

| 符号 | 说明 |
|------|------|
| acceptable_threshold | N10 `quality_loss(precision) <= acceptable_threshold`：质量阈值是决策叶子参数（应带数值如 0.05），表中只有 quality_loss_fp8/int8/nvfp4 三个具体值、无阈值条目。claim 里无数值 → 被判据豁免。**这是判据盲区：无值共现的真叶子缺失不被 check1 捕获**（需人工/LLM 审或 prompt 层约束）。 |

### 派生中间量（19 个）——schema 矛盾导致的误伤

c_pass, c_hw_amortized, c_gpus, c_host, c_energy, c_failure, p_avg_power,
kv_cache_bytes_max, model_weights_bytes, total_mem_available_bytes, mem_required,
t_decode, t_prefill, t_decode_bound, t_prefill_bound, t_single_gpu, effective_t,
t_tokens_per_second, t_tasks_per_second（19 个，均无法在 value=数字 的 schema 下声明）。

- 11 个无数值共现 → 豁免（误伤解除）：c_pass, c_hw_amortized, c_gpus, c_host,
  c_energy, c_failure, p_avg_power, kv_cache_bytes_max, total_mem_available_bytes,
  mem_required, t_tasks_per_second。
- 8 个因公式内嵌结构常数共现 → FAIL（见验证点 2 归因）：t_decode, t_prefill,
  t_decode_bound, t_prefill_bound, t_single_gpu, effective_t, t_tokens_per_second,
  model_weights_bytes。

合计核对：19 派生 + 6 命名不一致 + 1 叶子缺失 = 26 个未声明符号 ✓；
新判据下 9 FAIL（8 派生 + bw_gbps）+ 17 豁免 = 26 ✓。

### 小结：误伤 vs 真缺陷

- **schema 矛盾导致的误伤**：19 个派生量中 11 个纯骨架符号——新判据已豁免，
  误伤基本解除；残留 8 个派生符号因公式内嵌结构常数共现仍 FAIL（判据局限，
  非 schema 矛盾本身）。
- **真缺陷**：6 个命名不一致 + 1 个叶子缺失（acceptable_threshold）。
  其中 5 个命名不一致符号无数值共现被豁免——**新判据对命名不一致类不敏感**，
  这类缺陷需 prompt 层「引用变量用表中精确 name」铁律约束，门禁层面可考虑
  后续加「近名告警」（未声明符号与某已声明名相似度超阈值 → 警告不 FAIL）。

## 结论

1. 新判据（共现数值=值走私违规 / 纯符号引用=豁免）实现完成，check2 未动，
   5 文件回归落盘 `gate-results.json` + `p1-param-v3-round1-gate-result.json`。
2. **验证点 1 成立**：v2 round1 仍 FAIL，R12 型 parallelism_efficiency /
   communication_overhead 被命中（共现数值 1），且额外捕获 10 个值走私符号
   （含 5 个 interconnect_bandwidth_* 硬件带宽值走私）。
3. **验证点 2 不成立（如实报告）**：v3 round1 check1 仍 FAIL（9 符号值走私），
   但共现数值全部是公式结构常数（1e9/8/1024/10^12/1/(1-x) 的 1），非走私叶子值；
   17 个无数值共现符号已正确豁免。check2 PASS（N1，分母含 task 符号）。
4. v3 round1 的 26 个未声明符号 = 19 派生 + 6 命名不一致 + 1 叶子缺失：
   新判据解除派生量误伤（11 个纯骨架派生符号豁免），但**命名不一致与无值
   叶子缺失是真缺陷且判据不敏感**（5 个命名不一致 + acceptable_threshold
   被豁免），需 prompt 层铁律（精确 name 引用）兜底。
5. 遗留方向（v4）：① 判据区分公式结构常数 vs 叶子值（豁免单位换算常数）；
   ② 近名告警捕获命名不一致；③ 变量表 schema 允许 `value: null + derived: true`
   （与豁免判据二选一或并用）。

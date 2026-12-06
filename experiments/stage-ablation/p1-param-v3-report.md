# P1 参数化 prompt v3 · round1 门禁验证报告（2026-12-06）

## v3 改动（相对 v2，仅铁律节新增两条，其余不变）

1. **符号声明铁律**（铁律节第 8 条）：公式/claim 中出现的每个变量符号必须在变量表中声明（name 字段），未声明 = 违规；写 claim 前先列符号逐一对照变量表，缺则补条目。
2. **分母量纲铁律**（铁律节第 9 条）：目标函数分母单位必须是「任务」(task) 不是 token；token 吞吐须显式引入换算因子 `tokens_per_task` 并声明入变量表，使分母化为 tasks/time。

prompt 文件：`projects/AI-计算科学/D1-persona-align/tasks/understanding-d/prompts/P1_decompose_param_v3.md`

## 验证配置

- 题面：`runs-s5-sm-l4-disambig.json` question 字段（S5 题，Qwen3-27B 本地工作站选型）
- 模型：27b @ 127.0.0.1:8787，temp=0.7，max_tokens=8000，enable_thinking=False
- 首次尝试（temp=0.7）即解析成功：26 nodes / 63 variables，out_len=17858（26.1s）
- 门禁：`param-output-gate.py`（本次加了 `--file/--tag` 文件覆盖模式，默认 v2 行为回归验证一致）

## 门禁结果（v3 round1）

| 检查 | 结果 | 证据 |
|------|------|------|
| check1 符号完整性 | **FAIL**（26 未声明符号） | 见下方失败模式分析 |
| check2 量纲一致性 | **PASS**（节点 N1） | 分母 = `(T_tasks_per_second * T_life_seconds)`，含 task 符号；且 `tokens_per_task` 已声明入变量表（63 条之一） |

## check1 失败模式分析（关键发现）

26 个未声明符号**全部是派生/中间量**（composite），无一遗漏叶子参数：

- 顶层目标函数符号：`c_pass`、`c_hw_amortized`、`c_energy`、`c_failure`、`t_tasks_per_second`、`t_life_seconds`
- 中间复合量：`kv_cache_bytes_max`、`mem_required`、`model_weights_bytes`、`t_decode`、`t_prefill`、`t_single_gpu`、`effective_t`、`t_decode_bound`、`t_prefill_bound`、`n_streams`、`p_avg_power`、`fail_rate_annual`、`bw_gbps`、`c_gpus`、`c_host`、`mem_available`、`total_mem_available_bytes`、`t_life_hours`、`acceptable_threshold` 等

模型声明了全部 63 个叶子值（硬件规格/价格/功耗/吞吐/精度损失等），但系统性跳过中间符号。

**根因（结构性矛盾）**：v3 铁律要求「claim 中每个符号必须声明」，但变量表 schema 是 `{name, value, unit, source, note}` 且 value 是数字——派生中间量没有固有数值，模型无法在不违反 schema 的前提下声明它们。规则与 schema 冲突时模型选择了只声明叶子。

**v4 方向建议**（未实施）：二选一——① 变量表 schema 允许 `value: null` + `derived: true`（派生量声明条目，note 写推导式）；② 门禁 check1 豁免「仅出现在公式骨架、不作为叶子值」的符号（需先定义判据）。

## 与 v2 四轮对比

| 轮次 | check1 | check2 | 备注 |
|------|--------|--------|------|
| v2 r1 | FAIL (38) | FAIL | 分母 `Throughput_effective * T_time_horizon`（token 口径） |
| v2 r2 | FAIL (35) | PASS | 分母含 `Throughput_tasks_per_year` |
| v2 r3 | FAIL (26) | FAIL | 分母 `Throughput_effective * T_life_years` |
| v2 r4 | FAIL (27) | FAIL | 分母 `Throughput_effective * T_operation_hours` |
| **v3 r1** | **FAIL (26)** | **PASS** | 分母 `T_tasks_per_second * T_life_seconds` + `tokens_per_task` 已入表 |

- **check2**：v2 四轮 1/4 PASS（且 r2 靠运气写出 task 符号）→ v3 首轮即 PASS 且 `tokens_per_task` 换算因子按铁律显式入表。分母量纲铁律有效。
- **check1**：数量持平（v2 均值 31.5 → v3 26），但构成改善——v2 未声明符号混杂叶子参数（如 `interconnect_bandwidth_3090`、`bytes_per_param_precision`），v3 未声明符号 100% 是派生量，叶子声明率显著提高。符号声明铁律部分有效（叶子层），派生层受 schema 矛盾阻塞。

## 结论

- 门禁**未全过**：check2 PASS，check1 FAIL（26 派生符号未声明）。
- 不硬凑 pass：check1 的失败是真实的，且暴露了 v3 规则与变量表 schema 的结构性矛盾（派生量无数值可填）。
- 下一步（待 D 裁）：v4 修 schema（允许派生量声明条目）或修门禁（豁免派生符号），再跑 1 轮验证。

## 落盘文件

- `p1-param-v3-round1-raw.txt` / `.parsed.json`
- `p1-param-v3-round1-gate-result.json`
- `p1-param-v3-round1-run.log`
- `p1-param-v3-run.py`（run 脚本）
- `param-output-gate.py`（+`--file/--tag` 模式，默认行为回归验证一致）

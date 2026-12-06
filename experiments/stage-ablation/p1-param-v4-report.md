# P1 参数化 prompt v4 · round1 门禁验证报告（2026-12-06）

## v4 改动（相对 v3，仅铁律节新增一条，其余逐字一致）

**引用变量铁律**（铁律节第 10 条，v4 新增）：claim/公式中引用的每个变量必须使用变量表中的精确 name（含设备后缀等），禁止用泛化别名（如 `bw_gbps` 代替 `bw_3090_gbps`、`n_streams` 代替 `n_concurrent_streams`）。同一量在表中有唯一 name，引用必须精确匹配。

prompt 文件：`projects/AI-计算科学/D1-persona-align/tasks/understanding-d/prompts/P1_decompose_param_v4.md`
（diff 验证：相对 v3 仅版本头 + 第 10 条，无其他改动。）

## 配套门禁精化（check1 结构常数豁免）

v3 round1 的 9 个 check1 违规符号，共现数值**全部**是 `1e9 / 8 / 1024 / 10^12 / (1-x)` 这类公式骨架结构常数（bit↔byte、B↔B、TFLOPS 换算），不是实例值——旧判据把它们当值走私是误伤。精化判据（已落盘 `param-output-gate.py` 文件头，逐条可辩护）：

- **STRUCTURAL_CONSTANTS** = 2 的幂 {1,2,4,8,16,32,64,128,256,512,1024} ∪ 十进制/SI 换算 {10,100,1000,1e6,1e9,1e12} ∪ {0}。
- 未声明符号与「非结构」数值共现 = 值走私（FAIL）；共现数值全为结构常数或为 0 = 公式骨架，豁免，回退 `exempted_formula_symbols`。
- 指数形式 `base^exp` 先求值再判（覆盖 `10^9`/`10^12` 写法）；求值结果 ∈ 集合 → 豁免，否则保守保留底数。
- 刻意不豁免：历法常数 60/24/365/3600/8760（常承载实例假设）与任意整数（4 卡阈值、16/32 GB/s 带宽值）。已知盲区：恰为 2 的幂的小整数阈值会被豁免，由 prompt 侧「题面给定值必须进变量表」兜底。

**回归锚**：v2 r1-4 重跑后仍全部 FAIL（见下），R12 型真缺陷（`interconnect_bandwidth_a100/v100` 的 600/300 GB/s 内联值）不被放过。

## 验证配置

- 题面：`runs-s5-sm-l4-disambig.json` question 字段（S5 题，Qwen3-27B 本地工作站选型）
- 模型：qwen3.8-27b-mtp @ 127.0.0.1:8787，temp=0.7，max_tokens=8000，enable_thinking=False
- 首次尝试（temp=0.7）即解析成功：20 nodes / 41 variables，out_len=10571（17.7s）
- 门禁：`param-output-gate.py`（精化后，`--file/--tag` 模式）

## 门禁结果（v4 round1）

| 检查 | 结果 | 证据 |
|------|------|------|
| check1 值走私 | **PASS**（0 违规 / 28 豁免） | 未声明符号（28 个派生量）的共现数值全为结构常数或 0 |
| check2 量纲一致性 | **PASS**（节点 N1） | 分母 = `T_throughput_tasks_per_year * T_life_years`，含 task 符号 |

check1 豁免的 28 个符号全是派生/中间量（`c_pass`、`c_amortized`、`t_decode_time`、`bw_gpu_gbps`、`mem_gpu_gb`…），叶子参数 41 个全部声明入表。

## 与 v3 对比

| 轮次 | check1 | check2 | 备注 |
|------|--------|--------|------|
| v2 r1-4 | FAIL (5/7/3/1) | 1/4 PASS | 精化判据下重跑，仍全 FAIL（回归锚保持） |
| v3 r1（旧判据） | FAIL (9 值走私) | PASS | 9 个违规符号共现数值全是 1e9/8/1024/10^12/(1-x) |
| v3 r1（精化判据重跑） | PASS (0 / 26 豁免) | PASS | 结构常数豁免命中全部 9 个 |
| **v4 r1** | **PASS (0 / 28 豁免)** | **PASS** | 首轮即双 PASS |

**关键验证点：v3 round1 的 6 个命名不一致符号在 v4 下的去向**

| v3 符号 | v4 下 | 状态 |
|---------|-------|------|
| `n_streams` | 消失；表内唯一 name = `n_concurrent_streams`（claim N7/N11/N14 精确引用） | ✅ 解决 |
| `bw_gbps` | 消失；表内 = `bw_3090_gbps`/`bw_v100_gbps`/`bw_m2u_gbps`/`bw_l40s_gbps`/`bw_a100_gbps`（设备后缀齐全） | ✅ 解决 |
| `fail_rate_annual` | 保留，但已声明入变量表（不再是未声明别名） | ✅ 合规 |
| `t_life_hours` | 消失；表内 = `t_life_years`（3 年口径，题面给定） | ✅ 解决 |
| `t_life_seconds` | 消失；同上 | ✅ 解决 |
| `mem_available` | 消失；表内 = `mem_total_required_gb` / `mem_kv_cache_per_token_mb` | ✅ 解决 |

6/6 全部解决（5 个别名消失被精确 name 取代，1 个转为正式声明）。引用变量铁律有效。

**附带观察**（如实记录，非门禁项）：
- v4 树更小（20 nodes/41 vars vs v3 26/63），结构常数 `24h*365days` 出现在 N4 claim 中——被 token 边界规则（数字粘连字母=标识符）正确过滤，未计入共现；这与历法常数不豁免的取舍叠加，意味着「24h/365days 写进 claim」目前不会被门禁抓到，属已知盲区（prompt 侧规则兜底）。
- v4 变量表出现了 search 来源的价格（`price_m2u_usd=4000` 等）——分解阶段填了未经检索的值，门禁不查 source 真实性，属另一维度问题。

## 结论

- v4 round1 **门禁双 PASS**（check1 0 违规 / check2 PASS），不硬凑：PASS 是精化判据 + 精确 name 铁律共同作用下的真实结果。
- 结构常数豁免判据落盘可辩护（文件头 docstring + 回归锚 v2 r1-4 仍 FAIL）。
- v3 的 6 个命名不一致符号 6/6 解决，引用变量铁律有效。

## 落盘文件

- `p1-param-v4-round1-raw.txt` / `.parsed.json` / `-run.log`
- `p1-param-v4-round1-gate-result.json`
- `p1-param-v4-run.py`（run 脚本，v3 脚本改 prompt 路径）
- `param-output-gate.py`（check1 结构常数豁免精化）
- `gate-results.json` / `p1-param-v3-round1-gate-result.json`（精化判据回归重跑产物）
- prompt：`projects/AI-计算科学/D1-persona-align/tasks/understanding-d/prompts/P1_decompose_param_v4.md`

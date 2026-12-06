# 参数化输出机械门禁报告（param-output-gate）

# origin: ai

日期: 2026-12-06 · 脚本: `experiments/stage-ablation/param-output-gate.py`（纯脚本确定性检查，无 LLM）
结果: `experiments/stage-ablation/gate-results.json` · 回归对象: `p1-param-v2-round{1,2,3,4}-raw.parsed.json`
题面口径锚: `s5-recon/s5-gold-spec.json`（c_pass 单位 ¢/task，分母 = 单位时间的有效**任务**吞吐）

## 检查1 符号完整性（D1）

**定义**: 从每个 node 的 `claim` 字段提取公式符号，检查是否都在 `variables[].name` 集合内（大小写归一化）。未声明符号 = 公式引用了变量表里没有的量（下游无法代入数值，分解不可执行）。

**符号形态**: 含下划线的英文标识符（snake_case）或 camelCase（首字母小写且内部含大写）。

**豁免规则**（脚本顶部常量，逐条可辩护）:

| 豁免 | 判据 | 可辩护性 |
|---|---|---|
| 数字字面量（$2000/64K/3yr/8760/27e9） | token 不以字母开头或为纯数字 → 天然不匹配符号形态 | 题面给定常数，不是符号 |
| 单位词（GB/W/¥/kWh/tok…） | `UNIT_WHITELIST`（27 词） | 物理/货币/吞吐单位，非公式变量 |
| 专有名词（PCIe/NVLink/CUDA/vLLM/RTX…） | `PROPER_NOUN_WHITELIST`（15 词） | 题面给定的硬件/软件/互连名，非变量 |
| 单字母（n/i/X/f） | 长度 1 排除 | 惯例下标/占位符，非声明对象 |
| 节点引用号 N\d+ | `NODE_REF_RE` | 树内引用，非公式符号 |
| 裸英文单词（Hardware/Option/precision…） | 无下划线且非 camelCase → 结构性不视为标识符 | 自然语言词，无需逐词白名单 |
| 标签前缀（"Label: 公式"） | 冒号前无运算符时整段剥离 | 节点标题不是公式 |
| 尾下划线残缺 token（`thr_3090_{precision}` → `thr_3090_`） | 剥尾下划线后按完整名查 | 花括号占位切分伪影，规范化名字后仍如实报未声明 |
| 前缀缩写（`Cost_host_4gpu` 之于已声明 `Cost_host_4gpu_USD`） | 真前缀且止于词边界 → 视为简写通过 | 同一变量的单位后缀省略，非新符号 |

**输出**: 未声明符号列表 + 出现节点 id（`gate-results.json` → `check1.undeclared[]`）。

## 检查2 量纲一致性（D2）

**定义**: 定位目标函数节点（claim 含 `c_pass =`，4 轮实证均为 N1 且唯一），取 `=` 后第一个 `/` 之后的分母侧，判定是否有任务吞吐语义：
- **(a)** 分母含换算因子符号（`tok_per_task` / `tasks_per_token` 正则匹配，大小写不敏感），或
- **(b)** 分母符号名含 `task` 而非 `token`。

**假设**（4 轮实证成立）: 分子不含 `/`；目标函数节点唯一。

**输出**: pass/fail + 目标函数节点 id + 分母原文片段与判定依据。

## 4 轮回归结果

| 轮 | check1 符号完整性 | 未声明符号数 | check2 量纲一致性 | 目标函数节点 | 分母原文 |
|---|---|---|---|---|---|
| round1 | **FAIL** | 38 | **FAIL** | N1 | `(Throughput_effective * T_time_horizon)` — token 吞吐 × 年限，无任务换算 |
| round2 | **FAIL** | 35 | **PASS** | N1 | `(T_life_years * Throughput_tasks_per_year)` — 满足 (b)，`Throughput_tasks_per_year` 含 task |
| round3 | **FAIL** | 26 | **FAIL** | N1 | `(Throughput_effective * T_life_years)` — 同上，token 口径 |
| round4 | **FAIL** | 27 | **FAIL** | N1 | `(Throughput_effective * T_operation_hours)` — 同上，token 口径 |

**check1 典型未声明符号（真缺陷抽样）**:
- round1: `parallelism_efficiency` / `communication_overhead`（N15-N16，多卡扩展效率讨论但变量表无条目 = 三层对账发现的 R12 类缺陷，被门禁抓到）；`interconnect_bandwidth_*`（N17-N21）；`kv_cache_size`、`throughput_effective`、`c_pass` 本身（N1 目标函数符号均未声明）。
- round4: `n_gpus` / `n_concurrent`（自由变量，题面要求纳入，变量表竟无条目）；`weights_size`、`mem_total`（N6-N19 反复使用）。
- 4 轮共性: `c_pass` 自身与 `c_energy`/`c_failure`/`c_hardware_amortized` 从未进变量表——目标函数符号缺失是系统性缺陷。

**check2 判定**: round2 的分母 `Throughput_tasks_per_year` 是真正的任务吞吐（其 N7 又用 `Avg_Tokens_per_Task` 做了 token→task 换算，但该换算因子符号本身未声明 → check1 抓出），故 check2 PASS 而 check1 FAIL，两检查正交互补。round1/3/4 分母是 token 吞吐 × 时间，缺 tok_per_task 换算因子，量纲从 ¢/task 漂成 ¢/token，check2 FAIL。

## 结论：门禁能否区分合格/不合格输出

**能。** 三项证据：
1. **抓到已知真缺陷**: round1 两项均 FAIL，且 check1 的未声明列表精确命中三层对账实证的 R12 类符号（`parallelism_efficiency` 等在 N15-N16 讨论、变量表无条目）与 D2 量纲缺陷（token 吞吐分母）——不是硬凑的 fail。
2. **不误杀正确结构**: round2 分母含 `Throughput_tasks_per_year`（任务吞吐语义）→ check2 PASS，说明 (b) 判据能识别正确的任务吞吐口径；同时 check1 仍 FAIL 抓出其 `avg_tokens_per_task` 换算因子未声明，两检查各管一维、互不覆盖。
3. **区分度**: 4 轮中 check2 给出 1 PASS / 3 FAIL 的分裂判定（非全过/全挂），check1 全部 FAIL 但数量梯度（38/35/26/27）与变量表规模（39/46/22/32 条）相关，可作为门禁通过后的改进度量。

**局限（如实标注）**:
- check1 的"未声明"含两类性质不同的问题：(i) 真缺陷（R12 类：讨论了但未声明）与 (ii) 中间量未声明（`kv_cache_size` 等派生量，可辩护为不必进变量表）。当前门禁不区分二者，全部计 fail——这是从严口径，若要放行派生量需加"派生量白名单"，但那会削弱门禁力，暂不加。
- check2 依赖"分子不含 `/`"假设；若未来输出在分子引入除法（如比值形式），分母定位会偏移，需升级为括号配平解析。
- 白名单是封闭集合：新型号名/新单位出现时需人工扩充 `UNIT_WHITELIST`/`PROPER_NOUN_WHITELIST`（扩充属可逆改动，留痕即可）。

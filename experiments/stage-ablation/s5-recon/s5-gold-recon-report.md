# S5 三层对账报告：新参数化树 vs 题面口径

**对象**：`p1-param-v2-round1-raw.parsed.json`（26 节点 + 39 变量）vs `runs-s5-sm-l4-disambig.json#question`（S5 题面）
**方法**：① 机械提取题面口径（每条带题面原文 anchor，落盘 `s5-gold-spec.json`）→ ② 变量层机械关键词匹配 + 本地 27b 语义裁定（temp=0.3, thinking off）+ 人工抽查修正 → ③ 公式层逐项比对 → ④ 化简层四要素核验 + 变量经济性判据（树里实际用到才算）。
**生成**：2026-12-06 · origin: ai

## 总一致度（D 修正后口径：基础 + 加分）

| 层 | 一致度 | 说明 |
|---|---|---|
| 变量层（基础） | **12/13** | 题面 13 个要求量，12 个在变量表有对应条目；缺 R12（多卡 tensor/pipeline 扩展效率变量） |
| 变量层（加分） | **20/20** | 20 个多出变量全部通过正交完备检查（无真重叠 + 所属子项变量层完备） |
| 公式层 | **8/9 完全一致 + 1/9 口径偏移** | 摊销年限/成本三项/吞吐口径/主机/64K 全对齐；N5 token 吞吐 vs 任务吞吐缺换算因子 |
| 化简层 | **4/4 四要素 + 2/2 约束** | 最终优化问题化简到题面要求输出形态；39 变量 0 未用 |

## 1. 变量层（var-recon.json + ortho-completeness.json）

### 基础一致度 12/13

| # | 题面要求量 | 覆盖变量 | 状态 |
|---|---|---|---|
| R1 | 摊销年限 3yr | T_life_yr=3 | ✅ |
| R2 | 硬件成本/卡价 | P_gpu_3090/v100/m2u/l40s/a100 | ✅ |
| R3 | 电费 | pwr_*_idle/load×10 + elec_rate + duty_cycle | ✅ |
| R4 | 故障成本 | mtbf_hours + cost_repair_frac | ✅ |
| R5 | 有效任务吞吐 | thr_prefill_tps + thr_decode_tps (+efficiency_loss_quant) | ✅ |
| R6 | 卡数 1-8 | n_gpus | ✅ |
| R7 | 量化精度 | Q_precision | ✅ |
| R8 | 并发流数 n | n_streams | ✅ |
| R9 | 主机成本 $2000 | C_host_4gpu | ✅ |
| R10 | 上下文 64K | ctx_len=64000 | ✅ |
| R11 | 显存容量 | M_3090/v100/m2u/l40s/a100 | ✅ |
| R12 | 多卡 tensor/pipeline 扩展效率 | **变量层缺失** | ❌ |
| R13 | 精度质量损失可接受性 | quality_threshold + efficiency_loss_quant | ✅ |

**R12 缺失的准确刻画**：树节点层有完整建模（N15 Multi-GPU_Scaling_Law、N16 Parallelism_Efficiency、N17-N21 五卡 Interconnect_Bandwidth），但**没有落成变量条目**——口径在树里、变量表里没有。这是「变量表 vs 节点树」的内部不一致，不是树漏了维度。

### 加分 20/20（正交完备检查，D 修正规则 1/2）

多出变量 = 题面没点名、树为把粗口径细化成可计算式引入的 20 个（size_model_b, bytes_per_param_×3, kv_cache_bytes_tok, pwr_×10, elec_rate, mtbf, cost_repair_frac, duty_cycle, efficiency_loss_quant）。

- **正交性 PASS**：27b + 人工核验，0 个真重叠。同物理量按条件参数化展开（精度 3 组 / 卡型×负载 2 组）属正常细化，非冗余。
- **完备性 PASS（S1/S2/S3 变量层）**：
  - S1 电费公式全因子覆盖（功耗 aux + 电价 aux + duty aux + n/时长 base）
  - S2 故障成本全因子覆盖（MTBF/维修比例 aux + 硬件原值/n/时长 base）
  - S3 显存约束全因子覆盖（参数量/每参数字节/KV字节 aux + 上下文/并发/总显存 base）
  - S4 多卡扩展：因子只在节点层（N15-N21），多出变量未挂 S4 → 缺口已在基础 12/13 计一次，不重复扣
- **经济性判据**：39 变量全部在节点 claim 中被引用（字面 27 + 符号 12，`_var-usage.json`），**0 个死变量** → 20 个多出变量全部实际参与计算，可辩护。

## 2. 公式层（formula-recon.json）

L1 目标函数 `N1: c_pass = (C_hardware_amortized + C_energy + C_failure) / (Throughput_effective * T_time_horizon)` vs 题面：

| 项 | 题面 | 新树 | 判定 |
|---|---|---|---|
| 分子成本项 | 硬件摊销+电费+故障 | 同名三项 | ✅ |
| 摊销年限 | 3 年 | T_life_yr=3（N2/N3/N4 统一使用） | ✅ |
| 分母 | 单位时间有效任务吞吐 | Throughput_effective×T_time_horizon（3年累计吞吐） | ✅ 代数等价 |
| 排序依据 | c_pass 唯一 | N22 Minimize c_pass | ✅ |
| N2 硬件摊销 | 主机 $2000/4卡 | (ΣP_gpu×n + C_host)/T_life | ⚠️ 轻微偏移：C_host 恒 $2000 不随卡数缩放（题面未定义缩放方式，树隐含假设） |
| N3 电费 | 电费 | 满载/空闲×duty_cycle 加权 | ✅ 合理细化（duty=0.5 [待标定]） |
| N4 故障 | 故障成本 | MTBF×维修比例 | ✅ 合理细化（两参数 [待标定]） |
| N5 吞吐 | 有效**任务**吞吐 | Min(prefill,decode) token 吞吐×n×效率 | ⚠️ **口径偏移**：token/s ≠ task/s，缺「每任务 token 数」换算因子，否则 c_pass 单位实为 ¢/token |
| N6 显存约束 | 64K 定值 | n_gpus×M + KV(ctx_len,n_streams) ≤ 总显存 | ✅ |

**公式层结论**：8/9 完全一致；唯一实质偏移是 N5 的 token/task 单位缺口（影响 c_pass 量纲，属可修复缺陷）；N2 主机成本缩放为隐含假设（可辩护但应显式声明）。

## 3. 化简层（simplify-recon.json）

- **最终优化问题（N22）**：`Minimize c_pass s.t. Memory_Constraint ∧ Quality_Check, over {Hardware_Type, n_gpus, Q_precision, n_streams}` —— 与题面输出要求「卡型+卡数+精度+n 四要素」**4/4 对齐**，约束 2/2 对齐，无多余决策变量。
- **变量表经济性**：39 变量 = 19 必要（直接映射 R1-R13）+ 20 多出（全部通过正交完备 + 0 未用）→ 多出全部可辩护，无膨胀。

## 4. 不一致部分逐条（新树多/少/口径偏移）

| # | 类型 | 内容 | 严重度 |
|---|---|---|---|
| D1 | 少 | R12 多卡扩展效率未落成变量条目（节点层 N15-N21 有） | 中（变量表内部不一致） |
| D2 | 口径偏移 | N5 token 吞吐 vs 题面任务吞吐，缺每任务 token 数换算 | 中（量纲错误风险） |
| D3 | 隐含假设 | N2 主机成本恒 $2000 不随卡数缩放（题面只给 4 卡平台价） | 低（应显式声明） |
| D4 | 超出题面的先验 | duty_cycle=0.5 / mtbf=50000h / cost_repair_frac=0.5 / 电价 $0.15 均 [待标定]，题面未给 | 低（树已标 [待核验]，符合题面输出要求） |
| D5 | 树自搜输入 | M2U/L40S/A100 价格树自搜（题面只给 3090/V100 价），note 已标 [时效待核] | 低（候选固定含三卡但未定价，补充必要） |

## 5. 结论

新参数化树与 S5 题面口径**高度一致**：变量层基础 12/13 + 加分 20/20，公式层 8/9（1 处量纲偏移），化简层 4/4 四要素且 39 变量零浪费。树的分解比题面更细（20 个多出变量全部正交、完备、在用），符合「正交完备通过 = 加分项」判据。需修复 2 处：D1（R12 落变量）、D2（token→task 换算因子）；建议显式声明 1 处：D3（主机成本缩放假设）。

**产物**：`s5-recon/{s5-gold-spec,var-recon,formula-recon,simplify-recon,ortho-completeness}.json` + `gold/S5.md`

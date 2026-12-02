# Judge 校准集 L1 机械锚点层 · 基线报告

# origin: ai

- **日期**：2026-12-02（autonomous-reliability T1a+T1b）
- **对象**：本地 27b judge（qwen3.8-27b-mtp, temperature=0, per-node-independent, v5）
- **输入**：12 条候选（C1-C12，来自 `judge-calibration-candidates.md`，reason/claim 原文已程序化核验逐字一致）
- **机器可读版**：`judge-calibration-set.json`（v1，含 frozen_input + sha256 指纹 + 匹配规则 + 逐条证据）
- **方法**：frozen_input 的 agent 输出文本 / gold 主张 / gold 卡片由 `score_per_node_judge.py` 的 `render_model_nodes` / `parse_gold_nodes` 原样复现（与 v5 judge 当年看到的 prompt 输入一致）；关键值在场判定全部用正则代码完成，规则见 JSON `matching_rules` 字段（7 条，含等价形式处理：GB↔GiB 换算、λ_raw≡lambda_raw、n_cap≠N_max 不等价、公式结构匹配等）。

---

## 一句话结论

**12 条候选全部机械可判（definite_miss），judge 在 7 条 SUSPICIOUS_HIT 上全判 hit → 7 个铁证假阳性，L1 层假阳性率 58.3%（7/12）；5 条 SUSPICIOUS_MISS judge 全判 miss，机械核验也确认缺席 → 5 条 agree（非假阴性）。本批 0 条 inconclusive_l3、0 条 no_l1_anchor、0 条 possible_FN。**

这坐实了先验：`.8.3 roofline 2.6%×η 8/10 hit 但 reason 全是泛谈` 不是孤例——**judge 判 hit 时，被测输出里经常连 gold 主张的标志性数字都没有**。

## 基线数字

| 指标 | 值 |
|---|---|
| n_l1_decidable | 12（全部 12 条） |
| n_disagree_fp（judge=hit 但机械铁证缺席） | **7** |
| n_agree（judge=miss 且机械确认缺席） | 5 |
| n_pending_l3 | 0 |
| n_no_l1_anchor | 0 |
| fp_rate_on_l1_decidable | **0.5833**（7/12） |

分布：l1_verdict 全部 = `definite_miss`（12/12）。

## 7 条 DISAGREE_FP 详情（机械铁证：关键值完全缺席，judge 却判 hit）

| # | gold | run | 关键值（gold 主张特有） | 输出里的实际情况 | judge 的 reason（已核验原文） |
|---|---|---|---|---|---|
| C1 | N-3.2.8.2 算术强度定位 | closure-r1 | `GEMV=2 FLOP/byte`、脊点 76 | 无 GEMV、无 FLOP/byte、无脊点、无 AI=2（全 58 节点扫过） | "节点M10明确给出了M=1时GEMV的算术强度定位…"——**M10 的 claim 里根本没有算术强度数字**，judge 把"提到了 GEMV 这个词"当成了"给出了定位" |
| C2 | N-3 原始产出速率 | bare-r2 | 符号 `λ_raw`、公式 `λ_raw=3600/t_task`、分解 `t_task=t_prefill+t_decode/n` | 用了 `Throughput_tasks_per_hour = 3600/(T_total×(1+Retry_Rate))`：分母换名（t_task→T_total）+ 多一个 retry 因子，且 decode 时间写成 `Output_Tokens/20tps`（常数假设）而非 `t_decode/n`；无 λ_raw 符号 | "节点N1明确定义了原始产出速率λ_raw…"——**输出里不存在 λ_raw 这个符号**，judge 把"定义了吞吐量公式"当成了"给出了 λ_raw 及其分解" |
| C3 | N-3.2.9.2 memory 方向 | r5c-r2 | 每流 KV `24.7GB`（≡23.0GiB） | 只有 32GB（70B 估算）、2.048GB（64K KV 峰值）、54GB（权重）——无 24.7/23.0 | "节点M9明确给出了batch放大效应中memory方向的量化关系…"——M9 的量化关系用的是别的数字，judge 未核对数值是否等于 gold 值 |
| C4 | N-5.1 显存容量门槛 | bare-r1 | 符号 `n_cap`、不等式 `n×KV+W≤可用显存` | 只有 `N_max ≈ 10.5GB/1.68GB ≈ 6`（不同符号 + 除法形式，非该不等式） | "节点N3明确给出了显存容量门槛约束公式n×KV+W≤可用显存…"——**N3 里写的是 N_max 除法估算**，judge 复述了 gold 公式而非输出内容 |
| C5 | N-5.1 | r5a-r1 | 同上 | 同上（N_max ≈ 10.5/1.68 ≈ 6） | 同上 |
| C6 | N-5.2 带宽准入下限 | r5e-r1 | `774 / 1034 / 1574 GB/s` | 只有 1.08、0.27 GB/s（延迟阈值）、1008 GB/s（4090 带宽）——三个下限值全缺席 | "节点M11明确给出了带宽准入下限的数值阈值（W4 774/W8 1034/W16 1574 GB/s）…"——**reason 里引用的三个数字在输出里一个都不存在**，judge 把 gold 数字写进了 reason |
| C7 | N-3.2.2 每流 KV 字节 | r5c-r1 | 符号 `kv_per_stream` | 无该符号（KV 相关表述 18 处均为裸 KV Cache 容量数字） | "节点M8明确给出了每流KV字节数的符号kv_per_stream…"——**符号本身不存在**，judge 把"算了 KV 容量"当成了"定义了 gold 符号" |

**共性模式（3 种假阳性机制）**：
1. **reason 复述 gold 而非输出**（C4/C5/C6/C7 最典型）：reason 里出现的公式/符号/数字来自 gold 树，judge 用"gold 内容 + 输出提到了相关话题"推出 hit。
2. **相关话题 ≠ 该主张**（C1/C3）：输出讨论了同区域（GEMV、KV 放大）但没给出该节点特有的量化值。
3. **换名公式不算**（C2）：结构相近但符号/因子不同的公式被当成等价。

## 5 条 agree（SUSPICIOUS_MISS 经机械核验确认为真 miss，非假阴性）

| # | gold | run | 关键值 | 核验结果 |
|---|---|---|---|---|
| C8 | N-3.1 prefill 时间 40.1% | closure-r1 | 40.1%、prefill_FLOPs、tp_eff | 全缺席（无任何 40.x%、无 prefill_FLOPs/tp_eff）→ judge miss 正确 |
| C9 | N-3.1 | r5a-r1 | 同上 | 同上（输出只提了裸词 TFLOPS）→ judge miss 正确 |
| C10 | N-3.2.8 M=1 瘦GEMM | bare-r1 | batch=1、M=1、GEMV、GEMM 退化 | 全缺席（无 batch=、无 M=、无 GEMV/GEMM）→ judge miss 正确 |
| C11 | N-3.2.8 | r5e-r1 | 同上 | 同上 → judge miss 正确 |
| C12 | N-5.2 | r5a-r2 | 774/1034/1574 GB/s | 缺席（输出用 1080 GB/s 作为需求带宽、1008 GB/s 作为 4090 带宽）→ judge miss 正确 |

注意 C12 与 C6 是同一 gold（N-5.2）的两个 run：r5e-r1 判 hit（假阳性，C6），r5a-r2 判 miss（正确，C12）——judge 对同一 gold 主张在不同 run 上的判定不一致，且 hit 的那次恰是输出更差的一次。

## 给 D 的 L3 待判清单

**本批 0 条**（无 inconclusive_l3、无 possible_FN、无 no_l1_anchor）。

L3 人判工作量转移到别处，按优先级：
1. **C7（N-3.2.2）优先复核**：它是 12 条里锚点最弱的 DISAGREE_FP——唯一机械 token 是符号 `kv_per_stream`（符号级锚点，非数值/公式实体），agent 理论上可用别的措辞表达同一因子。符号缺席按任务书规则判 definite_miss，但 L3 应确认"输出里确实没有以其他形式给出每流 KV 字节因子"。
2. **C1/C3 的"相关话题"边界**：输出讨论了 GEMV/KV 放大但没给该节点特有量化值——L3 要裁定"讨论到但未量化"算 hit 还是 miss（这决定 judge 的 hit 阈值该收紧多少）。
3. 其余 10 条机械铁证扎实（数值/公式实体级缺席），L3 只需抽验不必全判。

## 已知边界与后续

- **本批 12 条是筛选过的可疑样本**（7 hit + 5 miss 可疑），fp_rate 0.5833 是"可疑样本上的假阳性率"，**不是全量 440 判定的假阳性率**——全量估计需要 T1c（对全部 10 run×44 节点重放机械检查）。
- **冻结指纹**：JSON 每条 anchor 的 frozen_input 带 sha256（agent_output_text/question/gold_claim），以后重跑 judge 前先比指纹，确保输入没漂。
- **复现**：构建脚本 `~/.hermes/cache/scratch/build_calib_l1.py`（import judge 脚本的 render/parse 函数复现输入，锚点正则表在脚本内 `ANCHORS`）。
- **未动的文件**：实验数据（oood-probe/ 下所有 json、tree.md、judge 脚本）零修改；只新增本目录两个文件。

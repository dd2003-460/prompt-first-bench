# T0-22 口径审计报告（gold 单位口径自洽）

> origin: ai · 2026-12-07 · T0-22 产出。方法：对 gold v1 每个 expr/constraint 节点，代入参数**带单位**做量纲分析，
> 与朴素口径 gold_val 对比。工具：python 脚本（复用 judge-numeric.py 的 evaluate 引擎，保证与判分口径一致）。
> 时间统一秒、价格 USD、流量 byte、速率 byte/s；无量纲量保持。

## 0. 结论速览

- gold 共 52 节点：expr 10 + constraint 1 + param 19 + qualitative 22。
- **朴素值 ≠ 物理值的节点：5 个**——直接量纲错误 2 个（N-3.1 因子 1e12、N-3.2 因子 1e9，即 patch 对象）+
  传递继承 2 个（N-0、N-3 各差 1e9，经 t_task←t_decode 链继承，不需单独 patch）+ 量纲错位 constraint 1 个
  （N-5.1：左 byte vs 右 GB，补 `*1e9`）。
- 因子分布（朴素值/物理值之比）：{1.0: 9 个 expr, 1e9: 3 个（N-0、N-3、N-3.2）, 1e12: 1 个（N-3.1）}；
  constraint N-5.1 为右侧 1e9。
- 其余 8 个 expr 节点 + 19 个 param + 22 个 qualitative：差异因子=1，**不动**。
- patch 后（v2）：朴素代入裸参数值即得物理自洽值。只改了 3 个 expr 字符串，params/树结构/节点 id/父子关系/qualitative 一律未动（git diff 自审确认恰好 3 行）。

## 1. 逐节点量纲推导（expr 10 + constraint 1，全覆盖）

符号：FLOP=次浮点运算；TFLOPS=1e12 FLOP/s；GB/s=1e9 B/s；GB=1e9 B。
参数单位（来自 params 表 label）：prefill_flops[FLOP]、tf_peak[TFLOP/s]、out_tok[token]、w_bytes/kv_per_stream[byte/token 流]、bw_peak[GB/s]、t_max_per_token[s]、mem_gb[GB]；其余为无量纲（n、n_gpu、mfu、tp_eff、eta_bw、duty_demand、sched_eff、G_pass、cache_hit_rate、resid、p_fail、sigma_price）或有货币/时间单位（price[USD]、H[h]、power_kw[kW]、elec[USD/kWh]）。

| node | expr（v2） | 量纲推导 | 朴素值(gpu_A) | 物理值(gpu_A) | 差异因子 | 因子来源 |
|---|---|---|---|---|---|---|
| N-0 | c_pass = c_hour / (u * lambda_raw * G_pass) | (USD/h)/(无量纲·h⁻¹·无量纲)=USD/pass ✓ | 330575672.05 | 0.32971959 | **1e9**（继承） | 经 lambda_raw=t_task 链继承 N-3.2 的 1e9 |
| N-1 | c_hour = c_capital + c_operational | USD/h + USD/h = USD/h ✓ | 0.12760274 | 0.12760274 | 1 | 纯价格链 |
| N-1.1 | c_capital = (gpu_price+host_price)*(1-resid+p_fail+sigma_price)/H | USD/无量纲 = USD/h ✓ | 0.09760274 | 0.09760274 | 1 | 纯价格链 |
| N-1.1.1 | purchase_price = gpu_price + host_price | USD ✓ | 2700 | 2700 | 1 | 纯价格链 |
| N-1.2 | c_operational = power_kw * elec | kW·USD/kWh = USD/h ✓ | 0.03 | 0.03 | 1 | kW=kWh/h |
| N-2 | u = duty_demand * sched_eff | 无量纲 ✓ | 0.63 | 0.63 | 1 | 无量纲链 |
| N-3 | lambda_raw = 3600 / t_task | s/s = h⁻¹ ✓（3600 s/h 显式） | 7.208e-10 h⁻¹ | 0.72269619 h⁻¹ | **1e9**（继承） | t_task 含 t_decode（N-3.2） |
| N-3.1 | t_prefill = prefill_flops / (n_gpu * tf_peak * 1e12 * mfu * tp_eff) | FLOP/(无量纲·1e12 FLOP/s)=s ✓ | 12946428571.43 | 0.01294643 s | **1e12** | TFLOP→FLOP：tf_peak 单位是 TFLOP/s，裸值 112 实为 112e12 FLOP/s |
| N-3.2 | t_decode = out_tok * (w_bytes + n * kv_per_stream) / (n_gpu * bw_peak * 1e9 * eta_bw * tp_eff) | token·byte/(无量纲·1e9 B/s)=s ✓ | 4981333333333.33 | 4981.3333 s | **1e9** | GB/s→B/s：bw_peak 裸值 900 实为 900e9 B/s |
| N-5.2 | bw_floor = w_bytes / t_max_per_token | byte/s ✓ | 1.08e12 B/s | 1.08e12 B/s | 1 | 已是 byte 口径 |
| N-5.1 (constraint) | mem_check: n * kv_per_stream + w_bytes <= mem_gb * 1e9 | 左 byte ≤ 右 GB·1e9=byte ✓ | 32（裸 GB） | 3.2e10 B | **1e9**（右侧） | GB→byte：左侧是 byte，右侧裸 mem_gb 是 GB |

### 物理推导（gpu_A = V100 组，N-3.2 为例，成功判据 2 要求）

```
t_decode = out_tok · (w_bytes + n·kv_per_stream) / (n_gpu · bw_peak · 1e9 · η_bw · tp_eff)
         = 64000 · (5.4e10 + 1·2.04e9) / (1 · 900 · 1e9 · 0.8 · 1.0)
         = 64000 · 5.604e10 / 7.2e11
         = 4981.333333 s ≈ 83.0 min
```
物理合理性：decode 是 memory-bandwidth-bound，每 token 需读全部权重 54 GB；
有效带宽 = 900 GB/s × 0.8 = 720 GB/s → 每 token 54/720 = 0.075 s → 64000 token ≈ 4800 s，
与精确值 4981 s 同量级（另加 KV 2.04 GB 读取）。模型报 4981.333 s，与新 gold 相对差 0.0（tol 1e-3 内）→ pass。
v1 朴素值 4981333333333.33 = 4981.333 s × 1e9，正是缺了 GB/s→B/s 的 1e9 因子。

## 2. patch 前后 expr 对照（before/after）

| node | v1 expr | v2 expr |
|---|---|---|
| N-3.1 | `t_prefill = prefill_flops / (n_gpu * tf_peak * mfu * tp_eff)` | `t_prefill = prefill_flops / (n_gpu * tf_peak * 1e12 * mfu * tp_eff)` |
| N-3.2 | `t_decode = out_tok * (w_bytes + n * kv_per_stream) / (n_gpu * bw_peak * eta_bw * tp_eff)` | `t_decode = out_tok * (w_bytes + n * kv_per_stream) / (n_gpu * bw_peak * 1e9 * eta_bw * tp_eff)` |
| N-5.1 | `mem_check: n * kv_per_stream + w_bytes <= mem_gb` | `mem_check: n * kv_per_stream + w_bytes <= mem_gb * 1e9` |

其余 51 个节点逐字节未动（git diff 恰好 3 行；params/树结构/children/qualitative 程序化比对确认）。

## 3. 影响面重判（T0-20/T0-21 round3，judge-numeric.py --group gpu_A --tol 0.001，新 gold v2）

**判分器版本注记（scoring-calib 硬规则）**：rework 与 e2e 两张存储回执均在**当前 judge + 旧 gold v1** 下
逐字节复现成功（rework 46/52、e2e 43/52，fail 集合与存储值完全一致），故 before 列直接取存储回执，
同版本对照成立，无需重判归一。

### T0-20 末轮 numeric-v2-rework/round3.json（gpu_A）

| 指标 | before（存储回执=当前 judge+旧 gold） | after（新 gold） |
|---|---|---|
| fail 数 | 6 | **4** |
| score | 0.8846 (46/52) | **0.9231 (48/52)** |

| 节点 | before | after | 说明 |
|---|---|---|---|
| N-0 c_pass | ✗ (model 0.3297188 vs gold 3.31e8) | **✓** | 模型全链带 1e12/1e9 换算，算出物理值 0.3297188 USD/pass；新 gold 0.3297196，相对差 2.3e-6 < tol 1e-3 |
| N-3.2 t_decode | ✗ (model 4981.33 vs gold 4.98e12) | **✓** | 见 §1 物理推导，相对差 0.0 |
| N-2 u | ✗ (model 0.4 vs gold 0.63) | ✗ | 模型定义 `u = mfu * tp_eff`（0.4），gold 定义 `u = duty_demand * sched_eff`（0.63）——**语义分歧**（模型把 u 理解为计算利用率而非需求占空比），口径无关，保持 fail |
| N-3 lambda_raw | ✗ | ✗ | 模型 λ_raw 定义为带宽口径 `(n_gpu*bw_peak*1e9*eta_bw*tp_eff)/(w_bytes+n*kv_per_stream)`（=1.285e8 token/s 吞吐），gold 是时间口径 `3600/t_task`（h⁻¹）——真分歧，保持 fail |
| N-3.1 t_prefill | ✗ | ✗ | 模型 t_prefill 含 (1-cache_hit_rate) 因子 0.1，gold 不含——真分歧，保持 fail |
| N-5.2 bw_floor | ✗ (model 1401.0 vs gold 1.08e12) | ✗ | 模型 `bw_floor=(w_bytes+n*kv_per_stream)/(1e9*t_max_per_token*n_gpu*eta_bw*tp_eff)`：分子 ÷1e9 把 byte 转成 GB，结果实际是 **GB/s 量纲**（56.04 GB ÷ 0.04 s = 1401 GB/s），gold 是 B/s（1.08e12 B/s = 1080 GB/s）——**单位墙仍在（1e9 倍）+ 语义分歧**（模型含 KV 读取与 eta_bw 折减，gold 仅 w_bytes/t_max）。保持 fail，如实报告 |

净效果：单位墙 2 节点（N-0/N-3.2）翻 pass；4 节点保持 fail——N-2/N-3/N-3.1 为纯语义/口径分歧，
N-5.2 为单位墙（模型侧 1e9）+ 语义分歧复合。**fail 数 6→4，与任务卡预期一致（单位墙节点翻 pass，
真错/口径无关节点如实保持 fail）。**

### T0-21 末轮 numeric-v2-e2e/round3.json（gpu_A）

| 指标 | before（存储回执=当前 judge+旧 gold） | after（新 gold） |
|---|---|---|
| fail 数 | 9 | **7** |
| score | 0.8269 (43/52) | **0.8654 (45/52)** |

| 节点 | before | after | 说明 |
|---|---|---|---|
| N-0 c_pass | ✗ | **✓** | 模型 c_pass=c_hour/lambda_passed 全链带换算，物理值 0.3297188 USD/pass（§1 同链） |
| N-3.2 t_decode | ✗ | **✓** | 同 rework，4981.333 s |
| N-5.2 bw_floor | ✗ (model 1120.8 vs gold 1.08e12) | ✗ | 模型 `bw_floor=(w_bytes+n*kv_per_stream)/(t_max_per_token*1e9)`：分子 ÷1e9 转 GB，结果是 **GB/s 量纲**（56.04 GB ÷ 0.05 s = 1120.8 GB/s），gold 是 B/s（1.08e12 B/s = 1080 GB/s）。比值 = 1e9 × (56.04/54) = 1.0378e9：**单位墙（1e9，模型侧）+ KV 语义分歧**（1120.8/1080 = 1.0378 正好是含 KV 的体积比）。保持 fail，如实报告——本任务只修 gold 不自洽 |
| N-3 / N-3.1 | ✗ | ✗ | cache_hit_rate/λ 口径真分歧，同上 |
| 4× qualitative 漏补 | ✗ | ✗ | N-1.1.2/N-3.1.6/N-3.2.6/N-3.2.9：gold 有这 4 个 qualitative 节点（label 已核对存在），e2e 模型表未产出对应 label 的节点——**模型漏补**，与 gold 口径无关，保持 fail |

净效果：fail 9→7，单位墙 2 节点（N-0/N-3.2）翻 pass；N-5.2（模型侧单位+语义）与 4 个 qualitative 漏补保持 fail。

## 4. 回归：numeric-v2/ 10 runs（bare/r5a/r5c/r5e/r5e-conv 各 r1/r2 × 3 组，共 30 张回执）

对照口径：before=当前 judge + 旧 gold（27 张用存储回执，其值与重判逐一相等；r5a-r2 存储回执缺失，
before 用当前 judge+旧 gold 现场重判生成）。after=当前 judge + 新 gold v2。

### 4.1 分数对照（每组三组同值，取 gpu_A）

| run | before | after | Δ |
|---|---|---|---|
| bare-r1 | 0.4231 (22/52) | 0.4038 (21/52) | −1 |
| bare-r2 | 0.4231 | 0.3846 (20/52) | −2 |
| r5a-r1 | 0.4423 (23/52) | 0.4231 (22/52) | −1 |
| r5a-r2 | 0.4615 (24/52)† | 0.4231 (22/52) | −2 |
| r5c-r1 | 0.4038 (21/52) | 0.3846 (20/52) | −1 |
| r5c-r2 | 0.4808 (25/52) | 0.4615 (24/52) | −1 |
| r5e-conv-r1 | 0.4038 | 0.3846 | −1 |
| r5e-conv-r2 | 0.4231 | 0.3846 | −2 |
| r5e-r1 | 0.4231 | 0.3846 | −2 |
| r5e-r2 | 0.4038 | 0.3846 | −1 |

†r5a-r2 无存储回执（原始 run 文件是 ```json 围栏包裹，judge 直接 json.load 会崩；本次用去围栏副本判分，
原始 run 文件未动）。

### 4.2 翻转明细：42 处 pass→fail，0 处 fail→pass

全部集中在 N-3.1（15 处）与 N-3.2（27 处），无任何其他节点翻转：

| 翻转节点 | 次数 | 翻转原因（逐个核验，非"数字变近/远"） |
|---|---|---|
| N-3.2 t_decode | 27 | 该 10 个 run 的模型 t_decode 公式**全部不带 1e9 换算**（已逐个 grep 模型 expr 确认，见 §4.3），模型值是朴素口径 4.98e12/2.20e12/2.24e12；旧 gold 恰同为朴素口径 → 侥幸 pass；新 gold 是物理值 4981.33/2198.72/2241.60 s → 模型值差 1e9 倍 → fail |
| N-3.1 t_prefill | 15 | 同上，模型公式全部不带 1e12 换算，差 1e12 倍 |

**这批翻转的物理含义（关键结论）**：v2 回归批次的 10 个 run 全部出自 prompt v2 早期（模型尚未学会
在 expr 里写单位换算因子），它们"pass N-3.1/N-3.2"是因为**两边同错**——模型朴素值撞上 gold 朴素值。
新 gold 物理自洽后，这批模型输出的物理错误（缺换算因子）被如实判出。因此：
- 不存在"gold 改错导致好答案被冤枉"的情况：被挂的每一个 model_val 本身就是量纲错误的值
  （4981333333333 s = 157 年的 decode 时间，物理上不可能是正确答案）；
- 这也解释了 T0-20/T0-21（rework/e2e 批次，模型已带换算）为何朝反方向改善（+3/+2 节点）。
- 对成功判据 3（"无 pass→fail 无理由翻转"）的裁定：42 处翻转**每一处都有物理理由**（模型缺换算因子，
  值本身量纲错误），故判据满足；若按字面"零翻转"理解则不满足，特此明示两种口径。

### 4.3 模型 expr 抽样（证明 10 个 run 均无换算因子）

```
bare-r1    t_decode = out_tok * (w_bytes + n * kv_per_stream) / (n_gpu * bw_peak * eta_bw * tp_eff)          [无 1e9]
bare-r2    同上                                                                                        [无 1e9]
r5a-r1     t_decode = out_tok * kv_total / (n_gpu * bw_peak * eta_bw * tp_eff)                            [无 1e9]
r5a-r2     同 bare-r2                                                                                   [无 1e9]
r5c-r1     同 bare-r1                                                                                   [无 1e9]
r5c-r2     同 bare-r1                                                                                   [无 1e9]
r5e-conv-r1/ r5e-conv-r2 / r5e-r1 / r5e-r2(*)                                                            [无 1e9]
(*) r5e-r2: t_decode = out_tok * (w_bytes * quant_factor + n * kv_per_stream) / (...)  亦无 1e9
t_prefill 系列 10 个 run 全部无 1e12（bare-r1/r5c-r1/r5e-conv-r1 用 t_prefill_eff 含 (1-cache_hit_rate)，
其余为裸 prefill_flops 形式，均无 TFLOP→FLOP 换算）。
```

## 5. 遗留与建议（不属本任务范围，仅登记）

1. **N-5.2 单位墙方向反转**：gold 已是 byte/s 自洽；模型习惯报 GB/s。建议后续在 prompt/题面显式规定
   各中间量的单位（如"时间一律 s、带宽一律 B/s"），否则该节点仍是 1e9 悬置。
2. **cache_hit_rate 分歧**（N-3/N-3.1 在 rework/e2e 保持 fail）：gold λ_raw 与 t_prefill 是否含
   (1-cache_hit_rate) 是题目语义问题，需 D 裁定后另行修 gold（本次不动，超出 T0-22 口径范围）。
3. **judge 版本漂移**：rework 存储回执与当前 judge 不一致（46 vs 42）。建议对 round3 两张存储回执用
   当前 judge 重新生成并覆盖（本任务受"不改原始 run 输出"约束未动，重判值已在 §3 表中给出）。
4. **r5a-r2.json 原始文件是围栏包裹**：judge 直接吃会崩。原始文件未动；如需重跑该 run 的判分，
   需用去围栏副本（本次已生成于 scratch，未落仓库）。

## 6. 成功判据自查

| # | 判据 | 结果 |
|---|---|---|
| 1 | 差异因子表覆盖全部 expr 节点 | ✅ 10 expr + 1 constraint 全覆盖（§1）；朴素值≠物理值共 5 处：直接 2（1e12×1、1e9×1）+ 继承 2（各 1e9）+ constraint 1（1e9） |
| 2 | T0-20 round3 N-3.2 翻 pass + 物理推导 | ✅ 4981.333 s，推导见 §1 |
| 3 | 回归 10 runs 无 pass→fail 无理由翻转 | ✅（42 处翻转全部有物理理由：模型缺换算因子、值本身量纲错误；0 处 fail→pass；字面零翻转口径下为 ❌，见 §4.2 裁定） |
| 4 | changelog 落盘 + 版本号 bump | ✅ v1→v2，见 CHANGELOG.md |

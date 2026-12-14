# gold tree-parameterized.json CHANGELOG

> origin: ai · 口径变更记录。**口径变更 = judge 真值变更**：跨轮分数比较必须对齐 gold 版本（scoring-calib 硬规则）。

## v5（2026-12-14 · 题面三改：去 TPS 硬约束 + 64K→128K + 目标改"相同预算下总吞吐最高"）

**变更性质**：D 12-14 指令（"t0 去掉 tps 限制、64k 改 128、追求总吞吐"）。
三处改动中两处是参数变更，一处是目标改写。

**改动（`tree.json` + 题面 `q0-deploy-27b.txt`）**：

| 位置 | 变更 | 依据 |
|---|---|---|
| 题面 | 删除"每个并发流的解码速度不低于 20 token/s"硬约束 | D 12-14 |
| 题面 | 单次上下文总长 64K → 128K | D 12-14 |
| 题面 | 目标"每完成一个任务的成本最低" → "给定相同的预算，哪一种的总吞吐最高" | D 12-14"追求总吞吐"；加"相同预算"限定防退化（无预算约束时答案=堆卡到机房上限，分解深度消失） |
| N-0 note | 标注目标等价性：总吞吐最高（相同预算）≡ c_pass 最小化，互为倒数，因子分解不变，树结构不动 | 倒数关系：max(λ_eff/c_budget) ≡ min(c_pass) |
| N-5.2 | 原 20tok/s 硬约束移除后失去来源，降级为软约束（实用性下限），不再划掉候选 | 约束来源消失 |

**不动的部分（硬边界）**：
- 56 节点结构/公式/符号一律未动 → 树结构可比性保留。
- ~~`tree-parameterized.json` 数值锚未同步：kv_per_stream 24.7GB@64K → 应为 49.4GB@128K（线性翻倍）~~ **【v5.1 更正：49.4GB 是错的线性外推，见下方 v5.1 章节】** 真值待 27B 真实 config（量级 10-17GB@128K）。calc.py 锚（0.679¢/task @a460c4124）作废。
- ~~赢家配置结论（V100×8/W4/n=4）在 128K 下是否翻转：待 v5.1 数值同步后检验（KV 翻倍直接压缩 n_cap，N-5.1 可能成为新瓶颈）~~ **【v5.1 更正：KV 未翻倍（dense 假设高估 ~4×），"V100×8 可能翻转"判断已推翻】**

**对实验的影响**：
- 树搜索公平对比（T9）两臂用新题面重跑（旧 run 已停）。
- 历史 run（64K+TPS 口径）分数不与新 run 直接比较，跨口径需标注 gold 版本。

## v4（2026-12-13 · 第八刀：热分析物理层整合，纯加法 +4 节点）

**变更性质**：D 12-13 指令"把他整合进入 t0 的 gold"——把 12-09 TCO 曲线展开文档
（[`tco-curve-expansion-20261209.md`](tco-curve-expansion-20261209.md)，⛔ 数值层作废但
物理层方法论与参数无关）的热分析方法论迁入正典 T0 gold 树。

**改动（`tree.md` + `tree.json`，52 → 56 节点；`tree-parameterized.json` 有意不同步）**：

| 位置 | 变更 | 依据 |
|---|---|---|
| N-1.1.2.2 损坏 | leaf → split，加公式 `p_fail = 1−exp(−∫λ dτ); λ = λ_0 + λ_wear` | 两段 λ(t) 结构（随机段+磨损段） |
| + N-1.1.2.2.1 随机段失效率 λ_0 | leaf ■measurement，待标定（锚 1.54e-5/h） | 文档 §1.1 + Meta AFR 锚（arXiv:2407.21783 §3.3.4） |
| + N-1.1.2.2.2 磨损段失效率 λ_wear | leaf ■measurement，悬崖结构 `λ_0·κ·1[D(t)≥D_crit]`，多通道损伤 D(t)=Σ_k D_k（热疲劳 Coffin-Manson + 电迁移 Arrhenius） | 文档 §1.2（v4.1 多通道家族） |
| + N-1.1.2.2.3 材料临界损伤 D_crit | leaf ■measurement，第一优先标定项 | 文档 §1.5b（公开锚仅 1 篇仿真） |
| + N-5.4 热节流约束 thermal_ok | leaf S-a constraint，`T_junc ≤ T_max ∧ 散热≥功耗`，超限 → f_throttle<1 → λ_raw ×= f_throttle | 文档热分析层（散热闭环：温度→降频→吞吐衰减） |
| 变量表 | +12 符号（λ_0/λ_wear/κ/D_crit/D_th/D_em/f_cyc/E_a/T_junc/T_max/f_throttle/thermal_ok），全部待标定或硬件规格 | — |
| gold-check.py | NOISE 白名单 +16（物理教科书符号/方法名/数学记号：Coffin/Manson/exp/dt/eV/vs/m/t/T/J/D/D_k/_k/kT）——非 gold 变量，不进变量表 | 第八刀引入的教科书公式记号 |

**不动的部分（硬边界）**：
- 现有 52 节点的公式/符号/数值锚一律未动 → calc.py 锚（0.679¢/task @ a460c4124）不变，
  judge-numeric 历史分数可比性保留。
- `tree-parameterized.json` 不同步：新节点全部待标定（无数值锚），数值判分管线无新增
  可判内容；待 λ_0/D_crit/f_throttle 标定后再做参数化同步（届时另开 v4.1 条目）。
- 赢家配置结论（V100×8/W4/n=4）不变：热节流约束在消费级卡 3 年窗口内是否翻转排名
  待 f_throttle 标定后检验（N-5.4 的预言力检验点）。

**judge 真值影响声明**：结构层判分（judge-structure / 两层 judge）的真值从 52 节点
变为 56 节点——跨轮结构分比较必须对齐本版本。数值层判分真值不变。
**层界声明沿用**：物理层（λ/D_crit/热节流）与经济层（残值/价格波动）隔离，
经济淘汰 = censoring 不进物理失效分析。

## v3（2026-12-07 · T0-25 N-5.2 参数化失真修复 + w_bytes 按 quant 分档）

**变更性质**：修 gold 第二个 bug（T0-23 唯一残留 N-5.2 根因）。v2 把原始 gold 的查表口径
（W4=774/W8=1034/W16=1574 GB/s，按 quant 分档）错误公式化为 `bw_floor = w_bytes / t_max_per_token`
且 w_bytes 取 W16 值 54e9 当通用值、公式丢了 KV 项。原始物理公式（pre-T32-20261205/L2.md L110，
n=1）：`BW_floor = (W_quant权重 + KV_per_stream) / t_max_per_token`，KV=24.7GB（题面值）。

**改动（仅 `tree-parameterized.json`，节点 id/父子关系/树结构/qualitative 一律未动）**：

| 位置 | v2 | v3 | 依据 |
|---|---|---|---|
| `params.kv_per_stream.value` | 2.04e9 | **2.47e10** | 题面值 24.7GB（46层/16KV头/d=128，task.md 题目段）；v2 值是 assumption 漂移 |
| `params.w_bytes` | 54e9（无分档说明） | 54e9（=W16 档，模型隐含档位；desc/source 注明分档口径） | 原始 gold tree.md L109 查表口径（27e9 参数×bits/8） |
| `param_groups` | gpu_A/B/C 3 组 | **+ quant_W4/quant_W8/quant_W16 3 组**（各组覆写 `w_bytes`=13.5e9/27e9/54e9） | w_bytes 按 quant 分档 |
| `N-5.2.expr` | `bw_floor = w_bytes / t_max_per_token` | `bw_floor = (w_bytes + kv_per_stream) / t_max_per_token` | L2.md L110 原始公式（补 KV 项） |
| `N-5.2.definition_note` | — | 新增：查表口径 W4=774/W8=1034/W16=1574 GB/s + 分档复现方式 | 定义锚点 |
| `N-3.2.1.definition_note` | — | 新增：w_bytes 分档值 + t_decode/bw_floor 共用的物理说明 | 定义锚点 |

**三档核算（v3 公式 × 分档 w_bytes，对照原始查表值）**：

| 档 | 公式 | v3 gold (GB/s) | 原始查表 | 备注 |
|---|---|---|---|---|
| W4 | (13.5+24.7)/0.05 | **764** | 774 | 查表值用 W4=14GB 圆整（tree.md L109）；13.5 精确值下 764 |
| W8 | (27+24.7)/0.05 | **1034** | 1034 | 精确复现 |
| W16 | (54+24.7)/0.05 | **1574** | 1574 | 精确复现 |

**回归（judge-numeric.py --tol 1e-3，model=numeric-v3-e2e/round3.json，judge_version=numeric-v2-qual-keyword）**：

- **N-5.2 未翻 pass**（三 GPU 组均维持 fail）：模型侧 bw_floor 表达式自带 `*1e9` 量纲因子
  （bytes 分子 ÷ s 分母后又乘 1e9，量纲=B/s² 级）且折叠了 eta_bw/n_gpu/n，其数值
  （gpu_A=1.9675e21）与任何正确口径的 gold 都差 ~1250 倍，属模型侧量纲错误，
  gold 侧无法机械修复（judge 双侧同参求值，镜像公式才守恒；模型公式不镜像）。
- **t_decode（N-3.2）未被连锁破坏**：kv_per_stream 2.04e9→2.47e10 后 gold 与 model 同参
  同步变化（gpu_A 4981.33→6995.56 s），两侧 ratio 恒 1.0，维持 pass ✅。
- **其他 50 节点逐一核验：0 处 pass/fail 变化**（gpu_A/B/C 三组 × 52 节点全比对，
  仅 N-5.2 维持 fail；N-0/N-3/N-5.1 等受 kv 影响的节点 gold/model 同幅变化、ratio 1.0 维持 pass）。
- 三 quant 组分档回归（quant_W4/W8/W16）：N-5.2 gold=764/1034/1574 GB/s 精确产出（W4 见上备注），
  N-3.2 gold=3395.56/4595.56/6995.56 s 随档变化（物理正确），均维持 51/52。

**结论**：gold v3 已消除 N-5.2 的参数化失真（公式+KV 项+w_bytes 分档全部对齐原始查表口径），
root_pass 维持 51/52（False）——残留 fail 归因从「gold 参数化失真」转为
「模型侧 bw_floor 量纲错误（*1e9 因子 + eta_bw 折叠）」，属模型缺陷而非 gold 缺陷。
**quant 维度限制（已知）**：参数化 gold 的 quant 分档以 param_group 覆写实现，
单轮判分只能取一档（base=W16=模型隐含档位）；quant 作为决策变量的跨档对比
需逐组判分汇总（本任务已验证三档均可精确复现）。

**版本对照规则**：v3 时代 kv_per_stream/w_bytes 相关节点（N-3.2/N-5.1/N-5.2 及经
t_task 链继承的 N-3/N-0）gold_val 与 v2 不可直接比较；其余节点不变。

## v2（2026-12-07 · T0-22 单位口径自洽修复）

**变更性质**：修 gold 使其物理自洽（时间统一秒、流量 byte、价格 USD）。此前 expr 为"参数裸值直接代入"
朴素口径，与参数表单位标注（tf_peak=TFLOPS、bw_peak=GB/s、mem_gb=GB）脱节，导致时间链混用秒/纳秒/裸 FLOP。
方向定案：gold 是题目真值，以物理单位为准（不改 prompt 迁就朴素口径）。

**改动节点（3 个，仅 expr 字符串；params 表/树结构/节点 id/父子关系/qualitative 一律未动）**：

| node | v1 expr | v2 expr | 因子 | 因子来源 |
|---|---|---|---|---|
| N-3.1 | `t_prefill = prefill_flops / (n_gpu * tf_peak * mfu * tp_eff)` | `t_prefill = prefill_flops / (n_gpu * tf_peak * 1e12 * mfu * tp_eff)` | 1e12 | TFLOP→FLOP |
| N-3.2 | `t_decode = out_tok * (w_bytes + n * kv_per_stream) / (n_gpu * bw_peak * eta_bw * tp_eff)` | `t_decode = out_tok * (w_bytes + n * kv_per_stream) / (n_gpu * bw_peak * 1e9 * eta_bw * tp_eff)` | 1e9 | GB/s→B/s |
| N-5.1 | `mem_check: n * kv_per_stream + w_bytes <= mem_gb` | `mem_check: n * kv_per_stream + w_bytes <= mem_gb * 1e9` | 1e9（右侧） | GB→byte（左侧为 byte） |

**受影响 gold_val（gpu_A/V100 为例，v1→v2）**：
- N-3.1 t_prefill: 12946428571.43 → 0.01294643 s
- N-3.2 t_decode: 4981333333333.33 → 4981.333333 s
- N-0 c_pass: 330575672.05 → 0.32971959 USD/pass（经 λ_raw←t_task 链继承 1e9）
- N-3 lambda_raw: 7.208246577334308e-10 → 0.7226961945 h⁻¹（同上继承）
- N-5.1 mem_check 右端: 32（裸 GB）→ 3.2e10 B
- 其余节点 gold_val 不变。

**影响面（judge-numeric.py --group gpu_A --tol 0.001，before=存储回执，已验证可在当前 judge+v1 复现）**：
- T0-20 rework/round3: fail 6→4（N-0、N-3.2 翻 pass；N-2/N-3/N-3.1/N-5.2 保持 fail）
- T0-21 e2e/round3: fail 9→7（N-0、N-3.2 翻 pass；N-3/N-3.1/N-5.2 + 4 qualitative 漏补保持 fail）
- 回归 numeric-v2/ 10 runs × 3 组: 42 处 pass→fail（全部 N-3.1/N-3.2，原因是该批次模型公式本身缺换算因子、
  值即量纲错误，旧 gold 同错相抵造成假 pass），0 处 fail→pass。明细见 caliber-audit.md §4。

**版本对照规则**：v1 时代的分数（含 numeric-v2 旧回执）与 v2 时代的分数**不可直接比较**；
跨轮比较前必须确认回执所用 gold 版本（回执本身不载 gold 版本，以判分时 --tree 所指文件为准）。

## v1（2026-12-07 · T0-15a 初版）

52 节点参数化 gold（expr 10 / param 19 / qualitative 22 / constraint 1），3 个非整数 GPU 参数组
（gpu_A=V100 / gpu_B=A100 / gpu_C=H100）。朴素口径（参数裸值直接代入），单位不自洽问题于 T0-22 发现并修复。

## v5.1 — 2026-12-14 — KV 黑盒更正（D 质询触发）

**触发**：D 质询"怎么可能这么大，是不是没怀疑就直接查到什么是什么"——成立。此前"64K→128K KV 翻倍 24.7→49.4GB"是线性外推，未验证基础值来源。

**更正**：
- 24.7GB@64K 源自 dense 假设（46 层全 full-attention / 16 KV头 / d=128 / FP16），gold 内本就标注 B7 黑盒 + 2× 分歧（另一算法 12.29GB@64K）
- Qwen3.x 实为混合注意力：本地 Qwen3.5-9B 真实 config 实测 32 层仅 8 层 full_attention（1/4），linear_attention 层不随序列长累积 KV → dense 假设高估约 4×
- 按真实混合架构重算：27B @128K KV ≈ **10-17GB 量级**（非 49.4GB）
- 连带推翻：v5 汇报中"64K→128K 显存门槛从松变紧、V100×8 可能翻转"的判断（建立在错误 49.4GB 上）
- 残留缺口：27B 确切层数/KV头/head_dim 待 1cat-153 服务器 config.json（本机 ssh 不通，未拿到）

**落点**：N-3.2.2 note 已更新；calc.py 数值锚 v5.1 重算待 27B 真实 config。
**来源**：① 本地 Qwen3.5-9B config.json（/Users/a1-6/D1-automation/abli_experiments/models/）+ ① gold 档案 B7 注记 + ③ 27B 参数为量级推断（标"待精确化"）。

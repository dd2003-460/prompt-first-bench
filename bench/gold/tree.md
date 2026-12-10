# 全树一页

36 → **52 个节点**（含 N-0 根；2026-12-01 第五刀 N-3.2 过程级 +5；同日第六刀 .6/.8/.9 切分 +8，见 [`pre-T32-20261205/L4.md`](pre-T32-20261205/L4.md) §8；**2026-12-04 第七刀：N-1 成本子树按「一次性/持续性」重分类 +1，N-3.1 prefill 过程级算子潜力分支 +7，见 [`pre-T32-20261205/L4.md`](pre-T32-20261205/L4.md) §9**），主干深度 5（最深叶子 N-1.1.1.1 / N-3.2.8.3，4 段，与第七刀前持平，未猛钻）。判分尺子 = 解析器可解析节点数（36→52）。所有数字来自 [`calc.py`](../../../../pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py)（跨仓库 pfb repo；**数值锚版本钉 pfb commit a460c4124**，结构本文件 decomp commit f15c209——gold 自洽=结构+数值锚版本共同版本化。calc.py 一旦漂移会静默改变 judge L3 数值对账锚点（代入 calc.py 复现 0.679¢/task），故 judge 启动应校验 calc.py 当前 commit==钉住值，不一致即报警），赢家配置 V100×8 / W4 / n=4（calc.py ④ 排名结论 2026-11-30 D 质疑后修正：V100 单价 ≤ ~$2800/卡时 V100×8=0.627¢ 胜 3090×4=0.681¢；对 tp_eff 稳健、对 V100 单价敏感 [待核验]）。

长出这棵树的过程见 [`pre-T32-20261205/`](pre-T32-20261205/)（L0→L5 分层生长记录 + 草案 + alt 同级答案，2026-12-05 归档：T32 符号化后 tree.md 是唯一标准，过程文件仅供追溯）。

---

```
N-0  每个通过任务的成本  c_pass [¢/task]                        SHARE 1.00   split
│    c_pass = c_hour / ( u × λ_raw × G_pass )
│
├─ N-1  每小时持有成本  c_hour [$/h]                            .25   split
│  │    c_hour = 一次性(资本) + 持续性(运营)
│  ├─ N-1.1  一次性成本(资本)    = 摊销 + 故障(同源购买价)  split  ★第七刀
│  │  │    = (购买价 − 期末残值 + 期望损坏损失) / H
│  │  │    从购买价出发, 持有期价值沿三机制衰减: 残值(连续)/损坏(离散)/波动差(连续), 再按 H 摊到每小时
│  │  ├─ N-1.1.1  购买价        资本基数                          split
│  │  │  │    = 卡价 + 主机价
│  │  │  ├─ N-1.1.1.1  卡价     gpu_price  B4 2.2x leaf S-b  SHARED→N-1.1.2.2(损坏)
│  │  │  └─ N-1.1.1.2  主机价   host_price          leaf S-a
│  │  └─ N-1.1.2  价值衰减机制   持有期价值路径                    split
│  │     │    = 残值(连续,有drift,−) + 损坏(离散事件,+) + 波动差(强drift,区间,σ_price)
│  │     ├─ N-1.1.2.1  残值率(连续,有drift)  resid  B8  leaf S-b  期末回收(−) 技术淘汰贬值+AI溢价可反向
│  │     ├─ N-1.1.2.2  损坏(离散)    p_fail    B8  leaf S-b   提前报废(+) ★原故障节点
│  │     ├─ N-1.1.2.3  价值波动差(强drift) σ_price ■measurement leaf S-b  区间宽度可达点值数倍,符号可翻转;非确定性项不入加法
│  │     └─ N-1.1.2.4  摊销小时数   H         B8 2.02x leaf S-b  归一化周期
│  └─ N-1.2  持续性成本(运营)    = 电费                        split
│     │    = 整机功耗 × 电价
│     ├─ N-1.2.1  整机功耗      power_kw     .50            leaf S-a
│     └─ N-1.2.2  电价          elec         .50  B5 1.88x leaf S-b
│
├─ N-2  有效利用率  u [—]                                      .25   split   ★F-B
│  │    u = 业务需求占空比 × 调度效率
│  ├─ N-2.1  业务需求占空比     duty_demand  .60  B6  8.00x leaf S-b  ■瓶颈#1
│  └─ N-2.2  调度效率           sched_eff    .40  B6        leaf S-b
│
├─ N-3  原始产出速率  λ_raw [task/h]                            .25   split
│  │    λ_raw = 3600 / t_task ;  t_task = t_prefill + t_decode/n
│  ├─ N-3.1  prefill 时间        t_prefill                 ★F-A    split
│  │  │    = prefill_FLOPs / (卡数 × 峰值TFLOPS × MFU × tp_eff)
│  │  │    唯象层(MFU 糊成一团)↓ 过程级分解 = 算子潜力研究分支(第七刀)
│  │  ├─ N-3.1.1  prefill 计算量 prefill_FLOPs .30           leaf S-a
│  │  ├─ N-3.1.2  峰值算力       tf_peak       .25           leaf S-a
│  │  ├─ N-3.1.3  MFU            mfu           .45  B2 1.20x leaf S-b
│  │  │    ↑ 唯象层(.1~.3)把利用率糊成一个数; ↓ 过程级(.4~.6)=算子潜力研究分支
│  │  │      (第七刀, 对称 decode 侧 N-3.2.5~.9: 段直接挂 N-3.1, 不加容器, 不猛钻)
│  │  ├─ N-3.1.4  GEMM段(QKV/O/FFN投影)  大M→compute-bound  ★第七刀 split
│  │  │    = M_seq ≫ ridge_AI → compute-bound (util ≈ mfu)
│  │  │  ├─ N-3.1.4.1  roofline定位  M_seq≫ridge_AI→compute-bound  leaf S-a
│  │  │  └─ N-3.1.4.2  利用率+损失  util≈MFU(高)  损失=kernel launch/尾块/反量化  leaf S-b
│  │  ├─ N-3.1.5  非GEMM段(softmax/norm/激活/KV写)  elementwise→memory-bound ★第七刀 split
│  │  │    = util_elem = (AI_elem/ridge_AI) × η_bw ≪ 1 → memory-bound
│  │  │  ├─ N-3.1.5.1  roofline定位  AI_elem≈1≪ridge_AI→memory-bound  leaf S-a
│  │  │  └─ N-3.1.5.2  利用率+损失  util_elem=(AI_elem/ridge_AI)×η_bw≈极低  损失=GEMM外死时间(HBM往返)  leaf S-a
│  │  └─ N-3.1.6  算子优化潜力  融合非GEMM→省HBM往返  ■measurement
│  │  │    = op_potential ≈ (1 − GEMM段占比) × HBM往返时间
│  └─ N-3.2  decode 时间         t_decode                  ★F-A    split
│     │    = 输出tok × (W + n×KV) / (卡数 × 峰值BW × η_bw × tp_eff)
│     │    过程级：两条访存流（权重顺序读 / KV gather 读）+ 计算单元利用率
│     │    权重流: reuse_dist ≫ L2_cap → 直通HBM
│     ├─ N-3.2.1  权重字节       W_bytes       .25           leaf S-a
│     ├─ N-3.2.2  每流 KV 字节   kv_per_stream .20  B7 2.0x  leaf S-b  ★ 2倍分歧
│     ├─ N-3.2.3  峰值带宽       bw            .25           leaf S-a
│     ├─ N-3.2.4  有效带宽系数   eta_bw        .30  B3 1.43x leaf S-b  measurement（校准 .5/.6）
│     ├─ N-3.2.5  权重流访问模式 顺序大读→近峰值BW   ★F-E   leaf S-a
│     ├─ N-3.2.6  KV流访问模式   gather stride读（过程级，v6 切分）  ★F-E  split
│     │  │    = KV读 = gather(stride) × η_gather
│     │  ├─ N-3.2.6.1  gather 粒度失配  →η_gather<1（读粒度≠cache line→非连续访问）  ★F-E leaf S-b
│     │  └─ N-3.2.6.2  η_gather 有效带宽折损  gather→η_gather<1  ■measurement leaf S-b（校准.6.1）
│     ├─ N-3.2.7  L2 驻留判定    reuse_dist≫L2_cap→命中率≈0→直通HBM  ★F-E leaf S-a
│     ├─ N-3.2.8  M=1 瘦GEMM     batch=1→GEMV（过程级，v6 切分）  ★F-E  split
│     │  │    = M=1 → cuBLAS向量核(vec_route); AI = AI_gemv ≪ ridge_AI; util_vec = (AI_gemv/ridge_AI) × η
│     │  ├─ N-3.2.8.1  路由架构事实  vec_route: M=1→cuBLAS向量核, 不走TC  ★F-E leaf S-a
│     │  ├─ N-3.2.8.2  算术强度定位  GEMV=AI_gemv ≪ ridge_AI→深居memory-bound  ★F-E leaf S-a
│     │  └─ N-3.2.8.3  向量核利用率  util_vec=(AI_gemv/ridge_AI)×η  S-a leaf  可推导（roofline 恒等式；参数层残差=η 有效带宽）
│     └─ N-3.2.9  batch 放大效应  n↑双向trade-off（过程级，v6 切分）  ★F-E  split  SHARED→N-5
│       │    = n↑: GEMM加厚(compute↑) ∧ KV总量 = n × kv_per_stream (memory↑); n_opt = 交叉点(regime切换)
│       ├─ N-3.2.9.1  compute方向  n↑→M↑→GEMM加厚→TC利用率↑  ★F-E leaf S-b
│       ├─ N-3.2.9.2  memory方向   n↑→KV总量=n×kv_per_stream→HBM压力↑  ★F-E leaf S-b
│       └─ N-3.2.9.3  最优batch交叉点  n_opt=regime切换位置  ■measurement leaf S-b（C1∩C2导出）
│     └─ (并发数 n  → 由 N-5 决定, S-c, SHARED)
│
├─ N-4  任务通过率  G_pass [—]        nuisance              .25  B1 1.57x  stopped S-b  ■瓶颈#2
│
└─ N-5  可行域  feasible_set          constraint            —          split
   │    feasible_set = {候选配置 : n×KV + W ≤ mem ∧ bw ≥ BW_floor(quant)}
   ├─ N-5.1  显存容量门槛   n×KV + W ≤ 可用显存   → n_cap            leaf S-a
   ├─ N-5.2  带宽准入下限   BW_floor(quant)                     leaf S-a
   │         → 划掉 bw<BW_floor(quant) 的候选（明细见变量表/排除清单节）
   └─ N-5.3  缓存命中率     cache_hit_rate  nuisance  B8  7.6x       leaf S-b
```

## 变量表（T32 符号化, 2026-12-05）

| 变量 | 含义（物理量） | 类型 | 来源 | 实例值@赢家配置(3090×4/W4/n=2) |
|---|---|---|---|---|
| c_pass [¢/task] | 每个通过任务的成本（根标量） | 派生 | N-0 恒等式 | calc 输出（锚点 0.679） |
| c_hour [$/h] | 每小时持有成本 = 摊销+电费+故障 | 派生 | N-1 恒等式 | calc 输出 |
| u [—] | 有效利用率（业务占空比×调度效率） | 常数 | 黑盒 B6 中位数 | 0.35 |
| λ_raw [task/h] | 原始产出速率 = 3600/t_task | 派生 | N-3 恒等式 | calc 输出 |
| G_pass [—] | 任务通过率 | 常数 | 黑盒 B1 · phenomenological: 需真实任务成功率数据，题面未给，无第一性原理路径 | 0.68 |
| gpu_price [$] | 卡总价 = price_each×n_cards | 派生 | N-1.1.1 | 4200 |
| host_price [$] | 主机价（4 卡平台） | 常数 | L4 | 2000 |
| resid [—] | 残值率（期末回收比例） | 常数 | B8 · phenomenological: 二手市场价格，市场依赖，无推导路径 | 0.40 |
| H_hrs [h] | 摊销小时数（3 年） | 常数 | B8 | 26280 |
| p_fail [—] | 三年故障概率 | 常数 | B8 | 0.20 |
| power_kw [kW] | 整机功耗 = (n_cards×tdp+300)/1000 | 派生 | N-1.2.1 | 1.7 |
| elec [$/kWh] | 电价 | 常数 | 黑盒 B5 | 0.12 |
| prefill_FLOPs [FLOP] | prefill 计算量（2×参数量×序列长） | 常数 | L4（2×27e9×5898） | 594e12 |
| tf_peak [FLOPS] | 单卡峰值张量算力 | 常数 | 硬件规格 | 71e12 |
| mfu [—] | 模型 FLOPs 利用率 | 常数 | 黑盒 B2 中位数 | 0.45 |
| tp_eff [—] | 多卡互联效率 | 常数 | 标定值（S-a 未钉数值） | 0.81 |
| n_cards [—] | 卡数 | 场景键 | 配置 | 4 |
| bw [GB/s] | 单卡峰值显存带宽 | 常数 | 硬件规格 | 936 |
| eta_bw [—] | 有效带宽系数 | 常数 | 黑盒 B3 中位数 | 0.80 |
| W_bytes(quant) [GB] | 权重字节（按量化方案查表） | 查表键 quant | L4（27e9×bits/8） | W4=14 / W8=27 / W16=54 |
| kv_per_stream [GB] | 每流 KV 字节 @64K | 常数 | B7「我」口径（46层/16KV头） | 24.7 |
| out_tok [tok] | 每任务输出 token 数 | 常数 | L3 | 655 |
| n [—] | 并发数 = min(n_speed, n_cap) | 共享 | N-5 约束 | 2 |
| quant {W4,W8,W16} | 量化方案 | 场景键 | 配置 | W4 |
| mem [GB] | 单卡显存容量 | 常数 | 硬件规格 | 24 |
| tdp [W] | 单卡 TDP | 常数 | 硬件规格 | 350 |
| price_each [$/卡] | 单卡价格 | 常数 | 硬件规格 | 1050 |
| ridge_AI [FLOP/byte] | roofline 脊点 = tf_peak/bw | 派生 | N-3.1.4 | 76 |
| M_seq [—] | GEMM M 维（序列长） | 常数 | N-3.1.4 | 5898 |
| AI_gemv [FLOP/byte] | GEMV 算术强度 | 常数 | N-3.2.8.2 | 2 |
| reuse_dist [GB] | 每 step 复用距离（过 L2 的数据字节量） | 常数 | N-3.2.7 | 39 |
| L2_cap [GB] | L2 缓存容量 | 常数 | 已钉死（GA104 官方 6MB，AUDIT §三核验） | 0.006 |
| BW_floor(quant) [GB/s] | 带宽准入下限（按量化方案查表） | 查表键 quant | N-5.2 | W4=774 / W8=1034 / W16=1574 |
| duty_demand [—] | 业务需求占空比（有任务的时长占比） | 常数 | 黑盒 B6 · phenomenological: 需 3 个月真实任务排队日志，题面未给，无第一性原理路径 | 区间 [0.10, 0.80]（点值待标定） |
| sched_eff [—] | 调度效率（忙碌时长中真正干活的占比） | 常数 | 黑盒 B6 | 待标定（区间） |
| t_prefill [s] | 每任务 prefill 段时间 | 派生 | N-3.1 恒等式 | calc 输出 |
| t_decode [s] | 每任务 decode 段总时间 | 派生 | N-3.2 恒等式 | calc 输出 |
| t_task [s] | 每任务总处理时间 = t_prefill + t_decode/n | 派生 | N-3 恒等式 | calc 输出 |
| cache_hit_rate [—] | 缓存命中率（KV 读命中缓存的比例） | 常数 | B8 | 待标定 |
| n_cap [—] | 显存容量门槛导出的并发上限 | 派生 | N-5.1 | calc 输出 |
| η_gather [—] | KV gather 有效带宽折损（实际/峰值） | 常数 | measurement（N-3.2.6.1 校准） | 待标定 |
| σ_price [$/卡] | 价值波动不确定区间宽度（强 drift） | 常数 | B8 | 待标定（宽度可达点值数倍） |
| op_potential [s/task] | 非 GEMM 算子融合潜力（HBM 往返节省） | 派生 | N-3.1.6 | 待测量 |
| util_elem [—] | 非 GEMM 段算术强度利用率 = (AI_elem/ridge_AI)×η_bw | 派生 | N-3.1.5.2 | 极低（≪1） |
| vec_route [—] | 路由架构事实（M=1→cuBLAS 向量核，不走 TC） | 常数 | N-3.2.8.1（硬件事实） | 已确认 |
| util_vec [—] | 向量核利用率（M=1 GEMV）= (AI_gemv/ridge_AI)×η | 派生 | N-3.2.8.3 | 可推导（roofline 恒等式） |
| n_opt [—] | 最优 batch 交叉点（regime 切换位置） | 派生 | N-3.2.9.3（C1∩C2 导出） | 待测量 |
| feasible_set [集合] | 可行配置集合（约束交集 C1∩C2∩C3） | 派生 | N-5 恒等式 | 8×3 候选空间减排除 |

**图例**　`.25` SHARE（对父节点的弹性份额）｜`2.2x` BOUND｜`B4` 黑盒编号（见 [`L5`](L5-blackbox.md)）｜`S-a/b/c` 停止依据（见 [`README`](README.md)）｜`★` 本次分解订正的地方

> **补充**：混合负载下效率大幅下降的发现见 [`L6-mixed-load.md`](L6-mixed-load.md)——并发扩展不是线性的，混合负载使实际吞吐远低于理论值，可能改变赢家排名。

---

## 三处 `SHARED`

| 参数 | 出现在 | 符号 | 后果 |
|---|---|---|---|
| `gpu_price` | `N-1.1.1.1`(购买价)、`N-1.1.2.2`(损坏引用) | 同号 | 真实弹性 0.275，比只看摊销高 17%（第七刀重编号，物理路径不变） |
| `quant` | `N-3.2.1`、`N-5.1`、`N-4` | **前两条降成本，第三条升成本** | W4 不是无条件最优；`ΔG > 0.08` 时输给 W8 |
| `n` 并发数 | `N-3.2`、`N-5.1`、`N-5.2` | — | 不是自由量，`n = min(n_speed, n_cap)`，S-c |

---

## OC-1 卡片格式（三个样例）

每个节点的完整 12 字段形式。字段定义见 [`../rubric/output-contract.md`](../rubric/output-contract.md)。

```
### N-0  每个通过任务的成本
PARENT:  -
NOW:     未知
GOAL:    ¢/task，前三名的区间不重叠
GAP:     缺「每小时多少钱」「几成小时在干活」「干活时每小时出几个」「出的里面几个算数」
IN:      候选硬件 8×3；27B 权重规格；token 画像 90:9:1 @64K
OUT:     c_pass
KIND:    signal
RES:     -
SHARE:   1.00
BOUND:   -
TEST:    跑 calc.py，对每个可行配置输出一个 ¢/task
STATUS:  split
```

```
### N-2.1  业务需求占空比
PARENT:  N-2
NOW:     未知，区间 [0.10, 0.80]
GOAL:    一个标量，±0.05
GAP:     没有任务日志
IN:      三个月的 GPU 任务排队记录
OUT:     duty_demand
KIND:    nuisance
RES:     时间
SHARE:   0.60
BOUND:   8.00x
TEST:    统计日志里 GPU 忙时 / 总时。1 小时
STATUS:  stopped:S-b   → 黑盒 B6   ■ 全题瓶颈第 1
```

```
### N-5.2  带宽准入下限
PARENT:  N-5
NOW:     W4 774 / W8 1034 / W16 1574 GB/s
GOAL:    对每个候选判 pass/fail
GAP:     -
IN:      候选的峰值带宽 × 卡数 × η_bw × tp_eff
OUT:     bw_ok
KIND:    constraint
RES:     显存带宽
SHARE:   -
BOUND:   -
TEST:    BW_eff ≥ 下限？M2Ultra 560 < 774 → fail
STATUS:  leaf:S-a
```

---

## 和旧版 `reference/tree-v0.md` 的关系

`../tasks/T0-local-27b/reference/tree-v0.md` 是这棵树的**上一版**，有三处已订正的错误
（prefill:decode 25:75、利用率埋在第三层、缺故障损耗节点），
并且用的是 19 个节点的旧编号。

**评分以本目录为准。** 旧文件保留，因为 `KIND-KEY` 和 `gold-numbers` 两节仍在被 rubric 的 S5 / C1 引用，
而且它是 F-A/F-B/F-C 这三处订正的「订正前」证据。

# 全树一页

36 → **56 个节点**（含 N-0 根；2026-12-01 第五刀 N-3.2 过程级 +5；同日第六刀 .6/.8/.9 切分 +8，见 [`pre-T32-20261205/L4.md`](pre-T32-20261205/L4.md) §8；**2026-12-04 第七刀：N-1 成本子树按「一次性/持续性」重分类 +1，N-3.1 prefill 过程级算子潜力分支 +7，见 [`pre-T32-20261205/L4.md`](pre-T32-20261205/L4.md) §9；2026-12-13 第八刀：N-1.1.2.2 损坏物理层展开 +3（两段 λ：随机段/磨损段/多通道损伤 D_crit 悬崖，方法论迁移自 [`tco-curve-expansion-20261209.md`](tco-curve-expansion-20261209.md) 物理层，数值全部待标定）+ N-5.4 热节流约束 +1（散热闭环：温度→降频→吞吐衰减），纯加法，现有 52 节点公式/数值锚不动**），主干深度 6（最深叶子 N-1.1.2.2.3，5 段；其余与第七刀前持平，未猛钻）。判分尺子 = 解析器可解析节点数（36→56）。所有数字来自 [`calc.py`](../../../../pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py)（跨仓库 pfb repo；**数值锚版本钉 pfb commit a460c4124**，结构本文件 decomp commit f15c209——gold 自洽=结构+数值锚版本共同版本化。calc.py 一旦漂移会静默改变 judge L3 数值对账锚点（代入 calc.py 复现 0.679¢/task），故 judge 启动应校验 calc.py 当前 commit==钉住值，不一致即报警），赢家配置 V100×8 / W4 / n=4（calc.py ④ 排名结论 2026-11-30 D 质疑后修正：V100 单价 ≤ ~$2800/卡时 V100×8=0.627¢ 胜 3090×4=0.681¢；对 tp_eff 稳健、对 V100 单价敏感 [待核验]）。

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
│  │     ├─ N-1.1.2.2  损坏(离散)    p_fail    B8  split   提前报废(+) ★原故障节点 ★第八刀
│  │     │    = p_fail = 1 − exp(−∫₀ᴴ λ(τ)dτ) ;  λ = λ_0 + λ_wear(t) ;  磨损段悬崖条件 D(t) ≥ D_crit（第八刀）
│  │     │    物理层两段结构迁移自 12-09 TCO 曲线展开文档（数值层作废, 方法论层与参数无关）
│  │     │  ├─ N-1.1.2.2.1  随机段失效率  λ_0  ■measurement leaf S-b  芯片固有失效, 与工况无关
│  │     │  │    = λ_0 ∈ [待标定] ；锚: 公开年失效率 9%/年（中断口径, 出处见变量表）
│  │     │  ├─ N-1.1.2.2.2  磨损段失效率  λ_wear  ■measurement leaf S-b  热循环疲劳驱动, 悬崖结构
│  │     │  │    = λ_wear = λ_0·κ·1[D(t) ≥ D_crit] ；D(t) = Σ_k D_k 多通道损伤（并联悬崖: 任一通道过临界即失效）
│  │     │  │    通道族: 热疲劳 D_th = ∫ f_cyc·(ΔT/ΔT₀)^m dt（m≈2-4, Coffin-Manson）+ 电迁移 D_em = ∫ J^n·exp(−E_a/kT) dt（E_a≈0.4-0.7eV）
│  │     │  │    预言力: 持有窗口 H 相对 D_crit 位置 = 最大翻转因子（临界前平缓, 跨临界后 p_fail 可翻倍）
│  │     │  └─ N-1.1.2.2.3  材料临界损伤  D_crit  ■measurement leaf S-b  第一优先标定项（最大杠杆）
│  │     │         = D_crit ∈ [待标定] ；标定误差直接变 p_fail 方差；公开锚穷尽检索仅 1 篇仿真（见 12-09 TCO 曲线展开文档 §1.5b）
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
   └─ N-5.4  热节流约束     thermal_ok      constraint  ★第八刀      leaf S-a
          = T_junc ≤ T_max ∧ 散热能力 ≥ 持续功耗 ；超限 → f_throttle < 1 → λ_raw ×= f_throttle
          散热闭环: 功耗(W) → 热阻 → 结温 T_junc → 降频阈值 → 吞吐衰减系数 f_throttle（显式公式, 待标定）
          持续负载 vs 突发负载热时间常数差异: 持续负载 T_junc 趋稳态, 突发负载峰值更高但均值低
          物理层迁移自 12-09 TCO 曲线展开文档热分析层（数值待标定, 消费级卡/边缘散热语境）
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
| p_fail [—] | 三年故障概率（二手卡单卡损坏） | 常数 | 有据常数（二手三年损坏概率，Meta AFR 9%/年新卡基线外推 3 年≈27% 偏上，AUDIT §三 GW4；待自有队列故障日志钉死） | 0.20 |
| power_kw [kW] | 整机功耗 = (n_cards×tdp+300)/1000 | 派生 | N-1.2.1 | 1.7 |
| elec [$/kWh] | 电价 | 常数 | 黑盒 B5 | 0.12 |
| prefill_FLOPs [FLOP] | prefill 计算量（2×参数量×序列长） | 常数 | L4（2×27e9×5898） | 594e12 |
| tf_peak [FLOPS] | 单卡峰值张量算力 | 常数 | 硬件规格 | 71e12 |
| mfu [—] | 模型 FLOPs 利用率（prefill/compute-bound 侧） | 常数 | 有据常数（外部经验带 0.38-0.55 中部，AUDIT §三 GW4；待 nsys 实测 27B@3090 钉死点值） | 0.45 |
| tp_eff [—] | 多卡互联效率 | 常数 | 标定值（S-a 未钉数值） | 0.81 |
| n_cards [—] | 卡数 | 场景键 | 配置 | 4 |
| bw [GB/s] | 单卡峰值显存带宽 | 常数 | 硬件规格 | 936 |
| eta_bw [—] | 有效带宽系数 | 常数 | 黑盒 B3 中位数 | 0.80 |
| W_bytes(quant) [GB] | 权重字节（按量化方案查表） | 查表键 quant | L4（27e9×bits/8） | W4=14 / W8=27 / W16=54 |
| kv_per_stream [GB] | 每流 KV 字节 @64K | 常数 | B7「我」口径（46层/16KV头）[v5.1推翻:dense假设,真值~10-17GB@128K待config] | 24.7 |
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
| λ_0 [/h] | 随机段失效率（芯片固有失效，与工况无关） | 常数 | 第八刀·有据常数（公开年失效率 9%/年，中断口径 1.54e-5/h，arXiv:2407.21783 §3.3.4；正典 T0 语境待重标定） | 待标定（锚 1.54e-5） |
| λ_wear [/h] | 磨损段失效率（热循环疲劳驱动，悬崖结构） | 派生 | 第八刀·N-1.1.2.2.2 | 待标定（= λ_0·κ·1[D(t)≥D_crit]） |
| κ [—] | 磨损段/随机段失效率比（悬崖后放大因子） | 常数 | 第八刀·■measurement | 待标定 |
| D_crit [—] | 材料临界损伤（多通道损伤并联悬崖阈值，第一优先标定项） | 常数 | 第八刀·■measurement（公开锚仅 1 篇仿真） | 待标定 |
| D_th [—] | 热疲劳通道损伤 = ∫f_cyc·(ΔT/ΔT₀)^m dt（Coffin-Manson, m≈2-4） | 派生 | 第八刀·N-1.1.2.2.2 | 待标定 |
| D_em [—] | 电迁移通道损伤 = ∫J^n·exp(−E_a/kT) dt（E_a≈0.4-0.7eV） | 派生 | 第八刀·N-1.1.2.2.2 | 待标定 |
| f_cyc [/h] | 热循环频率（温度振荡周期率，持续负载下由负载波动决定） | 常数 | 第八刀·■measurement | 待标定 |
| E_a [eV] | 电迁移激活能（典型范围 0.4-0.7） | 常数 | 第八刀·硬件规格（arXiv:2106.09308/2101.00969） | 0.4-0.7 |
| T_junc [°C] | GPU 结温（热分析状态量） | 派生 | 第八刀·N-5.4 | 待标定 |
| T_max [°C] | 降频阈值结温（厂商规格） | 常数 | 第八刀·硬件规格 | 待标定（按候选卡查规格） |
| f_throttle [—] | 吞吐衰减系数（热节流惩罚，持续负载下 λ_raw ×= f_throttle） | 常数 | 第八刀·■measurement | 待标定 |
| thermal_ok {0,1} | 热节流约束判定（T_junc≤T_max ∧ 散热能力≥持续功耗） | 派生 | 第八刀·N-5.4 约束 | 待标定 |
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
IN:      候选硬件 8×3；27B 权重规格；token 画像 90:9:1 @64K [v5: 题面已改128K, 此处@64K为旧口径]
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


```
### N-1  每小时持有成本
PARENT:  N-0
NOW:     calc 输出（赢家配置）
GOAL:    $/h 标量
GAP:     -
IN:      N-1.1 一次性 + N-1.2 持续性
OUT:     c_hour
KIND:    signal
RES:     $
SHARE:   .25
BOUND:   -
TEST:    摊销+电费 与父公式一致
STATUS:  split
```

```
### N-1.1  一次性成本(资本)
PARENT:  N-1
NOW:     calc 输出（赢家配置）
GOAL:    资本成本标量
GAP:     -
IN:      购买价 + 三衰减机制
OUT:     -
KIND:    intermediate
RES:     $
SHARE:   -
BOUND:   -
TEST:    (购买价−残值+期望损坏)/H 与父公式一致
STATUS:  split
```

```
### N-1.1.1  购买价
PARENT:  N-1.1
NOW:     calc 输出（赢家配置）
GOAL:    $ 标量
GAP:     -
IN:      候选硬件清单
OUT:     -
KIND:    intermediate
RES:     $
SHARE:   -
BOUND:   -
TEST:    卡价+主机价 与父公式一致
STATUS:  split
```

```
### N-1.1.1.1  卡价
PARENT:  N-1.1.1
NOW:     4200（gpu_price=price_each×n_cards）
GOAL:    $ 标量
GAP:     -
IN:      硬件规格表
OUT:     gpu_price
KIND:    constant
RES:     $
SHARE:   -
BOUND:   2.2x
TEST:    price_each×n_cards 对照规格表；SHARED→N-1.1.2.2(损坏)
STATUS:  leaf:S-b   → 黑盒 B4
```

```
### N-1.1.1.2  主机价
PARENT:  N-1.1.1
NOW:     2000
GOAL:    $ 标量
GAP:     -
IN:      L4 4 卡平台规格
OUT:     host_price
KIND:    constant
RES:     $
SHARE:   -
BOUND:   -
TEST:    对照硬件规格表
STATUS:  leaf:S-a
```

```
### N-1.1.2  价值衰减机制
PARENT:  N-1.1
NOW:     三机制合计（见子节点）
GOAL:    三机制分解齐全
GAP:     -
IN:      残值+损坏+波动差 三机制
OUT:     -
KIND:    intermediate
RES:     $
SHARE:   -
BOUND:   -
TEST:    子项(resid/p_fail/σ_price)进祖父公式
STATUS:  split
```

```
### N-1.1.2.1  残值率(连续,有drift)
PARENT:  N-1.1.2
NOW:     0.40
GOAL:    标量 0-1 + 置信区间
GAP:     无二手市场价格序列
IN:      持有期二手市场价格
OUT:     resid
KIND:    nuisance
RES:     -
SHARE:   -
BOUND:   -
TEST:    期末回收价/购买价，需市场数据
STATUS:  leaf:S-b   → 黑盒 B8
```

```
### N-1.1.2.2  损坏(离散)
PARENT:  N-1.1.2
NOW:     0.20
GOAL:    标量概率 + 置信区间
GAP:     -
IN:      自有 GPU 队列故障日志 / 公开 AFR 数据
OUT:     p_fail
KIND:    nuisance
RES:     -
SHARE:   -
BOUND:   -
TEST:    三年窗口内损坏事件率（Meta AFR 9%/年新卡基线外推）
STATUS:  leaf:S-b   → 黑盒 B8
```

```
### N-1.1.2.3  价值波动差(强drift)
PARENT:  N-1.1.2
NOW:     待标定（宽度可达点值数倍）
GOAL:    区间宽度（可达点值数倍）
GAP:     无价格时间序列
IN:      持有期二手市场价格时间序列
OUT:     σ_price
KIND:    measurement
RES:     $
SHARE:   -
BOUND:   -
TEST:    价格序列波动幅度测量；非确定性项不入加法
STATUS:  leaf:S-b
```

```
### N-1.1.2.4  摊销小时数
PARENT:  N-1.1.2
NOW:     26280
GOAL:    小时标量
GAP:     -
IN:      会计周期约定（3 年）
OUT:     H
KIND:    constant
RES:     h
SHARE:   -
BOUND:   2.02x
TEST:    3×365×24=26280h
STATUS:  leaf:S-b   → 黑盒 B8
```

```
### N-1.2  持续性成本(运营)
PARENT:  N-1
NOW:     calc 输出（赢家配置）
GOAL:    $/h 标量
GAP:     -
IN:      整机功耗 × 电价
OUT:     -
KIND:    intermediate
RES:     $
SHARE:   -
BOUND:   -
TEST:    与父公式一致
STATUS:  split
```

```
### N-1.2.1  整机功耗
PARENT:  N-1.2
NOW:     1.7
GOAL:    kW 标量
GAP:     -
IN:      n_cards×tdp + 主机开销
OUT:     power_kw
KIND:    constant
RES:     kW
SHARE:   .50
BOUND:   -
TEST:    (n_cards×tdp+300)/1000 代入
STATUS:  leaf:S-a
```

```
### N-1.2.2  电价
PARENT:  N-1.2
NOW:     0.12
GOAL:    $/kWh 标量
GAP:     -
IN:      地区电价
OUT:     elec
KIND:    nuisance
RES:     $
SHARE:   .50
BOUND:   1.88x
TEST:    对照地区电价公开数据
STATUS:  leaf:S-b   → 黑盒 B5
```

```
### N-2  有效利用率
PARENT:  N-0
NOW:     0.35
GOAL:    标量 ±0.05
GAP:     无任务日志
IN:      业务占空比 × 调度效率
OUT:     u
KIND:    signal
RES:     -
SHARE:   .25
BOUND:   -
TEST:    duty_demand×sched_eff 代入
STATUS:  split
```

```
### N-2.2  调度效率
PARENT:  N-2
NOW:     待标定（区间）
GOAL:    标量 ±0.05
GAP:     无调度器日志
IN:      忙碌时长中真正干活占比
OUT:     sched_eff
KIND:    nuisance
RES:     -
SHARE:   .40
BOUND:   -
TEST:    调度日志忙时/干活时比
STATUS:  leaf:S-b   → 黑盒 B6
```

```
### N-3  原始产出速率
PARENT:  N-0
NOW:     calc 输出（赢家配置）
GOAL:    task/h 标量
GAP:     -
IN:      t_task（N-3.1+N-3.2）
OUT:     λ_raw
KIND:    signal
RES:     task/h
SHARE:   .25
BOUND:   -
TEST:    3600/t_task 代入
STATUS:  split
```

```
### N-3.1  prefill 时间
PARENT:  N-3
NOW:     calc 输出（赢家配置）
GOAL:    秒 标量
GAP:     -
IN:      prefill_FLOPs/tf_peak/mfu/tp_eff
OUT:     t_prefill
KIND:    signal
RES:     s
SHARE:   -
BOUND:   -
TEST:    prefill_FLOPs/(卡数×tf_peak×mfu×tp_eff) 代入
STATUS:  split
```

```
### N-3.1.1  prefill 计算量
PARENT:  N-3.1
NOW:     594e12
GOAL:    FLOP 标量
GAP:     -
IN:      2×参数量×序列长
OUT:     prefill_FLOPs
KIND:    constant
RES:     FLOP
SHARE:   .30
BOUND:   -
TEST:    2×27e9×5898 复算
STATUS:  leaf:S-a
```

```
### N-3.1.2  峰值算力
PARENT:  N-3.1
NOW:     71e12
GOAL:    FLOPS 标量
GAP:     -
IN:      单卡峰值张量算力
OUT:     tf_peak
KIND:    constant
RES:     FLOPS
SHARE:   .25
BOUND:   -
TEST:    对照硬件规格表
STATUS:  leaf:S-a
```

```
### N-3.1.3  MFU
PARENT:  N-3.1
NOW:     0.45
GOAL:    标量 ±0.05
GAP:     无 27B@3090 同硬件已发表 MFU
IN:      prefill profiling 实测 / 文献值
OUT:     mfu
KIND:    nuisance
RES:     -
SHARE:   .45
BOUND:   1.20x
TEST:    nsys 实测 prefill MFU；外部经验带 0.38-0.55（AUDIT §三）
STATUS:  leaf:S-b   → 黑盒 B2
```

```
### N-3.1.4  GEMM段(QKV/O/FFN投影)
PARENT:  N-3.1
NOW:     compute-bound（M_seq≫ridge_AI）
GOAL:    compute-bound 判据 + 损失项量化
GAP:     -
IN:      M_seq/ridge_AI/损失项
OUT:     -
KIND:    intermediate
RES:     -
SHARE:   -
BOUND:   -
TEST:    M_seq≫ridge_AI→compute-bound（util≈mfu）
STATUS:  split
```

```
### N-3.1.4.1  roofline定位
PARENT:  N-3.1.4
NOW:     compute-bound（M_seq≫ridge_AI）
GOAL:    regime 判定
GAP:     -
IN:      M_seq vs ridge_AI
OUT:     -
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    M_seq≫ridge_AI→compute-bound
STATUS:  leaf:S-a
```

```
### N-3.1.4.2  利用率+损失
PARENT:  N-3.1.4
NOW:     util≈mfu（高）
GOAL:    损失项量化
GAP:     -
IN:      kernel launch/尾块/反量化时间
OUT:     -
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    profiling 各损失项占比
STATUS:  leaf:S-b
```

```
### N-3.1.5  非GEMM段(softmax/norm/激活/KV写)
PARENT:  N-3.1
NOW:     memory-bound（util_elem≪1）
GOAL:    memory-bound 判据
GAP:     -
IN:      AI_elem/ridge_AI/η_bw
OUT:     -
KIND:    intermediate
RES:     -
SHARE:   -
BOUND:   -
TEST:    util_elem=(AI_elem/ridge_AI)×η_bw≪1→memory-bound
STATUS:  split
```

```
### N-3.1.5.1  roofline定位
PARENT:  N-3.1.5
NOW:     memory-bound（AI_elem≈1≪ridge_AI）
GOAL:    regime 判定
GAP:     -
IN:      AI_elem vs ridge_AI
OUT:     -
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    AI_elem≈1≪ridge_AI→memory-bound
STATUS:  leaf:S-a
```

```
### N-3.1.5.2  利用率+损失
PARENT:  N-3.1.5
NOW:     util_elem≪1（极低）
GOAL:    死时间量化
GAP:     -
IN:      HBM 往返时间（GEMM 外）
OUT:     util_elem
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    profiling GEMM 外死时间占比
STATUS:  leaf:S-a
```

```
### N-3.1.6  算子优化潜力
PARENT:  N-3.1
NOW:     待测量
GOAL:    s/task 标量
GAP:     无融合实测
IN:      非 GEMM 段占比 × HBM 往返时间
OUT:     op_potential
KIND:    measurement
RES:     s
SHARE:   -
BOUND:   -
TEST:    op_potential≈(1−GEMM占比)×HBM往返 测量
STATUS:  measurement
```

```
### N-3.2  decode 时间
PARENT:  N-3
NOW:     calc 输出（赢家配置）
GOAL:    秒 标量
GAP:     -
IN:      out_tok/W_bytes/kv_per_stream/bw/eta_bw/tp_eff
OUT:     t_decode
KIND:    signal
RES:     s
SHARE:   -
BOUND:   -
TEST:    输出tok×(W+n×KV)/(卡数×bw×η_bw×tp_eff) 代入
STATUS:  split
```

```
### N-3.2.1  权重字节
PARENT:  N-3.2
NOW:     W4=14 / W8=27 / W16=54
GOAL:    GB 标量
GAP:     -
IN:      quant 量化方案
OUT:     W_bytes
KIND:    constant
RES:     GB
SHARE:   .25
BOUND:   -
TEST:    27e9×bits/8 查表（W4=14/W8=27/W16=54）
STATUS:  leaf:S-a
```

```
### N-3.2.2  每流 KV 字节
PARENT:  N-3.2
NOW:     24.7
GOAL:    GB 标量
GAP:     已解（闭式）
IN:      架构参数 46层/16KV头/128hd/fp16
OUT:     kv_per_stream
KIND:    constant
RES:     GB
SHARE:   .20
BOUND:   2.0x
TEST:    闭式 2×46×16×128×65536×2B=24.7GB 复算 [v5.1: dense假设已证伪, 此为历史锚非真值]
STATUS:  leaf:S-b   → 黑盒 B7
```

```
### N-3.2.3  峰值带宽
PARENT:  N-3.2
NOW:     936
GOAL:    GB/s 标量
GAP:     -
IN:      单卡峰值显存带宽
OUT:     bw
KIND:    constant
RES:     GB/s
SHARE:   .25
BOUND:   -
TEST:    对照硬件规格表
STATUS:  leaf:S-a
```

```
### N-3.2.4  有效带宽系数
PARENT:  N-3.2
NOW:     0.80（唯象，与 gather 机制矛盾待裁决）
GOAL:    由子树导出（非黑盒输入）
GAP:     唯象值 0.80 与 gather 机制矛盾待裁决
IN:      权重流/KV流 带宽测量
OUT:     eta_bw
KIND:    nuisance
RES:     -
SHARE:   .30
BOUND:   1.43x
TEST:    η_mix=(W+n·KV)/(W/η_w+n·KV/η_kv) 实测链重算（AUDIT §三）
STATUS:  leaf:S-b   → 黑盒 B3
```

```
### N-3.2.5  权重流访问模式
PARENT:  N-3.2
NOW:     近峰值 BW（顺序大读）
GOAL:    近峰值 BW 确认
GAP:     -
IN:      顺序大读访问模式
OUT:     -
KIND:    constant
RES:     GB/s
SHARE:   -
BOUND:   -
TEST:    权重流顺序读→BW≈峰值（微基准）
STATUS:  leaf:S-a
```

```
### N-3.2.6  KV流访问模式
PARENT:  N-3.2
NOW:     gather stride 读（过程级）
GOAL:    gather 损失量化
GAP:     -
IN:      gather 粒度/cache line
OUT:     -
KIND:    intermediate
RES:     -
SHARE:   -
BOUND:   -
TEST:    KV读=gather(stride)×η_gather
STATUS:  split
```

```
### N-3.2.6.1  gather 粒度失配
PARENT:  N-3.2.6
NOW:     η_gather<1（读粒度≠cache line）
GOAL:    η_gather<1 机理确认
GAP:     -
IN:      读粒度 vs cache line
OUT:     -
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    读粒度≠cache line→非连续访问（架构事实）
STATUS:  leaf:S-b
```

```
### N-3.2.6.2  η_gather 有效带宽折损
PARENT:  N-3.2.6
NOW:     待标定（η_gather）
GOAL:    标量 ±0.05
GAP:     无微基准
IN:      gather 微基准测量
OUT:     η_gather
KIND:    measurement
RES:     -
SHARE:   -
BOUND:   -
TEST:    gather 微基准：实际/峰值带宽比
STATUS:  leaf:S-b
```

```
### N-3.2.7  L2 驻留判定
PARENT:  N-3.2
NOW:     命中率≈0（reuse_dist≫L2_cap）
GOAL:    二元判定
GAP:     -
IN:      reuse_dist vs L2_cap
OUT:     -
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    reuse_dist≫L2_cap→命中率≈0→直通HBM
STATUS:  leaf:S-a
```

```
### N-3.2.8  M=1 瘦GEMM
PARENT:  N-3.2
NOW:     M=1→GEMV（cuBLAS 向量核）
GOAL:    向量核利用率量化
GAP:     -
IN:      batch=1/AI_gemv/ridge_AI/η
OUT:     -
KIND:    intermediate
RES:     -
SHARE:   -
BOUND:   -
TEST:    M=1→cuBLAS向量核; util_vec=(AI_gemv/ridge_AI)×η
STATUS:  split
```

```
### N-3.2.8.1  路由架构事实
PARENT:  N-3.2.8
NOW:     vec_route：M=1→cuBLAS 向量核（已确认）
GOAL:    二元事实
GAP:     -
IN:      cuBLAS 路由逻辑
OUT:     vec_route
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    M=1→向量核不走 TC（硬件事实，已确认）
STATUS:  leaf:S-a
```

```
### N-3.2.8.2  算术强度定位
PARENT:  N-3.2.8
NOW:     GEMV：AI_gemv≪ridge_AI→memory-bound
GOAL:    regime 判定
GAP:     -
IN:      AI_gemv vs ridge_AI
OUT:     -
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    AI_gemv≪ridge_AI→深居 memory-bound
STATUS:  leaf:S-a
```

```
### N-3.2.8.3  向量核利用率
PARENT:  N-3.2.8
NOW:     util_vec=(AI_gemv/ridge_AI)×η（可推导）
GOAL:    标量（可推导）
GAP:     -
IN:      AI_gemv/ridge_AI/η
OUT:     util_vec
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    util_vec=(AI_gemv/ridge_AI)×η 代入（roofline 恒等式）
STATUS:  leaf:S-a
```

```
### N-3.2.9  batch 放大效应
PARENT:  N-3.2
NOW:     n_opt=交叉点（regime 切换）
GOAL:    n_opt 定位
GAP:     -
IN:      compute 方向 ∧ memory 方向
OUT:     -
KIND:    intermediate
RES:     -
SHARE:   -
BOUND:   -
TEST:    n_opt=C1∩C2 交叉点（regime 切换）
STATUS:  split
```

```
### N-3.2.9.1  compute方向
PARENT:  N-3.2.9
NOW:     compute↑（n↑→GEMM 加厚）
GOAL:    compute 增幅量化
GAP:     -
IN:      n↑→M↑→GEMM 加厚
OUT:     -
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    TC 利用率随 n 曲线
STATUS:  leaf:S-b
```

```
### N-3.2.9.2  memory方向
PARENT:  N-3.2.9
NOW:     memory↑（KV=n×kv_per_stream）
GOAL:    HBM 压力增幅量化
GAP:     -
IN:      n×kv_per_stream
OUT:     -
KIND:    constant
RES:     -
SHARE:   -
BOUND:   -
TEST:    KV 总量=n×kv_per_stream 曲线
STATUS:  leaf:S-b
```

```
### N-3.2.9.3  最优batch交叉点
PARENT:  N-3.2.9
NOW:     待测量（n_opt）
GOAL:    标量
GAP:     无 sweep 实测
IN:      C1(compute)∩C2(memory) 交叉
OUT:     n_opt
KIND:    measurement
RES:     -
SHARE:   -
BOUND:   -
TEST:    n sweep 实测 regime 切换点
STATUS:  leaf:S-b
```

```
### N-4  任务通过率
PARENT:  N-0
NOW:     0.68（phenomenological）
GOAL:    标量 ±0.05
GAP:     无任务成功率数据
IN:      真实任务成功率日志
OUT:     G_pass
KIND:    nuisance
RES:     -
SHARE:   .25
BOUND:   1.57x
TEST:    成功任务/总任务 统计
STATUS:  stopped:S-b   → 黑盒 B1   ■ 全题瓶颈第 2
```

```
### N-5  可行域
PARENT:  N-0
NOW:     8×3 候选减排除
GOAL:    可行配置全集 pass/fail 判定
GAP:     -
IN:      候选配置 8×3
OUT:     feasible_set
KIND:    constraint
RES:     -
SHARE:   -
BOUND:   -
TEST:    C1∩C2 交集逐候选判定
STATUS:  split
```

```
### N-5.1  显存容量门槛
PARENT:  N-5
NOW:     calc 输出（n_cap）
GOAL:    并发上限标量
GAP:     -
IN:      mem/W_bytes/kv_per_stream
OUT:     n_cap
KIND:    constraint
RES:     -
SHARE:   -
BOUND:   -
TEST:    n_cap=floor((mem−W)/(n×KV)) 代入
STATUS:  leaf:S-a
```

```
### N-5.3  缓存命中率
PARENT:  N-5
NOW:     待标定
GOAL:    标量 ±0.05
GAP:     无缓存遥测
IN:      KV 缓存读遥测
OUT:     cache_hit_rate
KIND:    nuisance
RES:     -
SHARE:   -
BOUND:   7.6x
TEST:    缓存读命中/总读 统计
STATUS:  leaf:S-b   → 黑盒 B8
```


---

## 和旧版 `reference/tree-v0.md` 的关系

`../tasks/T0-local-27b/reference/tree-v0.md` 是这棵树的**上一版**，有三处已订正的错误
（prefill:decode 25:75、利用率埋在第三层、缺故障损耗节点），
并且用的是 19 个节点的旧编号。

**评分以本目录为准。** 旧文件保留，因为 `KIND-KEY` 和 `gold-numbers` 两节仍在被 rubric 的 S5 / C1 引用，
而且它是 F-A/F-B/F-C 这三处订正的「订正前」证据。

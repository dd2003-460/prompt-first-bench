# T32 符号化规格（Lead 定稿 2026-12-05，sub 机械套用用）
# 本文件是 sub 的唯一判断来源：映射照抄，不自创。tree.md 只读对照，改完 commit。

## A. 树区替换映射（old → new，逐条 patch，old 必须唯一匹配）
1. `N-3.1  prefill 时间        40.1%                       ★F-A    split` → `N-3.1  prefill 时间        t_prefill                 ★F-A    split`
2. `N-3.2  decode 时间         59.9%                       ★F-A    split` → `N-3.2  decode 时间         t_decode                  ★F-A    split`
3. `prefill_flops .30           leaf S-a  594 TFLOP` → `prefill_flops .30           leaf S-a`
4. `M=5898→AI≫脊点76→compute-bound` → `M_seq≫ridge_AI→compute-bound`
5. `elementwise AI≈1≪脊点76→memory-bound` → `AI_elem≈1≪ridge_AI→memory-bound`
6. `w_bytes       .25           leaf S-a  14/27/54 GB` → `w_bytes       .25           leaf S-a`
7. `复用距离(1 step≈39GB)≫L2容量→命中率≈0→直通HBM` → `reuse_dist≫L2_cap→命中率≈0→直通HBM`
8. `util=(AI/ridge)×η=(2/76)×η≈2.6%×η  S-a  可推导（roofline 恒等式；η=1→2.6%, η=0.6→1.6%, η=0.8→2.1%；参数层残差=η 有效带宽）` → `util=(AI_gemv/ridge_AI)×η  S-a  可推导（roofline 恒等式；参数层残差=η 有效带宽）`
9. `n↑→KV总量=n×24.7GB→HBM压力↑` → `n↑→KV总量=n×kv_per_stream→HBM压力↑`
10. `带宽准入下限   W4 774 / W8 1034 / W16 1574 GB/s         leaf S-a` → `带宽准入下限   BW_floor(quant)                     leaf S-a`
11. `→ 划掉 M2Ultra(560) · L40S×1 · A100×1-W16 · 3090×2-W8/W16` → `→ 划掉 bw<BW_floor(quant) 的候选（明细见变量表/排除清单节）`
12. `GEMV=2 FLOP/byte ≪ 脊点76→深居memory-bound` → `GEMV=AI_gemv ≪ ridge_AI→深居memory-bound`
13. `区间宽度可达点值2倍+` → `区间宽度可达点值数倍`

## B. 变量表节（插入位置：树区代码块结束后、`**图例**` 之前，标题 `## 变量表（T32 符号化, 2026-12-05）`）
表头：| 变量 | 含义（物理量） | 类型 | 来源 | 实例值@赢家配置(3090×4/W4/n=2) |
类型 ∈ {常数, 查表键, 场景键, 共享, 派生}。场景键先选支后代入（禁 Piecewise 形态，用查表函数如 W_bytes(quant)）。

| 变量 | 含义（物理量） | 类型 | 来源 | 实例值@赢家配置 |
|---|---|---|---|---|
| c_pass [¢/task] | 每个通过任务的成本（根标量） | 派生 | N-0 恒等式 | calc 输出（锚点 0.679） |
| c_hour [$/h] | 每小时持有成本 = 摊销+电费+故障 | 派生 | N-1 恒等式 | calc 输出 |
| u [—] | 有效利用率（业务占空比×调度效率） | 常数 | 黑盒 B6 中位数 | 0.35 |
| λ_raw [task/h] | 原始产出速率 = 3600/t_task | 派生 | N-3 恒等式 | calc 输出 |
| G_pass [—] | 任务通过率 | 常数 | 黑盒 B1 | 0.68 |
| gpu_price [$] | 卡总价 = price_each×n_cards | 派生 | N-1.1.1 | 4200 |
| host_price [$] | 主机价（4 卡平台） | 常数 | L4 | 2000 |
| resid [—] | 残值率（期末回收比例） | 常数 | B8 | 0.40 |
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
| reuse_dist [GB] | 每 step 复用距离 | 常数 | N-3.2.7 | 39 |
| L2_cap [GB] | L2 缓存容量 | 常数 | [待核验]（3090=6MB） | 0.006 |
| BW_floor(quant) [GB/s] | 带宽准入下限（按量化方案查表） | 查表键 quant | N-5.2 | W4=774 / W8=1034 / W16=1574 |

## C. 不变量
- 树结构零变化：53 节点/编号/父子/split/leaf/SHARE/BOUND 全保留，只动映射表列出的 11 处。
- 树区外数字（SHARED 表 0.275/17%、头部 changelog 36→52）不动，回执里标「树区外，待 D 裁」。
- calc.py / mech_formula_judge.py / tree-v0.md 不许改。
- 每 4 处 patch commit 一次（共 4 次 commit：映射 1-4 / 5-8 / 9-11 / 变量表节），回执 ≤200 字。

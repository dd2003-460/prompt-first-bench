# origin: ai
# 交叉验证：gold 树骨架 vs 7×24 性价比公式一致性（2026-12-14）
# 目的：确认 cost-performance-formula-7x24.md 的骨架是 gold 树（56节点）的正确展开，不是另起炉灶

## 逐项对齐（gold 树 split 节点公式 ←→ 7×24 公式）

| gold 节点 | gold 公式 | 7×24 公式对应 | 一致性 |
|-----------|-----------|--------------|--------|
| N-0 | c_pass = c_hour/(u·λ_raw·G_pass) | L = u·λ_raw·G_pass/c_hour（= 1/c_pass） | ✅ 完全一致（互为倒数） |
| N-1 | c_hour = 一次性(资本)+持续性(运营) | C̄(T) = (CapEx−Residual)/T + P_draw·$/kWh + 故障项 | ✅ 一致（摊销+电费+故障） |
| N-1.1 | 一次性 = 摊销+故障(同源购买价) | (CapEx−Residual)/T + (1/MTBF)(c_repair+c_downtime) | ✅ 一致 |
| N-1.1.1 | 购买价 = 卡价+主机价 | CapEx = 卡价+主机 | ✅ |
| N-1.1.2.2 | p_fail = 1−exp(−∫λ(τ)dτ); λ=λ_0+λ_wear; 悬崖 D(t)≥D_crit | 故障项用 MTBF（=1/λ 积分） | ✅ 一致（gold 更细：磨损+悬崖，我的公式是简化） |
| N-1.2 | 持续性 = 电费 | P_draw(ρ)·$/kWh | ✅ |
| N-2 | u = 业务占空比×调度效率 | 7×24 batch u→1（ρ→1） | ✅（7×24 是 u 的特例） |
| N-3 | λ_raw = 3600/t_task; t_task = t_prefill+t_decode/n | P_sustained = min(FLOPS/(2N), B·BW/(N·b_w)) | ✅ 一致（roofline 是 t_task 的 roofline 形式） |
| N-3.1 | t_prefill = FLOPs/(卡数×峰值TFLOPS×MFU×tp_eff) | prefill compute-bound roof | ✅ |
| N-3.2 | t_decode = 输出tok×(W+n·KV)/(卡数×峰值BW×η_bw×tp_eff) | decode bandwidth-bound roof | ✅ |

## 结论

7×24 公式骨架 = gold 树的正确 roofline 展开，无另起炉灶。
**gold 树比我的公式更细的地方**（本次任务要补齐的深入项）：
- N-1.1.2.2 故障：gold 有磨损段 λ_wear(t) + 悬崖条件 D(t)≥D_crit（热迁移前沿），我的公式只用 MTBF 简化 → 高级验收「热迁移→故障→TCO」正是要展开这个
- N-3.1.4/.5 prefill 细分 GEMM 段(QKV/O/FFN) vs 非GEMM 段(softmax/norm/激活/KV写) → 高级验收「prefill 架构细分 attention/FFN/新架构」正是要展开这个
- N-3.2.6/.8/.9 decode 过程级（KV gather stride / M=1 瘦GEMM / batch 放大 trade-off）

## 来源
- gold 树：pfb/bench/gold/tree.json（56 节点，本轮 grep 全 split 节点公式，①类一手）
- 7×24 公式：projects/AI-计算科学/D1-persona-align/research/2026-12-13-cost-performance-formula-7x24.md（②类本地文件）

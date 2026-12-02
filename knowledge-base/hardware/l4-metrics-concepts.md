# origin: ai · 2026-12-02 · L4 微架构指标概念词典（R6 检索臂本地 wiki）

> 用途: L4（微架构测量维度）概念定义 + 公式 + 典型量级，供 _local_corpus_search 的 grep 命中（任务卡 r6pre-wiki-taskcard.md）。
> 格式纪律: 每行含该维度至少一个别名（grep 按行取 snippet，术语稀疏 = snippet 没信息）。
> 数字纪律: 典型量级给区间不给假精确值; 公式均可从第一性原理推出; 拿不准的值标 [待核验]，不编。
> 规格锚点: knowledge-base/hardware/h100.json（字段: mem_bw_tbps / mem_gb / mem_type / flops_fp16_tflops / flops_int8_tops / tdp_w）。
> GPU 微架构 profiling 五维速览: SM occupancy / tensor core utilization / L2 cache hit rate / HBM SOL (带宽利用率) / kernel launch gap。

## SM Occupancy (SM占用率 / active warps per SM / NCU: sm__warps_active.avg.pct_of_peak_sustained_active)
- 定义(大白话): SM occupancy 衡量 SM 装得有多满——当前驻留的 warp 数占 SM 最大可驻留 warp 数的比例。
- 公式: occupancy = active_warps_per_SM / max_warps_per_SM（第一性原理: warp 是 SM 的调度单位，occupancy = 活跃 warp / 驻留上限）。
- NCU profiling 指标: sm__warps_active.avg.pct_of_peak_sustained_active 是该 metric 的直接读数；上限 max_warps_per_SM 由每 SM 最大驻留线程数 ÷ 32 推出（H100 ≈64 warps [待核验]）。
- 典型量级: compute-bound kernel 的 SM occupancy 目标 50%-90% [待核验]；decode GEMV 是带宽 bound，occupancy 偏低（常 <30%）不一定代表性能差 [待核验]。
- 可从规格推: h100.json 无 occupancy 直接字段，只能经 SM 数 × 每 SM 最大驻留线程上限间接约束（h100.json 无 SM 数字段 [待核验]）。
- 常见误区: SM occupancy ≠ 性能；occupancy 过高会挤占寄存器与 L2 cache（register pressure 权衡）[待核验]。

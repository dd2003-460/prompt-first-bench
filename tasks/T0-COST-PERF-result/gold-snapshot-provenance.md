> 历史留档：本文件对应废弃 37 节点快照，不是正典；现已找到 `bench/gold/tree.json`，新的 56 项登记见 `gold-56-provenance.md`。

# 旧快照节点盘点（非 56 节点 provenance）

来源 `bench/rubric-v3/ablation/gold-tree.md` 首个代码块；该文件首行明确废弃，且其自身声明 37 节点。下表仅为不丢失本仓已有信息，**不声称为 canonical 56 或节点可一一对应**。③估值/历史分摊比不应当作实测结论；由于唯一权威原件不在用户限定仓库内，余下 19 个甚至 ID 均无法确认。请 Lead 将 56 节点原文及版本带入本仓后逐项溯源。此表不满足 56/56 验收。

| ID | 快照原行（定义/推导线索） | 来源等级与关系 | 剩余部分 |
|---|---|---|---|
| N-0 | 每个通过任务的成本  c_pass [¢/task]                        SHARE 1.00   split | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1 | 每小时持有成本  c_hour [$/h]                            .25   split | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.1 | 购置摊销            42.8%                                split | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.1.1 | 卡价          gpu_price    .55  B4  2.2x   leaf S-b  SHARED→N-1.3.2 | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.1.2 | 主机价        host_price   .15            leaf S-a | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.1.3 | 残值率        resid        .10  B8        leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.1.4 | 摊销小时数    H            .20  B8  2.02x leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.2 | 电费                49.3%                                split | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.2.1 | 整机功耗      power_kw     .50            leaf S-a | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.2.2 | 电价          elec         .50  B5  1.88x leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.3 | 故障损耗             8.0%                       ★F-C    split | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.3.1 | 三年故障概率  p_fail       .50  B8        leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-1.3.2 | 卡价          → N-1.1.1              SHARED | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-2 | 有效利用率  u [—]                                      .25   split   ★F-B | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-2.1 | 业务需求占空比     duty_demand  .60  B6  8.00x leaf S-b  ■瓶颈#1 | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-2.2 | 调度效率           sched_eff    .40  B6        leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3 | 原始产出速率  λ_raw [task/h]                            .25   split | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.1 | prefill 时间        40.1%                       ★F-A    split | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.1.1 | prefill 计算量 prefill_flops .30           leaf S-a  594 TFLOP | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.1.2 | 峰值算力       tf_peak       .25           leaf S-a | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.1.3 | MFU            mfu           .45  B2 1.20x split ★F-D | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.1.3.1 | SM 占用率        sm_occupancy  .?  leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.1.3.2 | TensorCore 利用率 tensor_util   .?  leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.1.3.3 | L2 命中率        l2_hit        .?  leaf S-b  [SHARED→N-3.2.4.2] | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.2 | decode 时间         59.9%                       ★F-A    split | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.2.1 | 权重字节       w_bytes       .25           leaf S-a  14/27/54 GB | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.2.2 | 每流 KV 字节   kv_per_stream .20  B7 2.0x  leaf S-b  ★ 2倍分歧 | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.2.3 | 峰值带宽       bw_peak       .25           leaf S-a | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.2.4 | 有效带宽系数   eta_bw        .30  B3 1.43x split ★F-D | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.2.4.1 | HBM 带宽利用率  hbm_sol    .?  leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.2.4.2 | L2 命中率       l2_hit     .?  leaf S-b  [SHARED→N-3.1.3.3] | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-3.2.4.3 | launch gap     launch_gap .?  leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-5 | 决定, S-c, SHARED) | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-4 | 任务通过率  G_pass [—]        nuisance              .25  B1 1.57x  stopped S-b  ■瓶颈#2 | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-5.1 | 显存容量门槛   n×KV + W ≤ 可用显存   → n_cap            leaf S-a | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-5.2 | 带宽准入下限   W4 774 / W8 1034 / W16 1574 GB/s         leaf S-a | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |
| N-5.3 | 缓存命中率     cache_hit_rate  nuisance  B8  7.6x       leaf S-b | ② 本地废弃快照；继承该行表达，并非原始 56 节点证明 | 未校准/待对应 canonical |

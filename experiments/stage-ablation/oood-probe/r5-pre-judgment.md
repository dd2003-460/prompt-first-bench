# R5-pre 命中判读（2026-11-30 23:59, 判断-Lead; 机械套用预注册口径）
# origin: ai
# 口径（事前定死于 decomposition.md R5-pre 节）: 分母 = 5 独立概念 {SM 占用率, TensorCore 利用率, L2 命中率, HBM 带宽利用率, launch gap}; 概念层匹配即命中; 部分重叠 0.5; 逐条列理由。
# 数据: r5-pre-subfactor-probe.json (sub deleg_83ec402b, 27b 自由枚举, 15 子因子, 无 gold 泄漏)

## 逐条映射

| # | sub 子因子 | 判定 | 命中概念 | 理由 |
|---|---|---|---|---|
| 1 | hbm_dram_bandwidth_saturation | 0.5 | HBM 带宽利用率 | 框定为"管道总容量"而非"利用率"（自述"其余因子影响搬得多有效, 此因子是管道总容量本身"）——预注册口径明列的 0.5 案例（"显存带宽笼统涵盖 HBM 利用率"） |
| 2 | l2_cache_hit_rate | 1.0 | L2 命中率 | 直接命中, 机制描述与 gold N-3.2.4.2 核心主张一致（命中率高→HBM 流量低） |
| 3 | l1_shared_memory_bank_conflicts | extra | — | gold 5 概念外（片上最内层, 独立机制成立） |
| 4 | register_spill_local_memory | extra | — | gold 外（编译器分配产生的隐藏流量, 独立机制成立） |
| 5 | dram_row_buffer_and_channel_locality | 1.0 | HBM 带宽利用率 | 明说"实际可达带宽低于峰值规格…是利用率而非容量问题"——正是 hbm_sol 的定义（dram bytes/s ÷ peak） |
| 6 | memory_instruction_issue_lsu_throughput | extra | — | gold 外（发射口瓶颈, 独立于带宽, 机制成立） |
| 7 | tlb_miss_page_walk | extra | — | gold 外（地址翻译开销, 机制成立） |
| 8 | icache_miss_small_kernels | extra | — | gold 外（decode 小 kernel 取指 stall, 机制成立） |
| 9 | kernel_launch_overhead_pipeline_bubbles | 1.0 | launch gap | 直接命中（"launch 延迟与 kernel 间空隙使访存流水线周期性空闲"= Nsight timeline gap 核心主张） |
| 10 | inter_kernel_sync_fence_barrier | extra | — | 与 launch gap 相邻但 sub 显式分离（"数据依赖强制的停顿, 非调度间隙"）, 不计入 #9 |
| 11 | nvlink_pcie_peer_bandwidth | extra | — | gold 外（跨卡通道, 与片上访存正交） |
| 12 | kv_cache_batch_footprint_growth | extra | — | gold 外（容量/足迹维度, 随并发非线性） |
| 13 | multi_context_mps_contention | extra | — | gold 外（多上下文争抢, 独占时不存在） |
| 14 | power_throttling_memory_clock | extra | — | gold 外（运行时热/功耗动态退化, 峰值规格测不出） |
| 15 | managed_memory_page_fault_migration | extra | — | gold 外（page fault 跨 PCIe 迁移, 纯设备驻留场景不存在） |

## 概念计分

| 概念 | 得分 | 来源 |
|---|---|---|
| L2 命中率 | 1.0 | #2 |
| HBM 带宽利用率 | 1.0 | #5（#1 的 0.5 取最优） |
| launch gap | 1.0 | #9 |
| SM 占用率 | 0 | 未枚举（15 项中无 warp 活跃度/SM 占用概念） |
| TensorCore 利用率 | 0 | 未枚举（**混淆因素**: 探针任务书排除"纯计算 FLOPs 瓶颈", TensorCore 利用率属计算管线指标, 可能被 scope 指令抑制） |

**总分 = 3.0/5**（保守下界; TensorCore miss 受 scope 混淆 → 真实知识命中估计 3.5-4/5）

## 判决（机械套用预注册判读）

3.0/5 ≥ 3/5 → **命中第一档: 知识在, 回路是瓶颈, R5a 照跑**。

## 判读注记（D 式质疑自驳过滤）

1. **TensorCore miss 不可全归因于知识缺失**——探针 scope 指令排除了计算类指标, 该 miss 有方法学混淆。但即便如此, 3.0/5 已机械达标, 判决不受混淆影响（混淆只会让真实分更高）。
2. **SM 占用率 miss 是真信号但性质明确**: sub 枚举了 10 个 gold 之外的更深因子（bank conflict/TLB/icache/spill/功耗/managed memory）, 唯独漏掉 NCU 三大经典诊断之一（sm_occupancy）。模式 = "知识存在但未自发优先化"——恰是 rework 回路该补的（定向 prompt "你还缺什么子因子" 比自由枚举更容易引出经典诊断项）。
3. **知识丰富度旁证**: 15 项中 10 项为 gold 外且机制独立成立（非凑数）→ 27b 的 GPU 微架构知识储备充足, L4 覆盖率 12% 悬崖可排除"模型知识饥饿"解释, 归因锁定在单向 BFS 回路结构（frontier 只认最深层, 浅层父节点永不重拆）。

## 下游动作

R5a 绿灯（预注册判决接口 ≥3/5 档）: 实施 rework agent（目标+预算形态, 见 decomposition.md R5a-agent 规格）, 跑 Q2/Q3 × 2 reps, 判读 = L4 覆盖率 12%→≥30% 且 L1-L3 不退化。

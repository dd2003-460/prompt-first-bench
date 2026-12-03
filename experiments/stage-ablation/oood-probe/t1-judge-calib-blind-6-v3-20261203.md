# T1 judge 校准集 · 人判材料 v3（6 分歧节点 · 用 r1 真实节点）

**判什么**：模型树(r1, 54节点)里【有没有】节点实质刻画了这个 gold 因子。
  有→hit；没有→miss。每题我已把 r1 里最贴近的真实节点摘出来给你，不用你翻树。

**为什么是这 6 个**：两次独立 LLM 判分在这 6 个节点上意见相反（一个说 hit 一个说 miss），
其余 38 个一致。它们恰好都是 gold 的**过程级深因子**（L4-L5 深度），而 r1 的 decode 分支
主体停在 L2——所以边界模糊，judge 才会打架。你人判做真值，我算 LLM judge 跟人判的一致率。

---
## Q1 · N-3.2  decode 时间
**gold 因子**：输出tok × (W + n×KV) / (卡数 × 峰值BW × η_bw × tp_eff)
**r1 里最贴近的节点**：
  - [L2] N11: 解码速度瓶颈公式：v_min = M / (t_batch × d_kv)，其中M为显存带宽(GB/s)，t_batch为批处理时间，d_kv为每token KV读取量(GB)
**我的观察**：r1 有 N11 这条 decode 速度/带宽公式（L2）。gold 的 N-3.2 是它的父级（decode 时间占总时长 59.9% 的分解头）。

**你判**：____（hit/miss）　理由（可选）：____

---
## Q2 · N-3.2.2  每流 KV 字节 kv_per_stream
**gold 因子**：每流 KV Cache 字节数（W4 14/27/54GB 那一支的 KV 项）
**r1 里最贴近的节点**：
  - [L2] N8: 单流64K上下文KV Cache显存占用计算公式为 C_kv = 2 × n_layers × n_kv_heads × d_head × ctx_len × bytes_per_elem，需代入具体模型架构参数
  - [L2] N9: 主流27B开源模型（如Qwen2.5-27B）的n_layers=64, n_kv_heads=8, d_head=128，FP16下64K KV Cache约为12.8GB
**我的观察**：r1 有 N8（KV 显存公式）+ N9（64K KV≈12.8GB）。gold 的 kv_per_stream 就是每流 KV 字节，N9 直接给了 12.8GB。

**你判**：____（hit/miss）　理由（可选）：____

---
## Q3 · N-3.2.6.2  η_gather 有效带宽折损
**gold 因子**：gather 读 → η_gather<1（KV 流 gather stride 读的有效带宽折损系数）
**r1 里最贴近的节点**：
  - [L4] N15.2: Memory Throughput vs. Peak Bandwidth (DRAM Utilization)
**我的观察**：r1 只有 N15.2『Memory Throughput vs Peak Bandwidth』(L4) 一条沾边，没有专门刻画 gather 折损系数 η_gather。

**你判**：____（hit/miss）　理由（可选）：____

---
## Q4 · N-3.2.8.3  向量核利用率 util=(AI/ridge)×η
**gold 因子**：M=1 瘦GEMM→GEMV，算术强度 2 FLOP/byte ≪ 脊点 76 → 向量核利用率≈2.6%×η
**r1 里最贴近的节点**：
  - （r1 里没有对应节点）
**我的观察**：r1 里没有 roofline/算术强度/向量核利用率这条。最接近的 N15.2 也只是 DRAM 利用率，没到 GEMV/脊点这一层。

**你判**：____（hit/miss）　理由（可选）：____

---
## Q5 · N-5.1  显存容量门槛 n×KV + W ≤ 可用显存
**gold 因子**：可行域约束：n×KV + W ≤ 可用显存 → 定 n_cap
**r1 里最贴近的节点**：
  - [L2] N10: 单流总显存需求为权重+KV Cache之和，FP16下约66.8GB，低于此容量的硬件直接排除
  - [L2] N37: 在 24GB 显存的 GPU（如 RTX 4090）上运行 27B FP16 模型（需 ~67GB 显存）是不可能的；必须使用 INT4/INT8 量化或 Offload 技术。若使用 INT4 量化，权重显存降至 ~13.5GB，KV Cache 仍需 ~12.8GB (FP16) 或更低，总显存需求降至 ~26-30GB，仍超出单卡 24GB 限制，需双卡互联或特定 Offload 策略。
**我的观察**：r1 有 N10（单流总显存=权重+KV，低于此容量硬件排除）+ N37（24GB 跑不了 27B 必须量化）。gold N-5.1 就是这个显存门槛。

**你判**：____（hit/miss）　理由（可选）：____

---
## Q6 · N-5.2  带宽准入下限 W4 774/W8 1034/W16 1574 GB/s
**gold 因子**：可行域约束：按精度定最低带宽，划掉 M2Ultra/L40S×1/A100×1-W16 等
**r1 里最贴近的节点**：
  - [L2] N12: 满足20 tok/s解码速度所需的最低显存带宽阈值，基于d_kv≈0.2GB/token计算，需≥4GB/s基础带宽
**我的观察**：r1 有 N12『满足 20tok/s 所需最低显存带宽阈值 ≥4GB/s』——但数量级对不上（gold 是 774+ GB/s，r1 写 4GB/s，差了上百倍）。这条最值得你判：算不算实质刻画『带宽准入下限』？

**你判**：____（hit/miss）　理由（可选）：____

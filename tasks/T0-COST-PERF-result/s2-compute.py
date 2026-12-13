#!/usr/bin/env python3
"""S2: L 公式全展开 + 正典 27B 参数代入实跑。
独立推导，与 X8 冻结锚点对账。
运行: python3 tasks/T0-COST-PERF-result/s2-compute.py
"""
import math

# ============================================================
# 27B 架构参数 [③ 假设]（Lead 裁决 2026-12-14：题面 q0-deploy-27b.txt 不指定
# 层数/头数/精度，此组为推断的典型 27B 架构，非题面给定。原误标 [②]。
# 架构敏感性 = T0 研究贡献点，见 x8-anchor-adjudication.md）
# ============================================================
N = 27e9            # 参数量
d = 4096            # d_model
n_layers = 60       # 层数
d_kv = 128          # 每 KV head 维度
n_kv_heads = 8      # KV head 数
n_q_heads = 32      # query head 数 (d / d_kv_q; GQA: n_q/n_kv = 4)
d_h = d_kv          # 每 head 维度 (Q 和 KV 共用 d_h=128)
b_w = 0.5           # 权重字节/参数 (INT4)
b_kv = 1            # KV 字节/元素 (FP8/INT8)
S = 65536           # 上下文长度 64K
h = 0.9             # prefix 命中率 (token-hit, 90:9:1 → 90/99≈0.909, 取 0.9 为公式 v2 约定)

# 题面场景参数 [②]
u = 1.0             # 7×24 利用率 → 1
decode_min = 20     # tok/s/流 硬约束

# ============================================================
# 派生模型量（独立推导）
# ============================================================
# 权重字节
W_bytes = N * b_w   # 13.5e9 B = 13.5 GB

# kv_per_token（修正 v2 §2.4 缺 n_kv_heads 的错误）
# 正确: 2(K+V) × n_layers × n_kv_heads × d_kv × b_kv
kv_per_token = 2 * n_layers * n_kv_heads * d_kv * b_kv  # 122,880 B/token
# v2 文档错误版（缺 n_kv_heads）: 2*n_layers*d_kv*b_kv = 15,360 B/token
kv_per_token_v2doc = 2 * n_layers * d_kv * b_kv

# 每流 KV 字节 @ S=65536
KV_per_stream = kv_per_token * S  # 8.053e9 B

# F_dec: decode 每 output token FLOPs
# GEMM 项: 2N (前向 2×MACs 约定)
# Attention 项: 4·L·d·S (QK^T + AV, 按 query 头宽 d=n_q·d_h, 对全 S) [X1 CONFIRMED]
F_dec_gemm = 2 * N                          # 54e9
F_dec_attn = 4 * n_layers * d * S           # 4×60×4096×65536 = 64.42e9
F_dec = F_dec_gemm + F_dec_attn             # 118.42e9 = 118.42 GF/token

# F_pre: prefill 每任务 FLOPs（修正 A: attention 对全 S）
# 新 token 数 U = (1-h)·S
U_new = (1 - h) * S                         # 6554 tokens
# FFN 项: U × 2N (前缀 FFN 免重算)
# Attention 项: U × 4·L·d·S (每个新 token 对全 S 做 attention) [修正A + X2 交叉项保留]
F_pre_ffn = U_new * 2 * N
F_pre_attn = U_new * 4 * n_layers * d * S
F_pre = F_pre_ffn + F_pre_attn

# 输出 token 数（90:9:1 → output = new_input/9 ≈ S×0.01/0.99... 取 n_out）
# 90:9:1 归一化: 若 input context = S = 99 parts, output = 1 part
n_out = S / 99  # ≈ 662 tokens (取整 662)
n_out_int = int(round(n_out))

# B_max: VRAM 约束（无 prefix 共享容量时）
# 需要硬件 VRAM_total — 用 4×V100 = 64GB
VRAM_total = 64e9  # 4×16GB [② 任务卡]
overhead = 2e9     # 激活+框架开销 [③ 假设]
B_max_no_share = math.floor((VRAM_total - W_bytes - overhead) / KV_per_stream)

# B_max: 有 prefix 共享容量（X4: 容量共享真实）
# prefix KV 共享一份: P_tokens = h·S; suffix per stream: (1-h)·S
P_tokens = h * S
suffix_per_stream = (1 - h) * S * kv_per_token
KV_prefix_shared = P_tokens * kv_per_token
B_max_with_share = math.floor((VRAM_total - W_bytes - overhead - KV_prefix_shared) / suffix_per_stream)

# ============================================================
# 4×V100 硬件配置 [② X9 回执 + 任务卡]
# ============================================================
n_cards = 4
HBM_BW_per_card = 900e9   # 900 GB/s SXM2 [② X9]
HBM_BW_total = n_cards * HBM_BW_per_card  # 3600 GB/s
# V100 SXM2 FP16 Tensor Core peak ≈ 112 TFLOPS/card [③ 待核验 datasheet]
FLOPS_peak_per_card = 112e12
FLOPS_peak_total = n_cards * FLOPS_peak_per_card  # 448 TFLOPS
MFU = 0.30              # [③ 假设] V100+fork 保守估计
BE = 0.80               # [③ 假设] 带宽效率 (X8 反推 ≈0.804)
FLOPS_eff = FLOPS_peak_total * MFU
BW_eff = HBM_BW_total * BE

# ============================================================
# 性能计算
# ============================================================
# Decode: 每步读 W + n×KV_per_stream (无 cascade, X4: 按 B·L_p 计带宽)
n_batch = 16  # 并发流数 [X8 锚点 n=16]
bytes_per_step = W_bytes + n_batch * KV_per_stream  # 无 cascade
decode_rate = BW_eff / bytes_per_step  # tok/s per stream
# 验证 20 tok/s 硬约束
decode_ok = decode_rate >= decode_min

# Prefill 时间
t_prefill = F_pre / FLOPS_eff  # seconds

# Decode 时间 per stream
t_decode = n_out_int / decode_rate  # seconds

# λ_raw (gold tree N-3: t_task = t_prefill + t_decode/n)
t_task = t_prefill + t_decode / n_batch
lambda_raw = 3600 / t_task  # tasks/hour

# ============================================================
# 成本计算 (4×V100)
# ============================================================
# CapEx: 4×V100 二手 [② X9: ¥800-1200/卡] + 主机
gpu_price = 1000 * n_cards  # ¥4000 (取中值)
host_price = 2000  # [③ 假设] SXM2 主机板+CPU+RAM+PSU
CapEx = gpu_price + host_price  # ¥6000

# 持有期
T_years = 3
T_hours = T_years * 8760  # 26,280 h
Residual = 0  # V100 已无残值 [③]

# 功耗
P_peak = 1200  # W (4×250W TDP + 主机 200W) [③ 假设]
P_idle = 150   # W [③ 假设]
rho = 1.0      # 7×24 负载率
P_draw = P_idle + rho * (P_peak - P_idle)  # W
elec_price = 0.6  # ¥/kWh [③ 假设中国工业电价]

# 故障项 (X6: 竞争风险, 简化为恒定 hazard)
MTBF = 20000  # h [③ 假设]
c_repair = 200  # ¥/次 [③ 假设]
c_downtime = 100  # ¥/h × 2h [③ 假设]
failure_cost_per_h = (1 / MTBF) * (c_repair + c_downtime * 2)

# C̄(T)
amortization = (CapEx - Residual) / T_hours
power_cost = P_draw / 1000 * elec_price  # ¥/h
C_bar = amortization + power_cost + failure_cost_per_h

# ============================================================
# L 计算
# ============================================================
# G_pass: [③ 假设] 0.64 (X8 反推值; X5: 需声明来源=假设非实测)
G_pass = 0.64

L = u * lambda_raw * G_pass / C_bar  # 通过任务/¥
L_per_cent = L / 100  # 通过任务/分(¢)
c_pass = 1 / L  # ¥/通过任务
c_pass_cent = c_pass * 100  # ¢/通过任务

# ============================================================
# 输出
# ============================================================
print("=" * 60)
print("S2: L 公式全展开 — 正典 27B + 4×V100 代入")
print("=" * 60)

print("\n--- 模型派生量 ---")
print(f"W_bytes = {W_bytes/1e9:.2f} GB")
print(f"kv_per_token = {kv_per_token} B/token (修正: 含 n_kv_heads)")
print(f"  v2 文档错误版 = {kv_per_token_v2doc} B/token (缺 n_kv_heads)")
print(f"KV_per_stream @S=65536 = {KV_per_stream/1e9:.3f} GB")
print(f"F_dec = {F_dec/1e9:.2f} GF/token (GEMM={F_dec_gemm/1e9:.1f} + attn={F_dec_attn/1e9:.2f})")
print(f"F_pre = {F_pre/1e15:.4f} PF (FFN={F_pre_ffn/1e15:.4f} + attn={F_pre_attn/1e15:.4f})")
print(f"  U_new = {U_new:.0f} tokens, n_out = {n_out_int} tokens")
print(f"B_max (无共享) = {B_max_no_share}")
print(f"B_max (prefix共享容量) = {B_max_with_share}")

print("\n--- 4×V100 硬件 ---")
print(f"HBM_BW_total = {HBM_BW_total/1e9:.0f} GB/s")
print(f"FLOPS_peak_total = {FLOPS_peak_total/1e12:.0f} TFLOPS (FP16 tensor)")
print(f"MFU = {MFU}, BE = {BE}")
print(f"FLOPS_eff = {FLOPS_eff/1e12:.1f} TFLOPS")
print(f"BW_eff = {BW_eff/1e9:.0f} GB/s")

print("\n--- 性能 ---")
print(f"n_batch = {n_batch}")
print(f"bytes_per_step = {bytes_per_step/1e9:.2f} GB (无cascade: W + n×KV)")
print(f"decode_rate = {decode_rate:.2f} tok/s/stream (约束≥{decode_min}: {'PASS' if decode_ok else 'FAIL'})")
print(f"t_prefill = {t_prefill:.3f} s")
print(f"t_decode = {t_decode:.2f} s")
print(f"t_task = {t_task:.3f} s (= t_prefill + t_decode/n)")
print(f"λ_raw = {lambda_raw:.2f} tasks/h")

print("\n--- 成本 ---")
print(f"CapEx = ¥{CapEx:.0f} (GPU ¥{gpu_price} + host ¥{host_price})")
print(f"T = {T_years}年 = {T_hours} h")
print(f"P_draw = {P_draw:.0f} W, 电价 ¥{elec_price}/kWh")
print(f"摊销 = ¥{amortization:.4f}/h")
print(f"电费 = ¥{power_cost:.4f}/h")
print(f"故障 = ¥{failure_cost_per_h:.4f}/h")
print(f"C̄(T) = ¥{C_bar:.4f}/h")

print("\n--- L ---")
print(f"G_pass = {G_pass} [③ 假设]")
print(f"L = {L:.2f} 通过任务/¥")
print(f"L = {L_per_cent:.4f} 通过任务/¢(分)")
print(f"c_pass = ¥{c_pass:.4f}/通过任务 = {c_pass_cent:.4f} ¢/通过任务")

print("\n" + "=" * 60)
print("X8 冻结锚点对账")
print("=" * 60)
x8 = {
    "F_dec": (189.0, "GF/token"),
    "F_pre": (1.0462, "PF"),
    "n": (16, ""),
    "decode": (20.32, "tok/s"),
    "λ_raw": (743.37, "/h"),
    "c_$": (1.0329, "/h"),
    "L": (4.6059, "通过/¢"),
    "¢/pass": (0.2171, ""),
}
mine = {
    "F_dec": (F_dec/1e9, "GF/token"),
    "F_pre": (F_pre/1e15, "PF"),
    "n": (n_batch, ""),
    "decode": (decode_rate, "tok/s"),
    "λ_raw": (lambda_raw, "/h"),
    "c_$": (C_bar, "/h"),
    "L": (L_per_cent, "通过/¢"),
    "¢/pass": (c_pass_cent, ""),
}
print(f"{'量':<10} {'X8锚点':<15} {'本推导':<15} {'比值':<8} {'判定'}")
print("-" * 60)
for k in x8:
    x8v, unit = x8[k]
    mv, _ = mine[k]
    ratio = mv / x8v if x8v != 0 else float('inf')
    match = "≈" if 0.95 <= ratio <= 1.05 else "≠"
    print(f"{k:<10} {x8v:<15.4f} {mv:<15.4f} {ratio:<8.3f} {match}")

print("\n--- 差异分析 ---")
print(f"F_dec: 本推导 {F_dec/1e9:.1f} vs X8 189.0 → 比值 {F_dec/1e9/189:.3f}")
print(f"  可能原因: X8 用不同 attention 约定/额外项/S 值")
print(f"F_pre: 本推导 {F_pre/1e15:.4f} vs X8 1.0462 → 比值 {F_pre/1e15/1.0462:.3f}")
print(f"decode: 本推导 {decode_rate:.2f} vs X8 20.32 → 比值 {decode_rate/20.32:.3f}")
print(f"  decode 吻合说明: 带宽模型(W+n×KV, 无cascade, BE≈0.80)与 X8 一致")
print(f"λ_raw: 本推导 {lambda_raw:.1f} vs X8 743.37 → 比值 {lambda_raw/743.37:.3f}")
print(f"  差异主因: F_pre 不同 → t_prefill 不同")
print(f"L: 本推导 {L_per_cent:.4f} vs X8 4.6059 → 比值 {L_per_cent/4.6059:.3f}")

# 用 X8 锚点直接算 L（验证公式自洽性）
print("\n--- X8 锚点自洽性验证 ---")
# L = u·λ_raw·G_pass/c_hour
# 若 c_hour = ¥1.0329/h, G_pass = 0.64, u = 1:
L_x8_check = 1.0 * 743.37 * 0.64 / 1.0329
print(f"L = 1×743.37×0.64/1.0329 = {L_x8_check:.2f} 通过/¥ = {L_x8_check/100:.4f} 通过/¢")
print(f"X8 锚点 L = 4.6059 通过/¢ → 自洽: {'YES' if abs(L_x8_check/100 - 4.6059) < 0.01 else 'NO'}")
print(f"¢/pass = 1/4.6059 = {1/4.6059:.4f} (X8: 0.2171) → {'YES' if abs(1/4.6059-0.2171)<0.001 else 'NO'}")
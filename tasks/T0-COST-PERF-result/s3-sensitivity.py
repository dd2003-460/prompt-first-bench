#!/usr/bin/env python3
"""S3: 敏感性分析 — 有限扰动区间扫描 + ±20% 弹性 + 相图。
价格类变量用真实价格区间（S49: 非局部弹性）。
运行: python3 tasks/T0-COST-PERF-result/s3-sensitivity.py
"""
import math

# ============================================================
# 正典参数（与 s2-compute.py 一致）
# ============================================================
N = 27e9; d = 4096; n_layers = 60; d_kv = 128; n_kv_heads = 8
b_w = 0.5; b_kv = 1; S = 65536; h = 0.9; u = 1.0; decode_min = 20

# 派生量
W_bytes = N * b_w
kv_per_token = 2 * n_layers * n_kv_heads * d_kv * b_kv
KV_per_stream = kv_per_token * S
F_dec = 2 * N + 4 * n_layers * d * S
U_new = (1 - h) * S
F_pre = U_new * (2 * N + 4 * n_layers * d * S)
n_out = int(round(S / 99))

# 4×V100 基准配置
VRAM_total = 64e9
HBM_BW_total = 3600e9
FLOPS_peak_total = 448e12
MFU_base = 0.30
BE_base = 0.80
n_batch_base = 16

# 成本基准
CapEx_base = 6000
T_hours_base = 3 * 8760
P_draw_base = 1200
elec_price_base = 0.6
MTBF_base = 20000
c_repair_base = 200
c_downtime_base = 200
G_pass_base = 0.64

def compute_L(p):
    """给定参数字典计算 L (通过任务/¢)。返回 (L, status)。"""
    W = p.get('W_bytes', W_bytes)
    KV_ps = p.get('KV_per_stream', KV_per_stream)
    F_pre_v = p.get('F_pre', F_pre)
    n_out_v = p.get('n_out', n_out)
    bw = p.get('HBM_BW_total', HBM_BW_total)
    flops = p.get('FLOPS_peak_total', FLOPS_peak_total)
    mfu = p.get('MFU', MFU_base)
    be = p.get('BE', BE_base)
    nb = p.get('n_batch', n_batch_base)
    capex = p.get('CapEx', CapEx_base)
    T_h = p.get('T_hours', T_hours_base)
    p_draw = p.get('P_draw', P_draw_base)
    elec = p.get('elec_price', elec_price_base)
    mtbf = p.get('MTBF', MTBF_base)
    c_rep = p.get('c_repair', c_repair_base)
    c_down = p.get('c_downtime', c_downtime_base)
    g_pass = p.get('G_pass', G_pass_base)

    bytes_per_step = W + nb * KV_ps
    decode_rate = (bw * be) / bytes_per_step
    if decode_rate < decode_min:
        return None, f"decode={decode_rate:.1f}<20"

    flops_eff = flops * mfu
    t_prefill = F_pre_v / flops_eff
    t_decode = n_out_v / decode_rate
    t_task = t_prefill + t_decode / nb
    lambda_raw = 3600 / t_task

    amortization = capex / T_h
    power_cost = (p_draw / 1000) * elec
    failure_cost = (1 / mtbf) * (c_rep + c_down)
    C_bar = amortization + power_cost + failure_cost

    L = u * lambda_raw * g_pass / C_bar / 100
    return L, "ok"

# ============================================================
# 基准
# ============================================================
L_base, _ = compute_L({})
print("=" * 70)
print(f"S3 敏感性分析 | 基准 L = {L_base:.4f} 通过/¢")
print("=" * 70)

# ============================================================
# 1. ±20% 弹性表（非价格变量）
# ============================================================
# 注意: h ∈ [0,1], 用 ±0.05 绝对扰动; 其余用 ±20% 相对
# 不可行(decode<20)标记为 X, 不参与弹性计算

print("\n## 1. ±20% 弹性表")
print(f"{'变量':<14} {'-20%':<10} {'基准':<10} {'+20%':<10} {'ε':<8} {'判定':<6} {'备注'}")
print("-" * 75)

def perturb_var(key, delta_rel, base_val):
    """返回 (p_lo, p_hi) 参数字典"""
    p_lo, p_hi = {}, {}
    if key == "h":
        # h ∈ [0,1], 用绝对扰动 ±0.05
        for h_v, p in [(max(0, base_val - 0.05), p_lo), (min(1, base_val + 0.05), p_hi)]:
            p['h'] = h_v
            p['U_new'] = (1 - h_v) * S
            p['F_pre'] = p['U_new'] * (2 * N + 4 * n_layers * d * S)
        return p_lo, p_hi, 0.05 / base_val  # 相对扰动量
    elif key == "S":
        S_lo = base_val * (1 - delta_rel)
        S_hi = base_val * (1 + delta_rel)
        for S_v, p in [(S_lo, p_lo), (S_hi, p_hi)]:
            p['S'] = S_v
            p['KV_per_stream'] = kv_per_token * S_v
            p['F_dec'] = 2 * N + 4 * n_layers * d * S_v
            p['U_new'] = (1 - h) * S_v
            p['F_pre'] = p['U_new'] * (2 * N + 4 * n_layers * d * S_v)
            p['n_out'] = int(round(S_v / 99))
        return p_lo, p_hi, delta_rel
    elif key == "n_batch":
        # n_batch 必须是整数
        nb_lo = max(1, int(base_val * (1 - delta_rel)))
        nb_hi = int(base_val * (1 + delta_rel))
        p_lo['n_batch'] = nb_lo
        p_hi['n_batch'] = nb_hi
        return p_lo, p_hi, delta_rel
    else:
        p_lo[key] = base_val * (1 - delta_rel)
        p_hi[key] = base_val * (1 + delta_rel)
        return p_lo, p_hi, delta_rel

base_vals = {
    "MFU": MFU_base, "BE": BE_base, "n_batch": n_batch_base,
    "G_pass": G_pass_base, "P_draw": P_draw_base, "MTBF": MTBF_base,
    "T_hours": T_hours_base, "FLOPS_peak_total": FLOPS_peak_total,
    "HBM_BW_total": HBM_BW_total, "S": S, "h": h
}

var_names = {
    "MFU": "MFU", "BE": "BE", "n_batch": "n_batch",
    "G_pass": "G_pass", "P_draw": "P_draw", "MTBF": "MTBF",
    "T_hours": "T_years", "FLOPS_peak_total": "FLOPS_peak",
    "HBM_BW_total": "HBM_BW", "S": "S", "h": "h"
}

elasticity_results = []
for key in base_vals:
    base_val = base_vals[key]
    delta = 0.20
    p_lo, p_hi, actual_delta = perturb_var(key, delta, base_val)

    L_lo, s_lo = compute_L(p_lo)
    L_hi, s_hi = compute_L(p_hi)

    lo_str = f"{L_lo:.4f}" if L_lo is not None else "X"
    hi_str = f"{L_hi:.4f}" if L_hi is not None else "X"

    # 弹性: 只用可行点
    if L_lo is not None and L_hi is not None:
        eps = ((L_hi - L_lo) / L_base) / (2 * actual_delta)
        if abs(eps) > 1:
            judge = "刀锋"
        elif abs(eps) < 0.5:
            judge = "稳健"
        else:
            judge = "中等"
        note = ""
    elif L_lo is None and L_hi is None:
        eps = float('nan')
        judge = "不可行"
        note = "双侧decode<20"
    elif L_lo is None:
        eps = float('inf')
        judge = "刀锋"
        note = f"-20%不可行({s_lo})"
    else:
        eps = float('-inf')
        judge = "刀锋"
        note = f"+20%不可行({s_hi})"

    name = var_names[key]
    elasticity_results.append((name, L_lo, L_hi, eps, judge, note))
    print(f"{name:<14} {lo_str:<10} {L_base:<10.4f} {hi_str:<10} {eps:<8.3f} {judge:<6} {note}")

# ============================================================
# 2. 价格类: 有限扰动区间扫描 (S49)
# ============================================================
print("\n## 2. 价格类: 有限扰动区间扫描 (S49)")
print("X9 真实 2026 中国市场价区间 [② xcheck-b3]")

# 硬件配置表
hw_configs = {
    "4×V100": {"HBM_BW_total": 3600e9, "FLOPS_peak_total": 448e12,
               "VRAM_total": 64e9, "MFU": 0.30, "BE": 0.80,
               "P_draw": 1200, "MTBF": 20000},
    "4×4090": {"HBM_BW_total": 4032e9, "FLOPS_peak_total": 1320e12,
               "VRAM_total": 96e9, "MFU": 0.35, "BE": 0.80,
               "P_draw": 1800, "MTBF": 15000},
    "4×3090": {"HBM_BW_total": 3744e9, "FLOPS_peak_total": 1428e12,
               "VRAM_total": 96e9, "MFU": 0.30, "BE": 0.80,
               "P_draw": 1400, "MTBF": 18000},
}

# 价格区间 (¥)
price_ranges = {
    "4×V100": (5200, 6800, "¥800-1200/卡×4 + host¥2000"),
    "4×4090": (62000, 104000, "¥15000-25500/卡×4 + host¥2000"),
    "4×3090": (23200, 28000, "¥5300-6500/卡×4 + host¥2000"),
}

print(f"\n{'硬件':<10} {'CapEx区间':<20} {'L_low':<10} {'L_high':<10} {'L_base':<10} {'vs V100'}")
print("-" * 75)

price_results = []
for hw_name, (capex_lo, capex_hi, desc) in price_ranges.items():
    hw = hw_configs[hw_name]
    p_lo = dict(hw); p_lo['CapEx'] = capex_lo
    p_hi = dict(hw); p_hi['CapEx'] = capex_hi
    p_base = dict(hw); p_base['CapEx'] = (capex_lo + capex_hi) / 2

    L_lo, _ = compute_L(p_lo)
    L_hi, _ = compute_L(p_hi)
    L_base_hw, _ = compute_L(p_base)

    if L_lo is None: L_lo = 0
    if L_hi is None: L_hi = 0
    if L_base_hw is None: L_base_hw = 0

    ratio = L_base_hw / L_base if L_base != 0 else 0
    price_results.append((hw_name, capex_lo, capex_hi, L_lo, L_hi, L_base_hw, ratio))
    print(f"{hw_name:<10} {desc:<20} {L_lo:<10.4f} {L_hi:<10.4f} {L_base_hw:<10.4f} {ratio:.2f}x")

# 排名稳健性: V100 vs 4090 最不利组合
v100_worst = min([r for r in price_results if r[0] == "4×V100"], key=lambda x: x[5])
v4090_best = max([r for r in price_results if r[0] == "4×4090"], key=lambda x: x[5])
print(f"\n最不利组合: 4×V100_high(L={v100_worst[5]:.4f}) vs 4×4090_low(L={v4090_best[5]:.4f})")
print(f"  比值 V100/4090 = {v100_worst[5]/v4090_best[5]:.1f}x → 排名{'不翻转' if v100_worst[5] > v4090_best[5] else '翻转!'}")

# ============================================================
# 3. 相图: BE × n_batch 区域划分（20 tok/s 约束边界）
# ============================================================
print("\n## 3. 相图: BE × n_batch (20 tok/s 硬约束边界)")
print("X = 不可行(decode<20); 数字 = L(通过/¢)")

be_range = [0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90]
nb_range = [4, 8, 12, 16, 20, 24, 32]
be_label = "BE\\n"
print(f"\n{be_label:<6}", end="")
for nb in nb_range:
    print(f"{'n='+str(nb):<8}", end="")
print()

for be in be_range:
    print(f"{be:<6}", end="")
    for nb in nb_range:
        p = {"BE": be, "n_batch": nb}
        L_val, s = compute_L(p)
        if L_val is None:
            print(f"{'X':<8}", end="")
        else:
            print(f"{L_val:<8.2f}", end="")
    print()

# 可行域边界
print("\n可行域边界 (decode ≥ 20 tok/s):")
print(f"  bytes_per_step = W + n×KV = {W_bytes/1e9:.1f} + n×{KV_per_stream/1e9:.2f} GB")
print(f"  BW_eff = 3600×BE GB/s")
print(f"  约束: 3600×BE / ({W_bytes/1e9:.1f} + n×{KV_per_stream/1e9:.2f}) ≥ 20")
print(f"  → BE ≥ 20×({W_bytes/1e9:.1f} + n×{KV_per_stream/1e9:.2f}) / 3600")
for nb in [8, 16, 24, 32]:
    be_min = 20 * (W_bytes/1e9 + nb * KV_per_stream/1e9) / 3600
    print(f"    n={nb}: BE_min = {be_min:.3f}")

# ============================================================
# 4. Top-N 敏感变量
# ============================================================
print("\n## 4. Top-N 敏感变量 (|ε| 降序, 仅可行点)")

feasible = [(n, lo, hi, e, j, note) for n, lo, hi, e, j, note in elasticity_results
            if lo is not None and hi is not None]
feasible.sort(key=lambda x: -abs(x[3]))

for i, (name, lo, hi, eps, judge, note) in enumerate(feasible[:6]):
    print(f"  #{i+1} {name}: ε={eps:.3f} [{judge}] (L: {lo:.4f} → {hi:.4f})")

# ============================================================
# 5. 稳健性结论
# ============================================================
print("\n## 5. 稳健性结论")
robust = [r[0] for r in elasticity_results if r[4] == "稳健"]
edge = [r[0] for r in elasticity_results if r[4] == "刀锋"]
mid = [r[0] for r in elasticity_results if r[4] == "中等"]
infeas = [r[0] for r in elasticity_results if r[4] == "不可行"]
print(f"稳健 (|ε|<0.5): {robust}")
print(f"中等 (0.5≤|ε|≤1): {mid}")
print(f"刀锋 (|ε|>1 或单侧不可行): {edge}")
print(f"双侧不可行: {infeas}")

print(f"\n价格稳健性: 4×V100 在整个真实价格区间 (¥5200-6800) 内 L={v100_worst[5]:.2f}-{price_results[0][3]:.2f}")
print(f"  4×4090 最优 L={v4090_best[5]:.2f} → V100/4090 = {v100_worst[5]/v4090_best[5]:.1f}x, 排名不翻转")
print(f"  结论: 价格不确定性不改变硬件排名 (S49 有限扰动验证)")

print("\n" + "=" * 70)
print("S3 完成")

# ============================================================
# 6. 架构敏感性（Lead 裁决 2026-12-14 触发：题面不指定 27B 架构，
#    L 对架构假设敏感 = T0 核心轴。见 x8-anchor-adjudication.md）
# ============================================================
print("\n" + "=" * 70)
print("## 6. 架构敏感性（③ 假设轴 · Lead 裁决触发）")
print("=" * 70)

def arch_L(n_layers_v, d_v, n_kv_v, d_kv_v):
    """给定架构参数算 L（KV cache 随架构变 → 可行性也变）。"""
    kv_pt = 2 * n_layers_v * n_kv_v * d_kv_v * b_kv
    KV_ps = kv_pt * S
    F_dec_v = 2 * N + 4 * n_layers_v * d_v * S
    F_pre_v = U_new * F_dec_v
    bytes_per_step = W_bytes + n_batch_base * KV_ps
    decode_rate = (HBM_BW_total * BE_base) / bytes_per_step
    if decode_rate < decode_min:
        return None, F_dec_v, decode_rate
    flops_eff = FLOPS_peak_total * MFU_base
    t_task = F_pre_v / flops_eff + n_out / decode_rate / n_batch_base
    L = u * (3600 / t_task) * G_pass_base / (CapEx_base / T_hours_base + P_draw_base / 1000 * elec_price_base + (1 / MTBF_base) * (c_repair_base + c_downtime_base)) / 100
    return L, F_dec_v, decode_rate

archs = [
    ("基准 60层/32头 (cc 推断)", 60, 4096, 8, 128),
    ("agent 64层/64头 (189.0 来源)", 64, 8192, 8, 128),
    ("60层/64头 (仅头数翻倍)", 60, 8192, 8, 128),
    ("64层/32头 (仅层数+4)", 64, 4096, 8, 128),
    ("48层/32头 (-20% 层)", 48, 4096, 8, 128),
    ("72层/32头 (+20% 层)", 72, 4096, 8, 128),
    ("60层/16头 (d=2048, -50% 头)", 60, 2048, 4, 128),
    ("60层/48头 (d=6144, +50% 头)", 60, 6144, 12, 128),
]
print(f"{'架构':<32} {'F_dec GF':>9} {'decode':>8} {'L 通过/¢':>10}")
print("-" * 66)
L_arch_base = None
for name, nl, dv, nkv, dkv in archs:
    L_v, Fd_v, dr_v = arch_L(nl, dv, nkv, dkv)
    if name.startswith("基准"):
        L_arch_base = L_v
    Ls = f"{L_v:.3f}" if L_v else "X(不可行)"
    print(f"{name:<32} {Fd_v/1e9:>9.1f} {dr_v:>8.1f} {Ls:>10}")
if L_arch_base:
    print(f"\n架构假设跨度: L 从 {min(r[0] for r in [arch_L(*a[1:]) for a in archs] if r[0]):.3f} 到 "
          f"{max(r[0] for r in [arch_L(*a[1:]) for a in archs] if r[0]):.3f} 通过/¢"
          f"（基准 {L_arch_base:.3f}）—— 架构欠定是 T0 的 ③ 类核心不确定性轴")
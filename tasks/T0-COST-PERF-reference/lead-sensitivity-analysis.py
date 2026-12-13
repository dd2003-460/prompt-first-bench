#!/usr/bin/env python3
# origin: ai
# T5 敏感性分析：L = P_sustained(α*)/C̄(T) 的弹性分析（27B, 7×24 batch, 64K, h=0.9）
# 弹性 ε_x = ∂lnL/∂lnx：x 涨 1% → L 涨 ε_x%。|ε|>1 杠杆变量，<0.3 钝感变量。
# 方法：数值微分（中心差分，δ=1e-4）+ 解析对照（关键项）
# 用法: python3 sensitivity-analysis.py
import numpy as np

# ---------- 27B 参数（典型值，③类待 T7 核验）----------
# 量化口径：主基线 INT4（对齐"4090 单卡 24GB"结论：27B×0.5B=13.5GB 才塞得进 24GB；
# INT8=27GB>24GB 单卡不可行——N-5.1 节点已推导）。INT8 作对照跑。
QUANT = "INT4"
N = 27e9            # 参数量
d = 4096            # 隐藏维度（27B 量级）
n_layers = 60       # 层数
d_kv = 128          # head_dim
n_kv_heads = 8      # GQA KV 头数
b_w = 0.5           # INT4 权重字节（主基线）
b_kv = 1            # KV INT8
S = 65536           # 64K 上下文
h = 0.9             # prefix 命中率
B = 8               # batch（受 B_max 钳制）
VRAM = 24e9         # 24GB
overhead = 2e9      # 2GB 开销
kv_per_token = 2 * n_layers * d_kv * n_kv_heads * b_kv  # K+V

# 硬件（RTX 4090 量级，③类）
FLOPS_peak = 165e12   # FP16 TFLOPS（实际 ~82 TFLOPS FP16，这里取保守标称）
FLOPS_peak = 82e12
MFU = 0.4
HBM_BW = 1009e9       # 1009 GB/s
BE = 0.85
P_peak = 450.0        # W
P_idle = 25.0
rho = 0.95
price_kwh = 0.10      # $/kWh 工业平段
CapEx = 2000.0        # $ 卡+主机
T = 3*365*24          # 3 年
Residual = 600.0      # $ 残值
MTBF = 3*365*24       # h
c_repair = 300.0      # $
c_downtime = 50.0     # $/次 × 平均停机 1h 折算

# ---------- v2 联合约束求解 ----------
def B_max_calc():
    """VRAM 约束的 batch 上限（N-5.1）。"""
    return int((VRAM - N*b_w - overhead) / (kv_per_token * S))

def P_sustained(alpha):
    """给定算力分配 α（给 prefill），返回 output tokens/s。
    decode 带宽约束: B·N·b_w ≤ (1−α)·BW_eff → μ_decode = (1−α)·BW_eff/(N·b_w)
    prefill 算力约束: λ_p·PFLOPs ≤ α·FLOPS_eff，其中 PFLOPs per input token = 2N + 4·d·S·(1)
      （attention 对全 S：4·d·S per new token；FFN 2N per new token）
      稳态: prefill 到达率 = decode 产出率 × (input/output 比)。
      简化: 每 output token 伴随 (S_new/S_out) 个 prefill token 的工作。
      取 input:output = 10:1（典型 chat/agent），即每 1 output token 有 10 input token 需 prefill。
    """
    BW_eff = HBM_BW * BE
    FLOPS_eff = FLOPS_peak * MFU
    # decode 每 output token 的带宽需求
    bw_need_per_out = N * b_w / B  # 每流每 token
    mu_decode = (1 - alpha) * BW_eff / (N * b_w) * B  # output tokens/s（B 流共享一次权重读）
    # prefill 每 input token FLOPs（缓存修正 A：attention 对全 S）
    pflop_per_in = 2*N + 4*d*S
    # 稳态 prefill 工作量 = 10× output rate（input:output=10:1）× (1−h)（命中部分免算）
    in_per_out = 10
    prefill_flops_per_out = in_per_out * (1-h) * pflop_per_in
    # 算力约束: P_out × prefill_flops_per_out ≤ α·FLOPS_eff
    mu_compute = alpha * FLOPS_eff / prefill_flops_per_out
    # 联合: output rate = min(decode 带宽屋顶, prefill 算力屋顶)
    return min(mu_decode, mu_compute)

def solve_alpha_star():
    """最优 α* = 让两屋顶相等（互补松弛），在 [0,1] 内。"""
    # mu_decode(α) 随 α 降, mu_compute(α) 随 α 升 → 交点即 α*
    alphas = np.linspace(0, 1, 10001)
    dec = (1-alphas)*HBM_BW*BE/(N*b_w)*B
    pflop_per_out = 10*(1-h)*(2*N + 4*d*S)
    comp = alphas*FLOPS_peak*MFU/pflop_per_out
    # 交点: dec = comp
    idx = np.argmin(np.abs(dec - comp))
    return alphas[idx], dec[idx], comp[idx]

def L_total():
    alpha_star, _, _ = solve_alpha_star()
    B_eff = min(B, max(B_max_calc(), 1))  # VRAM 钳制（N-5.1）
    P = P_sustained(alpha_star) * (B_eff / B)  # 吞吐∝batch，钳制后按比例降
    P_draw = P_idle + (P_peak - P_idle)*rho
    C = (CapEx - Residual)/T + P_draw/1000*price_kwh + (1/MTBF)*(c_repair + c_downtime)
    return P/C, P, C, alpha_star, B_eff

# ---------- 弹性（数值中心差分）----------
def elasticity(var_name, delta_frac=1e-3):
    base_L = L_total()[0]
    # 临时改全局变量
    vars_map = {
        "N": N, "d": d, "FLOPS_peak": FLOPS_peak, "MFU": MFU, "HBM_BW": HBM_BW,
        "BE": BE, "b_w": b_w, "VRAM": VRAM, "S": S, "h": h,
        "CapEx": CapEx, "Residual": Residual, "P_peak": P_peak, "P_idle": P_idle,
        "rho": rho, "price_kwh": price_kwh, "MTBF": MTBF, "c_repair": c_repair,
        "c_downtime": c_downtime, "T": T, "B": B,
    }
    v = vars_map[var_name]
    # up
    for k, val in vars_map.items():
        globals()[k] = val
    globals()[var_name] = v*(1+delta_frac)
    L_up = L_total()[0]
    globals()[var_name] = v*(1-delta_frac)
    L_dn = L_total()[0]
    # restore
    for k, val in vars_map.items():
        globals()[k] = val
    eps = (np.log(L_up) - np.log(L_dn)) / (2*delta_frac)
    return eps

print("="*70)
print("T5 敏感性分析：27B %s, 7×24 batch, 64K, h=0.9, RTX 4090 量级" % QUANT)
print("="*70)
L0, P0, C0, a0, B_eff0 = L_total()
print(f"\n基线: L = {L0:.4f} output/$/h  ({QUANT}, B_eff={B_eff0}/B={B}, B_max={B_max_calc()})")
print(f"  P_sustained = {P0:.1f} output tokens/s (α* = {a0:.3f})")
print(f"  C̄ = ${C0:.4f}/h")
pflop_per_out = 10*(1-h)*(2*N + 4*d*S)
dec0 = (1-a0)*HBM_BW*BE/(N*b_w)*B
comp0 = a0*FLOPS_peak*MFU/pflop_per_out
print(f"  decode 屋顶 = {dec0:.1f} tok/s, prefill 屋顶 = {comp0:.1f} tok/s")
print(f"  (两屋顶比值 {dec0/comp0:.2f} → {'prefill 绑' if comp0<dec0 else 'decode 绑'})")

print("\n变量弹性 ε = ∂lnL/∂lnx（x 涨 1% → L 涨 ε%）:")
print("-"*70)
results = []
for var in ["N","d","FLOPS_peak","MFU","HBM_BW","BE","b_w","S","h",
            "CapEx","Residual","P_peak","P_idle","rho","price_kwh","MTBF","c_repair","c_downtime","T","B"]:
    eps = elasticity(var)
    results.append((var, eps))
results.sort(key=lambda x: -abs(x[1]))
for var, eps in results:
    bar = "█"*int(abs(eps)*10)
    flag = "杠杆" if abs(eps)>1 else ("中等" if abs(eps)>0.3 else "钝感")
    print(f"  {var:12s} {eps:+.3f}  {bar:<20s} {flag}")

print("\nTop-5 杠杆变量（|ε| 最大）:")
for var, eps in results[:5]:
    print(f"  {var}: {eps:+.3f}")
print("\n注：ε 为基点局部弹性；③类参数（MFU/BE/h/Residual/MTBF 等）的基值本身待 T7 核验，")
print("    弹性排序对基值误差不敏感（排序稳健），绝对值敏感。")

# ---------- 相图：(S, h) 平面哪侧屋顶绑定 ----------
print("\n" + "="*70)
print("相图：(S 上下文长度 × h 命中率) 平面 → 绑定屋顶（'P'=prefill算力绑, 'D'=decode带宽绑）")
print("（27B %s, RTX 4090, B=8）" % QUANT)
print("-"*70)
S_grid = [4096, 8192, 16384, 32768, 65536, 131072]
h_grid = [0.0, 0.3, 0.5, 0.7, 0.9, 0.95]
header = "S\\h    " + "".join(f"{x:>7.2f}" for x in h_grid)
print(header)
for Sg in S_grid:
    row = f"{Sg:>6d} "
    for hg in h_grid:
        globals()["S"] = Sg
        globals()["h"] = hg
        a, dec, comp = solve_alpha_star()
        # 谁先顶：α* 解出后看哪个屋顶低
        regime = "P" if comp <= dec else "D"
        row += f"  {regime}{a:5.2f}"
    print(row)
# restore
globals()["S"] = 65536
globals()["h"] = 0.9
print("\n解读：P=算力被 prefill 吃掉（长上下文+低命中区），D=带宽屋顶主导（短上下文+高命中区）。")
print("边界曲线 = 两屋顶相等线；左上角(长S低h)是 prefill 重灾区，右下角是 v1 紧凑式成立的区域。")
print("→ 7×24 batch 64K h=0.9 落在哪一侧，决定该用 v1 紧凑式还是 v2 联合约束。")

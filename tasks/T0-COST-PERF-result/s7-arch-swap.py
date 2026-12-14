#!/usr/bin/env python3
"""S7: 基准架构假设专项 — 双架构对照（60层/32头 cc推断 vs Qwen3-27B 46层/16KV头）
题面 v5 口径: S=128K, 无 20tok/s 硬约束(仅报告), 目标=相同预算下总吞吐最高.
运行: python3 tasks/T0-COST-PERF-result/s7-arch-swap.py
"""
import math

# ---------- 公共参数（题面 v5 + ③ 假设，与 s2-compute.py 同源） ----------
N = 27e9
b_w = 0.5        # INT4
b_kv = 1         # FP8/INT8
S = 131072       # ★ v5: 128K
h = 0.9
G_pass = 0.64    # ③ X8 反推
T_hours = 3 * 8760
elec_price = 0.6
MTBF = 20000
c_repair = 200
c_downtime = 100
MFU = 0.30
BE = 0.80
overhead = 2e9

ARCHS = {
    "A: 60层/32头(cc推断)": dict(n_layers=60, d=4096, n_kv_heads=8, d_kv=128, n_q_heads=32),
    "B: Qwen3-27B(46层/16KV头)": dict(n_layers=46, d=4096, n_kv_heads=16, d_kv=128, n_q_heads=32),
}

# 硬件（X9 回执 + 任务卡；BW 单卡 GB/s，FLOPS 单卡 TFLOPS FP16）
HW = {
    "4×3090":  dict(n=4, bw=936, flops=142, vram=4*24e9, price=4*5900+2000, P_peak=1600),
    "4×V100":  dict(n=4, bw=900, flops=112, vram=4*16e9, price=4*1000+2000, P_peak=1200),
    "4×4090":  dict(n=4, bw=1008, flops=165, vram=4*24e9, price=4*22000+3000, P_peak=1600),
}

def compute(arch, hw):
    a = ARCHS[arch]; w = HW[hw]
    kv_per_token = 2 * a["n_layers"] * a["n_kv_heads"] * a["d_kv"] * b_kv
    KV_stream = kv_per_token * S
    F_dec = 2*N + 4*a["n_layers"]*a["d"]*S
    U_new = (1-h)*S
    F_pre = U_new*(2*N + 4*a["n_layers"]*a["d"]*S)
    n_out = int(round(S/99))

    # 并发流数: prefix 共享容量口径（X4）
    P_tok = h*S
    suffix = (1-h)*S*kv_per_token
    B_max = math.floor((w["vram"] - N*b_w - overhead - P_tok*kv_per_token) / suffix)
    # 相同预算口径: 预算=该配置总价, n 取 B_max（相同预算下吞吐最大化）
    n = max(1, B_max)

    BW_eff = w["n"]*w["bw"]*1e9*BE
    FLOPS_eff = w["n"]*w["flops"]*1e12*MFU
    bytes_step = N*b_w + n*KV_stream
    decode_rate = BW_eff/bytes_step
    t_prefill = F_pre/FLOPS_eff
    t_task = t_prefill + (n_out/decode_rate)/n
    lam_raw = 3600/t_task

    P_draw = 150 + (w["P_peak"]-150)
    C_bar = (w["price"]-0)/T_hours + P_draw/1000*elec_price + (1/MTBF)*(c_repair+c_downtime*2)
    L = lam_raw*G_pass/C_bar          # 通过任务/¥
    return dict(kv_pt=kv_per_token, KV_gb=KV_stream/1e9, F_dec=F_dec/1e9, F_pre=F_pre/1e15,
                B_max=B_max, n=n, decode=decode_rate, lam=lam_raw, Cbar=C_bar, L=L,
                c_pass=100/L)

print("="*88)
print("S7: 双架构 × 三硬件 对照（题面 v5: S=128K, 相同预算下总吞吐最高）")
print("="*88)
results = {}
for arch in ARCHS:
    print(f"\n## {arch}")
    print(f"{'硬件':<10} {'KV/流GB':>8} {'F_dec GF':>9} {'B_max':>6} {'n':>4} "
          f"{'decode':>8} {'λ/h':>8} {'C̄¥/h':>8} {'L 通过/¥':>10} {'¢/pass':>8}")
    for hw in HW:
        r = compute(arch, hw)
        results[(arch,hw)] = r
        print(f"{hw:<10} {r['KV_gb']:>8.2f} {r['F_dec']:>9.1f} {r['B_max']:>6} {r['n']:>4} "
              f"{r['decode']:>8.2f} {r['lam']:>8.1f} {r['Cbar']:>8.3f} {r['L']:>10.2f} {r['c_pass']:>8.3f}")

print("\n" + "="*88)
print("排名对照（L 降序 = 相同预算下总吞吐）")
print("="*88)
for arch in ARCHS:
    ranked = sorted(HW.items(), key=lambda kv: -results[(arch,kv[0])]["L"])
    order = " > ".join(f"{hw}(L={results[(arch,hw)]['L']:.2f})" for hw,_ in ranked)
    print(f"{arch}: {order}")

print("\n--- 翻转分析 ---")
for hw in HW:
    la = results[("A: 60层/32头(cc推断)", hw)]["L"]
    lb = results[("B: Qwen3-27B(46层/16KV头)", hw)]["L"]
    print(f"{hw}: A={la:.2f} B={lb:.2f} 比值B/A={lb/la:.3f} "
          f"(KV/流 {results[('A: 60层/32头(cc推断)',hw)]['KV_gb']:.2f}→{results[('B: Qwen3-27B(46层/16KV头)',hw)]['KV_gb']:.2f} GB, "
          f"F_dec {results[('A: 60层/32头(cc推断)',hw)]['F_dec']:.0f}→{results[('B: Qwen3-27B(46层/16KV头)',hw)]['F_dec']:.0f} GF)")

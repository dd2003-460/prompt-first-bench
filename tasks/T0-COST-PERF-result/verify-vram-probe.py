#!/usr/bin/env python3
"""04-verify 红队探针: VRAM 约束 B_max 是否翻转 3090>V100 排名。

s3-sensitivity.py 的 compute_L 写死 n_batch=16 且不用 VRAM_total。
本探针把 n_batch 改为按显存推的 B_max = floor((VRAM-W)/KV_ps),
再看 20tok/s decode 约束允许的 n_max, 取两者较小者重算 L。
目的: 3090 唯一真实优势(大显存→更多并发)建模后, 排名还稳吗?
"""
# --- 复用 s3 的常量与公式 (60层/32头 基准架构) ---
N = 27e9; d = 4096; n_layers = 60; d_kv = 128; n_kv_heads = 8
b_w = 0.5; b_kv = 1; S = 65536; h = 0.9; u = 1.0; decode_min = 20
W_bytes = N * b_w                       # 13.5 GB 权重
kv_per_token = 2 * n_layers * n_kv_heads * d_kv * b_kv   # 122880 B/token
KV_ps = kv_per_token * S                # 每流 KV cache
U_new = (1 - h) * S
F_dec = 2 * N + 4 * n_layers * d * S
F_pre = U_new * F_dec
n_out = int(round(S / 99))

# 硬件配置 (来自 s3 hw_configs)
HW = {
    "4×V100": dict(HBM_BW=3600e9, FLOPS=448e12,  VRAM=64e9,  MFU=0.30, BE=0.80,
                   P_draw=1200, MTBF=20000, CapEx=6000,  T_h=3*8760, elec=0.6,
                   c_rep=200, c_down=200, G_pass=0.64),
    "4×4090": dict(HBM_BW=1008e9, FLOPS=1651e12, VRAM=96e9,  MFU=0.30, BE=0.80,
                   P_draw=1500, MTBF=15000, CapEx=20800, T_h=3*8760, elec=0.6,
                   c_rep=200, c_down=200, G_pass=0.64),
    "4×3090": dict(HBM_BW=3744e9, FLOPS=1428e12, VRAM=96e9,  MFU=0.30, BE=0.80,
                   P_draw=1400, MTBF=18000, CapEx=25600, T_h=3*8760, elec=0.6,
                   c_rep=200, c_down=200, G_pass=0.64),
}

def L_of(hw, nb):
    """给定硬件+并发数算 L; decode<20 返回 None."""
    bytes_per_step = W_bytes + nb * KV_ps
    decode_rate = (hw["HBM_BW"] * hw["BE"]) / bytes_per_step
    if decode_rate < decode_min:
        return None, decode_rate
    flops_eff = hw["FLOPS"] * hw["MFU"]
    t_task = F_pre / flops_eff + n_out / decode_rate / nb
    lam = 3600 / t_task
    C_bar = hw["CapEx"]/hw["T_h"] + (hw["P_draw"]/1000)*hw["elec"] + (1/hw["MTBF"])*(hw["c_rep"]+hw["c_down"])
    return u * lam * hw["G_pass"] / C_bar / 100, decode_rate

print(f"KV 每流 = {KV_ps/1e9:.2f} GB | 权重 = {W_bytes/1e9:.1f} GB | S={S}")
print(f"{'硬件':<10} {'VRAM':>6} {'B_max显存':>9} {'n_max解码':>9} {'n取':>5} {'L(VRAM约束)':>12} {'L(原n=16)':>11}")
print("-"*72)
rows = {}
for name, hw in HW.items():
    bmax = int((hw["VRAM"] - W_bytes) // KV_ps)      # 显存上限
    # decode 约束允许的最大 n: decode_rate>=20 → (bw*be)/(W+n*KV)>=20 → n <= (bw*be/20 - W)/KV
    n_decode = int((hw["HBM_BW"]*hw["BE"]/decode_min - W_bytes) // KV_ps)
    nb = max(1, min(bmax, n_decode))
    L_v, dr = L_of(hw, nb)
    L_old, _ = L_of(hw, 16)
    rows[name] = L_v
    Lvs = f"{L_v:.4f}" if L_v else "X"
    Los = f"{L_old:.4f}" if L_old else "X"
    print(f"{name:<10} {hw['VRAM']/1e9:>5.0f}G {bmax:>9} {n_decode:>9} {nb:>5} {Lvs:>12} {Los:>11}")

print("\n=== 排名对比 ===")
rank_new = sorted(rows, key=lambda k: -(rows[k] or 0))
print("VRAM 约束后排名:", " > ".join(rank_new))
v100, v3090 = rows.get("4×V100"), rows.get("4×3090")
if v100 and v3090:
    print(f"3090/V100 = {v3090/v100:.3f}x  (原模型 1.09x)")
    print(f"3090 比 V100 贵 {(HW['4×3090']['CapEx']-HW['4×V100']['CapEx'])/1e4:.2f} 万元, 换来 L +{(v3090/v100-1)*100:.0f}%")

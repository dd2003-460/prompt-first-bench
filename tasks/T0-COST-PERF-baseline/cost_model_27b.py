#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
27B 本地推理：每「完成一个任务」的成本（价格基准 2026-12，美元）

任务画像（单任务）
  上下文 64K = 57.6K 可缓存共享前缀(90%) + 5.76K 新输入(9%) + 0.64K 输出(1%)
  硬约束：每个并发流 decode ≥ 20 tok/s
  通过率 p，失败重做 => 期望尝试次数 = 1/p

建模取舍（也是三个最容易算错的地方）
 1) 前缀缓存省的是 prefill 算力 + 显存容量，不是 decode 带宽。
    显存里共享前缀的 KV block 可被 N 个流 ref-count 共用（占用 = W + KV_pfx + N*KV_tail），
    但常规 paged-attention decode 每一步仍然每个流各读一遍前缀 KV。
    要用 cascade attention（FlashInfer / SGLang，前缀 query 跨流批处理）才把带宽也省掉。
 2) decode 不只读权重。27B FP8 权重 27.5GB，而 64K 上下文的 KV（全注意力 GQA8）是 16GB，
    同一量级。这类任务里真正决定成本的是 KV 字节数，不是「27B」。
 3) 算力约束不能省。20 tok/s × (2P + attn) 每流约 1.4 TFLOPS，
    普通卡在中等并发下不会碰到；cascade 模式下会，必须一起算，否则会得出「无限并发」。
"""
import math

OUT_TOK, NEW_TOK, PFX_TOK = 640, 5760, 57600
CTX_TOK = 65536
TARGET = 20.0
GIB = 1024.0 ** 3
P = 27.4e9
N_LAYERS = 64
KV_DIM = 8 * 128          # GQA: kv_heads * head_dim

KV = {
    "全注意力 (64L / 8 KVh / 128d)": dict(per_tok=2 * 64 * 8 * 128 * 2, fixed=0.0),
    "Gemma3 式混合 (10/62 全局层)":   dict(per_tok=2 * 10 * 16 * 128 * 2,
                                       fixed=52 * 1024 * (2 * 16 * 128 * 2) / GIB),
}

HW = [
    dict(id="RTX 5090 ×1 (32G)",       bw=1792, mem=32,  fl=420,  rent=0.90,  capex=7500,  kw=0.75),
    dict(id="RTX 5090 ×2 (64G)",       bw=3584, mem=62,  fl=840,  rent=1.80,  capex=15000, kw=1.40),
    dict(id="RTX 5090 ×3 (96G)",       bw=5376, mem=93,  fl=1260, rent=2.70,  capex=22500, kw=2.10),
    dict(id="RTX PRO 6000 ×1 (96G)",   bw=1792, mem=96,  fl=1000, rent=2.50,  capex=16500, kw=0.70),
    dict(id="RTX PRO 6000 ×2 (192G)",  bw=3584, mem=190, fl=2000, rent=5.00,  capex=33000, kw=1.40),
    dict(id="Mac Studio M5U (256G)",   bw=1228, mem=240, fl=220,  rent=0.55,  capex=10499, kw=0.27),
    dict(id="MI300X (192G)",           bw=5300, mem=190, fl=1300, rent=2.30,  capex=20000, kw=0.80),
    dict(id="H200 (141G)",             bw=4800, mem=140, fl=1600, rent=3.40,  capex=30000, kw=0.75),
    dict(id="B200 (180G)",             bw=8000, mem=178, fl=3500, rent=5.50,  capex=40000, kw=1.00),
]
BW_EFF, CMP_EFF = 0.62, 0.28
ELEC, YEARS, OVH = 0.20, 3.0, 1.5


def kv_gb(arch, n, kdt=2):
    a = KV[arch]
    return (a["per_tok"] * n + a["fixed"] * GIB) * (kdt / 2) / GIB


def solve(h, w_gb, arch, kdt=2, cascade=False):
    kp, kt = kv_gb(arch, PFX_TOK, kdt), kv_gb(arch, NEW_TOK + OUT_TOK, kdt)
    kc = kv_gb(arch, CTX_TOK, kdt)
    bw = h["bw"] * BW_EFF
    fl = h["fl"] * 1e12 * CMP_EFF
    gf = 2 * P + 4 * N_LAYERS * CTX_TOK * KV_DIM      # 每 token FLOP（权重 + 注意力）
    r = dict(N=0, tps=0.0, tasks_h=0.0, bind="显存不够")
    for n in range(1, 4001):
        if w_gb + OVH + kp + n * kt > h["mem"]:
            bind = "显存容量"; break
        # 一步 decode：一次读 pass 同时出 n 个 token（权重与共享前缀只读一次）
        read = w_gb + (kp + n * kt if cascade else n * kc)
        s_bw, s_fl = bw / read, fl / (n * gf)
        s = min(s_bw, s_fl)
        if s < TARGET:
            bind = ("带宽" if s_bw <= s_fl else "算力") + f"撞 20 tok/s 门槛（{n} 流）"
            break
        r = dict(N=n, tps=s, tasks_h=n * s * 3600 / OUT_TOK, bind="达标")
    if r["N"]:
        pf = h["fl"] * 1e12 * CMP_EFF / (2 * P * NEW_TOK) * 3600     # 任务/h 上限
        if r["tasks_h"] > pf:
            r["tasks_h"], r["bind"] = pf, "prefill 算力为上限"
    return r


def owned(h, hd):
    return h["capex"] / (YEARS * 365 * hd) + h["kw"] * ELEC


def money(x):
    if math.isinf(x) or x == 0: return "  --  "
    if x < 0.01: return f"{x*100:.2f}¢"
    if x < 1:    return f"{x*100:.1f}¢"
    return f"${x:.2f}"


def table(w_gb, arch, kdt, p, cascade, wname):
    tag = "cascade 共享前缀 kernel" if cascade else "常规 paged-attn decode"
    print(f"\n#### {wname} 权重 {w_gb:.1f}GB ｜ {arch} ｜ KV {'fp16' if kdt==2 else 'fp8'} ｜ {tag} ｜ p={p}")
    print(f"{'硬件':<24}{'并发':>4}{'每流':>6}{'任务/h':>8}{'任务/天':>8}"
          f"{'租$/任务':>10}{'$1000任务':>10}{'自购8h':>9}{'自购24h':>9}  说明")
    print("-" * 116)
    rows = []
    for h in HW:
        r = solve(h, w_gb, arch, kdt, cascade)
        if not r["N"]:
            print(f"{h['id']:<24}{0:>4}{'-':>6}{'-':>8}{'-':>8}{'-':>10}{'-':>10}{'-':>9}{'-':>9}  {r['bind']}")
            continue
        tph = r["tasks_h"] * p
        cr = h["rent"] / tph
        c8, c24 = owned(h, 8) / tph, owned(h, 24) / tph
        rows.append(dict(id=h["id"], N=r["N"], tps=r["tps"], tph=tph, cr=cr, c8=c8, c24=c24))
        print(f"{h['id']:<24}{r['N']:>4}{r['tps']:>6.0f}{tph:>8.0f}{tph*24:>8.0f}"
              f"{money(cr):>10}{money(cr*1000):>10}{money(c8):>9}{money(c24):>9}  {r['bind']}")
    ok = [x for x in rows if x["cr"] > 0]
    if ok:
        br = min(ok, key=lambda t: t["cr"]); bo = min(ok, key=lambda t: t["c8"])
        print(f"  → 租：{br['id']} 最便宜 ({money(br['cr'])}/任务)｜"
              f"自购 8h/天：{bo['id']} 最便宜 ({money(bo['c8'])}/任务)")
    return rows


if __name__ == "__main__":
    A1, A2 = list(KV)
    table(27.5, A1, 2, 0.9, False, "FP8")
    table(27.5, A1, 1, 0.9, False, "FP8")
    table(15.5, A1, 1, 0.9, False, "Q4")
    table(27.5, A2, 2, 0.9, False, "FP8")
    table(27.5, A1, 1, 0.9, True,  "FP8")
    table(15.5, A1, 1, 0.9, True,  "Q4")
    table(27.5, A1, 2, 0.6, False, "FP8")


# ---------------- 附加分析 ----------------
def summary():
    print("\n" + "=" * 100)
    print("A. 每任务需要的 GPU 秒数（决定一切的量）")
    print("   每任务 = 640 次 decode step；每 step 读 (权重 + 并发流 KV 总量)")
    print("   64K 全注意力 + fp16 KV 时，每个流 KV = 16.0GB，和 27B FP8 权重 27.5GB 同量级")
    for cid, bw, note in [("RTX 5090 / PRO 6000 (1.8TB/s)", 1792, ""),
                          ("H200 (4.8TB/s)", 4800, ""),
                          ("MI300X (5.3TB/s)", 5300, ""),
                          ("B200 (8.0TB/s)", 8000, ""),
                          ("Mac / 双 EPYC DDR5 (~1.2TB/s)", 1150, "带宽够但延迟高，实测更低")]:
        for kname, per in [("fp16 KV, 16.0GB/流", 16.0), ("fp8 KV, 8.0GB/流", 8.0)]:
            agg = bw * BW_EFF / (27.5 + per)          # 聚合 tok/s（与并发无关）
            sec = 640 / agg
            print(f"   {cid:<32}{kname:<22}聚合 {agg:6.0f} tok/s → {sec:5.1f} GPU-秒/任务"
                  f"（1000 任务 = {sec*1000/3600:5.2f} GPU-小时）  {note}")
    print("\n   ↑ 关键：全注意力长上下文下，聚合吞吐 ≈ 带宽 / 单流 KV，加并发几乎不提吞吐，")
    print("     只增加显存占用。所以「每任务成本」几乎就是「GPUs-秒 × 每卡时价」。")

    print("\n" + "=" * 100)
    print("B. 自购 vs 租用：盈亏平衡每天用几小时（3 年直线摊销，$0.20/kWh）")
    for h in HW:
        if not h["rent"]: continue
        be = h["capex"] / (YEARS * 365 * (h["rent"] - h["kw"] * ELEC))
        print(f"   {h['id']:<24} 自购 ${h['capex']:>6} / 租 ${h['rent']:.2f}/h → "
              f"每天跑 {be:4.1f}h 以上才划算" + ("（永远不如租）" if be > 24 else ""))

    print("\n" + "=" * 100)
    print("C. 通过率 p 的杠杆（p 从 0.9 → 0.95 等于全硬件成本打 0.947 折）")
    base = None
    for p in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99):
        r = solve(HW[4], 27.5, "全注意力 (64L / 8 KVh / 128d)", 1, False)  # PRO 6000?
        print(f"   p={p:.2f} 期望尝试 {1/p:4.2f} 次 → 成本倍数 {1/p/1.0:.2f}x"
              f"（相对 p=1.00）")


def breakeven_note():
    pass

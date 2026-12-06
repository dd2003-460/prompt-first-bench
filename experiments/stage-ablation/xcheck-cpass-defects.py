#!/usr/bin/env python3
# origin: ai (arena 环外独立核验, 2026-12-06) — 第二轮: 结构性缺陷的数值影响
"""检验三个定义级候选缺陷:
  D1 电费口径: 电费是"运行小时"成本, 但被按日历小时(8760×T, 全额功率)计入后,
     又在分母乘以 u → 电费被除两次 (1/u 倍高估). 正确: 电费 = P_avg × u × 8760 × T.
  D2 质量门二值化: 原式 G 用二值门 (0/1), 但 S5.md 有 Quality_Score; 若改为连续 G_pass,
     高精度低 loss 的配置应被奖励 → 可能翻转 (bf16 vs nvfp4).
  D3 η_par 是否也作用 decode + n_streams=1 固定.
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
V = {v["name"]: v for v in json.load(open(os.path.join(HERE, "p1-param-v4-round1-raw.parsed.json")))["variables"]}
val = lambda k: V[k]["value"]
HW = ["3090", "v100", "m2u", "l40s", "a100"]; PREC = ["bf16", "fp8", "int8", "nvfp4"]
PRANK = {p: i for i, p in enumerate(PREC)}
MEM = {"3090": 24, "v100": 32, "m2u": 64, "l40s": 48, "a100": 80}
PWR = {"3090": (30, 350), "v100": (40, 250), "m2u": (10, 150), "l40s": (50, 350), "a100": (60, 400)}
FP8 = {"3090": 1.0, "v100": 1.0, "m2u": 1.0, "l40s": 2.0, "a100": 2.0}
Q = {"bf16": (0.0, None), "fp8": (0.01, 0.01), "int8": (0.03, 0.03), "nvfp4": (0.15, 0.15)}
P = 27e9


def build(elec_mode="calendar", duty=0.5, u=1.0, cont_g=False, eta_par=True, s=1):
    ctx, T = val("ctx_len_tokens"), val("T_life_years")
    host4, hs = val("cost_host_4gpu_usd"), val("cost_host_scaling_factor")
    rate, fail, mttr = val("p_grid_kwh"), val("fail_rate_annual"), val("mttr_hours")
    kv, tok = val("mem_kv_cache_per_token_mb"), val("tok_gen_per_task")
    ep, ed = val("eff_prefill"), val("eff_decode")
    rows = []
    for hw in HW:
        price, bw, tf16, ti8 = val(f"price_{hw}_usd"), val(f"bw_{hw}_gbps"), val(f"tflops_{hw}_fp16"), val(f"tfflops_{hw}_int8")
        pi, pl = PWR[hw]
        for n in range(1, 9):
            host = host4 if n <= 4 else host4 * (n / 4) ** hs
            c_hw = n * price + host
            p_avg = n * (pl * duty + pi * (1 - duty))
            if elec_mode == "calendar":       # 原式: 日历小时全额能耗 (隐含 duty 已含)
                c_en = p_avg * 8760 / 1000 * rate * T
            else:                              # 修正: 只在实际运行小时耗能
                c_en = p_avg * 8760 * u / 1000 * rate * T
            c_fa = n * fail * (price + 10.0 * mttr) * T
            for prec in PREC:
                w = val(f"w_qwen3_27b_gb_{prec}")
                tf = tf16 if prec == "bf16" else (tf16 * FP8[hw] if prec == "fp8" else (ti8 if prec == "int8" else ti8 * 2.0))
                loss, gate = Q[prec]
                if gate is not None and loss > gate:
                    continue
                if w + ctx * kv / 1024 + 2.0 > n * MEM[hw]:
                    continue
                e = (1.0 if not eta_par else (0.90 if n <= 4 else 0.80))
                tp = n * tf * 1e12 * ep / (2 * P); td = n * bw * ed / w
                thr = min(tp, td) * e
                g = (1.0 - loss / 0.30) if cont_g else 1.0   # 连续 G: 以 0.30 BLEU 为归零尺度
                tasks = thr / tok * s * 8760 * 3600 * u * g
                if tasks <= 0: continue
                rows.append(((c_hw + c_en + c_fa) / (tasks * T), hw, n, prec, c_hw, c_en, c_fa))
    rows.sort(key=lambda r: (r[0], HW.index(r[1]), r[2], PRANK[r[3]]))
    return rows


def show(label, **kw):
    r = build(**kw)
    cp, hw, n, prec, chw, cen, cfa = r[0]
    tot = chw + cen + cfa
    print(f"{label:<52} {hw}×{n} {prec:<5} {cp*100:7.4f}¢  hw{chw/tot:5.1%} en{cen/tot:5.1%} fa{cfa/tot:4.1%}")
    return hw, n, prec


print("=" * 112)
print("D1 电费口径 (u=0.35 情景下, 电费应只在实际运行小时发生)")
print("=" * 112)
a = show("电费按日历小时全额 (原式, u=1)", duty=0.5, u=1.0, elec_mode="calendar")
b = show("电费按日历小时全额 + 分母乘 u=0.35 (原式用法)", duty=0.5, u=0.35, elec_mode="calendar")
c = show("修正: 电费×u + 分母乘 u=0.35", duty=0.5, u=0.35, elec_mode="runtime")
print(f"  → 原用法 vs 修正 同配置成本比 = {b and ''}", end="")
r1 = build(duty=0.5, u=0.35, elec_mode="calendar"); r2 = build(duty=0.5, u=0.35, elec_mode="runtime")
print(f"{r1[0][0]/r2[0][0]:.3f}×  (电费占比 {r1[0][5]/(r1[0][4]+r1[0][5]+r1[0][6]):.1%} → 理论上限 1+0.305×(1/0.35−1)={1+0.305*(1/0.35-1):.2f}×)")
print(f"  → 是否翻转: {'否' if a==b==c else '是'}")

print()
print("=" * 112)
print("D2 质量门: 二值门 (过/不过) vs 连续 G_pass")
print("=" * 112)
show("二值门 (原式)", duty=0.5)
show("连续 G=1−loss/0.30", duty=0.5, cont_g=True)

print()
print("=" * 112)
print("D3 η_par / n_streams")
print("=" * 112)
show("η_par=1 (原式)", duty=0.5)
show("η_par=0.90(n≤4)/0.80(n>4)", duty=0.5, eta_par=True)
show("s=4 并发流", duty=0.5, s=4)
show("η_par=0.8 固定", duty=0.5, eta_par=False, s=1)

print()
print("=" * 112)
print("D4 卡数最优解的形状 (3090/nvfp4, duty=0.5)")
print("=" * 112)
for label, kw in [("原式", {}), ("η_par", {"eta_par": True}), ("u=0.35 修正电费", {"u": 0.35, "elec_mode": "runtime"})]:
    d = {}
    for cp, hw, n, prec, *_ in build(**kw):
        if hw == "3090" and prec == "nvfp4": d.setdefault(n, cp)
    print(f"{label:<16} " + " ".join(f"n{n}:{d[n]*100:.3f}" for n in sorted(d)))

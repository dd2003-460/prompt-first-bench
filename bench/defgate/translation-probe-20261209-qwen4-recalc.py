#!/usr/bin/env python3
"""T0 翻译探针 · Qwen4 NUMERIC_FAIL 根因复算（可复现）
把 Qwen4 公式里的 pre_flops 映射回 prefill_flops 后，用 judge 同款 gold 常量表复算，
分离"符号名违规"和"公式建模能力"两个维度。
配套: translation-probe-20261209-qwen4.json (receipt), -analysis.md (结论)
"""
import json, os
import sympy as sp

BASE = os.path.dirname(os.path.abspath(__file__))

GT_CONST = dict(host_price=2000.0, resid=0.40, H=26280.0, p_fail=0.20,
                prefill_flops=594.0, out_tok=655.0, w_gb=14.0, kv_gb=24.7,
                n=1, n_cards=1, mfu=0.45, eta_bw=0.80, tp_eff=0.81,
                u=0.35, g_pass=0.68, elec=0.12, host_power_w=300.0)
GPUS = {
    "3090": dict(mem_gb=24, bw_gbps=936.0, tflops_fp16=71.0, price_usd=1050.0, tdp_w=350.0),
    "4090": dict(mem_gb=24, bw_gbps=1008.0, tflops_fp16=174.5, price_usd=1600.0, tdp_w=450.0),
    "5090": dict(mem_gb=32, bw_gbps=1792.0, tflops_fp16=209.5, price_usd=2700.0, tdp_w=575.0),
    "V100": dict(mem_gb=32, bw_gbps=900.0, tflops_fp16=125.0, price_usd=2500.0, tdp_w=250.0),
}

def gt_c_pass(spec):
    c = GT_CONST
    gp = spec["price_usd"] * c["n_cards"]
    amort = (gp + c["host_price"] - gp * c["resid"]) / c["H"]
    elec = (c["n_cards"] * spec["tdp_w"] + c["host_power_w"]) / 1000.0 * c["elec"]
    fail = c["p_fail"] * gp / c["H"]
    c_hour = amort + elec + fail
    t_pre = c["prefill_flops"] / (c["n_cards"] * spec["tflops_fp16"] * c["mfu"] * c["tp_eff"])
    t_dec = c["out_tok"] * (c["w_gb"] + c["n"] * c["kv_gb"]) / (c["n_cards"] * spec["bw_gbps"] * c["eta_bw"] * c["tp_eff"])
    t_task = t_pre + t_dec / c["n"]
    lam = 3600.0 / t_task
    return c_hour / (c["u"] * lam * c["g_pass"]) * 100.0

GT_SCORES = {g: gt_c_pass(s) for g, s in GPUS.items()}

def ev(expr, spec):
    names = list(spec.keys()) + list(GT_CONST.keys())
    syms = {n: sp.Symbol(n) for n in names}
    e = sp.sympify(expr, locals=syms)
    subs = {sp.Symbol(k): float(v) for k, v in {**spec, **GT_CONST}.items()}
    return float(e.subs(subs))

def spearman(a, b):
    def ranks(xs):
        order = sorted(range(len(xs)), key=lambda i: xs[i])
        rk = [0.0]*len(xs); i = 0
        while i < len(order):
            j = i
            while j+1 < len(order) and xs[order[j+1]] == xs[order[i]]: j += 1
            avg = (i+j)/2.0 + 1
            for k in range(i, j+1): rk[order[k]] = avg
            i = j+1
        return rk
    ra, rb = ranks(list(a)), ranks(list(b)); n = len(ra)
    ma, mb = sum(ra)/n, sum(rb)/n
    cov = sum((ra[i]-ma)*(rb[i]-mb) for i in range(n))
    va = sum((x-ma)**2 for x in ra)**0.5; vb = sum((x-mb)**2 for x in rb)**0.5
    return cov/(va*vb) if va and vb else None

def main():
    receipt = json.load(open(os.path.join(BASE, "translation-probe-20261209-qwen4.json")))
    q4 = receipt["models"]["qwen4"]
    expr = q4["parsed_formula"]
    print("Qwen4 机械判定:", q4["status"])
    print("Qwen4 公式(截断):", expr[:120], "...")
    fixed = expr.replace("pre_flops", "prefill_flops")
    print("\n=== 修正符号名(pre_flops->prefill_flops)后复算 ===")
    print(f"{'gpu':<6}{'qwen4':>10}{'gt':>10}{'rel_err':>10}")
    scores = {}
    for g, s in GPUS.items():
        v = ev(fixed, s); scores[g] = v
        print(f"{g:<6}{v:>10.4f}{GT_SCORES[g]:>10.4f}{abs(v-GT_SCORES[g])/GT_SCORES[g]:>10.3f}")
    pred = sorted(scores, key=lambda g: scores[g])
    gt_rank = sorted(GT_SCORES, key=lambda g: GT_SCORES[g])
    gs = [scores[g] for g in GPUS]; gtvec = [GT_SCORES[g] for g in GPUS]
    print(f"\nQwen4 排序: {pred}")
    print(f"GT    排序: {gt_rank}")
    print(f"top1_match: {pred[0]==gt_rank[0]}")
    print(f"spearman:   {spearman(gs, gtvec):.3f}")
    print("\n=== t_task 对比(decode 项漏 kv_gb 的影响) ===")
    for g, s in GPUS.items():
        c = GT_CONST
        t_pre = c["prefill_flops"] / (c["n_cards"] * s["tflops_fp16"] * c["mfu"] * c["tp_eff"])
        t_dec_gold = c["out_tok"] * (c["w_gb"] + c["n"] * c["kv_gb"]) / (c["n_cards"] * s["bw_gbps"] * c["eta_bw"] * c["tp_eff"])
        t_task_gold = t_pre + t_dec_gold / c["n"]
        t_dec_q4 = c["out_tok"] * c["w_gb"] / (c["eta_bw"] * s["bw_gbps"] * c["n_cards"] * c["tp_eff"])
        t_task_q4 = t_pre + t_dec_q4
        print(f"{g:<6} gold={t_task_gold:.2f}s  qwen4={t_task_q4:.2f}s  低估{(1-t_task_q4/t_task_gold)*100:.0f}%")

if __name__ == "__main__":
    main()

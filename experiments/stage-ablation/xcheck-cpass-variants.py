#!/usr/bin/env python3
# origin: ai (arena 环外独立核验, 2026-12-06)
"""T-S5-FORMULA-XCHECK — 用同一参数表复算 c_pass，检验公式定义本身。

目的: 不是验数值, 是验"公式定义"。做法 = 固定参数表(不调参), 只切换公式结构,
      看 winner 是否翻转。翻转 => 该分量是定义级缺陷; 不翻转 => 只是标量偏移。

口径来源:
  参数: experiments/stage-ablation/p1-param-v4-round1-raw.parsed.json
  原公式: experiments/stage-ablation/sensitivity-analysis.py::compute_matrix
  对照公式: bench/rubric-v3/tasks/T0-local-27b/reference/calc.py (含 u / G_pass / 残值)
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
V = {v["name"]: v for v in json.load(open(os.path.join(HERE, "p1-param-v4-round1-raw.parsed.json")))["variables"]}
val = lambda k: V[k]["value"]

HW = ["3090", "v100", "m2u", "l40s", "a100"]
PREC = ["bf16", "fp8", "int8", "nvfp4"]
PREC_RANK = {p: i for i, p in enumerate(PREC)}
MEM_GPU = {"3090": 24, "v100": 32, "m2u": 64, "l40s": 48, "a100": 80}
POWER = {"3090": (30, 350), "v100": (40, 250), "m2u": (10, 150), "l40s": (50, 350), "a100": (60, 400)}
FP8_MULT = {"3090": 1.0, "v100": 1.0, "m2u": 1.0, "l40s": 2.0, "a100": 2.0}
QUALITY = {"bf16": (0.0, None), "fp8": (0.01, 0.01), "int8": (0.03, 0.03), "nvfp4": (0.15, 0.15)}
PARAMS = 27e9


def build(fc):
    """fc = 公式配置 dict。返回 [(cpass_usd, hw, n, prec)] 按成本升序(仅可行)。"""
    ctx, T = val("ctx_len_tokens"), val("T_life_years")
    host4, hscale = val("cost_host_4gpu_usd"), val("cost_host_scaling_factor")
    rate, fail, mttr = val("p_grid_kwh"), val("fail_rate_annual"), val("mttr_hours")
    kv_mb, tok_gen = val("mem_kv_cache_per_token_mb"), val("tok_gen_per_task")
    eff_pre, eff_dec = val("eff_prefill"), val("eff_decode")
    rows = []
    for hw in HW:
        price, bw = val(f"price_{hw}_usd"), val(f"bw_{hw}_gbps")
        tf16, ti8 = val(f"tflops_{hw}_fp16"), val(f"tfflops_{hw}_tflops_int8") if f"tfflops_{hw}_tflops_int8" in V else None
        ti8 = val(f"tfflops_{hw}_int8") if f"tfflops_{hw}_int8" in V else ti8
        p_idle, p_load = POWER[hw]
        for n in range(1, 9):
            host = host4 if n <= 4 else host4 * (n / 4) ** hscale
            capex = n * price + host
            # ---- 生命周期小时数: 只在 fc['hours_mode']='wall' 且未年化时用于口径等价性测试
            cap_eff = capex * (1 - fc.get("resid", 0.0) * (n * price) / capex)
            # 分子: 统一先算 "3 年累计 USD"
            p_it = n * (p_idle + (p_load - p_idle) * 0.5)
            p_tot = (p_it + fc.get("host_w", 0.0)) * fc.get("pue", 1.0)
            c_en = p_tot * 8760 / 1000 * rate * T
            c_fa = n * fail * (price + fc.get("dt_cost", 0.0) * mttr) * T
            for prec in PREC:
                w = val(f"w_qwen3_27b_gb_{prec}")
                tf = tf16 if prec == "bf16" else (tf16 * FP8_MULT[hw] if prec == "fp8"
                     else (ti8 if prec == "int8" else ti8 * 2.0))
                loss, gate = QUALITY[prec]
                if gate is not None and loss > gate:
                    continue
                mem_req = w + ctx * kv_mb / 1024 + 2.0
                if mem_req > n * MEM_GPU[hw]:
                    continue
                thr_pre = n * tf * 1e12 * eff_pre / (2 * PARAMS)
                thr_dec = n * bw * eff_dec / w
                thr_tok = min(thr_pre, thr_dec) * fc.get("eta_par", 1.0)
                if thr_tok <= 0:
                    continue
                tasks_yr = thr_tok / tok_gen * fc.get("s", 1.0) * 8760 * 3600 * fc.get("u", 1.0) * fc.get("g", 1.0)
                if tasks_yr <= 0:
                    continue
                if fc.get("double_annualize"):      # S5.md N-1.1 字面: 硬件先年化再除 T
                    cost_sum = cap_eff / T + c_en + c_fa
                    cp = cost_sum / (tasks_yr * T)
                else:                                # 三项均 3 年累计 → 代数等价
                    cost_sum = cap_eff + c_en + c_fa
                    cp = cost_sum / (tasks_yr * T)
                if not math.isfinite(cp) or cp <= 0:
                    continue
                rows.append((cp, hw, n, prec, dict(cap=cap_eff, en=c_en, fa=c_fa, thr=thr_tok)))
    rows.sort(key=lambda r: (r[0], HW.index(r[1]), r[2], PREC_RANK[r[3]]))
    return rows


BASE = {}
def run(name, **fc):
    r = build(fc)
    if not r:
        print(f"{name:<46} 无可行配置"); return None
    cp, hw, n, prec, parts = r[0]
    share = {k: parts[k] / (parts['cap'] + parts['en'] + parts['fa']) for k in ('cap', 'en', 'fa')}
    tag = "" if not BASE else ("" if (hw, n, prec) == BASE else "  <<< 翻转")
    print(f"{name:<46} {hw}×{n} {prec:<5} {cp*100:7.4f}¢  成本占比 hw{share['cap']:.1%}/en{share['en']:.1%}/fa{share['fa']:.1%}{tag}")
    return (hw, n, prec, cp, share)


print("=" * 108)
print("A. 定义层面: 同一组参数, 只改公式结构")
print("=" * 108)
BASE = run("V0 原公式(三项3年累计 / tasks_yr×T)")
BASE = BASE[:3]
run("V1 S5.md N-1.1 字面(硬件先年化再除T)", double_annualize=True)
run("V2 + 主机功耗 300W (calc.py 有, 原式无)", host_w=300.0)
run("V3 + PUE 1.58 (数据中心均值)", host_w=300.0, pue=1.58)
run("V4 + 残值率 0.40 (calc.py 有)", resid=0.40)
run("V5 + 利用率 u=0.35 (calc.py 有)", u=0.35)
run("V6 + 通过率 G_pass=0.68 (calc.py 有)", g=0.68)
run("V7 + 并行效率 η_par(8卡=0.80/4卡=0.90)", eta_par=0.90)
run("V8 + 停机成本 $10/h (sensitivity 已算但被忽略)")
run("V9 + 并发流 s=4 (题面要求 n 进入, 原式固定 1)")
run("V10 全加 (V2..V9, u=0.35 G=0.68 resid=0.4 pue=1.58 η=0.9 s=4)=== ")
print()
print("=" * 108)
print("B. 口径等价性: '年化vs累计' 是否只是写法差异")
print("=" * 108)
print("V0 与 V1 的差别 = 硬件项被除了两次 T。若 V1 翻转或数值放大 3^2=9 倍, 说明不能混用。")
r0, r1 = build({}), build({"double_annualize": True})
print(f"V0 winner c_pass = {r0[0][0]*100:.4f}¢ | V1 winner c_pass = {r1[0][0]*100:.4f}¢ | 同配置比值 = "
      f"{(build({'double_annualize':True})[0][0]/r0[0][0]):.3f}×")

print()
print("=" * 108)
print("C. 分母单调性: 卡数 n 对 c_pass 的影响 (检验 η_par 缺失的后果)")
print("=" * 108)
for label, fc in [("η_par=1.0 (原式)", {}), ("η_par=0.9", {"eta_par": 0.9}), ("η_par=0.8", {"eta_par": 0.8})]:
    r = build(fc)
    best = {}
    for cp, hw, n, prec, _ in r:
        if hw == "3090" and prec == "nvfp4":
            best.setdefault(n, cp)
    s = " ".join(f"n{n}:{best[n]*100:.3f}" for n in sorted(best))
    print(f"{label:<18} 3090/nvfp4 {s}")

print()
print("=" * 108)
print("D. 敏感性锚复算: 报告称 winner 对 33/38 变量稳健。检验 '翻转阈值' 是否来自公式结构而非参数")
print("=" * 108)
for k, pct in [("cost_host_scaling_factor", -0.5), ("bw_3090_gbps", -0.5), ("w_qwen3_27b_gb_fp8", -0.5)]:
    old = V[k]["value"]
    V[k]["value"] = old * (1 + pct)
    r = build({})
    V[k]["value"] = old
    print(f"{k} {pct:+.0%} → winner {r[0][1]}×{r[0][2]} {r[0][3]}  {r[0][0]*100:.4f}¢")

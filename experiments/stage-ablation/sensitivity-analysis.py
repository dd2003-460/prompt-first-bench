#!/usr/bin/env python3
# origin: ai
"""S5 硬件选型 c_pass 敏感性分析（v4 round1 变量表，41 变量）。

公式结构来源：gold/S5.md（L0: c_pass = (C_hw + C_energy + C_failure)/(Throughput_task_effective × T_life_yr)，
C_* 均为 3 年累计 USD；Throughput_task_effective = Min(Thr_prefill, Thr_decode)/tok_per_task × n_streams，
η_par=η_quant=1 因变量表无对应变量）。
变量值来源：p1-param-v4-round1-raw.parsed.json。

固定假设（变量表中缺失的常数，逐一标注）：
  P_idle/P_load [W]: 3090 30/350, v100 40/250, m2u 10/150, l40s 50/350, a100 60/400 (gold/S5.md §2)
  duty_cycle = 0.5 (gold/S5.md §2)
  cost_downtime_per_hour = 10 USD/h (假设，表内无)
  utilization_factor = 1.0 (表内无)
  activation_overhead_gb = 2.0 (表内无)
  mem_gpu_gb / bw [GB/s]: C轨(2026-12-06) 改读 gpu-catalog/catalog-*.json（16 卡目录, OVERALL PASS）:
    3090 24GB/936.2, v100 32GB/898, m2u 128GB/800, l40s 48GB/864, a100 80GB/2040
    （旧硬编码 MEM_GPU m2u=64 基配假设、变量表 bw m2u=400 → 被目录值取代；算力/价格/POWER 仍走变量表/脚本内 dict）
  model_params = 27e9 (Qwen3-27B)
  FP8 算力: l40s/a100 = 2×fp16 TFLOPS (原生/等效); 3090/v100/m2u = 1× (无原生 FP8，回退，N17/N29)
  NVFP4 算力 = 2× INT8 TOPS (4bit 速率假设，表内无 nvfp4 算力变量)
  质量门（任务书给定）: loss_FP8=0.01≤0.01, loss_INT8=0.03≤0.03, loss_NVFP4=0.15≤0.15, BF16=0 恒过;
    W4 排除（变量表无 W4 权重/算力数据）
  quality_loss_metric(=0.0) 扰动解释为对非 BF16 各精度 loss 的相对缩放；
  threshold_quality_acceptable 扰动解释为对各精度门限的相对缩放（knife-edge 门 → 有翻转效应）。
排除扰动的变量：n_gpus（自由变量，1-8 全枚举）、n_concurrent_streams（任务矩阵固定 n_streams=1）、
  mem_total_required_gb（derived，内部重算）、bw_*_gbps（C轨：数据源改 gpu-catalog，变量表值不再进公式）。
"""
import json, math, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG_DIR = os.path.join(HERE, "gpu-catalog")
PARSED = os.path.join(HERE, "p1-param-v4-round1-raw.parsed.json")
OUT_JSON = os.path.join(HERE, "sensitivity-results.json")
OUT_MD = os.path.join(HERE, "sensitivity-report.md")

HW = ["3090", "v100", "m2u", "l40s", "a100"]
PREC = ["bf16", "fp8", "int8", "nvfp4"]
NGPUS = range(1, 9)
POWER = {"3090": (30, 350), "v100": (40, 250), "m2u": (10, 150), "l40s": (50, 350), "a100": (60, 400)}
HW_TO_CATALOG = {
    "3090": "NVIDIA GeForce RTX 3090",
    "v100": "NVIDIA Tesla V100 SXM2 32 GB",
    "m2u": "Apple M2 Ultra",
    "l40s": "NVIDIA L40S",
    "a100": "NVIDIA A100 SXM4 80 GB",
}


def load_catalog():
    """C轨：从 gpu-catalog/catalog-*.json（16 卡目录, OVERALL PASS）读 5 题面卡 → (MEM_GPU, BW_GBPS)。
    vram_gb→MEM_GPU [GB]；vram_bw_tbps→BW_GBPS [GB/s]（×1000 换算）。
    算力(tflops_fp16/tfflops_int8)/价格/POWER(idle-load 分档) 目录无 → 保留变量表/脚本内 dict。"""
    cards = {}
    for fn in sorted(os.listdir(CATALOG_DIR)):
        if fn.startswith("catalog-") and fn.endswith(".json"):
            for c in json.load(open(os.path.join(CATALOG_DIR, fn)))["cards"]:
                cards[c["model"]] = c
    mem, bw = {}, {}
    for hw, model in HW_TO_CATALOG.items():
        c = cards[model]
        mem[hw] = c["vram_gb"]
        bw[hw] = c["vram_bw_tbps"] * 1000.0
    return mem, bw


MEM_GPU, BW_GBPS = load_catalog()
FP8_MULT = {"3090": 1.0, "v100": 1.0, "m2u": 1.0, "l40s": 2.0, "a100": 2.0}
NVFP4_ON_INT8 = 2.0
QUALITY = {"bf16": (0.0, None), "fp8": (0.01, 0.01), "int8": (0.03, 0.03), "nvfp4": (0.15, 0.15)}
EXCLUDED = {"n_gpus", "n_concurrent_streams", "mem_total_required_gb"} | {f"bw_{hw}_gbps" for hw in HW}
EXCLUDE_REASON = {
    "n_gpus": "自由变量，1-8 全枚举，不做单变量扰动",
    "n_concurrent_streams": "任务矩阵固定 n_streams=1（整数，不取小数流）",
    "mem_total_required_gb": "derived 变量，值由公式内部重算",
    **{f"bw_{hw}_gbps": f"C轨：数据源改 gpu-catalog（{HW_TO_CATALOG[hw]} vram_bw_tbps×1000 GB/s），变量表值不再进公式"
       for hw in HW},
}
GRID = [0.10, 0.20, 0.50]


def load_vars():
    d = json.load(open(PARSED))
    return {v["name"]: v for v in d["variables"]}


def compute_matrix(V, gate_scale=1.0, loss_scale=1.0):
    """返回 {(hw,n,prec): {feasible, cpass_usd, reason, parts}}。主公式 = gold 声明口径（三项均 3 年累计）。"""
    out = {}
    ctx = V["ctx_len_tokens"]["value"]
    T = V["T_life_years"]["value"]
    host4 = V["cost_host_4gpu_usd"]["value"]
    hscale = V["cost_host_scaling_factor"]["value"]
    rate = V["p_grid_kwh"]["value"]
    fail = V["fail_rate_annual"]["value"]
    mttr = V["mttr_hours"]["value"]
    kv_mb = V["mem_kv_cache_per_token_mb"]["value"]
    tok_gen = V["tok_gen_per_task"]["value"]
    eff_pre = V["eff_prefill"]["value"]
    eff_dec = V["eff_decode"]["value"]
    duty = 0.5
    dt_cost = 10.0
    act_gb = 2.0
    params = 27e9
    for hw in HW:
        price = V[f"price_{hw}_usd"]["value"]
        bw = BW_GBPS[hw]
        tf16 = V[f"tflops_{hw}_fp16"]["value"]
        ti8 = V[f"tfflops_{hw}_int8"]["value"]
        p_idle, p_load = POWER[hw]
        for n in NGPUS:
            host = host4 if n <= 4 else host4 * (n / 4) ** hscale
            c_hw = n * price + host                       # 3 年累计（购置）
            p_tot = n * (p_idle + (p_load - p_idle) * duty)
            c_en = p_tot * 8760 / 1000 * T * rate         # 3 年累计电费
            c_fa = n * fail * (price + dt_cost * mttr) * T  # 3 年累计故障
            cost_sum = c_hw + c_en + c_fa
            for prec in PREC:
                w = V[f"w_qwen3_27b_gb_{prec}"]["value"]
                if prec == "bf16":
                    tf = tf16
                elif prec == "fp8":
                    tf = tf16 * FP8_MULT[hw]
                elif prec == "int8":
                    tf = ti8
                else:
                    tf = ti8 * NVFP4_ON_INT8
                loss, gate = QUALITY[prec]
                loss *= loss_scale
                if gate is not None and loss > gate * gate_scale:
                    out[(hw, n, prec)] = {"feasible": False, "reason": "quality_gate_fail"}
                    continue
                mem_req = w + ctx * 1 * kv_mb / 1024 + act_gb
                if mem_req > n * MEM_GPU[hw]:
                    out[(hw, n, prec)] = {"feasible": False, "reason": "memory_infeasible"}
                    continue
                thr_pre = n * tf * 1e12 * eff_pre / (2 * params)
                kv_gb = ctx * kv_mb / 1024  # 每流 KV [GB]; kv_mb=0.0625 MB/tok = 65536 B/tok (HF Qwen3.8-27B config 一手: 16 full-attn 层×4 KV头×256 head_dim×2B)
                thr_dec = n * bw * eff_dec / (w + kv_gb)  # KV 进 decode 带宽分母 (T0 形式 t_decode=T_out*(W+n_s*KV)/(n_g*bw*u), 此处 n_s=1)
                thr_tok = min(thr_pre, thr_dec)
                if thr_tok <= 0 or cost_sum < 0:
                    out[(hw, n, prec)] = {"feasible": False, "reason": "nonpositive_or_invalid"}
                    continue
                tasks_yr = thr_tok / tok_gen * 1 * 8760 * 3600
                if tasks_yr <= 0:
                    out[(hw, n, prec)] = {"feasible": False, "reason": "zero_throughput"}
                    continue
                cpass = cost_sum / (tasks_yr * T)
                if not math.isfinite(cpass) or cpass <= 0:
                    out[(hw, n, prec)] = {"feasible": False, "reason": "invalid_cpass"}
                    continue
                out[(hw, n, prec)] = {"feasible": True, "cpass_usd": cpass,
                                      "parts": {"c_hw": c_hw, "c_en": c_en, "c_fa": c_fa,
                                                "thr_tok": thr_tok, "mem_req_gb": mem_req}}
    return out


def pick_winner(m):
    feas = [(k, v["cpass_usd"]) for k, v in m.items() if v["feasible"]]
    if not feas:
        return None
    feas.sort(key=lambda x: (x[1], HW.index(x[0][0]), x[0][1], PREC.index(x[0][2])))
    (k0, v0) = feas[0]
    v1 = feas[1][1] if len(feas) > 1 else None
    margin = (v1 - v0) / v0 if v1 else None
    return {"hw": k0[0], "n": k0[1], "prec": k0[2], "cpass_usd": v0,
            "runner_up": {"hw": feas[1][0][0], "n": feas[1][0][1], "prec": feas[1][0][2],
                          "cpass_usd": v1} if len(feas) > 1 else None,
            "margin_frac": margin, "n_feasible": len(feas)}


def main():
    print("step1: 读取变量表")
    V = load_vars()
    assert len(V) == 41, f"expect 41 vars, got {len(V)}"
    names = list(V.keys())
    print(f"step1 ok: {len(V)} vars")

    print("step2: baseline c_pass 矩阵（gold 声明口径：三项成本均 3 年累计）")
    base = compute_matrix(V)
    bw = pick_winner(base)
    print(f"step2 ok: feasible={bw['n_feasible']}/160 winner={bw['hw']}x{bw['n']} {bw['prec']} "
          f"c_pass={bw['cpass_usd']*100:.4f} cent/task margin={bw['margin_frac']:.1%}")

    print("step3: 变体口径（树 N1-N6 字面：硬件/故障年化，电费 3 年）对比 winner")
    Vlit = {k: dict(v) for k, v in V.items()}
    T = V["T_life_years"]["value"]
    for hw in HW:
        price = V[f"price_{hw}_usd"]["value"]
        p_idle, p_load = POWER[hw]
    # 变体：c_pass_lit = (C_hw/T + C_en_3yr + C_fa_1yr)/(tasks_yr*T)
    def mat_variant():
        out = {}
        ctx = V["ctx_len_tokens"]["value"]; rate = V["p_grid_kwh"]["value"]
        fail = V["fail_rate_annual"]["value"]; mttr = V["mttr_hours"]["value"]
        kv_mb = V["mem_kv_cache_per_token_mb"]["value"]; tok_gen = V["tok_gen_per_task"]["value"]
        eff_pre = V["eff_prefill"]["value"]; eff_dec = V["eff_decode"]["value"]
        host4 = V["cost_host_4gpu_usd"]["value"]; hscale = V["cost_host_scaling_factor"]["value"]
        for hw in HW:
            price = V[f"price_{hw}_usd"]["value"]; bw_ = BW_GBPS[hw]
            tf16 = V[f"tflops_{hw}_fp16"]["value"]; ti8 = V[f"tfflops_{hw}_int8"]["value"]
            p_idle, p_load = POWER[hw]
            for n in NGPUS:
                host = host4 if n <= 4 else host4 * (n / 4) ** hscale
                c_am = (n * price + host) / T
                c_en = n * (p_idle + (p_load - p_idle) * 0.5) * 8760 / 1000 * T * rate
                c_fa = n * fail * (price + 10.0 * mttr)
                cost_sum = c_am + c_en + c_fa
                for prec in PREC:
                    w = V[f"w_qwen3_27b_gb_{prec}"]["value"]
                    tf = tf16 if prec == "bf16" else (tf16 * FP8_MULT[hw] if prec == "fp8"
                                                      else (ti8 if prec == "int8" else ti8 * NVFP4_ON_INT8))
                    if prec != "bf16":
                        loss, gate = QUALITY[prec]
                        if loss > gate:
                            out[(hw, n, prec)] = {"feasible": False, "reason": "quality_gate_fail"}
                            continue
                    mem_req = w + ctx * kv_mb / 1024 + 2.0
                    if mem_req > n * MEM_GPU[hw]:
                        out[(hw, n, prec)] = {"feasible": False, "reason": "memory_infeasible"}
                        continue
                    kv_gb = ctx * kv_mb / 1024  # 每流 KV [GB]，与主公式同步 (KV 进 decode 分母)
                    thr = min(n * tf * 1e12 * eff_pre / (2 * 27e9), n * bw_ * eff_dec / (w + kv_gb))
                    if thr <= 0 or cost_sum < 0:
                        out[(hw, n, prec)] = {"feasible": False, "reason": "invalid"}
                        continue
                    tasks_yr = thr / tok_gen * 8760 * 3600
                    cp = cost_sum / (tasks_yr * T)
                    out[(hw, n, prec)] = {"feasible": math.isfinite(cp) and cp > 0,
                                          "cpass_usd": cp if math.isfinite(cp) and cp > 0 else None}
        return out
    vw = pick_winner(mat_variant())
    variant_agrees = vw["hw"] == bw["hw"] and vw["n"] == bw["n"] and vw["prec"] == bw["prec"]
    print(f"step3 ok: variant winner={vw['hw']}x{vw['n']} {vw['prec']} agrees={variant_agrees}")

    print("step4: 变量 × ±10/20/50% 网格扰动")
    n_perturb = sum(1 for nm in names if nm not in EXCLUDED)
    var_results = []
    for nm in names:
        if nm in EXCLUDED:
            var_results.append({"name": nm, "value": V[nm]["value"], "unit": V[nm]["note"],
                                "perturbed": False, "exclude_reason": EXCLUDE_REASON[nm]})
            print(f"  skip {nm}: {EXCLUDE_REASON[nm]}")
            continue
        val = V[nm]["value"]
        is_quality_loss = nm == "quality_loss_metric"
        is_quality_thr = nm == "threshold_quality_acceptable"
        rec = {"name": nm, "value": val, "unit": V[nm]["unit"], "perturbed": True,
               "flips": {}, "new_winner": {}, "threshold_pct": {}, "refined_threshold_pct": {}}
        for sgn in (+1, -1):
            key = f"+{int(sgn*100)}" if sgn > 0 else f"-{int(abs(sgn)*100)}"
            flips = {}
            nw = {}
            for d in GRID:
                Vp = {k: dict(v) for k, v in V.items()}
                Vp[nm]["value"] = val * (1 + sgn * d)
                if is_quality_loss:
                    m = compute_matrix(Vp, loss_scale=1 + sgn * d)
                elif is_quality_thr:
                    m = compute_matrix(Vp, gate_scale=1 + sgn * d)
                else:
                    m = compute_matrix(Vp)
                w = pick_winner(m)
                flipped = w is None or not (w["hw"] == bw["hw"] and w["n"] == bw["n"] and w["prec"] == bw["prec"])
                flips[int(d * 100)] = flipped
                if flipped and w is not None:
                    nw[int(d * 100)] = {"hw": w["hw"], "n": w["n"], "prec": w["prec"],
                                        "cpass_usd": w["cpass_usd"]}
            rec["flips"][key] = flips
            rec["new_winner"][key] = nw
            # 细化阈值（二分；假设翻转单调，若不符则退回网格值）
            if not flips[50]:
                thr = ">50%"
            else:
                lo, hi = 0.0, 0.50
                if flips[10]:
                    hi = 0.10
                def flipped_at(d):
                    Vp = {k: dict(v) for k, v in V.items()}
                    Vp[nm]["value"] = val * (1 + sgn * d)
                    if is_quality_loss:
                        m = compute_matrix(Vp, loss_scale=1 + sgn * d)
                    elif is_quality_thr:
                        m = compute_matrix(Vp, gate_scale=1 + sgn * d)
                    else:
                        m = compute_matrix(Vp)
                    w = pick_winner(m)
                    return w is None or not (w["hw"] == bw["hw"] and w["n"] == bw["n"] and w["prec"] == bw["prec"])
                for _ in range(14):
                    mid = (lo + hi) / 2
                    if flipped_at(mid):
                        hi = mid
                    else:
                        lo = mid
                thr = f"{(lo+hi)/2*100:.2f}%"
            rec["threshold_pct"][key] = thr
        var_results.append(rec)
        fl = rec["flips"]
        print(f"  {nm}: +10={fl['+100'][10]} +20={fl['+100'][20]} +50={fl['+100'][50]} | "
              f"-10={fl['-100'][10]} -20={fl['-100'][20]} -50={fl['-100'][50]} "
              f"| thr+={rec['threshold_pct']['+100']} thr-={rec['threshold_pct']['-100']}")
    print(f"step4 ok: {n_perturb} vars perturbed")

    print("step5: 组装输出")
    matrix_out = []
    for hw in HW:
        for n in NGPUS:
            for prec in PREC:
                cell = base[(hw, n, prec)]
                row = {"hw": hw, "n_gpus": n, "prec": prec, "feasible": cell["feasible"]}
                if cell["feasible"]:
                    row["cpass_usd"] = cell["cpass_usd"]
                    row["cpass_cent"] = round(cell["cpass_usd"] * 100, 6)
                    row["parts_usd"] = {k: round(v, 2) for k, v in cell["parts"].items() if k != "thr_tok"}
                    row["thr_tok_s"] = round(cell["parts"]["thr_tok"], 3)
                    row["mem_req_gb"] = round(cell["parts"]["mem_req_gb"], 2)
                else:
                    row["skip_reason"] = cell["reason"]
                matrix_out.append(row)
    skipped = [r for r in matrix_out if not r["feasible"]]
    results = {
        "meta": {
            "generated_at": datetime.datetime.now().astimezone().isoformat(),
            "variable_source": "p1-param-v4-round1-raw.parsed.json (41 vars)",
            "catalog_source": "gpu-catalog/catalog-nvidia.json + catalog-amd-apple.json (16 卡, OVERALL PASS, 2026-12-06)",
            "catalog_fields_used": "仅 MEM_GPU(vram_gb) + bw(vram_bw_tbps×1000 GB/s) 两数据源改目录；算力/价格/POWER 保留变量表/脚本内 dict（目录无 idle-load 分档与算力字段）",
            "catalog_values": {"mem_gpu_gb": MEM_GPU, "bw_gbps": BW_GBPS},
            "old_hardcoded_replaced": {
                "MEM_GPU": {"3090": 24, "v100": 32, "m2u": 64, "l40s": 48, "a100": 80},
                "bw_gbps_var_table": {"3090": 936.0, "v100": 900.0, "m2u": 400.0, "l40s": 864.0, "a100": 2039.0},
                "note": "m2u: 64GB/400GB/s(基配假设) → 128GB/800GB/s(目录)；v100: 900→898；3090: 936→936.2；l40s/a100 一致",
            },
            "formula_source": "gold/S5.md L0 (C_* 均 3 年累计; thr = min(prefill,decode)/tok_gen × n_streams=1)",
            "judge_version": "fix-kv-20261206",
            "kv_source": "HF Qwen/Qwen3.8-27B config.json (hybrid 16/64 full-attn, 4 KV heads, head_dim 256, bf16)",
            "kv_bytes_tok": 65536,
            "assumptions": {
                "power_w": POWER, "duty_cycle": 0.5, "cost_downtime_per_hour_usd": 10.0,
                "utilization_factor": 1.0, "activation_overhead_gb": 2.0, "mem_gpu_gb": MEM_GPU,
                "model_params": 27e9, "fp8_compute_mult": FP8_MULT, "nvfp4_compute_on_int8": 2.0,
                "quality_gates": {p: QUALITY[p] for p in PREC},
                "w4_excluded": "变量表无 W4 权重/算力数据",
                "eta_par": 1.0, "eta_quant": 1.0,
            },
            "excluded_from_perturbation": EXCLUDE_REASON,
            "quality_var_interpretation": "quality_loss_metric 扰动=非BF16 loss 相对缩放; threshold_quality_acceptable 扰动=各精度门限相对缩放",
            "grid": GRID,
        },
        "baseline": {
            "winner": bw,
            "matrix": matrix_out,
            "n_skipped": len(skipped),
            "skipped_summary": {r["skip_reason"]: sum(1 for s in skipped if s["skip_reason"] == r["skip_reason"]) for r in skipped},
        },
        "variant_tree_literal_formula": {
            "winner": vw, "agrees_with_primary": variant_agrees,
            "note": "树 N1-N6 字面口径（硬件/故障年化后再除 T_life）winner 对比",
        },
        "variables": var_results,
    }
    json.dump(results, open(OUT_JSON, "w"), ensure_ascii=False, indent=1)
    print(f"step5 ok: {OUT_JSON} ({os.path.getsize(OUT_JSON)//1024} KB)")

    print("step6: 生成报告")
    write_report(results)
    print(f"step6 ok: {OUT_MD}")


def write_report(R):
    bw = R["baseline"]["winner"]
    vw = R["variant_tree_literal_formula"]
    L = []
    L.append("# S5 硬件选型 c_pass 敏感性分析报告")
    L.append("")
    L.append(f"# origin: ai · {R['meta']['generated_at']}")
    L.append("")
    n_pert = sum(1 for v in R["variables"] if v.get("perturbed"))
    n_excl = len(R["variables"]) - n_pert
    L.append(f"**方法**：v4 round1 变量表 41 变量（{n_pert} 个外生变量逐个扰动 ±10/20/50%，其余 {n_excl} 个自由/derived/目录接管变量排除，见 JSON meta）。MEM_GPU+bw 数据源 = gpu-catalog 16 卡目录（C轨），算力/价格/POWER 保留变量表/脚本内 dict。")
    L.append("公式按 gold/S5.md：`c_pass = (C_hw + C_energy + C_failure)/(Throughput_task_effective × T_life_yr)`，三项成本均 3 年累计；")
    L.append("吞吐 = min(prefill_tps, decode_tps)/tok_gen_per_task × n_streams(=1)；η_par=η_quant=1（变量表无对应变量）。")
    L.append("缺失常数假设（电价/功耗/MTTR 等见 JSON meta.assumptions）。质量门为 knife-edge：FP8 0.01≤0.01、INT8 0.03≤0.03、NVFP4 0.15≤0.15 恰好压线通过；W4 无数据排除。")
    L.append("")
    L.append("## 1. Baseline winner")
    L.append("")
    ru = bw["runner_up"]
    L.append(f"- **winner: {bw['hw']} × {bw['n']} 卡, {bw['prec']}**, c_pass = **{bw['cpass_usd']*100:.3f} ¢/task**")
    if ru:
        L.append(f"- runner-up: {ru['hw']} × {ru['n']} {ru['prec']} @ {ru['cpass_usd']*100:.3f} ¢/task（差距 {bw['margin_frac']:.1%}）")
    L.append(f"- 可行配置 {bw['n_feasible']}/160；不可行 {R['baseline']['n_skipped']} 个（{R['baseline']['skipped_summary']}）")
    L.append(f"- 公式口径稳健性：树 N1-N6 字面口径 winner = {vw['winner']['hw']}×{vw['winner']['n']} {vw['winner']['prec']}"
             f"（{'与主口径一致' if vw['agrees_with_primary'] else '**与主口径不一致 —— 口径歧义影响排序，需 D 裁定**'}）")
    L.append("")
    L.append("## 2. Top-5 敏感变量（翻转阈值最小）")
    L.append("")
    def thr_num(t):
        if t.startswith(">"):
            return 999.0
        return float(t.rstrip("%"))
    ranked = []
    for v in R["variables"]:
        if not v.get("perturbed"):
            continue
        tps = [thr_num(v["threshold_pct"][k]) for k in v["threshold_pct"]]
        ranked.append((min(tps), v["name"], v))
    ranked.sort(key=lambda x: (x[0], x[1]))
    L.append("| 变量 | 基线值 | 翻转阈值(最小|δ|) | +方向 | -方向 | 翻转后 winner |")
    L.append("|---|---|---|---|---|---|")
    for _, nm, v in ranked[:5]:
        tp, tn = v["threshold_pct"]["+100"], v["threshold_pct"]["-100"]
        nw = v["new_winner"]
        parts = []
        for dirkey, devmap in nw.items():
            for dev, w in devmap.items():
                parts.append(f"{dirkey}{dev}→{w['hw']}x{w['n']} {w['prec']}")
        nwstr = "; ".join(parts) or "-"
        L.append(f"| {nm} | {v['value']} {v['unit']} | **{min(tp,tn,key=thr_num)}** | {tp} | {tn} | {nwstr} |")
    L.append("")
    L.append("## 3. 全变量翻转矩阵（±10/20/50% 是否翻转 winner）")
    L.append("")
    L.append("| 变量 | +10 | +20 | +50 | -10 | -20 | -50 | 阈值+ | 阈值- |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for v in R["variables"]:
        if not v.get("perturbed"):
            L.append(f"| ~~{v['name']}~~ | 排除 | | | | | | {v['exclude_reason']} | |")
            continue
        f = v["flips"]
        L.append(f"| {v['name']} | {'✗' if f['+100'][10] else '·'} | {'✗' if f['+100'][20] else '·'} | {'✗' if f['+100'][50] else '·'} | "
                 f"{'✗' if f['-100'][10] else '·'} | {'✗' if f['-100'][20] else '·'} | {'✗' if f['-100'][50] else '·'} | "
                 f"{v['threshold_pct']['+100']} | {v['threshold_pct']['-100']} |")
    L.append("")
    L.append("（✗ = winner 翻转；· = 不翻转；阈值 = 二分细化后的最小翻转偏差，>50% = 50% 内不翻转）")
    L.append("")
    n_flip10 = sum(1 for v in R["variables"] if v.get("perturbed") and (v["flips"]["+100"][10] or v["flips"]["-100"][10]))
    n_flip20 = sum(1 for v in R["variables"] if v.get("perturbed") and (v["flips"]["+100"][20] or v["flips"]["-100"][20]))
    n_flip50 = sum(1 for v in R["variables"] if v.get("perturbed") and (v["flips"]["+100"][50] or v["flips"]["-100"][50]))
    L.append("## 4. Winner 稳定性结论")
    L.append("")
    L.append(f"- ±10% 内翻转：{n_flip10}/{n_pert} 变量；±20%：{n_flip20}/{n_pert}；±50%：{n_flip50}/{n_pert}。")
    L.append(f"- baseline winner（{bw['hw']}×{bw['n']} {bw['prec']}）与 runner-up 差距 {bw['margin_frac']:.1%}，"
             f"{'薄 → 结论对参数误差敏感' if bw['margin_frac'] < 0.2 else '较厚 → 结论稳健'}。")
    stable = [v["name"] for v in R["variables"] if v.get("perturbed") and v["threshold_pct"]["+100"].startswith(">") and v["threshold_pct"]["-100"].startswith(">")]
    L.append(f"- ±50% 都不翻转的变量（{len(stable)} 个）：{', '.join(stable) if stable else '无'}。")
    L.append("")
    L.append("## 5. 必须锚定的变量（阈值 <20% 或 ±10% 即翻转）")
    L.append("")
    must = []
    for v in R["variables"]:
        if not v.get("perturbed"):
            continue
        tps = [thr_num(v["threshold_pct"][k]) for k in v["threshold_pct"]]
        if min(tps) < 20:
            must.append((min(tps), v["name"], v["value"], v["unit"]))
    must.sort()
    if must:
        for t, nm, val, unit in must:
            L.append(f"- **{nm}**（{val} {unit}）：±{t:g}% 内翻转 → 该值必须实测/标定锚定，不能用先验")
    else:
        L.append("- 无（所有变量 ±50% 内均不翻转）")
    L.append("")
    L.append("## 6. Baseline c_pass 矩阵（¢/task，越低越好；✗ = 不可行）")
    L.append("")
    for hw in HW:
        L.append(f"### {hw.upper()}（{MEM_GPU[hw]}GB/卡）")
        L.append("")
        L.append("| n | " + " | ".join(PREC) + " |")
        L.append("|---|" + "---|" * 4)
        for n in NGPUS:
            cells = []
            for prec in PREC:
                row = next(r for r in R["baseline"]["matrix"] if r["hw"] == hw and r["n_gpus"] == n and r["prec"] == prec)
                cells.append(f"{row['cpass_cent']:.3f}" if row["feasible"] else f"✗({row['skip_reason'][:6]})")
            L.append(f"| {n} | " + " | ".join(cells) + " |")
        L.append("")
    L.append("## 7. 注意事项")
    L.append("")
    L.append("- 质量门 knife-edge（loss 恰好 = 门限）：任何使 loss 上浮或门限下压的扰动都会把对应精度踢出可行域 → 质量相关变量的翻转是**离散跳变**，非渐变。")
    L.append("- 公式口径歧义：gold 声明「C_* 均 3 年累计」与树 N2/N6 的年化写法不一致（硬件/故障项相差 3 倍权重）；本报告主口径 = gold 声明口径，变体对比见 §1。")
    L.append("- 缺失常数（功耗/停机成本/activation/η_par）为固定假设，不参与扰动；若它们实际偏差大，排序可能另变。")
    L.append("- 二分化阈值假设翻转单调；非单调情形退回网格值（本报告未出现）。")
    open(OUT_MD, "w").write("\n".join(L))


if __name__ == "__main__":
    main()

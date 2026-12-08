#!/usr/bin/env python3
"""自检 v2: B (candidates 覆盖率 48/48) + C (目录数字一致性 + 推导复算, 按 v2 模型).
v2 修正 (对应 A1+A2): 批处理带宽模型 (W + n*KV_s), KV 按精度档 (46层/16头/128维),
显存随 n_max (权重 + 前缀KV 1份 + n_max*每流KV + 工作区), prefill 补 Attention FLOPs,
INT4=W4A16 (tops: nvfp4 有值卡否则 int8/2), p 按精度档, 成本 /n_max/3600, 折旧 3 年,
缺数据未参评 口径 (price_usd=null 或 int8_tops=null)."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/gpu-catalog"

def load_cards():
    cards = []
    for f in ("catalog-nvidia.json", "catalog-amd-apple.json"):
        with open(os.path.join(CAT, f), encoding="utf-8") as fh:
            cards += json.load(fh)["cards"]
    return cards

def main():
    cards = load_cards()
    with open(os.path.join(HERE, "out", "candidates.json"), encoding="utf-8") as fh:
        cand = json.load(fh)
    rows = cand["rows"]
    P = cand["meta"]["params"]
    kvb = cand["meta"]["kv_bytes_per_token"]
    errors = []

    # ---- B: 覆盖率 ----
    combos = {(c["model"], q) for c in cards for q in ("FP16", "INT8", "INT4")}
    got = {(r["card"], r["quant"]) for r in rows}
    if len(cards) != 16:
        errors.append(f"目录卡数={len(cards)} != 16")
    if len(rows) != 48:
        errors.append(f"rows={len(rows)} != 48")
    missing = combos - got
    extra = got - combos
    if missing:
        errors.append(f"missing combos: {missing}")
    if extra:
        errors.append(f"extra combos: {missing if False else extra}")
    for r in rows:
        if r["feasible"] and ("cost_per_task_usd" not in r or r["cost_per_task_usd"] is None):
            errors.append(f"feasible 行无成本数值: {r['card']}/{r['quant']}")
        if not r["feasible"] and "reason" not in r:
            errors.append(f"不可行/缺数据行无理由: {r['card']}/{r['quant']}")
        if r["status"] == "缺数据未参评" and r["feasible"]:
            errors.append(f"缺数据行标可行: {r['card']}/{r['quant']}")

    # ---- C: 目录数字一致性 + 推导复算 (独立重算, 不 import compute.evaluate) ----
    by_model = {c["model"]: c for c in cards}
    BPS = {"FP16": 2.0, "INT8": 1.0, "INT4": 0.5}
    for r in rows:
        c = by_model[r["card"]]
        if r.get("price_usd") != c.get("price_usd"):
            errors.append(f"price 不一致 {r['card']}: {r.get('price_usd')} vs catalog {c.get('price_usd')}")
        q = r["quant"]
        # tops 口径复算
        if q == "FP16":
            expect_tops = (c["int8_tops"] / 2) if c.get("int8_tops") is not None else None
        elif q == "INT8":
            expect_tops = c.get("int8_tops")
        else:
            # v6: INT4=W4A16 口径统一 int8/2 (撤销 nvfp4 例外)
            expect_tops = (c["int8_tops"] / 2) if c.get("int8_tops") is not None else None
        if not r["feasible"]:
            # 缺数据口径与目录字段一致
            reason = r["reason"]
            if "price_usd=null" in reason and c["price_usd"] is not None:
                errors.append(f"价格理由与目录矛盾: {r['card']}")
            if "算力字段" in reason and expect_tops is not None:
                errors.append(f"算力理由与目录矛盾: {r['card']}/{q} (expect_tops={expect_tops})")
            if "显存不足" in reason:
                bps = BPS[q]
                need = (P["params_b"] * bps + P["tok_hit"] * kvb[q] + (P["tok_new"] + P["tok_out"]) * kvb[q]
                        + P["workspace_gb"] * 1e9) / 1e9
                if need <= c["vram_gb"]:
                    errors.append(f"显存理由与目录矛盾: {r['card']}/{q} 需 {need:.2f} <= {c['vram_gb']}")
            if "速度不足" in reason:
                bps = BPS[q]
                tok_s_1 = P["eta_bw"] * c["vram_bw_tbps"] * 1e12 / (P["params_b"] * bps + P["tok_hit"] * kvb[q] + (P["tok_new"] + P["tok_out"]) * kvb[q])
                if tok_s_1 >= P["min_tok_s"]:
                    errors.append(f"速度理由与目录矛盾: {r['card']}/{q} 单流 {tok_s_1:.1f} >= {P['min_tok_s']}")
            continue
        # 可行行: 全链复算
        bps = r["bps"]
        if abs(bps - BPS[q]) > 1e-9:
            errors.append(f"bps 不符 {r['card']}/{q}: {bps} vs {BPS[q]}")
        weight_gb = P["params_b"] * bps / 1e9
        if abs(weight_gb - r["weight_gb"]) > 0.01:
            errors.append(f"weight_gb 复算不符 {r['card']}/{q}: {weight_gb} vs {r['weight_gb']}")
        kv_prefix_gb = P["tok_hit"] * kvb[q] / 1e9
        if abs(kv_prefix_gb - r["kv_prefix_gb"]) > 0.01:
            errors.append(f"kv_prefix_gb 复算不符 {r['card']}/{q}: {kv_prefix_gb} vs {r['kv_prefix_gb']}")
        kv_stream_gb = (P["tok_new"] + P["tok_out"]) * kvb[q] / 1e9
        if abs(kv_stream_gb - r["kv_stream_gb"]) > 0.01:
            errors.append(f"kv_stream_gb 复算不符 {r['card']}/{q}: {kv_stream_gb} vs {r['kv_stream_gb']}")
        if abs(expect_tops - r["tops_used"]) > 1e-6:
            errors.append(f"tops 不一致 {r['card']}/{q}: {expect_tops} vs {r['tops_used']}")
        bw_bytes = P["eta_bw"] * c["vram_bw_tbps"] * 1e12  # v6: 有效带宽
        w_bytes = P["params_b"] * bps
        kv_s_bytes = (P["tok_new"] + P["tok_out"]) * kvb[q]
        n_speed = int(max(0, (bw_bytes // P["min_tok_s"] - w_bytes - P["tok_hit"] * kvb[q]) // kv_s_bytes))
        n_vram = int((c["vram_gb"] * 1e9 - w_bytes - P["tok_hit"] * kvb[q] - P["workspace_gb"] * 1e9) // kv_s_bytes)
        n_max = max(0, min(n_speed, n_vram))
        if n_max != r["n_max"]:
            errors.append(f"n_max 复算不符 {r['card']}/{q}: {n_max} vs {r['n_max']}")
        tok_s = bw_bytes / (w_bytes + P["tok_hit"] * kvb[q] + n_max * kv_s_bytes)
        if abs(tok_s - r["tok_s_single"]) / tok_s > 0.01:
            errors.append(f"tok_s 复算不符 {r['card']}/{q}: {tok_s} vs {r['tok_s_single']}")
        vram_need_gb = (w_bytes + P["tok_hit"] * kvb[q] + n_max * kv_s_bytes + P["workspace_gb"] * 1e9) / 1e9
        if vram_need_gb > c["vram_gb"] + 1e-6:
            errors.append(f"显存判据错误: {r['card']}/{q} 标可行但需 {vram_need_gb:.2f}GB > {c['vram_gb']}GB")
        if abs(vram_need_gb - r["vram_need_gb"]) > 0.01:
            errors.append(f"vram_need 复算不符 {r['card']}/{q}: {vram_need_gb:.2f} vs {r['vram_need_gb']}")
        # prefill (Linear + Attention)
        flops = 2 * P["params_b"] * P["tok_new"] + 4 * P["n_layers"] * P["n_heads"] * P["head_dim"] * P["tok_new"] * (P["tok_hit"] + P["tok_new"] / 2)
        if abs(flops - cand["meta"]["prefill_flops"]) > 1e-6:
            errors.append(f"prefill_flops meta 不符: {flops} vs {cand['meta']['prefill_flops']}")
        t_prefill = flops / (r["tops_used"] * 1e12)
        # 容差: 绝对 0.001s (candidates 存 3 位小数) 或相对 1%
        if abs(t_prefill - r["t_prefill_s"]) > max(0.001, 0.01 * t_prefill):
            errors.append(f"t_prefill 复算不符 {r['card']}/{q}: {t_prefill} vs {r['t_prefill_s']}")
        p = P["pass_rate"][q]
        if p != r["p"]:
            errors.append(f"p 不符 {r['card']}/{q}: {p} vs {r['p']}")
        t_decode = P["tok_out"] / tok_s / p
        if abs(t_decode - r["t_decode_s"]) / t_decode > 0.01:
            errors.append(f"t_decode 复算不符 {r['card']}/{q}: {t_decode} vs {r['t_decode_s']}")
        t_attempt = t_prefill + t_decode
        if abs(t_attempt - r["t_attempt_s"]) / t_attempt > 0.01:
            errors.append(f"t_attempt 复算不符 {r['card']}/{q}: {t_attempt} vs {r['t_attempt_s']}")
        life_h = P["util_life_years"] * 8760 * P["util_frac"]
        dep = c["price_usd"] / life_h
        ele = (c["tdp_w"] or 0) / 1000 * P["price_kwh_usd"]
        # v6 (arena 审计 #1): prefill per-task 不摊薄, 只 decode 按 n_max 摊
        cost = (t_prefill + t_decode / n_max) * (dep + ele) / 3600
        if abs(cost - r["cost_per_task_usd"]) / cost > 0.01:
            errors.append(f"cost 复算不符 {r['card']}/{q}: {cost} vs {r['cost_per_task_usd']}")

    # ---- run-formulas 与 tree 一致性 ----
    with open(os.path.join(HERE, "out", "run-formulas.json"), encoding="utf-8") as fh:
        rf = json.load(fh)["formulas"]
    with open(os.path.join(HERE, "out", "tree.json"), encoding="utf-8") as fh:
        tree = json.load(fh)
    tids = {n["id"] for n in tree["nodes"]}
    if set(rf) != tids:
        errors.append(f"run-formulas 节点集 != tree 节点集: {set(rf) ^ tids}")
    for n in tree["nodes"]:
        if n["formula"] != rf[n["id"]]:
            errors.append(f"tree/run-formulas 公式文本不一致: {n['id']}")

    if errors:
        print("FAIL")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    n_feas = sum(1 for r in rows if r["feasible"])
    n_miss = sum(1 for r in rows if r["status"] == "缺数据未参评")
    print(f"PASS: 48/48 覆盖, {n_feas} 可行行全链独立复算一致 (weight/kv/tops/n_max/tok_s/vram/prefill+attn/t_decode/cost), "
          f"{n_miss} 缺数据未参评 理由与目录字段一致, run-formulas/tree 节点集+文本一致")

if __name__ == "__main__":
    main()

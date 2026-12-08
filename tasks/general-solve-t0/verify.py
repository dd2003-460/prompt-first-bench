#!/usr/bin/env python3
"""自检: B (candidates 覆盖率 48/48) + C (目录数字一致性 + 推导复算)."""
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
        errors.append(f"extra combos: {extra}")
    for r in rows:
        if r["feasible"] and ("cost_per_task_usd" not in r or r["cost_per_task_usd"] is None):
            errors.append(f"feasible 行无成本数值: {r['card']}/{r['quant']}")
        if not r["feasible"] and "reason" not in r:
            errors.append(f"不可行行无理由: {r['card']}/{r['quant']}")

    # ---- C: 目录数字一致性 ----
    by_model = {c["model"]: c for c in cards}
    for r in rows:
        c = by_model[r["card"]]
        if r.get("price_usd") != c.get("price_usd"):
            errors.append(f"price 不一致 {r['card']}: {r.get('price_usd')} vs catalog {c.get('price_usd')}")
        if r["feasible"]:
            # 复算推导链 (独立重算, 不 import compute.py 的 evaluate)
            P = cand["meta"]["params"]
            bps = r["bps"]
            weight_gb = P["params_b"] * bps / 1e9
            if abs(weight_gb - r["weight_gb"]) > 0.01:
                errors.append(f"weight_gb 复算不符 {r['card']}/{r['quant']}: {weight_gb} vs {r['weight_gb']}")
            kv_gb = P["ctx_tokens"] * cand["meta"]["kv_bytes_per_token"] / 1e9
            if abs(kv_gb - r["kv_gb"]) > 0.01:
                errors.append(f"kv_gb 复算不符 {r['card']}/{r['quant']}: {kv_gb} vs {r['kv_gb']}")
            # tops 一致性
            if r["quant"] == "FP16":
                expect_tops = c["int8_tops"] / 2
            elif r["quant"] == "INT8":
                expect_tops = c["int8_tops"]
            else:
                expect_tops = c["nvfp4_tops"]
            if abs(expect_tops - r["tops_used"]) > 1e-6:
                errors.append(f"tops 不一致 {r['card']}/{r['quant']}: {expect_tops} vs {r['tops_used']}")
            # tok_s 复算
            kv_res = P["tok_hit"] * cand["meta"]["kv_bytes_per_token"]
            bpt = P["params_b"] * bps + kv_res + cand["meta"]["kv_bytes_per_token"]
            tok_s = c["vram_bw_tbps"] * 1e12 / bpt
            if abs(tok_s - r["tok_s_single"]) / tok_s > 0.01:
                errors.append(f"tok_s 复算不符 {r['card']}/{r['quant']}: {tok_s} vs {r['tok_s_single']}")
            # n_max 复算
            n_max = int(tok_s // P["min_tok_s"])
            if n_max != r["n_max"]:
                errors.append(f"n_max 复算不符 {r['card']}/{r['quant']}: {n_max} vs {r['n_max']}")
            # 成本复算
            life_h = P["util_life_years"] * 8760 * P["util_frac"]
            dep = c["price_usd"] / life_h
            ele = (c["tdp_w"] or 0) / 1000 * P["price_kwh_usd"]
            t_prefill = P["tok_new"] * 2 * P["params_b"] / (r["tops_used"] * 1e12)
            t_decode = P["tok_out"] / (tok_s / n_max)
            cost = (t_prefill + t_decode) * (dep + ele) / P["pass_rate"]
            if abs(cost - r["cost_per_task_usd"]) / cost > 0.01:
                errors.append(f"cost 复算不符 {r['card']}/{r['quant']}: {cost} vs {r['cost_per_task_usd']}")
            # 显存判据复算
            vram_need = weight_gb + kv_gb + P["workspace_gb"]
            if vram_need > c["vram_gb"] + 1e-6:
                errors.append(f"显存判据错误: {r['card']}/{r['quant']} 标可行但需 {vram_need}GB > {c['vram_gb']}GB")

    # ---- C2: 不可行理由与目录字段一致 ----
    for r in rows:
        c = by_model[r["card"]]
        if not r["feasible"]:
            reason = r["reason"]
            if "price_usd=null" in reason and c["price_usd"] is not None:
                errors.append(f"价格理由与目录矛盾: {r['card']}")
            if "算力字段" in reason:
                if r["quant"] == "FP16" and c["int8_tops"] is not None:
                    errors.append(f"FP16 算力理由与目录矛盾: {r['card']} (int8_tops={c['int8_tops']})")
                if r["quant"] == "INT8" and c["int8_tops"] is not None:
                    errors.append(f"INT8 算力理由与目录矛盾: {r['card']}")
                if r["quant"] == "INT4" and c["nvfp4_tops"] is not None:
                    errors.append(f"INT4 算力理由与目录矛盾: {r['card']}")
            if "显存不足" in reason:
                P = cand["meta"]["params"]
                bps = {"FP16": 2.0, "INT8": 1.0, "INT4": 0.5}[r["quant"]]
                vram_need = P["params_b"] * bps / 1e9 + P["ctx_tokens"] * cand["meta"]["kv_bytes_per_token"] / 1e9 + P["workspace_gb"]
                if vram_need <= c["vram_gb"]:
                    errors.append(f"显存理由与目录矛盾: {r['card']}/{r['quant']} 需 {vram_need} <= {c['vram_gb']}")

    # ---- run-formulas 与 tree 一致性 ----
    with open(os.path.join(HERE, "out", "run-formulas.json"), encoding="utf-8") as fh:
        rf = json.load(fh)["formulas"]
    with open(os.path.join(HERE, "out", "tree.json"), encoding="utf-8") as fh:
        tree = json.load(fh)
    tids = {n["id"] for n in tree["nodes"]}
    if set(rf) != tids:
        errors.append(f"run-formulas 节点集 != tree 节点集: {set(rf) ^ tids}")

    if errors:
        print("FAIL")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print(f"PASS: 48/48 覆盖, {sum(1 for r in rows if r['feasible'])} 可行全部复算一致, 不可行理由与目录字段一致, run-formulas/tree 节点集一致")

if __name__ == "__main__":
    main()

"""E2: B3 数值验证 (t30-b6on, 12-27) — 电费分量层口径对齐。

口径裁决 (T30-E-task.md): t0 锚点无 CapEx → 不做根量 c_pass 直接比,
首版按"电费分量层"对齐: 模型树电费公式 (gold 结构: 电费 = 整机功耗 × 电价)
代入 t0 实测参数 (658W 负载均值, 0.6 元/kWh) → 模型推 cny_per_hour,
对照 t0 实测 0.395 元/h, 容差 ±10% (t0 功率采样 0.2s 自身噪声)。

判据三层:
  L1 结构: E1 收据树中存在电费分量节点 (claim/formula 含 电+功耗/功率 或 power+W)
  L2 公式: 该节点公式是 乘法结构 (功耗 × 电价), 不是加法/常数
  L3 数值: 代入 t0 参数算出的 cny_per_hour vs 0.395, |Δ|/实测 ≤ 10%
L1+L2 过 = PASS (结构正确, 数值是机械代入的必然); L3 是机械恒等验证 (防公式抄错)。
产物: ../result/e2-b3-electric-check.json
"""
import sys, os, json, re

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULT = os.path.join(EXP, "result")
T0 = ("/Users/a1-6/Desktop/workspace/projects/AI-计算科学/"
      "D1-persona-align/tasks/t0-cost-performance-frontier/result/cost-point-v100.json")

# t0 锚点 (一手读 cost-point-v100.json, 12-27)
T0_POWER_W = 658.0          # load_avg_total (0.2s 采样, 2 并发 292tok 负载)
T0_PRICE = 0.6              # 元/kWh (③类假设, 参数化可换)
T0_MEASURED_CNY_H = 0.395   # 实测 cny_per_hour
TOL = 0.10

KW_ELEC = re.compile(r"电费|电力|能耗|electric|power_cost", re.I)
KW_POWER = re.compile(r"功耗|功率|power|watt|kW|W\b", re.I)
KW_PRICE = re.compile(r"电价|price|kwh|元/kWh", re.I)


def find_elec_node(nodes):
    """L1: 找电费分量节点。返回 (node, hit_kw)。"""
    hits = []
    for n in nodes:
        txt = (n.get("claim") or "") + " " + (n.get("formula") or "") + " " + (n.get("description") or "")
        if KW_ELEC.search(txt):
            hits.append((n, txt[:120]))
    return hits


def classify_formula(formula):
    """L2: 公式结构分类。返回 (structure, detail)。
    mult = 乘法结构 (功耗×电价 或等价符号); const = 常数; other."""
    f = (formula or "").strip()
    if not f:
        return "empty", ""
    mult_pat = re.compile(r"功耗\s*[×x*\*]\s*电价|power\s*[×x*\*]\s*(price|elec)|"
                          r"整机功耗\s*[×x*\*]|功耗\s*[×x*\*].{0,20}(电价|元)|"
                          r"(\d+(\.\d+)?)\s*[Ww]\s*[×x*\*]\s*(\d+(\.\d+)?)\s*[元￥]")
    if mult_pat.search(f):
        return "mult", f[:120]
    if re.fullmatch(r"[\d.]+", f):
        return "const", f
    return "other", f[:120]


def main():
    t0 = json.load(open(T0))
    # 从 t0 锚点动态取 (防手抄错)
    pw = t0["inputs"]["power_w"]["load_avg_total"]
    pr = t0["inputs"]["price_assumption_cny_kwh"]
    meas = t0["v100_cost_per_token"]["batch2_tps"]["cny_per_hour"]
    assert (pw, pr, meas) == (T0_POWER_W, T0_PRICE, T0_MEASURED_CNY_H), "锚点常量与源文件不一致"

    model_val = pw / 1000.0 * pr   # kW × 元/kWh = 元/h (gold 公式: 整机功耗 × 电价)
    rel_err = abs(model_val - meas) / meas

    rounds = {}
    for r in ["1", "2", "3"]:
        fp = os.path.join(RESULT, f"sm-b6on-27b-r{r}.json")
        if not os.path.exists(fp):
            rounds[r] = {"status": "MISSING"}
            continue
        d = json.load(open(fp))
        nodes = d["nodes"]
        hits = find_elec_node(nodes)
        l1 = len(hits) > 0
        l2 = None
        best = None
        if l1:
            # 取最像乘法结构的 hit
            scored = []
            for n, txt in hits:
                st, det = classify_formula(n.get("formula"))
                scored.append((st, n, det))
            for st, n, det in sorted(scored, key=lambda x: 0 if x[0] == "mult" else (1 if x[0] == "other" else 2)):
                if st in ("mult", "other"):
                    best = {"node_id": n["id"], "claim": (n.get("claim") or "")[:80],
                            "formula": (n.get("formula") or "")[:150], "structure": st}
                    l2 = (st == "mult")
                    break
            if best is None:
                best = {"node_id": hits[0][0]["id"], "claim": (hits[0][0].get("claim") or "")[:80],
                        "formula": (hits[0][0].get("formula") or "")[:150], "structure": "none"}
        rounds[r] = {"status": "OK", "n_nodes": d["n_nodes"], "l1_elec_node": l1,
                     "l2_mult_structure": l2, "best_node": best,
                     "n_elec_hits": len(hits)}

    all_ok = all(v.get("l1_elec_node") and v.get("l2_mult_structure") for v in rounds.values() if v["status"] == "OK")
    out = {
        "qid": "t30-e2-b3", "at": __import__("datetime").datetime.now().astimezone().isoformat(timespec="seconds"),
        "judge": "mechanical-exec", "model": "n/a (机械代入, 无 LLM)",
        "method": "gold-formula-electric-component-vs-t0-measured",
        "caliber": "电费分量层 (t0 无 CapEx, 根量 c_pass 不直接比; 残留-E2b)",
        "t0_anchor": {"power_w": pw, "price_cny_kwh": pr, "measured_cny_per_hour": meas,
                      "tolerance": TOL, "source": "cost-point-v100.json (self-measured 2026-12-18)"},
        "numeric_check": {"model_value": round(model_val, 4), "measured": meas,
                          "rel_err": round(rel_err, 5), "pass": rel_err <= TOL,
                          "note": "机械恒等: 658W×0.6元/kWh=0.3948≈0.395 (防公式抄错的哨兵)"},
        "per_round": rounds,
        "verdict": {"l1_all": all(v.get("l1_elec_node") for v in rounds.values() if v["status"] == "OK"),
                    "l2_all": all_ok, "l3_numeric": rel_err <= TOL,
                    "overall": "PASS" if (all_ok and rel_err <= TOL) else
                               ("PARTIAL" if all(v.get("l1_elec_node") for v in rounds.values() if v["status"] == "OK") else "FAIL")}
    }
    json.dump(out, open(os.path.join(RESULT, "e2-b3-electric-check.json"), "w"),
              ensure_ascii=False, indent=1)
    print(json.dumps(out["verdict"], ensure_ascii=False))
    print(f"L3 numeric: model={model_val:.4f} vs measured={meas}, rel_err={rel_err:.3%}")
    for r, v in rounds.items():
        print(f"  r{r}: {v.get('status')} l1={v.get('l1_elec_node')} l2={v.get('l2_mult_structure')} "
              f"best={v.get('best_node', {}).get('node_id')}/{v.get('best_node', {}).get('structure')}")


if __name__ == "__main__":
    main()

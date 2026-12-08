#!/usr/bin/env python3
"""敏感性分析: 排名对 p / 电价 / 折旧年限 / KV 量化 / 工作区余量 的稳定性."""
import json, os
from compute import load_cards, evaluate, PARAMS

HERE = os.path.dirname(os.path.abspath(__file__))

def ranking(**over):
    P = dict(PARAMS)
    P.update(over)
    rows = []
    for card in load_cards():
        for quant in ("FP16", "INT8", "INT4"):
            ok, info = evaluate(card, quant, P)
            if ok:
                rows.append((card["model"], quant, info["cost_per_task_usd"], info["n_max"]))
    rows.sort(key=lambda r: r[2])
    return rows

base = ranking()
print("BASE:", [(r[0], r[1], round(r[2], 4)) for r in base[:3]])
cases = [
    ("p=0.5", dict(pass_rate=0.5)),
    ("p=0.95", dict(pass_rate=0.95)),
    ("电价=0.10", dict(price_kwh_usd=0.10)),
    ("电价=0.30", dict(price_kwh_usd=0.30)),
    ("折旧=3y", dict(util_life_years=3)),
    ("折旧=10y", dict(util_life_years=10)),
    ("KV-FP16(kv_quant=2)", dict(kv_quant_bytes=2)),
    ("workspace=0.5GB", dict(workspace_gb=0.5)),
    ("workspace=5GB", dict(workspace_gb=5.0)),
]
for name, over in cases:
    r = ranking(**over)
    top3 = [(x[0], x[1]) for x in r[:3]]
    base_top3 = [(x[0], x[1]) for x in base[:3]]
    flag = "SAME-TOP3" if top3 == base_top3 else f"CHANGED -> {top3}"
    # top1 翻转检查
    print(f"{name:22s} top1={r[0][0]}/{r[0][1]} {r[0][2]:.4f}  {flag}")

# 电价翻转阈值: A100-FP16 vs L40S-INT8
# cost = t_att*(price/L + tdp/1000*ce)/p ; 求 ce 使两者相等
import compute as C
def cost(card_model, quant, ce, P=PARAMS):
    card = next(c for c in load_cards() if c["model"] == card_model)
    ok, info = evaluate(card, quant, {**P, "price_kwh_usd": ce})
    return info["cost_per_task_usd"] if ok else None

lo, hi = 0.0, 10.0
for _ in range(60):
    mid = (lo + hi) / 2
    if cost("NVIDIA A100 SXM4 80 GB", "FP16", mid) < cost("NVIDIA L40S", "INT8", mid):
        lo = mid
    else:
        hi = mid
print(f"电价翻转阈值 A100-FP16 vs L40S-INT8: ce* = {mid:.4f} $/kWh")

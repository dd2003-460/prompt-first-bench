#!/usr/bin/env python3
"""敏感性分析 v2: 排名对 p / 电价 / 折旧年限 / KV 量化 / 工作区余量 的稳定性.
v2: pass_rate 为按精度档的 dict; 新增 全档同 p 对照 与 top1 翻转阈值 (B200-INT8 vs B200-INT4)."""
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
print("BASE:", [(r[0], r[1], round(r[2], 6)) for r in base[:3]])
cases = [
    ("p全档=0.5", dict(pass_rate={"FP16": 0.5, "INT8": 0.5, "INT4": 0.5})),
    ("p全档=0.95", dict(pass_rate={"FP16": 0.95, "INT8": 0.95, "INT4": 0.95})),
    ("p全档同=0.8(对照)", dict(pass_rate={"FP16": 0.8, "INT8": 0.8, "INT4": 0.8})),
    ("电价=0.10", dict(price_kwh_usd=0.10)),
    ("电价=0.30", dict(price_kwh_usd=0.30)),
    ("折旧=5y", dict(util_life_years=5)),
    ("折旧=10y", dict(util_life_years=10)),
    ("KV全档FP16(kv_bytes=2)", dict(kv_bytes_override=2)),
    ("workspace=0.5GB", dict(workspace_gb=0.5)),
    ("workspace=5GB", dict(workspace_gb=5.0)),
]
for name, over in cases:
    r = ranking(**over)
    top3 = [(x[0], x[1]) for x in r[:3]]
    base_top3 = [(x[0], x[1]) for x in base[:3]]
    flag = "SAME-TOP3" if top3 == base_top3 else f"CHANGED -> {top3}"
    print(f"{name:26s} top1={r[0][0]}/{r[0][1]} {r[0][2]:.6f}  {flag}")

# top1 翻转阈值: B200-INT8 (p=0.8) vs B200-INT4 (p=0.6), 扫电价
import compute as C
def cost(card_model, quant, ce, P=PARAMS):
    card = next(c for c in load_cards() if c["model"] == card_model)
    ok, info = evaluate(card, quant, {**P, "price_kwh_usd": ce})
    return info["cost_per_task_usd"] if ok else None

lo, hi = 0.0, 10.0
for _ in range(60):
    mid = (lo + hi) / 2
    if cost("NVIDIA B200 SXM6", "INT8", mid) < cost("NVIDIA B200 SXM6", "INT4", mid):
        lo = mid
    else:
        hi = mid
print(f"电价翻转阈值 B200-INT8 vs B200-INT4: ce* = {mid:.4f} $/kWh")

# p 翻转阈值: B200-INT4 的 p 降到多少会输给 B200-INT8 (固定基准电价)
lo, hi = 0.01, 1.0
for _ in range(60):
    mid = (lo + hi) / 2
    P4 = {**PARAMS, "pass_rate": {"FP16": 0.8, "INT8": 0.8, "INT4": mid}}
    c8 = cost("NVIDIA B200 SXM6", "INT8", 0.15)
    c4 = cost("NVIDIA B200 SXM6", "INT4", 0.15, P4)
    if c4 < c8:
        lo = mid
    else:
        hi = mid
print(f"p 翻转阈值: B200-INT4 的 p 低于 p* = {mid:.4f} 时 top1 让位 B200-INT8")

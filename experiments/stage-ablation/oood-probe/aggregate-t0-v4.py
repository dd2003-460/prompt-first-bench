#!/usr/bin/env python3
"""T0 判分聚合：10 runs（5 臂 × 2 轮）× gold 树的覆盖分布 + 扰动敏感性分类。

用法: aggregate-t0-v4.py [v4|v5]   (默认 v4)
  v4 = 36 节点尺子（第五刀后）, v5 = 44 节点尺子（第六刀后, .6/.8/.9 切分）
输入: sm-t0-{bare,closure,r5a,r5c,r5e}-r{1,2}-pernode-v{4,5}.json
口径:
  - 覆盖 = hit/N（同尺子: 一批内所有 run 用同一 gold 版本）
  - 扰动敏感性（D 2026-12-01 定义, 复用 aggregate-n5-hitrates-v2 通用分类）:
      h=N STABLE_HIT / h=0 STABLE_MISS / 0<h<N FLIPPER
  - 主计分轴 = 前沿区命中率（2026-12-01 D 批评落地: 总分轴被饱和层撑分, 无臂间分辨力）
  - 噪声地板参照: noisefloor/summary.json 中位 coverage Δ=0.054（±0.05 内跨 run 差不算信号）
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else "v4"
# 敏感性剔除: measurement 类节点判官口径偏宽（2026-12-01 v5 抽检: .8.3 泛谈即 hit,
# .6.2 通用安全系数冒充 η_gather 即 hit）。聚合时含/不含两套前沿区命中率对照,
# 防偏宽节点稀释臂间差。
EXCLUDE = {"N-3.2.6.2", "N-3.2.8.3"}
ARMS = ["bare", "closure", "r5a", "r5c", "r5e"]
NEW_NODES = {
    "v4": ["N-3.2.5", "N-3.2.6", "N-3.2.7", "N-3.2.8", "N-3.2.9"],
    "v5": ["N-3.2.6.1", "N-3.2.6.2", "N-3.2.7", "N-3.2.8.1", "N-3.2.8.2",
           "N-3.2.8.3", "N-3.2.9.1", "N-3.2.9.2", "N-3.2.9.3"],
}[VER]

runs = {}
judge_err = {}  # run -> [gold_ids] 判官故障节点（不计入分母, 2026-12-01: 旧代码 JUDGE_ERROR 无重试直接计 miss）
for arm in ARMS:
    for rep in (1, 2):
        p = f"{BASE}/sm-t0-{arm}-r{rep}-pernode-{VER}.json"
        if not os.path.exists(p):
            print(f"MISSING {p}")
            continue
        d = json.load(open(p))
        runs[f"{arm}-r{rep}"] = {v["gold_id"]: v["hit"] for v in d["verdicts"]}
        errs = [v["gold_id"] for v in d["verdicts"]
                if str(v.get("reason", "")).startswith("JUDGE_ERROR")]
        if errs:
            judge_err[f"{arm}-r{rep}"] = errs

if not runs:
    raise SystemExit(f"no {VER} files found")

gold_ids = sorted(set().union(*[set(r) for r in runs.values()]),
                  key=lambda s: [int(x) for x in s.split("-")[1].split(".")])
n_runs = len(runs)

print(f"# T0 {VER} 聚合（{n_runs} runs × {len(gold_ids)} gold 节点）\n")
print("| gold 节点 | h/" + str(n_runs) + " | 分类 | 命中臂 |")
print("|---|---|---|---|")
rows = []
for g in gold_ids:
    hs = [r[g] for r in runs.values()]
    h = sum(hs)
    cls = "STABLE_HIT" if h == n_runs else ("STABLE_MISS" if h == 0 else "FLIPPER")
    arms_hit = sorted({k.split("-r")[0] for k, r in runs.items() if r[g]})
    mark = " ★新" if g in NEW_NODES else ""
    rows.append((g, h, cls, arms_hit))
    print(f"| {g}{mark} | {h}/{n_runs} | {cls} | {','.join(arms_hit) or '-'} |")

print(f"\n## 臂级覆盖（总）")
for arm in ARMS:
    covs = []
    for rep in (1, 2):
        k = f"{arm}-r{rep}"
        if k in runs:
            errs = set(judge_err.get(k, []))
            valid = {g: h for g, h in runs[k].items() if g not in errs}
            covs.append((sum(valid.values()) / len(valid), len(errs)))
    if covs:
        means = [c[0] for c in covs]
        errs_tot = sum(c[1] for c in covs)
        tag = f"  [JUDGE_ERROR 剔除 {errs_tot} 节点]" if errs_tot else ""
        vals = " / ".join(f"{c[0]:.3f}" for c in covs)
        print(f"- {arm}: {vals}  (mean {sum(means)/len(means):.3f}){tag}")

# 2026-12-01 D 批评落地：总分轴无臂间分辨力（L1 饱和撑分），主计分轴 = 前沿区命中率。
# 前沿区 = 非饱和节点（h<n_runs）；饱和节点（STABLE_HIT）降级 sanity check 不参与排序。
saturated = {g for g, h, cls, _ in rows if cls == "STABLE_HIT"}
frontier = [g for g in gold_ids if g not in saturated]
print(f"\n## 前沿区命中率（主计分轴, 前沿区 {len(frontier)}/{len(gold_ids)} 节点, 饱和 {len(saturated)} 节点降级 sanity）")
for arm in ARMS:
    fcovs = []
    for rep in (1, 2):
        k = f"{arm}-r{rep}"
        if k in runs:
            errs = set(judge_err.get(k, []))
            fv = [runs[k][g] for g in frontier if g not in errs]
            fcovs.append(sum(fv) / len(fv) if fv else float("nan"))
    if fcovs:
        fvals = " / ".join(f"{c:.3f}" for c in fcovs)
        print(f"- {arm}: {fvals}  (mean {sum(fcovs)/len(fcovs):.3f})")

# 敏感性: 剔除 measurement 偏宽节点后的前沿区命中率（对照用, 主口径仍是上面全量）
frontier_x = [g for g in frontier if g not in EXCLUDE]
print(f"\n## 前沿区命中率（敏感性: 剔除 {sorted(EXCLUDE)} 后 {len(frontier_x)} 节点）")
for arm in ARMS:
    fcovs = []
    for rep in (1, 2):
        k = f"{arm}-r{rep}"
        if k in runs:
            errs = set(judge_err.get(k, []))
            fv = [runs[k][g] for g in frontier_x if g not in errs]
            fcovs.append(sum(fv) / len(fv) if fv else float("nan"))
    if fcovs:
        fvals = " / ".join(f"{c:.3f}" for c in fcovs)
        print(f"- {arm}: {fvals}  (mean {sum(fcovs)/len(fcovs):.3f})")

print(f"\n## 本版新增节点命中")
for g, h, cls, arms_hit in rows:
    if g in NEW_NODES:
        print(f"- {g}: {h}/{n_runs} {cls}  臂={arms_hit or '无'}")

flippers = [r for r in rows if r[2] == "FLIPPER"]
stable_miss = [r for r in rows if r[2] == "STABLE_MISS"]
print(f"\nflip_rate = {len(flippers)}/{len(gold_ids)} = {len(flippers)/len(gold_ids):.3f}")
print(f"STABLE_MISS 节点: {[r[0] for r in stable_miss]}")

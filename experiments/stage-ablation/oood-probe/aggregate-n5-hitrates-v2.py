#!/usr/bin/env python3
"""n=5 节点级命中率聚合 v2 — 消费 pernode-v2 判官输出 + 执行 P-coverage-dilution 判决协议。

STATUS 2026-12-01: 通用分类逻辑 VALID（h=5 STABLE_HIT / h=0 STABLE_MISS / 0<h<5 FLIPPER
= D 定义的扰动敏感性机械判据，适用于任何域的 n 复跑）。
Q3 专用部分（P-coverage-dilution 判决协议、sm-q3v2-* 输入）随 Q3 域作废而 DEPRECATED
（见 Q3-DEPRECATED-20261201.md）。新域使用时替换输入文件 + 判决协议。

取代 aggregate-n5-hitrates.py（读旧 goldcov-v3 批量判分格式，保留作历史）。
输入: sm-q3v2-bare-r{1..5}-pernode-v2.json（verdicts 恒含全部 30 gold 节点，hit/miss 都在）
用法: python3 aggregate-n5-hitrates-v2.py [--base DIR] [--min-reps N]

扰动敏感性分类（D 2026-12-01 定义：tier=深度，节点重要性由扰动敏感性机械判）:
  h=n   : STABLE_HIT  稳定命中=送分/freebie，对扰动不敏感，低信息量
  h=0   : STABLE_MISS 稳定盲点，对扰动不敏感但揭示模型系统性盲区，也是强信号
  0<h<n : FLIPPER     扰动敏感=判别节点，hit 状态随 rep 翻转，高信息量
  flip_rate = FLIPPER 节点数 / 总节点数 = 整体敏感性

判决（P-coverage-dilution，预注册，只执行不思考）:
  CONFIRMED:   N-7.1~N-7.4 全部 h>=4 且 N-2.3 或 N-3.2 至少一个 h<=1
  INVALIDATED: N-7 任一节点(N-7.1~N-7.4) h<=2
  UNCERTAIN:   N-2.3 或 N-3.2 h==2（伪复制警告，不下结论）
  优先级: INVALIDATED > CONFIRMED > UNCERTAIN > PARTIAL
"""
import argparse
import json
import os
import sys
from datetime import datetime

N7_NODES = ["N-7.1", "N-7.2", "N-7.3", "N-7.4"]
DISC_NODES = ["N-2.3", "N-3.2"]


def classify(h, n):
    if h == n:
        return "STABLE_HIT"
    if h == 0:
        return "STABLE_MISS"
    return "FLIPPER"


def decide(hmap):
    """预注册判决。hmap: gold_id -> h(int)。返回 (verdict, detail)。"""
    n7 = {k: hmap.get(k, 0) for k in N7_NODES}
    disc = {k: hmap.get(k, 0) for k in DISC_NODES}
    if any(h <= 2 for h in n7.values()):
        return "INVALIDATED", f"N-7 存在 h<=2: {n7} — 送分/边缘划分作废, coverage 结论重审"
    if all(h >= 4 for h in n7.values()) and any(h <= 1 for h in disc.values()):
        return "CONFIRMED", f"N-7 全送分 {n7} + 稳定漏掉的区分题 {disc}"
    if any(h == 2 for h in disc.values()):
        return "UNCERTAIN", f"区分题 h==2 中间态 {disc}, 伪复制警告, 需异族判官复测"
    return "PARTIAL", f"N-7={n7} 区分题={disc} — 未完全成立也未失效"


def main():
    ap = argparse.ArgumentParser(description="n=5 节点级命中率聚合 v2 (pernode-v2 判官 + P-coverage-dilution 判决)")
    ap.add_argument("--base", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--min-reps", type=int, default=3)
    args = ap.parse_args()

    data, missing = {}, []
    for r in range(1, 6):
        p = os.path.join(args.base, f"sm-q3v2-bare-r{r}-pernode-v2.json")
        if not os.path.exists(p):
            missing.append(r)
            continue
        data[r] = json.load(open(p, encoding="utf-8"))
    if missing:
        print(f"[warn] 缺 reps: {missing}")
    if len(data) < args.min_reps:
        print(f"[fail] 只有 {len(data)} 个 rep 可用 (<{args.min_reps}), 不足以判决")
        sys.exit(1)

    n = len(data)
    hits, kinds = {}, {}
    for r, d in sorted(data.items()):
        for v in d["verdicts"]:
            gid = v["gold_id"]
            kinds[gid] = v.get("kind", "?")
            if v.get("hit"):
                hits.setdefault(gid, set()).add(r)

    rows = []
    for gid in sorted(kinds):
        h = len(hits.get(gid, ()))
        rows.append({"gold_id": gid, "h": h, "n": n, "frac": round(h / n, 4),
                     "class": classify(h, n), "kind": kinds[gid]})
    rows.sort(key=lambda x: (-x["frac"], x["gold_id"]))

    print(f"\n=== n={n} 节点级命中率 (bare Q3-v2, pernode-v2 判官, 30 gold 节点) ===")
    print(f"{'gold_id':<10} {'h/n':<6} {'class':<12} kind")
    for x in rows:
        print(f"{x['gold_id']:<10} {x['h']}/{x['n']:<4} {x['class']:<12} {x['kind']}")
    n_flip = sum(1 for x in rows if x["class"] == "FLIPPER")
    print(f"\nflip_rate = {n_flip}/{len(rows)} = {n_flip / len(rows):.3f} (整体扰动敏感性)")

    hmap = {x["gold_id"]: x["h"] for x in rows}
    verdict, detail = decide(hmap)
    print(f"\n=== 判决 (P-coverage-dilution, 预注册) ===")
    print(f"verdict: {verdict} — {detail}")

    out = os.path.join(args.base, "n5-hitrates-v2.json")
    json.dump({
        "node_hitrates": {x["gold_id"]: x for x in rows},
        "flip_rate": round(n_flip / len(rows), 4),
        "n_flipper": n_flip,
        "verdict": verdict,
        "verdict_detail": detail,
        "reps": sorted(data.keys()),
        "missing_reps": missing,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"[written] {out}")


if __name__ == "__main__":
    main()

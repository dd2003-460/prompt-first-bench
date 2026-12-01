#!/usr/bin/env python3
"""n=5 节点级命中率聚合 — 执行 P-coverage-dilution 判决协议（预注册于 prediction-ledger）。

用法: python3 aggregate-n5-hitrates.py
输入: sm-q3v2-bare-r{1..5}-goldcov-v3.json (oood-probe/) + graph01 v3 分数
判决判据（预注册，只执行不思考）:
  成立: N-7.1~N-7.4 全部 h>=4/5 且 N-2.3 或 N-3.2 至少一个 h<=1/5
  失效: N-7 任一节点 h<=2/5
  中间态: N-2.3/N-3.2 h==2/5 → 判"不确定"(伪复制警告), 不下结论
"""
import json, sys, os

BASE = os.path.dirname(os.path.abspath(__file__))
REPS = [1, 2, 3, 4, 5]

def load_hits(rep):
    p = os.path.join(BASE, f"sm-q3v2-bare-r{rep}-goldcov-v3.json")
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    # 节点级命中: 找 hits 字段结构 (先探测)
    return d

def main():
    data = {}
    for r in REPS:
        d = load_hits(r)
        if d is None:
            print(f"[warn] r{r} 缺 goldcov-v3 文件, 跳过")
            continue
        data[r] = d

    if len(data) < 3:
        print(f"[fail] 只有 {len(data)} 个 rep 可用, 不足以判决 (需 >=3)")
        sys.exit(1)

    # 探测结构: 打印一个 rep 的键
    sample = data[min(data)]
    print(f"[info] rep 结构键: {list(sample.keys())}")
    # 找节点命中列表 — 实际字段: covered_nodes (list of {gold_id, matched_node_id, confidence})
    node_key = None
    for k in ("covered_nodes", "node_hits", "hits", "matched_nodes", "node_match", "per_node"):
        if k in sample:
            node_key = k
            break
    if node_key is None:
        print("[fail] 找不到节点级命中字段, 需人工看 JSON 结构")
        print(json.dumps(sample, ensure_ascii=False, indent=2)[:2000])
        sys.exit(1)

    # 聚合: gold_id -> 命中的 rep 集合
    hits = {}
    for r, d in sorted(data.items()):
        nodes = d[node_key]
        for item in nodes:
            nid = item.get("gold_id") if isinstance(item, dict) else item
            if nid:
                hits.setdefault(nid, set()).add(r)

    n = len(data)
    print(f"\n=== n={n} 节点级命中率 (bare Q3-v2, gold v3 30节点) ===")
    print(f"{'node':<14} {'h/n':<6} 分类")
    rows = []
    for nid in sorted(hits):
        h = len(hits[nid])
        rows.append((nid, h, n))
    rows.sort(key=lambda x: (-x[1]/x[2], x[0]))
    for nid, h, nn in rows:
        frac = h/nn
        cls = "FREEBIE" if frac >= 0.8 else ("DISCRIM" if frac <= 0.4 else "EDGE")
        print(f"{nid:<14} {h}/{nn:<4} {cls}")

    # 判决
    n7 = {nid: (h, nn) for nid, h, nn in rows if nid.startswith("N-7")}
    disc = {nid: (h, nn) for nid, h, nn in rows if nid in ("N-2.3", "N-3.2") or "N-2.3" in nid or "N-3.2" in nid}
    print("\n=== 判决 (预注册判据) ===")
    print(f"N-7 节点: {n7}")
    print(f"区分题节点(N-2.3/N-3.2): {disc}")
    n7_min = min((h/nn for h, nn in n7.values()), default=None)
    disc_max = max((h/nn for h, nn in disc.values()), default=None)
    if n7_min is None:
        print("verdict: N-7 节点未出现在命中字段, 需检查 node_key 映射")
    elif n7_min <= 2/5:
        print("verdict: INVALIDATED — N-7 存在 h<=2/5, 送分/边缘划分作废, coverage 结论重审")
    elif disc_max is not None and disc_max <= 1/5:
        print("verdict: CONFIRMED — N-7 全送分 + 存在稳定漏掉的区分题")
    elif disc_max is not None and disc_max == 2/5:
        print("verdict: UNCERTAIN — 区分题 h=2/5 中间态, 伪复制警告, 需异族判官复测")
    else:
        print(f"verdict: PARTIAL — N-7 送分成立(min={n7_min:.2f}) 但区分题未达 h<=1/5(max={disc_max}), 部分成立")

    # 落盘
    out = os.path.join(BASE, "n5-hitrates-v3.json")
    json.dump({
        "n_reps": n, "reps": sorted(data.keys()),
        "node_hitrates": {nid: {"h": h, "n": nn, "frac": h/nn} for nid, h, nn in rows},
        "n7": {k: {"h": v[0], "n": v[1]} for k, v in n7.items()},
        "discriminators": {k: {"h": v[0], "n": v[1]} for k, v in disc.items()},
    }, open(out, "w"), ensure_ascii=False, indent=2)
    print(f"\n[written] {out}")

if __name__ == "__main__":
    main()

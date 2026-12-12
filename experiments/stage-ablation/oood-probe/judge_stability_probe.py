#!/usr/bin/env python3
"""Judge 稳定性探针：对指定 gold 节点 × 指定 run，同输入判 N 遍，测自一致性。

动机（2026-12-10）：
  - 同一 run sm-t0-mech2-r1.json 两次判分 37 vs 32（7 节点翻转，超噪声地板 0.054）
  - 6 个从未命中节点（N-1.1/N-2.1/N-3.1.5/N-3.1.6/N-3.2.7/N-3.2.8.1）是并集上界 0.8846 的决定项
  - 若 judge 在这些节点上 temp=0 仍不稳定 → 0.8846 上界含测量误差，不能当结构结论
用法:
  python3 judge_stability_probe.py --run sm-t0-mech4-r1.json --ids N-1.1,N-2.1,N-3.1.5,N-3.1.6,N-3.2.7,N-3.2.8.1 --reps 3 --out probe-6nodes-mech4r1.json
"""
import argparse, json, time
import score_per_node_judge as spj

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--ids", required=True, help="逗号分隔 gold id")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sleep", type=float, default=1.0)
    a = ap.parse_args()
    ids = [x.strip() for x in a.ids.split(",") if x.strip()]
    d = json.load(open(a.run, encoding="utf-8"))
    gold_nodes = spj.parse_gold_nodes(spj.GOLD_TREE_MD)
    by_id = {g["id"]: g for g in gold_nodes}
    missing = [i for i in ids if i not in by_id]
    if missing:
        raise SystemExit(f"unknown gold ids: {missing}")
    model = spj.render_model_nodes(d)
    out = {"run": a.run, "reps": a.reps, "ids": ids, "results": {}, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    for gid in ids:
        g = by_id[gid]
        prompt = spj.NODE_PROMPT.format(gid=g["id"], kind=g["kind"], label=g["label"],
                                        card=g["card"] or "（无独立卡片, 以树内标注为准）", model=model)
        verdicts = []
        for r in range(a.reps):
            v = None
            for pa in range(3):
                try:
                    v = spj.parse_verdict(spj.judge_call(prompt))
                    break
                except Exception as e:
                    if pa == 2:
                        v = {"hit": False, "matched_node_id": None, "reason": f"JUDGE_ERROR: {e}"}
                    else:
                        time.sleep(3)
            verdicts.append(v)
            print(f"  {gid} rep{r+1}: {'HIT' if v['hit'] else 'miss'} ({v['matched_node_id'] or '-'}) :: {v['reason'][:80]}", flush=True)
            time.sleep(a.sleep)
        stable = all(x["hit"] == verdicts[0]["hit"] for x in verdicts)
        out["results"][gid] = {"stable": stable, "hits": sum(1 for x in verdicts if x["hit"]), "verdicts": verdicts}
        json.dump(out, open(a.out, "w"), ensure_ascii=False, indent=1)  # 增量落盘
    n_unstable = sum(1 for r in out["results"].values() if not r["stable"])
    print(f"[probe] {a.run} {len(ids)} nodes x {a.reps} reps: {n_unstable} unstable → {a.out}", flush=True)

if __name__ == "__main__":
    main()

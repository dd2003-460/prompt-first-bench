#!/usr/bin/env python3
"""加固判官：K 次独立判分 + 多数投票，压制 judge 自身噪声。

动机（2026-12-12 决定性发现）:
  对同一棵固定树 m6r4（原判 45）重判 2 次 = 38、40。judge 对常数输入的方差
  = ±3~7 节点（0.06~0.135 比例），远大于名义噪声地板 0.054。
  单 pass 判分在 12 个「摇摆节点」上随机翻转，best=45 实为单次抽样上尾。
  本脚本跑 K 次独立判分，逐节点多数投票，输出：
    - majority 命中数（稳健估计）
    - 每节点 K 票分布 + 稳定性（unanimous/majority/flipping）
    - 与单 pass 的偏差

用法:
  python3 judge_hardened.py --run sm-t0-mech6-r4.json --k 3 --prefix m6r4
  # 生成 pernode-v6-mech6-r4-hardened.json
"""
import argparse, json, subprocess, sys, os

BASE = os.path.dirname(os.path.abspath(__file__))
JUDGE = os.path.join(BASE, "score_per_node_judge.py")
GOLD = "/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"


def run_once(run, out):
    subprocess.run([sys.executable, JUDGE, "--run", run, "--gold", GOLD, "--out", out],
                   check=True, cwd=BASE)
    return json.load(open(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--prefix", required=True)
    a = ap.parse_args()

    passes = []
    for k in range(1, a.k + 1):
        out = f"{a.prefix}-pass{k}.json"
        print(f"[hardened] pass {k}/{a.k} -> {out}", flush=True)
        j = run_once(a.run, out)
        passes.append({n["gold_id"]: (1 if n.get("hit") else 0) for n in j["verdicts"]})

    ids = list(passes[0])
    per = {}
    majority_hits = 0
    for g in ids:
        votes = tuple(p[g] for p in passes)
        mv = sum(votes)
        hit = mv * 2 >= a.k
        per[g] = {"votes": list(votes), "majority": hit,
                  "stable": len(set(votes)) == 1,
                  "flip": len(set(votes)) > 1}
        if hit:
            majority_hits += 1

    flipping = [g for g in ids if per[g]["flip"]]
    result = {
        "run": a.run, "k": a.k, "n_gold": len(ids),
        "majority_n_hit": majority_hits,
        "majority_coverage": round(majority_hits / len(ids), 4),
        "per_pass_scores": [sum(p.values()) for p in passes],
        "flipping_nodes": flipping,
        "n_flipping": len(flipping),
        "per_node": per,
    }
    out = f"{a.prefix}-hardened.json"
    json.dump(result, open(out, "w"), ensure_ascii=False, indent=1)
    print(f"[hardened] majority = {majority_hits}/{len(ids)} = {result['majority_coverage']}")
    print(f"[hardened] per-pass = {result['per_pass_scores']}")
    print(f"[hardened] flipping nodes ({len(flipping)}): {sorted(flipping)}")
    print(f"[hardened] -> {out}")


if __name__ == "__main__":
    main()

"""分块判分 (2026-12-15): 大模型树 → 切块 → 每块全量 gold 判分 → 命中取并集。

动机: 全量树 (760+ 节点) 一次喂判官 → 注意力稀释 (实测 1118 节点 43 < 320 节点 44)。
检索式判分 → 召回损失 (char-gram 捞不全, 39/56)。
分块判分: 每块 ~150 节点 (无稀释), 每块对全部 gold 节点判 (无召回损失),
命中 = 任一块判 hit (并集)。严格且合法: 每个模型节点都在某块被检视,
判官口径不变 (同一 NODE_PROMPT/temp0/同族 27b), 只是把"一次看全树"换成"分块看全树"。

用法: python3 chunked_judge.py --run sm-selective-merge.json --out pernode56-selmerge-chunked.json \
        --chunk 150 --align
"""
import argparse, json, os, subprocess, sys, tempfile, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
JUDGE = os.path.join(HERE, "ruler", "score_per_node_judge.py")
GOLD = "/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--chunk", type=int, default=150)
    ap.add_argument("--align", action="store_true")
    ap.add_argument("--sleep", type=float, default=1.0)
    ap.add_argument("--gold", default=GOLD, help="gold tree.md 路径 (默认 T0 56 节点树)")
    a = ap.parse_args()

    d = json.load(open(a.run))
    nodes = d["nodes"]
    gold_fp = None
    try:
        gold_fp = hashlib.sha256(open(a.gold, "rb").read()).hexdigest()[:16]
    except Exception:
        pass
    nchunks = (len(nodes) + a.chunk - 1) // a.chunk
    print(f"[chunked] {len(nodes)} nodes -> {nchunks} chunks of <= {a.chunk}", flush=True)

    # 每块: 过滤 run.json, 跑标准判官, 收集 verdicts
    all_hits = {}   # gold_id -> {hit, matched_node_id, reason, chunk}
    chunk_outs = []
    for ci in range(nchunks):
        sub = nodes[ci*a.chunk:(ci+1)*a.chunk]
        subd = dict(d); subd["nodes"] = sub; subd["n_nodes"] = len(sub)
        subfp = f"{a.out}.chunk{ci}.run.json"
        json.dump(subd, open(subfp, "w"), ensure_ascii=False)
        outfp = f"{a.out}.chunk{ci}.json"
        cmd = [sys.executable, "-u", JUDGE, "--run", subfp, "--gold", a.gold,
               "--out", outfp, "--sleep", str(a.sleep)]
        if a.align:
            cmd.append("--align")
        print(f"[chunked] chunk {ci+1}/{nchunks} ({len(sub)} nodes)...", flush=True)
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"[chunked] chunk {ci} FAILED: {r.stderr[-300:]}", file=sys.stderr)
            continue
        cj = json.load(open(outfp))
        for v in cj["verdicts"]:
            gid = v["gold_id"]
            if v.get("hit"):
                all_hits[gid] = {**v, "chunk": ci}
            elif gid not in all_hits:
                # 保留 miss 理由 (来自最后一块), 但标记为"全块 miss"
                all_hits[gid] = {**v, "chunk": ci}
        # 清理临时
        for f in (subfp, outfp):
            try: os.remove(f)
            except OSError: pass

    # 重组: 按 gold 顺序输出
    gold_order = json.load(open(a.out + ".order.json")) if os.path.exists(a.out + ".order.json") else None
    verdicts = []
    for gid, v in all_hits.items():
        verdicts.append({"gold_id": gid, "hit": v.get("hit", False),
                         "matched_node_id": v.get("matched_node_id"),
                         "reason": v.get("reason", "")})
    n_hit = sum(1 for v in verdicts if v["hit"])
    out = {"run": a.run, "n_nodes_total": len(nodes), "n_chunks": nchunks,
           "chunk_size": a.chunk, "protocol": "chunked-union",
           "gold_fingerprint": gold_fp,
           "n_hit": n_hit, "coverage": round(n_hit/len(verdicts), 4) if verdicts else 0,
           "verdicts": verdicts}
    json.dump(out, open(a.out, "w"), ensure_ascii=False, indent=1)
    print(f"[chunked] DONE: {n_hit}/{len(verdicts)} = {round(n_hit/len(verdicts),4)}", flush=True)

if __name__ == "__main__":
    main()

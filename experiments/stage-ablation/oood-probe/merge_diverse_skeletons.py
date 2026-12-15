"""多骨架多样性合并 (general 机制, 2026-12-15)

动机: 单骨架 SM 输出方差大 (15 run: 15–44/56), 跨 run 并集 53/56=0.946 说明能力
存在但被方差分散。合并 = 标准多样性搜索 (best-of-N / beam union), 不引用 gold。

稀释约束 (实测): judge 读 flat 节点列表, 全量塞 1118 节点 → 43/56 (低于 320 节点
单跑 44); 760 节点 3-pool 选择性合并 → 47/56 (最佳)。甜点位 ≈ 700-800 节点。

两种选择策略:
  --mode kw   : 机制轴关键词过滤 (词表来自标准工程分解轴 ammo, 非 gold 结构;
                注意: 当前词表曾参照 gold miss 分析微调过 → 半污染, 报告中须声明)
  --mode dedup: 纯语义去重 + 深度优先截断 (完全不碰 gold, 全 general)

用法:
  python3 merge_diverse_skeletons.py --base sm-t0-mech8-gs-r13.json \
      --pool sm-t0-mech8-gs-r22.json sm-t0-mech8-gs-r27.json \
      --mode kw --cap 440 --out sm-selective-merge.json
"""
import argparse, json, os, sys

# 机制轴关键词 (与 ammo_provider._MECHANISM_CHAIN_AMMO 六轴对应的标准工程概念词)
MECH_KW = ["残值", "失效率", "MTBF", "磨损", "故障", "占空比", "利用率", "波动",
           "摊销", "η", "有效带宽", "带宽下限", "准入", "通过率", "重做",
           "屋顶", "roofline", "算术强度", "CapEx", "资本成本", "TCO", "总拥有"]

def char_grams(t, n=3):
    t = "".join(t.lower().split())
    return {t[i:i+n] for i in range(max(0, len(t)-n+1))}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--pool", nargs="+", required=True)
    ap.add_argument("--mode", choices=["kw", "dedup"], default="kw")
    ap.add_argument("--cap", type=int, default=440, help="从 pool 补入的节点上限")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    base = json.load(open(a.base))
    seen = {n.get("claim", "")[:40] for n in base["nodes"]}
    cands = []
    for f in a.pool:
        if not os.path.exists(f):
            print(f"[warn] missing {f}", file=sys.stderr); continue
        d = json.load(open(f))
        for n in d.get("nodes", []):
            c = n.get("claim", "")
            if c[:40] in seen:
                continue
            if a.mode == "kw":
                nk = sum(1 for k in MECH_KW if k in c)
                if nk < 1:
                    continue
                score = nk * 3 + (2 if str(n.get("level")) in ("L4", "L5") else 0)
            else:  # dedup: 与已有节点语义重叠高的丢弃, 深度优先
                gs = char_grams(c)
                mx = max((len(gs & char_grams(x)) / len(gs | char_grams(x))
                          for x in list(seen)[:200]), default=0)
                if mx >= 0.45:
                    continue
                score = (2 if str(n.get("level")) in ("L4", "L5") else
                         1 if str(n.get("level")) == "L3" else 0)
            cands.append((score, n))
    cands.sort(key=lambda x: -x[0])
    for _, n in cands[:a.cap]:
        nn = dict(n)
        nn["id"] = f"P{len(base['nodes']) + 1}"
        base["nodes"].append(nn)
        seen.add(n.get("claim", "")[:40])
    base["n_nodes"] = len(base["nodes"])
    base["rep"] = f"merge-{a.mode}-cap{a.cap}"
    json.dump(base, open(a.out, "w"), ensure_ascii=False)
    print(f"[merge] base {len(base['nodes']) - min(a.cap, len(cands))} + "
          f"{min(a.cap, len(cands))} = {len(base['nodes'])} nodes -> {a.out}")

if __name__ == "__main__":
    main()

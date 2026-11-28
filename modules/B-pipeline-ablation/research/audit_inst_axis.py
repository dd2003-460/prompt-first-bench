#!/usr/bin/env python3
"""Q9 inst 轴有效性审计 (D 2026-11-29 指令: 先确认 judge 没问题再跑)

检查项:
A. 混淆检查: inst 分数 vs 文本长度 (字符数) 的 Pearson r — 若 r>0.95, 单调曲线可能是长度假象
B. 逐 J 命中表: 21 叶 × 12 run 的 instantiated 命中矩阵 + 每 run 命中数
C. 误配抽样: 每个 J 的实例化命中行原文 (人工可读), 重点看可疑 J:
   - J7: 概念正则含"摊销", 实例化正则也含"摊销" → 循环匹配
   - J16: 概念正则含"关键路径", 实例化正则也含"关键路径" → 循环匹配
   - J4: 实例化 "Σ|/6|I(" 过宽
   - J10/J11/J19/J20: "/已审|/有效|/计划" 类通用等号模式
D. 长度归一化: inst 命中密度 (n_inst / 千字符) 是否仍单调
输出: data/q9-budget-scan/inst-axis-audit-20261129.json + stdout 摘要
零 LLM, 纯机械。
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "research"))
from q9_gold_signatures import SIG

SCAN_DIR = os.path.join(HERE, "..", "data", "q9-budget-scan")
OUT = os.path.join(SCAN_DIR, "inst-axis-audit-20261129.json")
BUDGETS = [50, 100, 150, 300]


def find_run(b, r):
    """找 q9-{b}-r{r} 的 run json (取最新 mtime)."""
    cands = []
    for fn in os.listdir(SCAN_DIR):
        if re.match(rf"^q9-{b}-r{r}-\d{{8}}-\d{{6}}\.json$", fn):
            cands.append(os.path.join(SCAN_DIR, fn))
    if not cands:
        return None
    return max(cands, key=os.path.getmtime)


def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = sum((x - mx) ** 2 for x in xs) ** 0.5
    vy = sum((y - my) ** 2 for y in ys) ** 0.5
    return cov / (vx * vy) if vx and vy else None


def main():
    runs = {}
    for b in BUDGETS:
        for r in range(1, 4):
            p = find_run(b, r)
            if p is None:
                print(f"!! missing q9-{b}-r{r}")
                continue
            runs[(b, r)] = p

    rows = []
    per_j_hits = {jid: {} for jid, _, _ in SIG}
    sample_lines = {jid: [] for jid, _, _ in SIG}

    for (b, r), p in sorted(runs.items()):
        d = json.load(open(p))
        nodes = d.get("nodes", [])
        text = "\n".join((n.get("claim") or "") for n in nodes)
        n_chars = len(text)
        per_j = {}
        for jid, cp, ip in SIG:
            c, i = re.compile(cp, re.I), re.compile(ip, re.I)
            inst_lines = [ln for ln in text.split("\n") if c.search(ln) and i.search(ln)]
            per_j[jid] = {"inst": len(inst_lines) > 0, "n_inst": len(inst_lines)}
            if inst_lines and jid in per_j_hits:
                per_j_hits[jid][(b, r)] = len(inst_lines)
                if len(sample_lines[jid]) < 3:
                    sample_lines[jid].append({"run": f"q9-{b}-r{r}",
                                              "line": inst_lines[0][:200]})
        n_inst = sum(1 for v in per_j.values() if v["inst"])
        rows.append({"run": f"q9-{b}-r{r}", "budget": b, "rep": r,
                     "n_nodes": len(nodes), "n_chars": n_chars,
                     "n_inst": n_inst, "inst": n_inst / 21,
                     "density": n_inst / (n_chars / 1000),
                     "per_j": per_j})

    # A. 混淆检查
    r_inst_len = pearson([x["n_chars"] for x in rows], [x["n_inst"] for x in rows])
    r_inst_nodes = pearson([x["n_nodes"] for x in rows], [x["n_inst"] for x in rows])

    # D. 长度归一化后是否仍单调 (档级均值)
    by_budget = {}
    for x in rows:
        by_budget.setdefault(x["budget"], []).append(x)
    norm = {b: {"inst_mean": sum(y["inst"] for y in v) / len(v),
                "density_mean": sum(y["density"] for y in v) / len(v),
                "chars_mean": sum(y["n_chars"] for y in v) / len(v)}
            for b, v in by_budget.items()}
    inst_mono = all(norm[b1]["inst_mean"] <= norm[b2]["inst_mean"]
                    for b1, b2 in zip(BUDGETS, BUDGETS[1:]) if b1 in norm and b2 in norm)
    dens_mono = all(norm[b1]["density_mean"] <= norm[b2]["density_mean"]
                    for b1, b2 in zip(BUDGETS, BUDGETS[1:]) if b1 in norm and b2 in norm)

    # B. 逐 J 命中矩阵 (12 run 中命中次数)
    j_matrix = {jid: sum(1 for v in per_j_hits[jid].values() if v > 0) for jid in per_j_hits}

    result = {
        "_doc": "Q9 inst 轴有效性审计 (机械, 零 LLM). D 2026-11-29 指令: judge 未验证前不扩规模.",
        "A_confounds": {
            "pearson_inst_vs_chars": round(r_inst_len, 4) if r_inst_len is not None else None,
            "pearson_inst_vs_nodes": round(r_inst_nodes, 4) if r_inst_nodes is not None else None,
            "note": "r>0.95 → inst 单调性可能是纯长度假象, 曲线不可信",
        },
        "B_j_hit_counts_12runs": j_matrix,
        "C_sample_lines": sample_lines,
        "D_length_normalized": {
            "by_budget": {str(k): {kk: round(vv, 4) for kk, vv in v.items()} for k, v in norm.items()},
            "inst_still_monotonic": inst_mono,
            "density_still_monotonic": dens_mono,
        },
        "rows": rows,
    }
    json.dump(result, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(f"-> {OUT}")
    print(f"A: r(inst,chars)={r_inst_len:.4f}  r(inst,nodes)={r_inst_nodes:.4f}")
    print(f"D: inst 单调={inst_mono}  density 单调={dens_mono}")
    for b in BUDGETS:
        if b in norm:
            print(f"  b{b}: inst={norm[b]['inst_mean']:.4f} density={norm[b]['density_mean']:.4f}/kchar chars={norm[b]['chars_mean']:.0f}")
    print("B: J 命中次数 (12 run):")
    for jid, cnt in j_matrix.items():
        flag = " <== 全中(无区分力)" if cnt == 12 else (" <== 全不中" if cnt == 0 else "")
        print(f"  {jid}: {cnt}/12{flag}")
    print("C: 可疑 J 样例行:")
    for jid in ("J7", "J16", "J4", "J10", "J11", "J19", "J20"):
        for s in sample_lines[jid][:2]:
            print(f"  {jid} [{s['run']}]: {s['line']}")


if __name__ == "__main__":
    main()

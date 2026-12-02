"""R5e 固化门禁 步骤2 分析: 生产版 vs 实验版 对照。
输入: sm-t0-r5e-prod-r1.json (生产路径 flag=True) vs sm-t0-r5e-r1.json (实验脚本)
对照: 新增 L4 节点 claim 集合重合度 + gold L4 5 概念人工判读覆盖。
产物: oood-probe/r5e-gate-step2-compare.json
"""
import json, re, time
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe"

prod = json.load(open(f"{AB}/sm-t0-r5e-prod-r1.json"))
exp = json.load(open(f"{AB}/sm-t0-r5e-r1.json"))
base = json.load(open(f"{AB}/sm-t0-bare-r1.json"))

prod_r5e = [n for n in prod["nodes"] if n.get("source") == "r5e-agent"]
exp_r5e = [n for n in exp["nodes"] if n.get("source") == "r5e-agent"]
prod_non_r5e = [n for n in prod["nodes"] if n.get("source") != "r5e-agent"]

# 前 40 节点应与基线同构（生产 SM 树生成部分）
prefix_same = (len(prod_non_r5e) == len(base["nodes"])
               and all(prod_non_r5e[i]["id"] == base["nodes"][i]["id"]
                       and prod_non_r5e[i]["claim"] == base["nodes"][i]["claim"]
                       for i in range(len(base["nodes"]))))

# claim 集合重合度（归一化: 去空白/小写）
def norm(s):
    return re.sub(r"\s+", " ", str(s)).strip().lower()
prod_claims = {norm(n["claim"]) for n in prod_r5e}
exp_claims = {norm(n["claim"]) for n in exp_r5e}
inter = prod_claims & exp_claims
jaccard = len(inter) / len(prod_claims | exp_claims) if (prod_claims | exp_claims) else 0.0

# 父节点对照
prod_parents = sorted({n["parent_ids"][0] for n in prod_r5e if n.get("parent_ids")})
exp_parents = sorted({n["parent_ids"][0] for n in exp_r5e if n.get("parent_ids")})

# gold L4 5 概念人工判读（概念层匹配, 不要求 NCU counter 名逐字）
CONCEPTS = {
    "sm_occupancy": ["sm occupancy", "sm active", "active warps", "occupancy", "活跃周期", "sm 占用", "占用率", "active cycles"],
    "tensor_util": ["tensor core", "tensor util", "tc pipe", "指令发射", "instruction issue", "tensor core instruction"],
    "l2_hit": ["l2 cache hit", "l2 hit", "l2 命中", "命中率", "hit rate", "l2 residency", "l2 驻留"],
    "hbm_sol": ["hbm", "effective bandwidth", "bandwidth utilization", "带宽利用率", "memory throughput", "访存"],
    "launch_gap": ["kernel launch", "launch overhead", "launch gap", "launch latency", "launch 开销", "kernel 启动", "gap time"],
}
def concept_hits(claims):
    hits = {}
    for cname, kws in CONCEPTS.items():
        matched = [c for c in claims if any(kw in c for kw in kws)]
        hits[cname] = {"hit": bool(matched), "examples": matched[:3]}
    return hits
prod_concepts = concept_hits(prod_claims)
exp_concepts = concept_hits(exp_claims)
n_prod_concepts = sum(1 for v in prod_concepts.values() if v["hit"])
n_exp_concepts = sum(1 for v in exp_concepts.values() if v["hit"])

ev = {
    "step": "repro-gate-compare",
    "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "prod": {"file": "sm-t0-r5e-prod-r1.json", "n_nodes": prod["n_nodes"],
             "n_r5e": len(prod_r5e), "parents": prod_parents,
             "wall_sec": prod.get("wall_sec"), "final_state": prod.get("final_state")},
    "exp": {"file": "sm-t0-r5e-r1.json", "n_nodes": exp["n_nodes"],
            "n_r5e": len(exp_r5e), "parents": exp_parents},
    "prefix_matches_baseline": prefix_same,
    "claim_overlap": {
        "n_prod_claims": len(prod_claims), "n_exp_claims": len(exp_claims),
        "n_intersect": len(inter), "jaccard": round(jaccard, 4),
        "intersect": sorted(inter),
        "prod_only": sorted(prod_claims - exp_claims),
        "exp_only": sorted(exp_claims - prod_claims),
    },
    "gold5_concepts": {
        "prod": prod_concepts, "exp": exp_concepts,
        "n_prod_hit": n_prod_concepts, "n_exp_hit": n_exp_concepts,
        "note": "概念层人工判读口径: 关键词匹配初筛, 最终判读以人工确认为准(本表给出初筛+样例)",
    },
    "prod_r5e_nodes": [{"id": n["id"], "parent": n["parent_ids"][0] if n.get("parent_ids") else None,
                        "claim": n["claim"]} for n in prod_r5e],
}
# pass 判据: 生产版新增 L4 节点数 >0, 5 概念全中(人工判读), 前 40 与基线同构
ev["pass"] = (len(prod_r5e) > 0 and n_prod_concepts == 5 and prefix_same)
out_fp = f"{AB}/r5e-gate-step2-compare.json"
json.dump(ev, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: ev[k] for k in ["prod", "exp", "prefix_matches_baseline",
                                      "claim_overlap", "gold5_concepts", "pass"]},
                 ensure_ascii=False, indent=1)[:4000])
print(f"\n[step2] PASS={ev['pass']} → {out_fp}", flush=True)

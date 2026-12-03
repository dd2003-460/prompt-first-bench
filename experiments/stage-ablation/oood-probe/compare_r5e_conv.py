"""T0 R5e conv 臂判分后对比: 与 exp(31/37) / prod-seeded(25/37) 差异节点清单.
读: sm-t0-r5e-conv-r1-goldcov.json + sm-t0-r5e-r1-goldcov.json + sm-t0-r5e-prod-seeded-r1-goldcov.json
产物: oood-probe/r5e-conv-compare.json
"""
import json, os
OP = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe"

def load(fp):
    d = json.load(open(fp))
    if d.get("verdicts"):
        rows = {r["gold_id"]: bool(r.get("hit")) for r in d["verdicts"]}
    else:
        rows = {r["gold_id"]: True for r in d.get("covered_nodes", [])}
        # 旧 baseline 脚本只列 covered; 补 miss
        import re
        gold = open("/Users/a1-6/Desktop/workspace/pfb/bench/rubric-v3/ablation/gold-tree.md").read()
        for gid in re.findall(r"^###\s+(N-[\d.]+)", gold, re.M):
            rows.setdefault(gid, False)
    return d, rows

conv_d, conv_rows = load(f"{OP}/sm-t0-r5e-conv-r1-goldcov.json")
exp_d, exp_rows = load(f"{OP}/sm-t0-r5e-r1-goldcov.json")
seed_d, seed_rows = load(f"{OP}/sm-t0-r5e-prod-seeded-r1-goldcov.json")
# exp 是旧 baseline 格式(只列 covered), 用 conv 全量 verdicts 的 gold id 全集补 miss
ALL_GOLD = set(conv_rows)
for gid in ALL_GOLD:
    exp_rows.setdefault(gid, False)
    seed_rows.setdefault(gid, False)

def cnt(rows):
    return sum(1 for v in rows.values() if v)

diff = {}
for gid in sorted(set(conv_rows) | set(exp_rows) | set(seed_rows)):
    c, e, s = conv_rows.get(gid), exp_rows.get(gid), seed_rows.get(gid)
    if c != e or c != s:
        diff[gid] = {"conv": c, "exp": e, "seeded": s}

out = {
    "conv": {"file": "sm-t0-r5e-conv-r1.json", "total": f"{cnt(conv_rows)}/{len(conv_rows)}",
             "n_nodes": conv_d.get("n_model_nodes") or conv_d.get("n_nodes"),
             "final_state": conv_d.get("final_state"), "wall_sec": conv_d.get("wall_sec")},
    "exp_ref": {"file": "sm-t0-r5e-r1.json", "total": f"{cnt(exp_rows)}/{len(exp_rows)}"},
    "seeded_ref": {"file": "sm-t0-r5e-prod-seeded-r1.json", "total": f"{cnt(seed_rows)}/{len(seed_rows)}"},
    "diff_nodes": diff,
    "n_diff": len(diff),
    "conv_only_hits": sorted(g for g, v in diff.items() if v["conv"] and not v["exp"] and not v["seeded"]),
    "conv_miss_vs_refs": sorted(g for g, v in diff.items() if not v["conv"]),
}
json.dump(out, open(f"{OP}/r5e-conv-compare.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))

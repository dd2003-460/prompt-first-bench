#!/usr/bin/env python3
"""mech11 合并器: 3 条独立分解树的 claim 去重并集 → 单 rep 交付树。
去重键 = 归一化 claim（小写、去空白标点）。保留首次出现的 level。重编号 M1..MN。
通用机制: 与 T0/gold 无关, 任何题面适用。"""
import json, re, sys, unicodedata

def norm(c):
    c = unicodedata.normalize("NFKC", c).lower()
    return re.sub(r"[\W_]+", "", c, flags=re.U)

legs = sys.argv[1:4]; out_fp = sys.argv[4]
seen, nodes = set(), []
for fp in legs:
    d = json.load(open(fp))
    for n in d["nodes"]:
        k = norm(n["claim"])
        if not k or k in seen:
            continue
        seen.add(k)
        nodes.append({"id": f"M{len(nodes)+1}", "claim": n["claim"],
                      "level": n["level"], "source": n["source"],
                      "status": n["status"], "edge_type": n["edge_type"],
                      "parent_ids": [], "_leg": fp.split("/")[-1]})
# C1 预注册截断（ensemble-preregistration.md）：>240 节点时按 (level 升序, 首次出现顺序) 保留前 240
CAP = int(__import__("os").environ.get("MERGE_CAP", "240"))
truncated = False
if len(nodes) > CAP:
    order = {n["id"]: i for i, n in enumerate(nodes)}
    nodes.sort(key=lambda n: (n["level"], order[n["id"]]))
    nodes = nodes[:CAP]
    truncated = True
    for i, n in enumerate(nodes):
        n["id"] = f"M{i+1}"
meta = json.load(open(legs[0]))
out = {"qid": meta["qid"].replace("-a", "-merged"), "arm": "t0_mech11",
       "audit_source": None, "cfg": meta["cfg"], "question": meta["question"],
       "wall_sec": sum(json.load(open(f))["wall_sec"] for f in legs),
       "final_state": "merged", "n_nodes": len(nodes), "nodes": nodes,
       "merge_info": {"legs": legs, "kept": len(nodes), "truncated": truncated, "cap": CAP}}
json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(f"[merge] {len(nodes)} unique nodes from {len(legs)} legs -> {out_fp}")

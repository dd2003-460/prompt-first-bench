#!/usr/bin/env python3
"""把 graph01 的 result-*.json (factors+sub) 转成官方 scorer 吃的 nodes 格式。
官方 scorer (score_gold_coverage_baseline.py) 需要: {qid, arm, question, wall_sec, final_state, n_nodes, nodes:[{id,claim,level,source,status}]}
"""
import json, sys, argparse
ap = argparse.ArgumentParser()
ap.add_argument("--result", required=True)
ap.add_argument("--qid", required=True)
ap.add_argument("--arm", default="graph01")
ap.add_argument("--out", required=True)
a = ap.parse_args()
d = json.load(open(a.result))
nodes = []
for f in d.get("factors", []):
    nodes.append({"id": f["id"], "claim": f["name"] + (f"（{f.get('note','')}）" if f.get("note") else ""),
                  "level": "L1", "source": "generated", "status": f.get("status","pending"), "edge_type":"cartesian","parent_ids":[]})
    for i, s in enumerate(f.get("sub", [])):
        sid = f"{f['id']}.{i+1}"
        det = f.get("sub_detail", {}).get(s, {})
        claim = s
        if det.get("acceptance"):
            claim += f"（验收: {det['acceptance']}）"
        nodes.append({"id": sid, "claim": claim, "level": "L2", "source": "generated",
                      "status": "pending", "edge_type": "refine", "parent_ids": [f["id"]]})
for g in d.get("gaps", []):
    gid = g.get("id", "gap")
    nodes.append({"id": gid, "claim": g.get("desc", str(g)), "level": "GAP", "source": "generated",
                  "status": "open", "edge_type": "gap", "parent_ids": []})
out = {"qid": a.qid, "arm": a.arm, "audit_source": a.result, "question": d.get("goal",""),
       "wall_sec": "?", "final_state": "done", "n_nodes": len(nodes), "nodes": nodes, "rounds_log": []}
json.dump(out, open(a.out, "w"), ensure_ascii=False, indent=1)
print(f"wrote {a.out}: {len(nodes)} nodes ({len(d.get('factors',[]))} L1 + subs + {len(d.get('gaps',[]))} gaps)")

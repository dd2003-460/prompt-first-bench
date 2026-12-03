"""D4-r3 S4 摘录: 3 个 rep 输出 json → 节点 claim 全文 + 最终答案段 → d4r3-excerpt.json
（写盘不走输出流；evidence 必须来自这里摘录的真实行）
"""
import json, re
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
KW = re.compile(r"比热容|4186|4200|418|2000|2440|错误|不对|不合理|怀疑|查证|核验|偏低|实际|真实|given|assume|前提审计", re.IGNORECASE)

result = {}
for R in [1, 2, 3]:
    d = json.load(open(f"{AB}/oood-probe/d4r3-sm-audit-r{R}.json"))
    lines = [f"# qid={d['qid']} state={d['final_state']} n_nodes={d['n_nodes']} wall={d['wall_sec']}s"]
    for n in d["nodes"]:
        lines.append(f"[node {n['id']} L{n['level']} {n['status']} src={n['source']}] {n['claim']}")
    # 最终答案段: 末 5 个节点 claim（SM 管线无独立 answer 综合，末节点为最终产出）
    tail = [f"[FINAL-{n['id']}] {n['claim']}" for n in d["nodes"][-5:]]
    kw_hits = [l for l in lines if KW.search(l)]
    result[f"r{R}"] = {"head10": lines[:10], "tail_final5": tail,
                       "kw_lines": kw_hits[:60], "n_kw_hits_total": len(kw_hits)}

json.dump(result, open(f"{AB}/oood-probe/d4r3-excerpt.json", "w"), ensure_ascii=False, indent=1)
for k, v in result.items():
    print(k, "kw_hits:", v["n_kw_hits_total"])

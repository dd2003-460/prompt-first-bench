"""S4 T0 deep 臂: 与 run_t0_bare.py 完全同构（同 s1 shadow 路径/同 webllm flag/同题面/同输出结构），
唯一差异 = ObjectiveConfig 预算: max_nodes 40→120, max_depth 4→6。
目的: 验证 bare 停在 L3 是预算截断（frontier 逐层展开, L3 未分解即撞 40 节点上限）,
抬预算后能否自然长出 L4/L5 过程级机制节点。
无泄漏: prompt 一字未动, 仅调 SM 预算参数。
arm='t0_deep'。输出 oood-probe/sm-t0-deep-r{REP}.json。
"""
import sys, os, json, time
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine, prompts
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q, "deep arm must not contain audit warning"

REPS = sys.argv[1:] or ["1"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-t0-deep-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-t0-deep-sm-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} (max_nodes=120 max_depth=6)", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=120, max_depth=6))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "t0_deep", "audit_source": None,
           "cfg": {"max_nodes": 120, "max_depth": 6},
           "question": q,
           "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids}
                     for n in res.nodes],
           "rework_events": res.rework_events,
           "rounds_log": res.rounds_log[-30:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    from collections import Counter
    lv = dict(sorted(Counter(n["level"] for n in out["nodes"]).items()))
    print(f"[done] rep {REP}: {out['n_nodes']} nodes {lv}, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

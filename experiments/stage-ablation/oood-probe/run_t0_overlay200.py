"""S4 T0 overlay 臂: 与 run_t0_mech.py 同构（同 s1 shadow/同 webllm flag/同题面/同输出结构），
唯一差异 = import prompts 前设 PFB_PROMPT_P1H_OVERLAY=s1/prompts_overlay_given_signals.md
（5 条域无关规则: 题面给定信号→候选集强制展开, 含 baseline 候选 + 完整性自检）。
目的: 13 个 both-miss 节点中 judge 点名『题面点名的方案/品类/现状未入候选集』的簇
     （cluster A 资本寿命/残值/故障/价格波动 + cluster C 部分）。
无泄漏: overlay 是通用规则（不点名 T0 硬件/量化/并发）, 题面一字未动。
arm='t0_overlay'。输出 oood-probe/sm-t0-overlay200-r{REP}.json。
"""
import sys, os, json, time
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
# overlay 必须在 import prompts 之前设置（prompts.py:154 读 env）
os.environ["PFB_PROMPT_P1H_OVERLAY"] = f"{S1}/prompts_overlay_t0_full.md"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine, prompts, s5_pipeline
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
assert s5_pipeline.__file__.startswith(S1), f"WRONG pipeline: {s5_pipeline.__file__}"
assert "题面给定信号→候选集强制展开" in prompts.P1H_INDEX, "given-signals overlay NOT applied to P1H_INDEX"
assert "标称→有效机制链" in s5_pipeline.P1H_INDEX, "mech clause (d) MISSING from shadow P1H_INDEX"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q, "overlay arm must not contain audit warning"

REPS = sys.argv[1:] or ["1"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-t0-overlay200-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-t0-overlay200-sm-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} (max_nodes=120 max_depth=6 + mech-d + overlay)", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=200, max_depth=6))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "t0_overlay", "audit_source": None,
           "cfg": {"max_nodes": 200, "max_depth": 6, "mech_patch_d": True,
                   "overlay": "prompts_overlay_given_signals.md"},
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

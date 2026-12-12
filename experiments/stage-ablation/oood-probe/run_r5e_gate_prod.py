"""R5e 固化门禁 步骤2: 复现门禁（flag=True 生产路径跑 T0, 对照实验版 sm-t0-r5e-r1.json）。
生产 SM _rework_contradiction 挂在 run() 循环外收敛点, 树定型后一次性触发。
产物: oood-probe/sm-t0-r5e-prod-r1.json（新增 L4 节点 source='r5e-agent'）
"""
import sys, os, json, time
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
os.chdir(AB)
import s5_state_machine, prompts
assert s5_state_machine.__file__ == os.path.join(AB, "s5_state_machine.py"), \
    f"WRONG SM: {s5_state_machine.__file__}"
print(f"[r5e-prod] SM={s5_state_machine.__file__}", flush=True)
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q
cfg = ObjectiveConfig(max_nodes=40, max_depth=4, contradiction_rework=True)
assert cfg.contradiction_rework is True, "flag must be ON"
qid = "oood-s4-t0-r5e-prod-sm-r1"
print(f"[r5e-prod] start {time.strftime('%H:%M:%S')} qid={qid} flag={cfg.contradiction_rework}", flush=True)
sm = DecompStateMachine(q, qid=qid, cfg=cfg)
t0 = time.time()
res = sm.run()
n_r5e = sum(1 for n in res.nodes if n.source == "r5e-agent")
out = {"qid": qid, "arm": "sm_t0_r5e_prod", "audit_source": None,
       "question": q, "wall_sec": round(time.time() - t0, 1),
       "flag": cfg.contradiction_rework,
       "final_state": res.final_state, "n_nodes": len(res.nodes),
       "n_r5e_nodes": n_r5e,
       "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                  "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids,
                  "evidence": n.evidence}
                 for n in res.nodes],
       "rounds_log": res.rounds_log[-20:]}
out_fp = f"{AB}/oood-probe/sm-t0-r5e-prod-r1.json"
json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(f"[r5e-prod] done: {out['n_nodes']} nodes (r5e +{n_r5e}), {out['wall_sec']}s, state={out['final_state']} → {out_fp} {time.strftime('%H:%M:%S')}", flush=True)
print("[r5e-prod-all-done]", flush=True)

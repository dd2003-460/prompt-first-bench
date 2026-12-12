"""R5e 固化门禁 步骤1: flag 关闭回归（flag=False 跑 T0, 验证挂载点 no-op）。
镜像 run_t0_bare.py 的 SM 配置, 但 import 生产 SM（experiments/stage-ablation/ 本体,
非 s1 副本）, 且显式 contradiction_rework=False（= 默认值, 双重保险）。
产物: oood-probe/sm-t0-flagoff-r1.json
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
print(f"[flagoff] SM={s5_state_machine.__file__}", flush=True)
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q
cfg = ObjectiveConfig(max_nodes=40, max_depth=4)
assert cfg.contradiction_rework is False, "flag must be OFF"
qid = "oood-s4-t0-flagoff-sm-r1"
print(f"[flagoff] start {time.strftime('%H:%M:%S')} qid={qid} flag={cfg.contradiction_rework}", flush=True)
sm = DecompStateMachine(q, qid=qid, cfg=cfg)
t0 = time.time()
res = sm.run()
out = {"qid": qid, "arm": "t0_flagoff_regression", "audit_source": None,
       "question": q, "wall_sec": round(time.time() - t0, 1),
       "flag": cfg.contradiction_rework,
       "final_state": res.final_state, "n_nodes": len(res.nodes),
       "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                  "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids}
                 for n in res.nodes],
       "rounds_log": res.rounds_log[-20:]}
out_fp = f"{AB}/oood-probe/sm-t0-flagoff-r1.json"
json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(f"[flagoff] done: {out['n_nodes']} nodes, {out['wall_sec']}s, state={out['final_state']} → {out_fp} {time.strftime('%H:%M:%S')}", flush=True)
print("[flagoff-all-done]", flush=True)

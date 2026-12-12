"""T0 R5e 无预算收敛跑 (D 2026-12-03 指令: 不设预算, 惩罚冗余).
max_nodes=500 仅作崩溃安全阀(历史最坏膨胀 726 节点/9h 病理, 500 防失控但不主导终止);
实际终止 = necessary 通过率收敛判据 (pass_rate<0.3 连续 stop_rounds=2 轮 → STOP)
+ max_depth=4 (对齐 gold 树深度). 冗余惩罚链: n-gram dedup(>0.7 丢) → necessary-judge(二元丢)
→ pass_rate 停止判据. 含 T19 prompt 改动 (role 机制角色字段, 未提交).
与 r1/r2 差异 = 预算轴 + T19, 对照时注意混杂.
产物: oood-probe/sm-t0-r5e-conv-nobudget.json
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
print(f"[r5e-conv] SM={s5_state_machine.__file__}", flush=True)
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q
cfg = ObjectiveConfig(max_nodes=500, max_depth=4, contradiction_rework=True)
assert cfg.contradiction_rework is True, "flag must be ON"
qid = "oood-s4-t0-r5e-conv-sm-nobudget"
print(f"[r5e-conv] start {time.strftime('%H:%M:%S')} qid={qid} flag={cfg.contradiction_rework}", flush=True)
sm = DecompStateMachine(q, qid=qid, cfg=cfg)
t0 = time.time()
res = sm.run()
n_r5e = sum(1 for n in res.nodes if n.source == "r5e-agent")
out = {"qid": qid, "arm": "sm_t0_r5e_conv", "audit_source": None,
       "question": q, "wall_sec": round(time.time() - t0, 1),
       "flag": cfg.contradiction_rework,
       "final_state": res.final_state, "n_nodes": len(res.nodes),
       "n_r5e_nodes": n_r5e,
       "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                  "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids,
                  "evidence": n.evidence}
                 for n in res.nodes],
       "rounds_log": res.rounds_log[-20:]}
out_fp = f"{AB}/oood-probe/sm-t0-r5e-conv-nobudget.json"
json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(f"[r5e-conv] done: {out['n_nodes']} nodes (r5e +{n_r5e}), {out['wall_sec']}s, state={out['final_state']} → {out_fp} {time.strftime('%H:%M:%S')}", flush=True)
print("[r5e-conv-all-done]", flush=True)

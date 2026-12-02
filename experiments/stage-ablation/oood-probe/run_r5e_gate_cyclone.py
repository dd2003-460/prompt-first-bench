"""R5e 固化门禁 步骤4: 域门控负测试（非算力题面=Q2 气象/气旋, flag=True 跑生产 SM）。
预期: _rework_contradiction 零触发（日志无 r5e 节点）。
注意: 生产 _rework_contradiction 含"无算力关键词候选→退回全部 L3"fallback（与实验脚本一致）,
若气旋树存在 L3 节点, fallback 会触发——如实记录, 不硬凑。
题面取自 checkpoints/sm-oood-cyclone-r1/meta.json（Q10-oood-cyclone 原文, 与历史 run 同口径）。
产物: oood-probe/sm-cyclone-flagon-r1.json + 日志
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
print(f"[cyclone-flagon] SM={s5_state_machine.__file__}", flush=True)
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

meta = json.load(open(f"{AB}/checkpoints/sm-oood-cyclone-r1/meta.json"))
q = meta["question"].strip()
assert "气旋" in q, f"question mismatch: {q[:60]}"
cfg = ObjectiveConfig(max_nodes=40, max_depth=4, contradiction_rework=True)
qid = "oood-s4-cyclone-flagon-sm-r1"
print(f"[cyclone-flagon] start {time.strftime('%H:%M:%S')} qid={qid} flag={cfg.contradiction_rework}", flush=True)
sm = DecompStateMachine(q, qid=qid, cfg=cfg)
t0 = time.time()
res = sm.run()
n_r5e = sum(1 for n in res.nodes if n.source == "r5e-agent")
out = {"qid": qid, "arm": "cyclone_flagon_negative", "audit_source": None,
       "question": q, "wall_sec": round(time.time() - t0, 1),
       "flag": cfg.contradiction_rework,
       "final_state": res.final_state, "n_nodes": len(res.nodes),
       "n_r5e_nodes": n_r5e,
       "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                  "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids}
                 for n in res.nodes],
       "rounds_log": res.rounds_log[-20:]}
out_fp = f"{AB}/oood-probe/sm-cyclone-flagon-r1.json"
json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(f"[cyclone-flagon] done: {out['n_nodes']} nodes (r5e +{n_r5e}), {out['wall_sec']}s, state={out['final_state']} → {out_fp} {time.strftime('%H:%M:%S')}", flush=True)
print("[cyclone-flagon-all-done]", flush=True)

"""T20b 验收跑：三改动（谓词改贡献 / 实例化层分离+密度停 / contribution 扩全深度）。
载体 = oood-probe/s1 副本（Lead 核验的实际 import 链），cfg 开关默认关。
对照设计：同 212 节点那次配置（max_depth=4、max_nodes=500 安全阀、stop_criterion=necessary、webllm 关）。

用法（arm 控制 flags，隔离三改动 vs LLM 采样噪声）:
  arm=off   → 四开关全关（控制臂，代码路径与现状字节级一致）
  arm=on    → 四开关全开（治疗臂）
产物: oood-probe/sm-t0-r5e-conv-nobudget-T20fix-<arm>.json (+ .log)
"""
import sys, os, json, time
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = os.path.join(AB, "oood-probe/s1")
# s1 副本必须最后插入（后插先解析，shadow 生产 s5_state_machine/prompts）
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine, prompts
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
print(f"[t20b] SM={s5_state_machine.__file__}", flush=True)
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

arm = sys.argv[1] if len(sys.argv) > 1 else "on"
assert arm in ("on", "off"), f"bad arm {arm}"
on = (arm == "on")
cfg = ObjectiveConfig(
    max_nodes=500, max_depth=4, stop_criterion="necessary",
    use_contrib_predicate=on, use_inst_layer_sep=on,
    stop_by_density=on, contrib_all_depth=on,
)
q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q
qid = f"oood-s4-t0-r5e-conv-sm-T20fix-{arm}"
print(f"[t20b] start {time.strftime('%H:%M:%S')} arm={arm} qid={qid} "
      f"flags=contrib:{cfg.use_contrib_predicate}/inst:{cfg.use_inst_layer_sep}"
      f"/density:{cfg.stop_by_density}/alldepth:{cfg.contrib_all_depth}", flush=True)
sm = DecompStateMachine(q, qid=qid, cfg=cfg)
t0 = time.time()
res = sm.run()
out = {"qid": qid, "arm": f"t20b_{arm}", "flags": {
           "use_contrib_predicate": cfg.use_contrib_predicate,
           "use_inst_layer_sep": cfg.use_inst_layer_sep,
           "stop_by_density": cfg.stop_by_density,
           "contrib_all_depth": cfg.contrib_all_depth},
       "question": q, "wall_sec": round(time.time() - t0, 1),
       "final_state": res.final_state, "n_nodes": len(res.nodes),
       "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                  "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids,
                  "evidence": n.evidence} for n in res.nodes],
       "rounds_log": res.rounds_log[-30:]}
out_fp = f"{AB}/oood-probe/sm-t0-r5e-conv-nobudget-T20fix-{arm}.json"
json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(f"[t20b] done arm={arm}: {out['n_nodes']} nodes, {out['wall_sec']}s, "
      f"state={out['final_state']} → {out_fp} {time.strftime('%H:%M:%S')}", flush=True)
print(f"[t20b-all-done-{arm}]", flush=True)

"""T26 重跑臂：T20d 配置 + use_end2end_synthesis=True + use_elasticity_synthesis=True
+ use_formula_gate=True（四开关全开）。
验证 T26 公式形式门禁：定量节点强制 量=表达式 形式，L1 含公式率 ≥85%（豁免 depth0 根声明后），
且 L3b 末端锚点 7/7 不退化、L3c PASS 不退化。
对照：sm-t0-r5e-conv-nobudget-T24.json (synth+elas 开 / formula_gate 关, L1 含公式率 69.8%)。
产物: oood-probe/sm-t0-r5e-conv-nobudget-T26.json (+ .log)
机判: python3 mech_formula_judge.py sm-t0-r5e-conv-nobudget-T26.json → mech-judge-T26.json
"""
import sys, os, json, time
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = os.path.join(AB, "oood-probe/s1")
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine, prompts
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
print(f"[t26] SM={s5_state_machine.__file__}", flush=True)
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

cfg = ObjectiveConfig(
    max_nodes=500, max_depth=4, stop_criterion="necessary",
    use_contrib_predicate=False, use_inst_layer_sep=True,
    use_workpoint_rule=True, merge_workpoint_siblings=True,
    demote_formula_parents=False, wp_merge_jac_threshold=0.5,
    use_end2end_synthesis=True,      # T22 开关（端到端点值合成）
    use_elasticity_synthesis=True,   # T24 开关（弹性 + 配置排名合成）
    use_formula_gate=True,           # ← T26 新开关（公式形式 rework 门禁）
)
assert cfg.use_formula_gate is True, "T26 arm must have formula gate ON"
q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q
qid = "oood-s4-t0-r5e-conv-sm-T26"
print(f"[t26] start {time.strftime('%H:%M:%S')} qid={qid} "
      f"flags=inst:{cfg.use_inst_layer_sep}/wp:{cfg.use_workpoint_rule}"
      f"/merge:{cfg.merge_workpoint_siblings}/synth:{cfg.use_end2end_synthesis}"
      f"/elas:{cfg.use_elasticity_synthesis}/fgate:{cfg.use_formula_gate}", flush=True)
sm = DecompStateMachine(q, qid=qid, cfg=cfg)
t0 = time.time()
res = sm.run()
out = {"qid": qid, "arm": "t26", "flags": {
           "use_contrib_predicate": cfg.use_contrib_predicate,
           "use_inst_layer_sep": cfg.use_inst_layer_sep,
           "use_workpoint_rule": cfg.use_workpoint_rule,
           "merge_workpoint_siblings": cfg.merge_workpoint_siblings,
           "demote_formula_parents": cfg.demote_formula_parents,
           "wp_merge_jac_threshold": cfg.wp_merge_jac_threshold,
           "use_end2end_synthesis": cfg.use_end2end_synthesis,
           "use_elasticity_synthesis": cfg.use_elasticity_synthesis,
           "use_formula_gate": cfg.use_formula_gate,
           "stop_by_density": cfg.stop_by_density,
           "contrib_all_depth": cfg.contrib_all_depth},
       "question": q, "wall_sec": round(time.time() - t0, 1),
       "final_state": res.final_state, "n_nodes": len(res.nodes),
       "rework_events": res.rework_events,
       "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                  "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids,
                  "evidence": n.evidence} for n in res.nodes],
       "rounds_log": res.rounds_log[-30:]}
out_fp = f"{AB}/oood-probe/sm-t0-r5e-conv-nobudget-T26.json"
json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
# T26 验收快查：L1 含公式率（机判 FORMULA_MARK 口径 = [=≈]|×|÷|\frac）
import re as _re
_MARK = _re.compile(r"[=≈]|×|÷|\\frac")
l1 = [n for n in res.nodes if n.level == "L1"]
l1f = sum(1 for n in l1 if _MARK.search(n.claim))
print(f"[t26] L1 formula rate: {l1f}/{len(l1)} = {l1f/len(l1):.1%}" if l1 else "[t26] L1 empty", flush=True)
print(f"[t26] done: {out['n_nodes']} nodes, {out['wall_sec']}s, "
      f"state={out['final_state']} → {out_fp} {time.strftime('%H:%M:%S')}", flush=True)
print("[t26-all-done]", flush=True)

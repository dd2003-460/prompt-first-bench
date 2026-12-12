"""T35-r2 重跑臂：T20d 配置 + T35-r2 公式声明注入 synthesize_answer 内联 prompt + use_end2end_synthesis=True + use_elasticity_synthesis=True
+ use_formula_gate=True（四开关全开，与 T26 臂配置完全一致）。
验证 T35-r2 公式门禁完备化（修两个已知缺陷）：
  A 类·时序漏网 —— 门禁从单点(循环后)改为分解主循环每轮 decompose+质询 rework 后各调一次，
                   质询 rework 改写掉的公式形式能被当轮扫到。
  B 类·单次无重试 —— _t26_formula_rework 加 max_attempts=2 逻辑重试（第二次换提示角度）。
幂等保护：每节点门禁 rework 合计 ≤ T35-r2_MAX_GATE_ATTEMPTS 次（防循环内重复烧 LLM）。
对照：sm-t0-r5e-conv-nobudget-T26.json (L1 含公式率 91.1%，门禁 5 flag/4 fixed)。
产物: oood-probe/sm-t0-r5e-conv-nobudget-T35-r2-r2.json (+ .log)
机判: python3 mech_formula_judge.py sm-t0-r5e-conv-nobudget-T35-r2-r2.json → mech-judge-T35-r2.json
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
print(f"[t35-r2] SM={s5_state_machine.__file__}", flush=True)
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
    use_formula_gate=True,           # T26 开关（公式形式 rework 门禁，T35-r2 完备化）
)
assert cfg.use_formula_gate is True, "T35-r2 arm must have formula gate ON"
q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q
qid = "oood-s4-t0-r5e-conv-sm-T35-r2"
print(f"[t35-r2] start {time.strftime('%H:%M:%S')} qid={qid} "
      f"flags=inst:{cfg.use_inst_layer_sep}/wp:{cfg.use_workpoint_rule}"
      f"/merge:{cfg.merge_workpoint_siblings}/synth:{cfg.use_end2end_synthesis}"
      f"/elas:{cfg.use_elasticity_synthesis}/fgate:{cfg.use_formula_gate}", flush=True)
sm = DecompStateMachine(q, qid=qid, cfg=cfg)
t0 = time.time()
res = sm.run()
out = {"qid": qid, "arm": "t35-r2", "flags": {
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
out_fp = f"{AB}/oood-probe/sm-t0-r5e-conv-nobudget-T35-r2-r2.json"
json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
# T35-r2 验收快查：L1 含公式率（机判 FORMULA_MARK 口径 = [=≈]|×|÷|\frac）
import re as _re
_MARK = _re.compile(r"[=≈]|×|÷|\\frac")
l1 = [n for n in res.nodes if n.level == "L1"]
l1f = sum(1 for n in l1 if _MARK.search(n.claim))
print(f"[t35-r2] L1 formula rate: {l1f}/{len(l1)} = {l1f/len(l1):.1%}" if l1 else "[t35-r2] L1 empty", flush=True)
print(f"[t35-r2] done: {out['n_nodes']} nodes, {out['wall_sec']}s, "
      f"state={out['final_state']} → {out_fp} {time.strftime('%H:%M:%S')}", flush=True)
print("[t27-all-done]", flush=True)

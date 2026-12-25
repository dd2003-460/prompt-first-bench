#!/usr/bin/env python3
"""g-layer 小探针 B 臂: 纯 prompt gate（防御层全关, use_mechanical_filters=False）。
与 A 臂 (probe_g_layer.py) 唯一差异 = 防御过滤器开关。2026-12-25 D 问"只有 prompt gate 呢"。

用法: python3 probe_g_layer.py [out.json]
口径 = slim runner (27b @ 8787, slim prompt + g-enum), max_depth=2。
"""
import json, os, sys, time
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = f"{AB}/oood-probe/s1"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
os.environ["PFB_PROMPT_P1H_INDEX_GATESPLIT"] = f"{S1}/prompts/p1h_index_structfirst_slim.md"
import s5_state_machine, prompts, s5_pipeline
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
assert "节点定义格式" in prompts.P1H_INDEX_GATESPLIT, "slim template NOT loaded"
assert "定义闸门" not in prompts.P1H_INDEX_GATESPLIT, "slim template must NOT carry gate rules"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

_MURL, _MMODEL = "http://127.0.0.1:8787/v1/chat/completions", "qwen3.8-27b"
import ablation_harness
ablation_harness.LLM_URL = _MURL
ablation_harness.LLM_MODEL = _MMODEL
print(f"[model] {_MMODEL} @ {_MURL}", flush=True)

q = open(f"{AB}/oood-probe/q0-minq-struct.txt").read().strip()
OUT = sys.argv[1] if len(sys.argv) > 1 else f"{AB}/oood-probe/probe-glayer-nomach-1225.json"
qid = f"oood-s4-t0-glayer-nomach-27b"

sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=60, max_depth=2,
                                                        use_general_stages=True,
                                                        use_gate_split=True,
                                                        use_symbolic_purity=True,
                                                        use_anti_enumeration=True,
                                                        use_layer_gate=True,
                                                        use_mechanical_filters=False))

VERDICTS = []
_orig = sm._layer_gate_verdict
def _logged(parent_claim, children):
    v = _orig(parent_claim, children)
    VERDICTS.append({
        "at": time.strftime("%H:%M:%S"),
        "parent": parent_claim[:200],
        "n_children": len(children),
        "child_claims": [c.claim[:150] for c in children],
        "verdict": v,
    })
    print(f"  [probe-verdict] ok={v['ok']} orth={v['orthogonal']} comp={v['complete']} "
          f"n={len(children)}", flush=True)
    return v
sm._layer_gate_verdict = _logged

t0 = time.time()
res = sm.run()
dt = time.time() - t0

lv = {}
for n in sm.nodes:
    lv[n.level] = lv.get(n.level, 0) + 1
out = {
    "qid": qid, "model": _MMODEL, "wall_sec": round(dt, 1),
    "final_state": res.get("final_state") if isinstance(res, dict) else str(res),
    "n_nodes": len(sm.nodes), "levels": lv,
    "verdicts": VERDICTS,
    "nodes": [{"id": n.id, "claim": n.claim, "level": n.level,
               "status": n.status, "parent_ids": n.parent_ids}
              for n in sm.nodes],
}
with open(OUT, "w") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"[probe-done] {len(sm.nodes)} nodes {lv} gate_verdicts={len(VERDICTS)} "
      f"{dt:.0f}s → {OUT}", flush=True)

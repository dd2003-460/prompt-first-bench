"""E1 runner: B6 coverage gate ON 端到端真 LLM run (t30-b6on, 12-27).

单变量 vs run_realtask_defclosure.py: +use_coverage_gate=True。
产物: ../result/sm-b6on-27b-r{round}.json (manifest output_pattern)。
用法: python3 run.py [rounds...]  (默认 1 2 3, 已存在则 skip)
"""
import sys, os, json, time, threading, tempfile

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULT = os.path.join(EXP, "result")
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
os.environ["PFB_PROMPT_P1H_INDEX_GATESPLIT"] = f"{S1}/prompts/p1h_index_structfirst.md"
import s5_state_machine, prompts, s5_pipeline
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
assert "结构优先模式" in prompts.P1H_INDEX_GATESPLIT, "structfirst template NOT loaded"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

_MURL = "http://127.0.0.1:8787/v1/chat/completions"
_MMODEL = "qwen3.8-27b"
import ablation_harness
ablation_harness.LLM_URL = _MURL
ablation_harness.LLM_MODEL = _MMODEL
print(f"[model] {_MMODEL} @ {_MURL}", flush=True)

q = open(f"{AB}/oood-probe/q0-minq-struct.txt").read().strip()
assert "27B" in q, "minq must keep 27B anchor"

REPS = sys.argv[1:] or ["1", "2", "3"]
MAX_NODES = 160

CFG_KW = dict(max_nodes=MAX_NODES, max_depth=6,
              use_general_stages=True, use_gate_split=True,
              use_symbolic_purity=True, use_layer_gate=True,
              use_mechanical_filters=False, use_gain_depth_gate=True,
              use_def_closure=True,
              use_coverage_gate=True)

for REP in REPS:
    out_fp = os.path.join(RESULT, f"sm-b6on-27b-r{REP}.json")
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-b6on-27b-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} (E1 B6 gate ON)", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(**CFG_KW))
    assert getattr(sm.cfg, "use_coverage_gate", False) is True, "cfg NOT carrying use_coverage_gate"
    t0 = time.time()
    ckpt_fp = f"{out_fp}.ckpt"
    _stop_ckpt = threading.Event()
    def _ckpt_loop():
        while not _stop_ckpt.wait(30):
            try:
                snap = [{"id": n.id, "claim": n.claim, "level": n.level,
                         "status": n.status, "edge_type": n.edge_type,
                         "parent_ids": n.parent_ids}
                        for n in sm.nodes]
                fd, tmp = tempfile.mkstemp(dir=os.path.dirname(ckpt_fp), suffix=".tmp")
                with os.fdopen(fd, "w") as f:
                    json.dump({"qid": qid, "n_nodes": len(snap), "nodes": snap,
                               "at": time.strftime("%H:%M:%S")}, f, ensure_ascii=False)
                os.replace(tmp, ckpt_fp)
            except Exception as e:
                print(f"[CKPT-WARN] {e}", flush=True)
    _t = threading.Thread(target=_ckpt_loop, daemon=True)
    _t.start()

    res = None
    for _attempt in range(3):
        try:
            res = sm.run()
            break
        except RuntimeError as _e:
            if "L1 skeleton empty" not in str(_e) or _attempt == 2:
                raise
            print(f"[retry] L1 skeleton empty (attempt {_attempt+1}/3)", flush=True)
            _stop_ckpt.set(); _t.join(timeout=2)
            sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(**CFG_KW))
            _stop_ckpt.clear()
            _t = threading.Thread(target=_ckpt_loop, daemon=True)
            _t.start()
    _stop_ckpt.set(); _t.join(timeout=2)

    out = {"qid": qid, "arm": "b6on", "audit_source": None,
           "cfg": dict(CFG_KW),
           "question": q,
           "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids,
                      "op_relation": getattr(n, "op_relation", ""),
                      "formula": getattr(n, "formula", ""),
                      "reasoning": getattr(n, "reasoning", ""),
                      "description": getattr(n, "description", ""),
                      "evidence": getattr(n, "evidence", ""),
                      "corrected_claim": getattr(n, "corrected_claim", ""),
                      "rework_count": getattr(n, "rework_count", 0),
                      "def_rework_count": getattr(n, "def_rework_count", 0),
                      "stop_reason": getattr(n, "stop_reason", "")}
                     for n in res.nodes],
           "rework_events": res.rework_events,
           "def_closure_receipt": getattr(sm, "def_closure_receipt", None),
           "rounds_log": res.rounds_log[-30:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    try: os.remove(ckpt_fp)
    except OSError: pass
    from collections import Counter
    lv = dict(sorted(Counter(n["level"] for n in out["nodes"]).items()))
    st = dict(Counter(n["status"] for n in out["nodes"]))
    cov_events = [e for e in out["rework_events"] if e.get("type") == "coverage_rework"]
    print(f"[done] rep {REP}: {out['n_nodes']} nodes {lv}, status={st}, "
          f"coverage_rework_events={len(cov_events)}, {out['wall_sec']}s, "
          f"state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

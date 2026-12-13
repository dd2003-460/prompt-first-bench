"""结构优先臂 · 简化题面 · 瘦身 prompt + g-enum (2026-12-13 D 指令:
"gate 全部移到 gate 层, 只需要递归分解, 然后公式, 定义格式告诉就好了")。

与 run_t0_structfirst_minq.py 的唯一差异:
  1. prompt 换成 p1h_index_structfirst_slim.md (只留 递归分解+符号公式+
     节点定义格式; 正交/完备/深度/定义闸门/例外收账/反枚举 全部下沉 gate 层)
  2. cfg 加 use_anti_enumeration=True (g-enum: 机械同父同公式簇 0 LLM +
     同父兄弟 LLM 判轴, 枚举簇合并成集合节点)
gate 层: use_gate_split (g-quant/g-reason/g-mech) + use_symbolic_purity (g-sym)
+ use_anti_enumeration (g-enum) 全开 = 验证职责完整落在 gate 层。
输出 sm-t0-structfirst-minq-slim-{MTAG}-r{REP}.json (与旧 prompt 臂并存)。
"""
import sys, os, json, time, threading, tempfile
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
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

# 模型切换 (与 minq runner 同口径): monkey-patch ablation_harness 模块级全局
MODELS = {
    "qwen435a3b": ("http://127.0.0.1:8000/v1/chat/completions", "Qwen4-35B-A3B-oQ4e-mtp"),
    "27b": ("http://127.0.0.1:8787/v1/chat/completions", "qwen3.8-27b"),
}
MODEL = "27b"
_args = sys.argv[1:]
_clean = []
_i = 0
while _i < len(_args):
    _v = _args[_i]
    if _v == "--model" and _i + 1 < len(_args):
        MODEL = _args[_i + 1]; _i += 2; continue
    if _v.startswith("--model="):
        MODEL = _v.split("=", 1)[1]; _i += 1; continue
    _clean.append(_v); _i += 1
sys.argv = [sys.argv[0]] + _clean
assert MODEL in MODELS, f"unknown model {MODEL}"
_MURL, _MMODEL = MODELS[MODEL]
import ablation_harness
ablation_harness.LLM_URL = _MURL
ablation_harness.LLM_MODEL = _MMODEL
print(f"[model] {_MMODEL} @ {_MURL}", flush=True)

# 简化题面 (与正典 q0 并存, 不覆盖)
q = open(f"{AB}/oood-probe/q0-minq-struct.txt").read().strip()
assert "90 : 9 : 1" not in q and "64K" not in q, "minq must NOT carry task profile"
assert "27B" in q, "minq must keep 27B anchor"

REPS = sys.argv[1:] or ["1"]
MAX_NODES = 160
_clean = []
_i = 0
while _i < len(REPS):
    _v = REPS[_i]
    if _v == "--max-nodes" and _i + 1 < len(REPS):
        MAX_NODES = int(REPS[_i + 1]); _i += 2; continue
    if _v == "--max-nodes":
        _i += 1; continue
    if _v.startswith("--max-nodes="):
        MAX_NODES = int(_v.split("=", 1)[1]); _i += 1; continue
    _clean.append(_v); _i += 1
REPS = _clean
MTAG = MODEL
USE_LAYER_GATE = os.environ.get("PFB_USE_LAYER_GATE", "0") == "1"
GLTAG = "-glayer" if USE_LAYER_GATE else ""
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-t0-structfirst-minq-slim-{MTAG}{GLTAG}-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-t0-structfirst-minq-slim-{MTAG}{GLTAG}-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} (slim prompt + g-enum, model={MTAG}, layer_gate={USE_LAYER_GATE})", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=MAX_NODES, max_depth=6,
                                                             use_general_stages=True,
                                                             use_gate_split=True,
                                                             use_symbolic_purity=True,
                                                             use_anti_enumeration=True,
                                                             use_layer_gate=USE_LAYER_GATE))
    assert getattr(sm.cfg, "use_anti_enumeration", False) is True, "cfg NOT carrying use_anti_enumeration"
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
    # L1 重试 (与 minq runner 同口径: 435a3b 偶发 L1 骨架 JSON 解析失败)
    res = None
    for _attempt in range(3):
        try:
            res = sm.run()
            break
        except RuntimeError as _e:
            if "L1 skeleton empty" not in str(_e) or _attempt == 2:
                raise
            print(f"[retry] L1 skeleton empty (attempt {_attempt+1}/3), 重建状态机重跑", flush=True)
            _stop_ckpt.set(); _t.join(timeout=2)
            sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=MAX_NODES, max_depth=6,
                                                                    use_general_stages=True,
                                                                    use_gate_split=True,
                                                                    use_symbolic_purity=True,
                                                                    use_anti_enumeration=True,
                                                                    use_layer_gate=USE_LAYER_GATE))
            _stop_ckpt.clear()
            _t = threading.Thread(target=_ckpt_loop, daemon=True)
            _t.start()
    _stop_ckpt.set(); _t.join(timeout=2)
    out = {"qid": qid, "arm": "t0_structfirst_minq_slim", "audit_source": None,
           "cfg": {"max_nodes": MAX_NODES, "max_depth": 6, "use_general_stages": True,
                   "use_gate_split": True, "use_symbolic_purity": True,
                   "use_anti_enumeration": True,
                   "mech_patches": ["structfirst-symbolic-tree-param-table", "minq-structure-only",
                                    "slim-prompt-gates-in-gate-layer"]},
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
                      "wpoint": getattr(n, "wpoint", False)}
                     for n in res.nodes],
           "rework_events": res.rework_events,
           "rounds_log": res.rounds_log[-30:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    try: os.remove(ckpt_fp)
    except OSError: pass
    from collections import Counter
    lv = dict(sorted(Counter(n["level"] for n in out["nodes"]).items()))
    st = dict(Counter(n["status"] for n in out["nodes"]))
    n_enum = sum(1 for e in out["rework_events"] if e.get("type") == "gate_enum")
    print(f"[done] rep {REP}: {out['n_nodes']} nodes {lv}, status={st}, gate_enum events={n_enum}, "
          f"{out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

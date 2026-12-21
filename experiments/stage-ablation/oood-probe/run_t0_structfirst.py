"""结构优先臂 (2026-12-13 D 指令: 先结构, 公式出来后机械遍历参数即可)。

与原题并存 (q0-deploy-27b.txt 不动), 状态机不变 (同一个 s5_state_machine),
唯一差异 = 分解模板换成 p1h_index_structfirst.md:
  树里只允许符号公式 + 参数表节点(source=param), 禁止硬件型号/裸数值物化。
走既有 --gate-split 路径 (P1H_INDEX_GATESPLIT 整模板替换, env 在 import 前设),
overlay 不挂 (整模板替换=实验者自管模板, 见 run_t0_mech8_gs.py 头部注释)。
输出 oood-probe/sm-t0-structfirst-r{REP}.json, 与 mech8-gs 系分开存放。
"""
import sys, os, json, time, threading, tempfile
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
# 结构优先: 整模板替换 (P1H_INDEX_GATESPLIT ← structfirst 模板)。
# 不设 overlay / axes: structfirst 模板自带全部规则, 域轴 hint 包不注入
# (结构臂不背域机制链负载; 机械 gate 层照跑, 通用判据)。
os.environ["PFB_PROMPT_P1H_INDEX_GATESPLIT"] = f"{S1}/prompts/p1h_index_structfirst.md"
import s5_state_machine, prompts, s5_pipeline
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
# 模板真的换上了 (防 env 未生效退回默认模板)
assert "结构优先模式" in prompts.P1H_INDEX_GATESPLIT, "structfirst template NOT loaded"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q, "must not contain audit warning"

REPS = sys.argv[1:] or ["1"]
MAX_NODES = 160
MAX_DEPTH = 6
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
    if _v == "--max-depth" and _i + 1 < len(REPS):
        MAX_DEPTH = int(REPS[_i + 1]); _i += 2; continue
    if _v.startswith("--max-depth="):
        MAX_DEPTH = int(_v.split("=", 1)[1]); _i += 1; continue
    _clean.append(_v); _i += 1
REPS = _clean
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-t0-structfirst-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-t0-structfirst-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} (structfirst: 符号公式树+参数表, 禁硬件物化)", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=MAX_NODES, max_depth=MAX_DEPTH,
                                                             use_general_stages=True,
                                                             use_gate_split=True,
                                                             use_symbolic_purity=True))
    assert getattr(sm.cfg, "use_gate_split", False) is True, "cfg NOT carrying use_gate_split"
    assert getattr(sm.cfg, "use_symbolic_purity", False) is True, "cfg NOT carrying use_symbolic_purity"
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
    res = sm.run()
    _stop_ckpt.set(); _t.join(timeout=2)
    out = {"qid": qid, "arm": "t0_structfirst", "audit_source": None,
           "cfg": {"max_nodes": MAX_NODES, "max_depth": MAX_DEPTH, "use_general_stages": True,
                   "use_gate_split": True,
                   "mech_patches": ["structfirst-symbolic-tree-param-table"]},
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
                      "rework_count": getattr(n, "rework_count", 0)}
                     for n in res.nodes],
           "rework_events": res.rework_events,
           "rounds_log": res.rounds_log[-30:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    try: os.remove(ckpt_fp)
    except OSError: pass
    from collections import Counter
    lv = dict(sorted(Counter(n["level"] for n in out["nodes"]).items()))
    st = dict(Counter(n["status"] for n in out["nodes"]))
    print(f"[done] rep {REP}: {out['n_nodes']} nodes {lv}, status={st}, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

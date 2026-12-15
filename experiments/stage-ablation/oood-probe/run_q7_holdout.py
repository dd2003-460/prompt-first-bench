"""留出题面冻结管线实测 (2026-12-15): 回应 Gemini4 反方审查「单题面验证+超参在 T0 反馈下调=隐性过拟合」。

与 run_t0_mech8_gs.py 的差异（且仅有）:
  1. 题面换成 q7-laptop.txt (personal-07 笔记本域, 44 节点 gold 树 bench/personal/gold/q7/tree.md)
  2. 不挂 T0 overlay (PFB_PROMPT_P1H_OVERLAY 不设) —— 通用模板原样, 零 T0 特化
  3. 不挂 gate-split (T0 域轴文件是 T0 特化件, 留出题面不能用)
其余一字不改: 同 s1 shadow SM / 同 9 门禁 / use_general_stages=True / max_nodes=160 max_depth=6
/ 同 LLM (8787 qwen3.8-27b-mtp) / 同判官 (ruler/score_per_node_judge.py --gold q7/tree.md)。

判分: 单 run 全量判分 (<300 节点不分块) + 8 run 合并后分块判分 (若合并树 >400 节点)。
输出 sm-q7-holdout-r{REP}.json。
"""
import sys, os, json, time, threading, tempfile
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
# 关键: 不设 PFB_PROMPT_P1H_OVERLAY —— 留出题面用纯通用模板 (T0 overlay 是 T0 特化件)
assert not os.environ.get("PFB_PROMPT_P1H_OVERLAY"), "holdout must run WITHOUT T0 overlay"
assert not os.environ.get("PFB_GATESPLIT_AXES_FILE"), "holdout must run WITHOUT gate-split"
import s5_state_machine, prompts, s5_pipeline
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
assert s5_pipeline.__file__.startswith(S1), f"WRONG pipeline: {s5_pipeline.__file__}"
# 通用模板断言 (无 T0 overlay 时 = 基础 6 门禁 a/b/c/e/f/g; T0 overlay 加的 d/h 是 T0 特化件)
assert "【硬停门禁（违反即整轮作废）】" in s5_pipeline.P1H_INDEX, "base hard-stop gate MISSING"
assert "只有六条都不满足" in s5_pipeline.P1H_INDEX, "base gate count (6) MISSING"
assert "【标称→有效机制链（总门禁）】" not in s5_pipeline.P1H_INDEX, "T0 overlay leaked into holdout template"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q7-laptop.txt").read().strip()
assert "【前提审计】" not in q, "holdout arm must not contain audit warning"
MAX_NODES = 160
REPS = sys.argv[1:] or ["1"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-q7-holdout-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-q7-holdout-sm-r{REP}"
    print(f"[start] Q7-holdout rep {REP} {time.strftime('%H:%M:%S')} "
          f"(frozen pipeline: mech8-gs cfg, NO T0 overlay, NO gate-split)", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=MAX_NODES, max_depth=6,
                                                             use_general_stages=True))
    assert getattr(sm.cfg, "use_general_stages", False) is True, "cfg NOT carrying use_general_stages"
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
    out = {"qid": qid, "arm": "q7_holdout_frozen", "audit_source": None,
           "cfg": {"max_nodes": MAX_NODES, "max_depth": 6, "use_general_stages": True,
                   "t0_overlay": False, "gate_split": False,
                   "note": "frozen pipeline from T0 tuning, zero Q7-specific adaptation"},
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
    print(f"[done] rep {REP}: {out['n_nodes']} nodes {lv}, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

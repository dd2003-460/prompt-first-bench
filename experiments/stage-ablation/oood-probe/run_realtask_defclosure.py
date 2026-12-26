"""真实调研任务臂 · 展开控制单变量干预 (T27 A3, 2026-12-25)。

与 run_realtask_gaindepth.py 的差异仅一处: use_def_closure=True (T28 定义闭合+真叶子判定,
边际增益决定停止 → 树可靠展开到满预算或增益枯竭, 治展开随机性 44↔160)。
其余口径 (题面/模板/预算/检索/verify/综合/gate 判据) 逐字一致。单变量纪律:
只改停止规则, 不改 fanout/gate 判据/verify/题面。

与完整 T0 (q0-deploy-27b.txt) 并存, 正典题面不动。唯一差异 = 题面去掉任务画像
(缓存比 90:9:1 / 64K / 20 token/s / 通过率), 只留"27B 本地部署 + 候选硬件性价比结构"。
赌点: 任务画像细节是诱发模型往实例化钻的诱因之一, 去掉后结构分解更干净。
口径警示: 题面合法数值变少 (90:9:1/64K/20token/s 不再是题面给定), 可比指标 =
硬件泄漏率 / sibling 笛卡尔积 / degraded 率, 不是结构覆盖率 (cache 因子没了树会变小)。
状态机 / 模板 / gate 全同 structfirst 臂, 输出 sm-t0-structfirst-minq-r{REP}.json。
"""
import sys, os, json, time, threading, tempfile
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

# 模型切换 (2026-12-13 D 指令: 435a3b 也跑一遍)。唯一 LLM 路径 =
# harness_backend.LocalLLMBackend → ablation_harness.call_llm (读模块级全局
# LLM_URL/LLM_MODEL, 调用时取值), monkey-patch 这两个全局即可, 不碰任何文件。
# 默认关 (27b@8787, 与 r1/r2/minq-27b 同口径); --model qwen435a3b 切 omlx@8000。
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
MTAG = MODEL  # 输出文件名带模型标签, 防 27b/435a3b 撞名
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-realtask-defclosure-{MTAG}-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-realtask-defclosure-{MTAG}-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} (T28 def-closure 单变量, model={MTAG})", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=MAX_NODES, max_depth=6,
                                                             use_general_stages=True,
                                                             use_gate_split=True,
                                                             use_symbolic_purity=True,
                                                             use_layer_gate=True,
                                                             use_mechanical_filters=False,
                                                             use_gain_depth_gate=True,
                                                             use_def_closure=True))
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
    # L1 重试 (2026-12-13): 435a3b 偶发 L1 骨架 JSON 解析失败 (max_tokens=2048
    # 截断/prose 包裹 → _extract_json 拿不到 dimensions → "L1 skeleton empty")。
    # 复现实测同 prompt 重试可出干净 JSON。runner 层重试, 不碰共享状态机。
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
                                                                    use_layer_gate=True,
                                                                    use_mechanical_filters=False,
                                                                    use_gain_depth_gate=True,
                                                                    use_def_closure=True))
            _stop_ckpt.clear()
            _t = threading.Thread(target=_ckpt_loop, daemon=True)
            _t.start()
    _stop_ckpt.set(); _t.join(timeout=2)
    out = {"qid": qid, "arm": "realtask_defclosure", "audit_source": None,
           "cfg": {"max_nodes": MAX_NODES, "max_depth": 6, "use_general_stages": True,
                   "use_gate_split": True, "use_symbolic_purity": True,
                   "use_layer_gate": True, "use_mechanical_filters": False, "use_gain_depth_gate": True, "use_def_closure": True,
                   "mech_patches": ["structfirst-symbolic-tree-param-table", "minq-structure-only", "S84-purellm: use_layer_gate=True + use_mechanical_filters=False", "T27-A3: use_gain_depth_gate=True (expansion-control single-var)", "T28: use_def_closure=True (def-closure single-var)"]},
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
    print(f"[done] rep {REP}: {out['n_nodes']} nodes {lv}, status={st}, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

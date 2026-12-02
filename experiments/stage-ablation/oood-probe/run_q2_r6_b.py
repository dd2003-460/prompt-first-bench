"""R6 臂 B: rework+本地检索（Q2, 27b MTP, 单 rep）
克隆 run_q2_bare.py 的 SM 配置（s1 shadow 路径/sys.path 顺序/webllm flag/
ObjectiveConfig(max_nodes=40,max_depth=4)/输出 JSON 结构），唯一改动：
在 SM rework 触发的重核验里，把 _local_corpus_search 命中的本地 snippet
合并进 verify_node 的 srcs（= rework prompt 的 evidence 段）。
接线方式（卡允许"实验脚本层包一层，不改生产源码"）：
  - monkeypatch s5_state_machine.verify_node：仅当 rework 进行中（flag 门控）
    时，用 node.search_query/claim 调 research_hook._local_corpus_search(qid='gpu')，
    命中的 srcs 追加到原 srcs 尾部再交给原 verify_node。
  - monkeypatch _rework_angle/_rework_directed 进出时置 flag。
不改生产 graph025.py / s1 源码。webllm 保持关（与 A 基线同口径）；本 run 检索=纯本地 corpus。
输出: oood-probe/sm-q2-r6b-r{REP}.json
"""
import sys, os, json, time
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine, prompts
assert (s5_state_machine.__file__ or "").startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert (prompts.__file__ or "").startswith(S1), f"WRONG prompts: {prompts.__file__}"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True  # 与 A 基线同口径：关 webllm
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/oood-probe/q2-question.txt").read().strip()
assert "【前提审计】" not in q

# ── 臂 B 接线：rework 重核验时把本地检索 snippet 合并进 evidence 段（srcs）──
_R6_REWORK_ACTIVE = [False]
_orig_verify = s5_state_machine.verify_node
_r6_local_log = []

def _patched_verify(node, srcs):
    if _R6_REWORK_ACTIVE[0]:
        try:
            query = node.get("search_query") or node.get("claim", "")
            hits = research_hook._local_corpus_search(query, max_results=2, qid="gpu")
        except Exception as e:
            hits = []
            print(f"  [R6-B] local retrieval error: {e}", flush=True)
        if hits:
            srcs = list(srcs or []) + hits
            _r6_local_log.append({"node_id": node.get("id"), "query": query[:80],
                                  "hits": len(hits),
                                  "titles": [h.get("title") for h in hits]})
            print(f"  [R6-B] rework {node.get('id')}: +{len(hits)} local src(s) "
                  f"{[h.get('title') for h in hits]}", flush=True)
        else:
            _r6_local_log.append({"node_id": node.get("id"), "query": query[:80],
                                  "hits": 0, "degraded": True})
            print(f"  [R6-B] rework {node.get('id')}: local retrieval EMPTY (degraded step)", flush=True)
    return _orig_verify(node, srcs)

s5_state_machine.verify_node = _patched_verify

def _gate_rework(orig):
    def wrapper(self, node, *a, **kw):
        _R6_REWORK_ACTIVE[0] = True
        try:
            return orig(self, node, *a, **kw)
        finally:
            _R6_REWORK_ACTIVE[0] = False
    return wrapper

DecompStateMachine._rework_angle = _gate_rework(DecompStateMachine._rework_angle)
DecompStateMachine._rework_directed = _gate_rework(DecompStateMachine._rework_directed)

REPS = sys.argv[1:] or ["1"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-q2-r6b-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True); continue
    qid = f"oood-r6b-q2-sm-r{REP}"
    print(f"[start] R6-B rep {REP} {time.strftime('%H:%M:%S')}", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=40, max_depth=4))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "r6b_rework_local_retrieval", "audit_source": None,
           "question": q, "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "retrieval_note": "webllm OFF (与 A 同口径); 臂B=rework 重核验时并入本地 corpus 检索 "
                             "(research_hook._local_corpus_search, term-density 重排 571317dc9, qid='gpu')",
           "r6_local_retrieval_log": _r6_local_log,
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids}
                     for n in res.nodes],
           "rework_events": res.rework_events,
           "rounds_log": res.rounds_log[-20:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[done] R6-B rep {REP}: {out['n_nodes']} nodes, {out['wall_sec']}s, state={out['final_state']} "
          f"local-rework-steps={len(_r6_local_log)} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done] R6-B", flush=True)

"""S4 T0 mech7 臂: 与 mech5 同构（同 s1 shadow/同题面/同七门禁 prompt），
唯一差异 = 输出序列化带三字段契约 formula/description/reasoning（生成端结构化契约,
s5_pipeline.P1H_INDEX 已含字段指令, commit c696e3523）。
目的: 测量字段契约对机械判分（mech_predicate_layer 21 谓词）的效果 delta。
对照: mech5 中位 0.7143 (r1-r5, 无字段序列化)。
arm='t0_mech7'。输出 oood-probe/sm-t0-mech7-r{REP}.json。
"""
import sys, os, json, time
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine, prompts, s5_pipeline
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
assert s5_pipeline.__file__.startswith(S1), f"WRONG pipeline: {s5_pipeline.__file__}"
# mech5 七门禁正面断言（与 mech5 相同 prompt）
assert "【标称→有效机制链（总门禁）】" in s5_pipeline.P1H_INDEX, "master gate MISSING"
assert "只有七条都不满足" in s5_pipeline.P1H_INDEX, "gate count 7 MISSING"
# 字段契约正面断言（mech7 新增）
for _fld in ["formula", "description", "reasoning"]:
    assert _fld in s5_pipeline.P1H_INDEX, f"field contract MISSING: {_fld}"
# 泄漏负面断言（与 mech5 相同）
for _bad in ["util=(AI/ridge)", "cuBLAS", "向量核", "参数流/中间结果流/状态缓存流",
             "矩阵乘类与逐元素类", "技术淘汰/代际更替", "符号可否翻转", "≥5%", "九条"]:
    assert _bad not in s5_pipeline.P1H_INDEX, f"LEAK REMAINS: {_bad}"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q, "mech arm must not contain audit warning"

REPS = sys.argv[1:] or ["1"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-t0-mech7-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-t0-mech7-sm-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} (max_nodes=120 max_depth=6 + field-contract-serialization)", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=120, max_depth=6))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "t0_mech7", "audit_source": None,
           "cfg": {"max_nodes": 120, "max_depth": 6, "mech_patches": ["mech7-field-contract"]},
           "question": q,
           "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids,
                      "formula": getattr(n, "formula", ""),
                      "description": getattr(n, "description", ""),
                      "reasoning": getattr(n, "reasoning", "")}
                     for n in res.nodes],
           "rework_events": res.rework_events,
           "rounds_log": res.rounds_log[-30:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    from collections import Counter
    lv = dict(sorted(Counter(n["level"] for n in out["nodes"]).items()))
    nf = sum(1 for n in out["nodes"] if n["formula"])
    print(f"[done] rep {REP}: {out['n_nodes']} nodes {lv}, formula={nf}/{out['n_nodes']}, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

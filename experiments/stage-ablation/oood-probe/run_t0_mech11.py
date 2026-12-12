"""S4 T0 mech6 臂: 与 mech4 同构（同 s1 shadow/同题面/同输出结构），
与 mech4 唯一差异 = ①九门禁坍缩为七条：(a)(b)(c) 原样 + (d) 扩为「标称→有效机制链」总门禁
（四条物理退化轴：访问模式[含算子分段]/执行路径dispatch/缓存驻留/竞争条件，吸收原 (g)(i) 机制家族）
+ (e)(f) 去 gold 词汇（删实例列举/任意阈值）+ (h)→(g) 原样保留
②删除 (i) 的 util=(AI/ridge)×η 恒等式模板（gate-audit 判定 = gold 叶子 N-3.2.8.3 原句，最重泄漏点）
③max_nodes 160→120 回退（减门禁挤占/稀释，对冲 mech4 −0.058 回归）。
目的: 军师战略重框——0.9 只需 47/52 且全在 49 并集内，真正杠杆 = 压方差 + 提中位；
     堆特化门禁边际≈0 且放大方差（mech4 中位 0.721 < mech3 0.7500）。
无泄漏: 泄漏词负面断言（util=(AI/ridge)/cuBLAS/向量核/gold 实例词汇）见下方 assert。
arm='t0_mech6'。输出 oood-probe/sm-t0-mech11-{REP}-{SUF}.raw.json。多 rep 取中位压方差。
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
# mech6 正面断言
assert "【标称→有效机制链（总门禁）】" in s5_pipeline.P1H_INDEX, "mech6 master gate MISSING"
assert "轴1 访问模式" in s5_pipeline.P1H_INDEX, "axis1 MISSING"
assert "轴2 执行路径 dispatch" in s5_pipeline.P1H_INDEX, "axis2 MISSING"
assert "轴3 缓存驻留层级" in s5_pipeline.P1H_INDEX, "axis3 MISSING"
assert "轴4 竞争条件" in s5_pipeline.P1H_INDEX, "axis4 MISSING"
assert "可辩护的量化忽略判据" in s5_pipeline.P1H_INDEX, "mech6 (e) de-golded MISSING"
assert "只有七条都不满足" in s5_pipeline.P1H_INDEX, "gate count 7 MISSING"
# mech6 泄漏负面断言（gate-audit 判定的 gold 反编译词汇必须全部消失）
for _bad in ["util=(AI/ridge)", "cuBLAS", "向量核", "参数流/中间结果流/状态缓存流",
             "矩阵乘类与逐元素类", "技术淘汰/代际更替", "符号可否翻转", "≥5%", "九条"]:
    assert _bad not in s5_pipeline.P1H_INDEX, f"LEAK REMAINS: {_bad}"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q, "mech arm must not contain audit warning"

REPS = sys.argv[1:-1] or ["1"]
SUF = sys.argv[-1]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-t0-mech11-{REP}-{SUF}.raw.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-t0-mech11-r{REP}-{SUF}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} (mech11 leg {SUF} max_nodes=120)", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=120, max_depth=6))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "t0_mech11", "audit_source": None,
           "cfg": {"max_nodes": 120, "max_depth": 6, "mech_patches": ["mech11-ensemble-3leg"]},
           "question": q,
           "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids}
                     for n in res.nodes],
           "rework_events": res.rework_events,
           "rounds_log": res.rounds_log[-30:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    from collections import Counter
    lv = dict(sorted(Counter(n["level"] for n in out["nodes"]).items()))
    print(f"[done] rep {REP}: {out['n_nodes']} nodes {lv}, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

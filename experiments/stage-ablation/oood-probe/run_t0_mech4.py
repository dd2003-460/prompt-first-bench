"""S4 T0 mech 臂: 与 run_t0_deep.py 同构（同 s1 shadow/同 webllm flag/同题面/同输出结构），
与 mech3 臂唯一差异 = ①(f)(g)(h) 按 (e) 硬化同款升级为 claim 字段硬要求（mech3 暴露：开放式门禁被笼统节点廉价满足）②新增 (i) 计算单元侧退化门禁（簇 B 残余：L2 驻留/cuBLAS 小 M 路由/向量核恒等式）③max_nodes 120→160（mech3 九门禁挤占 per-layer cap，抬预算减挤占）。
目的: deep 臂 17-miss 中最大簇 B（N-3.2.4~3.2.8.x 带宽/gather/L2/M=1 微观机制链, 9 节点）
     judge 点名『直接用理论峰值带宽, 未展开访问模式→利用率折损→实际值的机制链』。
     补丁 (d) 域无关: 凡速率/带宽/效率/命中率/占空比/寿命类量取标称值即收树 → 强制展开退化机制。
无泄漏: 补丁是通用判据（不点名 T0 硬件/量化/并发）, 题面一字未动。
arm='t0_mech'。输出 oood-probe/sm-t0-mech4-r{REP}.json。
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
assert "(d) 其 claim 给出的是速率" in s5_pipeline.P1H_INDEX, "mech patch (d) MISSING"
assert "(e) 其 claim 涉及一次计算" in s5_pipeline.P1H_INDEX, "mech patch (e) MISSING"
assert "(f) 其 claim 涉及资产/硬件/设备" in s5_pipeline.P1H_INDEX, "mech patch (f) MISSING"
assert "(g) 其 claim 涉及一个计算阶段" in s5_pipeline.P1H_INDEX, "mech patch (g) MISSING"
assert "(h) 其 claim 给出利用率/吞吐/成本类结论" in s5_pipeline.P1H_INDEX, "mech patch (h) MISSING"
assert "比例 ≥5% 即不可忽略" in s5_pipeline.P1H_INDEX, "mech patch (e)-quantify MISSING"
assert "访问模式类别（顺序大块读/随机 gather" in s5_pipeline.P1H_INDEX, "mech patch (e)-pattern-hard MISSING"
assert "只有九条都不满足" in s5_pipeline.P1H_INDEX, "gate count 9 MISSING"
assert "(i) 其 claim 给出计算单元的利用率" in s5_pipeline.P1H_INDEX, "mech patch (i) MISSING"
assert "两条路径的子节点 claim 必须显式写明" in s5_pipeline.P1H_INDEX, "mech patch (f)H MISSING"
assert "只写整个阶段的笼统瓶颈结论" in s5_pipeline.P1H_INDEX, "mech patch (g)H MISSING"
assert "隐式吸收进吞吐/成本公式而不单独成节点" in s5_pipeline.P1H_INDEX, "mech patch (h)H MISSING"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q, "mech arm must not contain audit warning"

REPS = sys.argv[1:] or ["1"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-t0-mech4-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-t0-mech4-sm-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} (max_nodes=120 max_depth=6 + mech-patch-d+eH+fH+gH+hH+i, max_nodes=160)", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=160, max_depth=6))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "t0_mech4", "audit_source": None,
           "cfg": {"max_nodes": 160, "max_depth": 6, "mech_patches": ["d","eH","fH","gH","hH","i"], "max_nodes": 160},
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

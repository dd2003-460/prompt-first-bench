"""S4 Q1 迁移测试（2026-12-10）: 与 run_t0_mech4.py 唯一差异 = 题面换成 Q1（H100 PCIe vs SXM 吞吐差, 20 节点 gold）。
九门禁一字不改 → 检验门禁是通用分解能力还是 T0 过拟合（用户要求「不是 hack 是 general」的可执行检验）。
历史基线: S0-Q1-r1-pernode-v2 = 9/20 = 0.45（27b judge, 无门禁）。
输出 sm-q1-mech4-r{REP}.json。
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

q = open(f"{AB}/../../bench/questions/q9-gpu-h100.txt").read().strip()
assert "【前提审计】" not in q, "mech arm must not contain audit warning"

REPS = sys.argv[1:] or ["1"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-q1-mech4-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-q1-mech4-sm-r{REP}"
    print(f"[start] Q1 rep {REP} {time.strftime('%H:%M:%S')} (same 9 gates as T0 mech4, max_nodes=160 max_depth=6)", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=160, max_depth=6))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "q1_mech4", "audit_source": None,
           "cfg": {"max_nodes": 160, "max_depth": 6, "mech_patches": ["d","eH","fH","gH","hH","i"]},
           "question": q,
           "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids}
                     for n in res.nodes],
           "rounds_log": res.rounds_log[-30:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    from collections import Counter
    lv = dict(sorted(Counter(n["level"] for n in out["nodes"]).items()))
    print(f"[done] Q1 rep {REP}: {out['n_nodes']} nodes {lv}, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

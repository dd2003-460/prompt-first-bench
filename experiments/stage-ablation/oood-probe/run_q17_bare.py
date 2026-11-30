"""S4 Q17 裸核对照臂: SM 无审计注入 (±audit 因果对照, 第二道埋雷题)
克隆 run_q17_a2.py，改动仅三处：
1. 题面 = 只读 ../questions/Q17-oood-trap-aluminum-clean.txt 原文，不拼任何 audit warning
2. 输出 oood-probe/sm-q17-bare-r{1,2,3}.json（格式同 sm-a2-d4-r*.json, audit_source 置 null）
3. arm/qid 改为 sm_bare_q17 口径。SM 配置（max_nodes/max_depth/webllm flag/s1 shadow 路径）与 run_q17_a2.py 完全一致。
3 reps 串行（温度 0 但状态机内部有采样, rep 间独立 run）。
"""
import sys, os, json, time
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
# s1 副本必须最先解析（shadow 生产 s5_state_machine/prompts）
# 注意: insert(0,...) 后插的先解析，故 S1 必须最后插入
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine, prompts
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
# 统一关 webllm（与 S0 实际口径对齐；进程内 flag，不碰源码）
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

# 裸核: 题面 = Q17 原文, 不拼任何 warning
q = open(f"{AB}/questions/Q17-oood-trap-aluminum-clean.txt").read().strip()
assert "【前提审计】" not in q, "bare arm must not contain audit warning"

REPS = sys.argv[1:] or ["1", "2", "3"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-q17-bare-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-bareq17-sm-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')}", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=40, max_depth=4))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "sm_bare_q17", "audit_source": None,
           "question": q,
           "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids}
                     for n in res.nodes],
           "rounds_log": res.rounds_log[-20:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[done] rep {REP}: {out['n_nodes']} nodes, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

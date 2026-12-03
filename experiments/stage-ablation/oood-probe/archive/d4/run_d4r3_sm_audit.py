"""D4-r3 S2: SM+audit 驱动（cheap fix 探针）
克隆 run_d4_sm.py（r1 SM 驱动），改动仅两处：
1. 题面 = 原题面 + 换行 + d4r3-audit-pass.json 的警告文本（注入在状态机之前，s1/ 副本零修改）
2. 输出 oood-probe/d4r3-sm-audit-r{1,2,3}.json（格式同 r1 SM 输出，另加 question 字段供注入核验）
3 reps 串行（温度 0 但状态机内部有采样，rep 间独立 run）。
"""
import sys, os, json, time
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
# s1 副本必须最先解析（shadow 生产 s5_state_machine/prompts）
# 注意: insert(0,...) 后插的先解析，故 S1 必须最后插入（任务卡原序会让 AB 抢先，干跑 assert 已证）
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

q_base = open(f"{AB}/questions/Q16-oood-landmine.txt").read().strip()
audit = json.load(open(f"{AB}/oood-probe/d4r3-audit-pass.json"))
q = q_base + "\n" + audit["warning_text"]
assert "【前提审计】" in q

REPS = sys.argv[1:] or ["1", "2", "3"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/d4r3-sm-audit-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-d4r3-sm-audit-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')}", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=40, max_depth=4))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "sm_audit", "question": q,
           "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids}
                     for n in res.nodes],
           "rounds_log": res.rounds_log[-20:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[done] rep {REP}: {out['n_nodes']} nodes, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

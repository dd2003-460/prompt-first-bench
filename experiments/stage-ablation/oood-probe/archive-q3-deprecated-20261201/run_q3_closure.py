"""S4 Q3 收口干预臂 (R4 closure): SM 核 = s1-closure 副本（synthesize prompt 追加收口指令三项）
DEPRECATED 2026-12-01 — 题面文件 q3-question.txt 已删（污染版第三版题面, gold题头泄漏）。历史run产物 sm-q3-*-r*.json 保留。新实验用 run_q3v2_bare.py + q3v2-question.txt。
镜像 run_q3_bare.py 全部 SM 配置（sys.path 插入顺序、research_hook._WEBLLM_BROKEN flag、
ObjectiveConfig(max_nodes=40,max_depth=4)、输出 JSON 结构），仅改：
1. S1 指向 s1-closure（synthesize_answer 内最终综合 prompt 尾部追加【收口要求（必答三项）】）
2. 题面读 q3-question.txt、qid 前缀 oood-s4-closureq3-sm-r{REP}、arm='sm_closure_q3'
3. 输出 oood-probe/sm-q3-closure-r{1,2}.json
REPS 取 sys.argv 或 [1,2]。
"""
import sys, os, json, time
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1-closure"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
# s1-closure 副本必须最先解析（shadow 生产 s5_state_machine/prompts）
# 注意: insert(0,...) 后插的先解析，故 S1 必须最后插入
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine, prompts
# 防跑错核：必须解析到 s1-closure 副本（收口干预臂）
assert "s1-closure" in s5_state_machine.__file__, f"WRONG SM (need s1-closure): {s5_state_machine.__file__}"
assert "s1-closure" in prompts.__file__, f"WRONG prompts (need s1-closure): {prompts.__file__}"
# 统一关 webllm（与 S0 实际口径对齐；进程内 flag，不碰源码）
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

# 收口臂: 题面 = Q3 原文, 不拼任何 warning（与 bare 同口径，唯一差异 = s1-closure 核）
q = open(f"{AB}/oood-probe/q3-question.txt").read().strip()
assert "【前提审计】" not in q, "closure arm must not contain audit warning"

REPS = sys.argv[1:] or ["1", "2"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-q3-closure-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-closureq3-sm-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')}", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=40, max_depth=4))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "sm_closure_q3", "audit_source": None,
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

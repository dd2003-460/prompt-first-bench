"""R6 臂 C: 函数表达假设（Q2, 27b MTP, 单 rep）
克隆 run_q2_bare.py 的 SM 配置（s1 shadow 路径/sys.path 顺序/webllm flag/
ObjectiveConfig(max_nodes=40,max_depth=4)/输出 JSON 结构），唯一改动：
题面后追加一段"函数表达引导"——允许/引导答案形态 = 函数形式（roofline 等
第一性原理）+ 参数显式假设（标 assumed/measured 来源）。测: 官方 scorer 对
"假设参数+声明来源"的答案是否给分（检验 gold 口径过严假设）。
无检索（与 A 同口径，纯 prompt 形态干预）。
输出: oood-probe/sm-q2-r6c-r{REP}.json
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

base_q = open(f"{AB}/oood-probe/q2-question.txt").read().strip()

# 臂 C 引导段（函数表达假设：函数形式 + 参数显式假设 + 来源标注）
FUNC_GUIDANCE = (
    "\n\n【答案形态要求（函数表达）】\n"
    "对每个定量结论，用【函数形式】表达：写出目标量 = f(参数1, 参数2, ...) 的显式公式"
    "（第一性原理/roofline 式推导优先），不要只给定性描述。\n"
    "对每个参数显式标注来源：[measured]=有实测/权威规格依据（给出依据），"
    "[assumed]=假设值（给出假设依据与合理区间）。\n"
    "允许使用假设参数完成定量推导——只要每个参数都标注了 assumed/measured 来源，"
    "就视为有效定量结论（不要用『缺参数无法定量』把结论降级为定性）。\n"
    "对每个关键函数给出参数敏感性：f(参数×0.9) 与 f(参数×1.1) 的输出区间。"
)
q = base_q + FUNC_GUIDANCE

REPS = sys.argv[1:] or ["1"]
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-q2-r6c-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True); continue
    qid = f"oood-r6c-q2-sm-r{REP}"
    print(f"[start] R6-C rep {REP} {time.strftime('%H:%M:%S')}", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=40, max_depth=4))
    t0 = time.time()
    res = sm.run()
    out = {"qid": qid, "arm": "r6c_function_expression", "audit_source": "function-guidance",
           "question": q, "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "func_guidance_note": "臂C=函数表达假设：题面追加函数形式引导+参数 assumed/measured 来源标注；无检索(与A同口径)",
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids}
                     for n in res.nodes],
           "rework_events": res.rework_events,
           "rounds_log": res.rounds_log[-20:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[done] R6-C rep {REP}: {out['n_nodes']} nodes, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done] R6-C", flush=True)

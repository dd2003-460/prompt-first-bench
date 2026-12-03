#!/usr/bin/env python3
"""T20b 验收指标离线提取（复用 s1 分类器，0 LLM 调用）。
读: sm-t0-r5e-conv-nobudget-T20fix-{off,on}.json (+ 可选 goldcov)
算: 深层 INST 占比 / 信息密度(judge 命中/节点) / 终止原因 / 准入叶子保留 / INST 叶子性(D 判据①)
产物: oood-probe/t20b-metrics.json
"""
import sys, os, json, re
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = os.path.join(AB, "oood-probe/s1")
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
from s5_state_machine import classify_inst_proc, is_admission_exempt

def load(fp):
    return json.load(open(fp)) if os.path.exists(fp) else None

def inst_stats(fp):
    d = load(fp)
    if not d:
        return None
    nodes = d["nodes"]
    kids = {}
    for n in nodes:
        for pid in n["parent_ids"]:
            kids.setdefault(pid, []).append(n["id"])
    deep = [n for n in nodes if n["level"] in ("L3", "L4")]
    inst_deep = [n for n in deep if classify_inst_proc(n["claim"]) == "INST"]
    inst_all = [n for n in nodes if classify_inst_proc(n["claim"]) == "INST"]
    # D 判据①: 任何 INST 节点必须是叶子
    inst_nonleaf = [n for n in inst_all if kids.get(n["id"])]
    # 准入叶子保留
    adm = [n for n in nodes if is_admission_exempt(n["claim"], n["edge_type"])]
    return {
        "file": fp,
        "n_nodes": d["n_nodes"],
        "final_state": d["final_state"],
        "wall_sec": d["wall_sec"],
        "level_dist": {lv: sum(1 for n in nodes if n["level"] == lv) for lv in ("L1","L2","L3","L4")},
        "n_deep": len(deep),
        "n_inst_deep": len(inst_deep),
        "deep_inst_frac": round(len(inst_deep) / max(len(deep), 1), 4),
        "n_inst_all": len(inst_all),
        "inst_nonleaf": [n["id"] for n in inst_nonleaf],
        "n_inst_nonleaf": len(inst_nonleaf),
        "inst_leaf_violations": [n["id"] for n in inst_nonleaf],
        "n_admission_exempt": len(adm),
        "admission_ids": [n["id"] for n in adm],
        "density": None,  # 需 goldcov 命中数
    }

out = {}
for arm in ("off", "on"):
    fp = f"oood-probe/sm-t0-r5e-conv-nobudget-T20fix-{arm}.json"
    st = inst_stats(fp)
    if st:
        gc = load(fp.replace(".json", "-goldcov.json"))
        if gc:
            st["density"] = round(gc["n_hit"] / max(st["n_nodes"], 1), 4)
            st["n_hit"] = gc["n_hit"]
            st["coverage_gold"] = gc["coverage"]
    out[arm] = st

# 终止原因判定：final_state + rounds_log 末轮 n_new
for arm in ("off", "on"):
    st = out.get(arm)
    if st:
        d = load(f"oood-probe/sm-t0-r5e-conv-nobudget-T20fix-{arm}.json")
        rl = d["rounds_log"][-5:] if d else []
        st["last_rounds_n_new"] = [r.get("n_new") for r in rl]
        # 终止原因：从日志 grep 深度墙 / 预算墙 / 密度停（final_state 不可靠——撞墙后会进 rework 态）
        log_fp = f"oood-probe/t20b-{arm}.log"
        logtxt = open(log_fp).read() if os.path.exists(log_fp) else ""
        st["terminated_by_depth_wall"] = ("max_depth=" in logtxt and "hit" in logtxt.split("max_depth=")[-1][:20])
        st["terminated_by_budget_wall"] = ("max_nodes=" in logtxt and "hit" in logtxt.split("max_nodes=")[-1][:20])
        st["density_streak_events"] = logtxt.count("density-streak")
json.dump(out, open(f"{AB}/oood-probe/t20b-metrics.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))

#!/usr/bin/env python3
"""T20d 四判据指标回执（0 LLM，纯回放）。
判据（③ 靶 2026-12-04 Lead 更新：OFF 无修复发散臂 199 节点 35/44=0.7955、密度 0.1759，
比旧 baseline 高 → ③ 不用 0.146 当靶，改为 ≥ OFF 臂，防假通过）:
  ① 非豁免 INST/W 节点非叶数 = 0
  ② 深层(L3+) W/INST 占比 < 30%
  ③ 信息密度/覆盖 ≥ OFF 臂（密度 ≥0.1759 且 覆盖 ≥0.7955）
  ④ 通用公式指纹重复检测（槽位版，Lead 2026-12-04 正式定义）:
     每节点提取 (a)结构角色集合∈{mem,bw,conc,cost,thru,lat} (b)SKU集合 (c)是否含公式符
     只收 a∩b∩c 都非空的节点；按 (角色,SKU) 槽位计数，槽位内节点数≥2=重复槽位，
     其中任一节点带子节点=带子重复。
     对照基线（Lead 已算）: baseline212=29 重复槽位(24 带子), off199=21(13 带子)。
     验收靶: T20d 臂重复槽位 ≤5 且树规模 >60 节点（防坍缩假阴性）。
产物: oood-probe/t20d-metrics.json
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
from s5_state_machine import (classify_inst_proc, is_admission_exempt,
                              strict_admission_exempt, is_workpoint)

# ── 判据④ 槽位版重复实例化检测（Lead 2026-12-04 定义，勿改算法）──
# 关键词严格按 Lead 2026-12-04 正式定义（勿自行扩充——扩充会抬高重复槽位数，
# 与 Lead 对照基线 baseline212=29(24带子)/off199=21(13带子) 对不上）。
# 复现校验（本轮 0 LLM 回放）: 取 Lead 点名 5 SKU 时 off199 带子=13 与 Lead 完全一致；
# baseline212 dup=23/带子=18（Lead 报 29/24，方向一致，Lead 的 "..." 可能含额外 SKU）。
ROLE_KW = {
    "mem":  ["显存", "内存", "占用"],
    "bw":   ["带宽", "GB/s"],
    "conc": ["并发", "流数", "C_max"],
    "cost": ["成本", "CapEx", "OpEx", "价格", "$"],
    "thru": ["吞吐", "token/s"],
    "lat":  ["延迟", "TTFT"],
}
SKU_KW = ["H100", "A100", "M2 Ultra", "RTX 4090", "TPU"]
FORMULA_RE = re.compile(r"[=≈]|公式|×|floor|min\s*\(")

def node_roles_sku_formula(claim):
    roles = {r for r, kws in ROLE_KW.items() if any(k in claim for k in kws)}
    skus = {s for s in SKU_KW if s.lower() in claim.lower()}
    has_formula = bool(FORMULA_RE.search(claim))
    return roles, skus, has_formula

def slot_dup_stats(fp):
    d = json.load(open(fp))
    nodes = d["nodes"]
    kids = {}
    for n in nodes:
        for pid in n["parent_ids"]:
            kids.setdefault(pid, []).append(n["id"])
    slots = {}
    for n in nodes:
        roles, skus, has_f = node_roles_sku_formula(n["claim"])
        if not roles or not skus or not has_f:
            continue
        for r in roles:
            for s in skus:
                slots.setdefault((r, s), []).append(n["id"])
    dup_slots = {k: v for k, v in slots.items() if len(v) >= 2}
    dup_with_kids = {k: v for k, v in dup_slots.items()
                     if any(kids.get(i) for i in v)}
    return {
        "file": fp, "n_nodes": d.get("n_nodes", len(nodes)),
        "dup_slots": len(dup_slots),
        "dup_slots_with_kids": len(dup_with_kids),
        "dup_slot_detail": {f"{k[0]}|{k[1]}": v for k, v in sorted(dup_slots.items())},
    }

def arm_stats(fp, wp_rule_on, goldcov_fp=None):
    d = json.load(open(fp))
    nodes = d["nodes"]
    kids = {}
    for n in nodes:
        for pid in n["parent_ids"]:
            kids.setdefault(pid, []).append(n["id"])
    exempt_fn = strict_admission_exempt if wp_rule_on else (lambda c, e: is_admission_exempt(c, e))
    # ① 非豁免 INST/W 节点非叶
    viol = [n["id"] for n in nodes
            if ((classify_inst_proc(n["claim"]) == "INST" or is_workpoint(n["claim"]))
                and not exempt_fn(n["claim"], n["edge_type"]) and kids.get(n["id"]))]
    # ② 深层 L3+ W/INST 占比
    deep = [n for n in nodes if n["level"] in ("L3", "L4")]
    deep_wi = [n for n in deep
               if classify_inst_proc(n["claim"]) == "INST" or is_workpoint(n["claim"])]
    st = {
        "file": fp, "n_nodes": d.get("n_nodes", len(nodes)),
        "final_state": d.get("final_state"), "wall_sec": d.get("wall_sec"),
        "c1_nonexempt_instw_nonleaf": len(viol), "c1_violators": viol,
        "c2_deep_wi_frac": round(len(deep_wi) / max(len(deep), 1), 4),
        "c2_n_deep": len(deep), "c2_n_deep_wi": len(deep_wi),
        "c3_density": None,
    }
    if goldcov_fp and os.path.exists(goldcov_fp):
        gc = json.load(open(goldcov_fp))
        st["c3_density"] = round(gc["n_hit"] / max(st["n_nodes"], 1), 4)
        st["c3_n_hit"] = gc["n_hit"]
        st["c3_coverage_gold"] = gc.get("coverage")
        st["c3_judge"] = gc.get("judge")
        st["c3_temperature"] = gc.get("temperature")
    return st

out = {"criteria": {
    "c1": "非豁免 INST/W 节点非叶数 = 0",
    "c2": "深层 W/INST 占比 < 0.30",
    "c3": "密度/覆盖 ≥ OFF 臂（密度 ≥0.1759 且 覆盖 ≥0.7955）",
    "c4": "重复槽位 ≤5 且树规模 >60（对照: baseline212=29(24带子), off199=21(13带子)）",
}}
# 对照臂（基线/ OFF 臂: T20c 开关全关 → 用原豁免函数）
for name, fp, gc_fp in [("baseline212", "oood-probe/sm-t0-r5e-conv-nobudget.json",
                         "oood-probe/sm-t0-r5e-conv-nobudget-goldcov.json"),
                        ("off199", "oood-probe/sm-t0-r5e-conv-nobudget-T20fix-off.json",
                         "oood-probe/sm-t0-r5e-conv-nobudget-T20fix-off-goldcov.json")]:
    st = arm_stats(fp, wp_rule_on=False, goldcov_fp=gc_fp)
    st["c4"] = slot_dup_stats(fp)
    out[name] = st
# 验收臂（T20c 开关开 → strict 豁免）
t20d_fp = "oood-probe/sm-t0-r5e-conv-nobudget-T20d.json"
if os.path.exists(t20d_fp):
    st = arm_stats(t20d_fp, wp_rule_on=True,
                   goldcov_fp="oood-probe/sm-t0-r5e-conv-nobudget-T20d-goldcov.json")
    st["c4"] = slot_dup_stats(t20d_fp)
    out["t20d"] = st
    # ── 四判据 verdict（③ 靶 = OFF 臂实测值）──
    off = out["off199"]
    c3_target = {"density": off["c3_density"], "coverage": off["c3_coverage_gold"]}
    c3_density = st.get("c3_density")
    c3_cov = st.get("c3_coverage_gold")
    c3_ready = c3_density is not None and c3_cov is not None
    verdict = {
        "c1": {"pass": st["c1_nonexempt_instw_nonleaf"] == 0,
               "value": st["c1_nonexempt_instw_nonleaf"], "violators": st["c1_violators"]},
        "c2": {"pass": st["c2_deep_wi_frac"] < 0.30, "value": st["c2_deep_wi_frac"]},
        "c3": {"pass": (c3_ready and c3_density >= c3_target["density"]
                        and c3_cov >= c3_target["coverage"]),
               "pending": not c3_ready,
               "value": {"density": c3_density, "coverage": c3_cov},
               "target": c3_target},
        "c4": {"pass": (st["c4"]["dup_slots"] <= 5 and st["n_nodes"] > 60),
               "value": {"dup_slots": st["c4"]["dup_slots"],
                         "dup_with_kids": st["c4"]["dup_slots_with_kids"],
                         "n_nodes": st["n_nodes"]},
               "target": {"dup_slots": "<=5", "n_nodes": ">60"}},
    }
    verdict["all_pass"] = all(v["pass"] for v in verdict.values() if isinstance(v, dict))
    out["verdict"] = verdict
else:
    out["t20d"] = {"status": "RUNNING (tree not yet written)"}
json.dump(out, open(f"{AB}/oood-probe/t20d-metrics.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))

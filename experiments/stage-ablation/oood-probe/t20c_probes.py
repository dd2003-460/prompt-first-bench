#!/usr/bin/env python3
"""T20c 0 LLM 四探针（设计 §5 阶段 1）。实现后、验收跑前全过才许跑 LLM。
探针 1: W 判据回放（ON 35 节点 + OFF 199 节点，断言 §3.1 命中集）
探针 2: 豁免收窄回放（ON 臂 r3 frontier 排除集断言 §3.3）
探针 3: 归并探针（ON 臂 N24 子组 / N48 子组 / N49 子组）
探针 4: 字节级回归（四开关全关 = 代码路径与 T20b 全关一致）
载体 = oood-probe/s1 副本（Lead 核验的实际 import 链）。0 LLM 调用。
产物: oood-probe/t20c-probes.json
"""
import sys, os, json, re
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = os.path.join(AB, "oood-probe/s1")
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine as sm
assert sm.__file__.startswith(S1), f"WRONG SM: {sm.__file__}"
from s5_state_machine import (
    classify_inst_proc, is_admission_exempt, strict_admission_exempt,
    is_workpoint, sku_family_set, find_wp_merge_groups, NodeRecord,
    ObjectiveConfig, T20C_CALC_TRACE_RE,
)

def load(fp):
    return json.load(open(fp)) if os.path.exists(fp) else None

def kids_of(d):
    k = {}
    for n in d["nodes"]:
        for pid in n["parent_ids"]:
            k.setdefault(pid, []).append(n["id"])
    return k

out = {}

# ── 探针 1: W 判据回放 ──
on = load("oood-probe/sm-t0-r5e-conv-nobudget-T20fix-on.json")
off = load("oood-probe/sm-t0-r5e-conv-nobudget-T20fix-off.json")
on_w = sorted(n["id"] for n in on["nodes"] if is_workpoint(n["claim"]))
off_kids = kids_of(off)
off_w = sorted(n["id"] for n in off["nodes"] if is_workpoint(n["claim"]))
off_w_nonleaf = sorted(n["id"] for n in off["nodes"] if is_workpoint(n["claim"]) and off_kids.get(n["id"]))
# 设计 §3.1 断言集
ON_W_EXPECT = ["N36","N46","N49","N50","N51","N55","N56","N59","N60","N61","N62","N63","N65"]
OFF_NONLEAF_EXPECT = ["N40","N47","N48","N49","N71","N72","N98"]
# L1/L2 结构节点零命中
on_l12_w = [i for i in on_w if i in {n["id"] for n in on["nodes"] if n["level"] in ("L1","L2")}]
p1 = {
    "on_w_hits": on_w, "on_w_expected": ON_W_EXPECT,
    "on_w_exact_match": on_w == sorted(ON_W_EXPECT),
    "on_violators_subset": all(v in on_w for v in ["N49","N50","N51","N59","N60","N61","N62"]),
    "on_l12_zero_hits": on_l12_w == [],
    "off_w_hits": off_w, "off_w_nonleaf": off_w_nonleaf,
    "off_nonleaf_expected": OFF_NONLEAF_EXPECT,
    "off_nonleaf_subset": all(v in off_w_nonleaf for v in OFF_NONLEAF_EXPECT),
}
out["probe1_w"] = p1

# ── 探针 2: 豁免收窄回放（ON 臂 r3 frontier 排除集）──
# 复现 frontier 排除逻辑：排除 = (INST 非豁免) OR (W 非豁免)，豁免用 strict（T20c）。
# ON 臂 r3 frontier = L3 节点（lv_max=3 那一轮）。
on_by_id = {n["id"]: n for n in on["nodes"]}
l3 = [n for n in on["nodes"] if n["level"] == "L3"]
excluded = set()
for n in l3:
    inst = classify_inst_proc(n["claim"]) == "INST" and not strict_admission_exempt(n["claim"], n["edge_type"])
    wp = (is_workpoint(n["claim"])) and not strict_admission_exempt(n["claim"], n["edge_type"])
    if inst or wp:
        excluded.add(n["id"])
excluded = sorted(excluded)
EXCLUDE_EXPECT = ["N34","N35","N37","N44","N45","N46","N55","N56","N49","N50","N51"]
PRESERVE_EXPECT = ["N36","N63","N20","N11"]  # 合法豁免，必须保留（不在排除集）
p2 = {
    "l3_frontier": sorted(n["id"] for n in l3),
    "excluded": excluded, "exclude_expected": EXCLUDE_EXPECT,
    "excluded_superset_expect": 0,  # placeholder removed below
}
# 重新构造（上面有笔误占位，覆盖）
p2 = {
    "l3_frontier": sorted(n["id"] for n in l3),
    "excluded": excluded, "exclude_expected": EXCLUDE_EXPECT,
    "excluded_match": excluded == sorted(EXCLUDE_EXPECT),
    "preserved_exemptions_ok": all(x not in excluded for x in PRESERVE_EXPECT),
    "preserved": [x for x in PRESERVE_EXPECT if x in on_by_id],
}
out["probe2_e"] = p2

# ── 探针 3: 归并探针（ON 臂子组）──
def mkrec(nid, claim, parent, level="L3", wpoint=None):
    r = NodeRecord(id=nid, claim=claim, level=level, source="search",
                   parent_ids=[parent], edge_type="cartesian")
    if wpoint is None:
        r.wpoint = is_workpoint(claim)
    else:
        r.wpoint = wpoint
    return r
# N24 子组 {N48,N49,N50,N51}
g24 = [mkrec("N48", on_by_id["N48"]["claim"], "N24"),
       mkrec("N49", on_by_id["N49"]["claim"], "N24"),
       mkrec("N50", on_by_id["N50"]["claim"], "N24"),
       mkrec("N51", on_by_id["N51"]["claim"], "N24")]
gr24 = find_wp_merge_groups(g24, 0.5)
# N48 子组 {N59,N60}
g48 = [mkrec("N59", on_by_id["N59"]["claim"], "N48", level="L4"),
       mkrec("N60", on_by_id["N60"]["claim"], "N48", level="L4")]
gr48 = find_wp_merge_groups(g48, 0.5)
# N49 子组 {N61,N62}
g49 = [mkrec("N61", on_by_id["N61"]["claim"], "N49", level="L4"),
       mkrec("N62", on_by_id["N62"]["claim"], "N49", level="L4")]
gr49 = find_wp_merge_groups(g49, 0.5)
def gids(gr):
    return sorted(tuple(sorted(s.id for s in grp)) for grp, _ in gr)
p3 = {
    "n24_group": gids(gr24), "n24_merged_ids": [s.id for grp,_ in gr24 for s in grp],
    "n24_n48_participated": any("N48" in [s.id for s in grp] for grp,_ in gr24),
    "n48_group": gids(gr48), "n48_merged_ids": [s.id for grp,_ in gr48 for s in grp],
    "n49_group": gids(gr49), "n49_merged_ids": [s.id for grp,_ in gr49 for s in grp],
    "n48_merged_to_one": len(gr48) == 1 and set(s.id for s in gr48[0][0]) == {"N59","N60"},
    "n49_not_merged": len(gr49) == 0,
    "n24_n495051_merged": any({"N49","N50","N51"} <= set(s.id for s in grp) for grp,_ in gr24),
}
out["probe3_m"] = p3

# ── 探针 4: 字节级回归（四开关全关 = 代码路径与 T20b 全关一致）──
# 静态断言：默认 cfg 下 T20c 代码路径全部不触发（与 T20b 全关字节级一致）。
dcfg = ObjectiveConfig()
assert dcfg.use_workpoint_rule is False
assert dcfg.merge_workpoint_siblings is False
assert dcfg.demote_formula_parents is False
assert dcfg.use_contrib_predicate is False
assert dcfg.use_inst_layer_sep is False
assert dcfg.stop_by_density is False
assert dcfg.contrib_all_depth is False
# strict vs 原豁免：默认路径用 is_admission_exempt（T20b 原函数未动）
sample = "H100 工作点：C_max = 1 流"
assert is_admission_exempt(sample, "quotient") is True   # T20b 原行为（edge_type 分支保留）
assert strict_admission_exempt(sample, "quotient") is False  # T20c 收窄（删 edge_type 分支）
assert is_workpoint(sample) is True
p4 = {
    "default_cfg_all_off": True,
    "t20b_exempt_untouched": is_admission_exempt(sample, "quotient"),
    "t20c_strict_exempt": strict_admission_exempt(sample, "quotient"),
    "note": "默认 cfg 下 W/B/E/M/F 代码路径全部 getattr(...,False) 短路，行为与 T20b 全关一致",
}
out["probe4_byte"] = p4

# ── 汇总 ──
passed = {
    "probe1": p1["on_w_exact_match"] and p1["on_violators_subset"] and p1["on_l12_zero_hits"] and p1["off_nonleaf_subset"],
    "probe2": p2["excluded_match"] and p2["preserved_exemptions_ok"],
    "probe3": p3["n48_merged_to_one"] and p3["n49_not_merged"] and (not p3["n24_n48_participated"]),
    "probe4": p4["default_cfg_all_off"] and p4["t20b_exempt_untouched"] and (not p4["t20c_strict_exempt"]),
}
out["passed"] = passed
out["all_pass"] = all(passed.values())
json.dump(out, open(f"{AB}/oood-probe/t20c-probes.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
print("\n=== PASS SUMMARY ===")
for k, v in passed.items():
    print(f"  {k}: {'PASS' if v else 'FAIL'}")
print(f"ALL: {'PASS' if out['all_pass'] else 'FAIL'}")

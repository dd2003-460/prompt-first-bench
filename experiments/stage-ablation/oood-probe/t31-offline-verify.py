#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T31 变量闭环门禁 · 离线验证（不重跑臂）。

对现有 T27 臂树 JSON 跑 s5_state_machine.variable_closure_gate（门禁做成可对任意
nodes 列表调用的纯函数），输出：
  ① Lead 点名的 21 个变量逐个 定义/assumed/仍缺 三态清单
     （机判 resolved 的变量标 resolved_via_judge + 机制[gdefs/anchor]）
  ② 注入后重跑 mech_formula_judge.closure_layer 的 L2 三链闭包率（前后对比）
  ③ 重跑 L4 数值自洽覆盖率（前后对比）
落盘 t31-offline-receipt.json。

用法: python3 t31-offline-verify.py
"""
import copy
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.join(HERE, "sm-t0-r5e-conv-nobudget-T27.json")
OUT = os.path.join(HERE, "t31-offline-receipt.json")

sys.path.insert(0, os.path.join(HERE, ".."))  # ablation_harness / s5_pipeline 在 stage-ablation 层
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "s1"))  # prompts.py 真实来源在 s1/（须在 stage-ablation 前）
# 真实 import 路径是 s1/ 下的（顶层 stage-ablation/s5_state_machine.py 是 12-03 陈旧未跟踪
# 副本，sys.path 方式会被它遮蔽）→ 按文件路径显式加载 s1 版
_spec = importlib.util.spec_from_file_location(
    "s5_state_machine_t31", os.path.join(HERE, "s1", "s5_state_machine.py"))
sm = importlib.util.module_from_spec(_spec)
sys.modules["s5_state_machine_t31"] = sm
_spec.loader.exec_module(sm)

spec = importlib.util.spec_from_file_location(
    "t31_mfj", os.path.join(HERE, "mech_formula_judge.py"))
mfj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mfj)

LEAD21 = ["A_dequant", "BW_base", "BW_ideal", "BW_mem", "BW_nominal",
          "BW_per_channel", "C_cpu", "C_platform", "C_ram", "E_decode_base",
          "E_pre", "E_total", "FLOPS_base", "Lifetime_hours", "P_dynamic",
          "Price_A100", "Price_M3", "R_min", "compute_overlap", "f_base",
          "t_dequant_extra"]

def closure_rates(nodes):
    l1 = mfj.parse_layer(nodes)
    gdefs = set(l1["global_lhs_defs"])
    cl = mfj.closure_layer(nodes, gdefs)
    return {ch: r["closure_rate"] for ch, r in cl.items()}, gdefs, cl

def main():
    tree = json.load(open(TREE))
    nodes = copy.deepcopy(tree["nodes"])
    n_before = len(nodes)

    # 注入前基线
    before, gdefs_before, cl_before = closure_rates(nodes)

    # 跑门禁（纯函数，只增节点）
    new_nodes, diag = sm.variable_closure_gate(nodes)
    nodes_after = nodes + new_nodes

    # 注入后重跑
    after, gdefs_after, cl_after = closure_rates(nodes_after)
    l4_before = mfj.l4_value_consistency(nodes)["stats"]
    l4_after = mfj.l4_value_consistency(nodes_after)["stats"]

    # 既有节点 claim 未被修改的核验（只增不改不变量）
    orig_byid = {n["id"]: n["claim"] for n in tree["nodes"]}
    invariant_ok = all(n["claim"] == orig_byid[n["id"]] for n in nodes_after
                       if n["id"] in orig_byid) and len(nodes_after) == n_before + len(new_nodes)

    # Lead 21 变量三态清单
    unres = diag["unresolved"]
    lead_report = []
    for v in LEAD21:
        if v in unres:
            u = unres[v]
            lead_report.append({"var": v, "status": u["status"],
                                "value": u["value"], "basis": u["basis"],
                                "refs": u["refs"][:4]})
        elif v in gdefs_before:
            lead_report.append({"var": v, "status": "resolved_via_judge",
                                "value": None, "basis": "gdefs(LHS 已定义)",
                                "refs": None})
        elif mfj.anchored_symbol(v):
            lead_report.append({"var": v, "status": "resolved_via_judge",
                                "value": None,
                                "basis": f"calc.py 锚点({mfj.anchored_symbol(v)})",
                                "refs": None})
        else:
            lead_report.append({"var": v, "status": "still_missing",
                                "value": None, "basis": None, "refs": None})

    receipt = {
        "task": "T31 变量闭环门禁 · 离线验证",
        "tree": os.path.basename(TREE),
        "gate_fn": "s5_state_machine.variable_closure_gate",
        "cfg_flag": "suggested_variable_closure_gate (默认关)",
        "invariant_only_add_no_modify": invariant_ok,
        "n_nodes_before": n_before,
        "n_injected": len(new_nodes),
        "n_nodes_after": len(nodes_after),
        "gate_summary": {"defined": diag["n_defined"],
                         "assumed": diag["n_assumed"],
                         "still_missing": diag["n_still_missing"]},
        "lead21_tri_state": lead_report,
        "l2_closure_before": before,
        "l2_closure_after": after,
        "l4_before": {"coverage_pct": l4_before["coverage_pct"],
                      "pass": l4_before["pass"], "fail": l4_before["fail"],
                      "unverifiable": l4_before["unverifiable"]},
        "l4_after": {"coverage_pct": l4_after["coverage_pct"],
                     "pass": l4_after["pass"], "fail": l4_after["fail"],
                     "unverifiable": l4_after["unverifiable"]},
        "injected_nodes": [{"id": n["id"], "claim": n["claim"],
                            "parent_ids": n["parent_ids"]} for n in new_nodes],
    }
    with open(OUT, "w") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=2)

    print(f"[T31-offline] 注入 {len(new_nodes)} 节点 "
          f"(defined={diag['n_defined']}, assumed={diag['n_assumed']}, "
          f"still_missing={diag['n_still_missing']}), "
          f"invariant_ok={invariant_ok}")
    print(f"  L2 before: {before}")
    print(f"  L2 after : {after}")
    print(f"  L4 cov before={l4_before['coverage_pct']}% after={l4_after['coverage_pct']}% "
          f"(pass {l4_before['pass']}->{l4_after['pass']}, "
          f"fail {l4_before['fail']}->{l4_after['fail']}, "
          f"unv {l4_before['unverifiable']}->{l4_after['unverifiable']})")
    for r in lead_report:
        print(f"  {r['var']:18s} {r['status']:20s} {r['value'] or ''} {r['basis'] or ''}")
    print(f"  -> {OUT}")


if __name__ == "__main__":
    main()

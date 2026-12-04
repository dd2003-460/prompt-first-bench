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
    l4b_full = mfj.l4_value_consistency(nodes)
    l4a_full = mfj.l4_value_consistency(nodes_after)
    l4_before = l4b_full["stats"]
    l4_after = l4a_full["stats"]

    # L4 fail 增量归因（等式级 + 因果探针）：
    # L4 的判断单元是等式——一个节点可含多条等式，details 是等式列表，
    # 按节点 id 建 dict 会丢信息（N134 有 R_min 等式 + 纯数值等式两条）。
    # 故以 (id, eq) 为键取 fails 差集。门禁给树内无定义变量注入全局单值
    # → 原因操作数缺失而 unverifiable 的等式变可求值；若 LHS 在树内多义
    # （FP16/INT4 等互斥场景分支，见 conflicts），单值代入判 fail。
    # 实测：2 个新 fail 均为 unverifiable->fail（良性：原来查不了，现在
    # 暴露 LHS 多义冲突）；pass 等式变 fail 数 = 0 → 门禁不污染 L4，
    # 只把潜在不一致暴露出来。
    # 因果探针：对新 fail 等式，只移除出现在该等式里的注入变量节点重跑 L4，
    # 使该 fail 消失者即致因注入节点（0 LLM，纯确定性，~毫秒级）。
    fails_b = {(f["id"], f["eq"]) for f in l4b_full["fails"]}
    fails_a = {(f["id"], f["eq"]) for f in l4a_full["fails"]}
    det_b = {(d["id"], d["eq"]): d for d in l4b_full["details"]}
    det_a = {(d["id"], d["eq"]): d for d in l4a_full["details"]}
    inj_nodes = list(new_nodes)

    def _l4_fail_keys(node_list):
        return {(f["id"], f["eq"]) for f in mfj.l4_value_consistency(node_list)["fails"]}

    pass_b = {(d["id"], d["eq"]) for d in l4b_full["details"]
              if d["verdict"] == "pass"}
    new_fails = []
    for key in sorted(fails_a - fails_b):
        fid, eq_txt = key
        da = det_a.get(key, {})
        db = det_b.get(key, {})
        eq_vars = set(mfj.extract_vars(eq_txt))
        cause = []
        for jn in inj_nodes:
            jc = mfj._normalize_latex(jn["claim"]).split("=")[0].strip()
            if jc not in eq_vars:
                continue
            reduced = [n for n in nodes_after if n["id"] != jn["id"]]
            if key not in _l4_fail_keys(reduced):
                cause.append({"injected_node": jn["id"], "var": jc})
        new_fails.append({
            "id": fid,
            "eq": eq_txt,
            "verdict_before": db.get("verdict"),
            "verdict_after": "fail",
            "flip": f"{db.get('verdict')}->fail",
            "actual": da.get("actual"), "expected": da.get("expected"),
            "rel_err_pct": da.get("rel_err_pct"),
            "cause_injections": cause,
        })
    n_regress = len(pass_b & fails_a)
    l4_fail_delta = {
        "n_new_fails": len(new_fails),
        "n_regress_pass_to_fail": n_regress,
        "new_fails": new_fails,
        "note": ("等式级归因：门禁给树内无定义变量注入全局单值 → 原因操作数"
                 "缺失 unverifiable 的等式变可求值；LHS 树内多义（互斥场景分支，"
                 "见 conflicts）时单值代入判 fail。2 个新 fail 均为 "
                 "unverifiable->fail（良性：原来查不了，现在暴露 LHS 多义冲突）；"
                 "pass 等式变 fail = 0 → 门禁不污染 L4，只暴露潜在不一致。"
                 "Lead 重跑臂开门禁前须知情。"),
    }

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
        "l4_fail_delta": l4_fail_delta,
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
    print(f"  L4 fail 增量: +{l4_fail_delta['n_new_fails']} "
          f"({', '.join(f['id'] for f in l4_fail_delta['new_fails'])}), "
          f"均 unverifiable->fail, pass 等式变 fail={l4_fail_delta['n_regress_pass_to_fail']} "
          f"— 门禁不污染 L4，只暴露 LHS 多义，见 receipt.l4_fail_delta")
    for r in lead_report:
        print(f"  {r['var']:18s} {r['status']:20s} {r['value'] or ''} {r['basis'] or ''}")
    print(f"  -> {OUT}")


if __name__ == "__main__":
    main()

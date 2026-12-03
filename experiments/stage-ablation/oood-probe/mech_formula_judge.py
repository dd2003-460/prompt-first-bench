#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mech_formula_judge.py — T21 确定性机械公式 judge（公式完整性/闭包维度）

背景：LLM judge（qwen3.8-27b）逐节点判 gold 覆盖时漏认——关键词搜索证实
T_task 端到端分解 / Decode 吞吐 / 带宽物理约束 / 折旧成本等核心公式在 T20d 臂
都存在，但 LLM 只判 24/44 命中。本脚本补一个**确定性机判维度**，与 LLM 的
"覆盖"维度互补（不替代）。

三层机判：
  L1 可解析  — 树节点里多少能解析出公式（claim 含 = / ≈ / 明确公式结构），提取变量集
  L2 闭包    — 对三条主链（decode / prefill / tco），收集链上公式节点的变量，
               检查每个变量是否被下游节点定义（LHS）或在 calc.py 真值里有锚点。
               闭包率 = 已定义变量 / 总变量
  L3 数值对账 — (a) 引擎自检：用 calc.py 真值代入 gold 主链公式，复现 0.679¢/task
               等锚点（证明机判能接地真值）；(b) 模型臂对账：树内数字在锚点语义
               上下文内命中锚点值 = PASS

用法：
  python3 mech_formula_judge.py <arm_tree.json> [--goldcov <goldcov.json>] [-o out.json]
  python3 mech_formula_judge.py --compare   # 生成对比表 md

只读输入，不改任何树文件。# origin: ai
"""
import argparse
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CALC_PATH = ("/Users/a1-6/Desktop/workspace/pfb/bench/rubric-v3/tasks/"
             "T0-local-27b/reference/calc.py")

# ---------------------------------------------------------------- L1 可解析 --

FORMULA_MARK = re.compile(r'[=≈]|×|÷|\\frac')


def is_formula_node(claim):
    """claim 含公式结构（赋值/近似/乘除号/LaTeX 分式）。"""
    return bool(FORMULA_MARK.search(claim))


VAR_RE = re.compile(r'(?<![A-Za-z0-9])([A-Za-z][A-Za-z_]*)')


def is_tracked(tok):
    """只追踪有数学含义的标识符：带下划线 / MFU。单字母多为单位或标签，丢弃。"""
    return ('_' in tok) or (tok == 'MFU')


def extract_vars(claim):
    return {t for t in VAR_RE.findall(claim) if is_tracked(t)}


ASSIGN_RE = re.compile(r'([A-Za-z][A-Za-z_]*)\s*[=≈]')


def lhs_defined(claim):
    """该节点 LHS 定义的变量（X = ... / X ≈ ...）。"""
    return {m.group(1) for m in ASSIGN_RE.finditer(claim) if is_tracked(m.group(1))}


def parse_layer(nodes):
    """L1: 可解析节点数 + 全局 LHS 定义集。"""
    n_formula = 0
    gdefs = set()
    per_node = []
    for n in nodes:
        c = n["claim"]
        f = is_formula_node(c)
        if f:
            n_formula += 1
        defs = lhs_defined(c)
        gdefs |= defs
        per_node.append({
            "id": n["id"],
            "formula": f,
            "n_vars": len(extract_vars(c)),
            "vars": sorted(extract_vars(c)),
            "defines": sorted(defs),
        })
    return {
        "n_nodes": len(nodes),
        "n_formula_nodes": n_formula,
        "parseable_frac": round(n_formula / len(nodes), 4) if nodes else 0.0,
        "global_lhs_defs": sorted(gdefs),
        "per_node": per_node,
    }


# ---------------------------------------------------------------- L2 闭包 --

# 变量名 -> calc.py 真值符号 的语义别名表（变量"在 calc.py 真值里有锚点"的判定）
CALC_ANCHOR_PATTERNS = {
    "bw":           [r"bandwidth", r"\bbw\b", r"gbps", r"峰值带宽"],
    "tf_peak":      [r"flops", r"tflops", r"peak.*(flop|tf)", r"峰值算力", r"算力"],
    "mfu":          [r"mfu", r"compute.*eff", r"efficiency"],
    "eta_bw":       [r"eta.*bw", r"effective.*bandwidth", r"bw.*eff", r"带宽.*效率"],
    "w_bytes":      [r"weight", r"bytes_per_param", r"bytes_per_elem", r"param.*byte", r"权重.*字节", r"权重大小"],
    "kv":           [r"kv"],
    "n":            [r"stream", r"batch", r"concurr", r"n_max", r"\bn\b"],
    "tp_eff":       [r"tp_eff", r"interconnect", r"link.*eff", r"多卡.*效率"],
    "price":        [r"price", r"hardware.*price", r"卡价", r"购置"],
    "host":         [r"host", r"主机"],
    "resid":        [r"resid", r"残值"],
    "h_hours":      [r"lifetime", r"h_hours", r"useful.*life", r"寿命", r"摊销小时", r"寿命小时", r"hour_of_use"],
    "p_fail":       [r"fail", r"fault", r"故障"],
    "prefill_flops":[r"prefill.*flops", r"flops.*new", r"prefill_flops", r"计算量"],
    "out_tok":      [r"out.*tok", r"n_out", r"output.*token", r"tokens?_per", r"输出.*token"],
    "u":            [r"utiliz", r"occupan", r"duty", r"利用率", r"占空比"],
    "g":            [r"success", r"pass.*rate", r"p_success", r"accuracy", r"通过率", r"成功率"],
    "elec":         [r"elec", r"kwh", r"电价", r"electricity"],
    "tdp":          [r"tdp", r"power", r"watt", r"功耗", r"功率"],
    "c_hour":       [r"c_hour", r"hourly", r"per.?hour", r"cost.*hour", r"每小时.*成本", r"单位时间"],
    "lam":          [r"lambda", r"\blam\b", r"task.*per.*hour", r"throughput.*task", r"吞吐"],
    "c_pass":       [r"c_pass", r"cost.*per.*task", r"(cost|price|c_).*(per|_)?task",
                     r"unit.*cost", r"cost_per_successful", r"单位.*成本", r"每.*任务.*成本"],
    "t_task":       [r"t_task", r"end.?to.?end", r"total.*time", r"time_per_task",
                     r"端到端", r"总耗时"],
    "t_prefill":    [r"t_prefill", r"prefill.*time", r"ttft", r"预填充.*时间"],
    "t_decode":     [r"t_decode", r"decode.*time", r"decode.*latency", r"per.?token",
                     r"decode.*延迟", r"解码.*延迟"],
}


def anchored_symbol(var):
    v = var.lower()
    for sym, pats in CALC_ANCHOR_PATTERNS.items():
        for p in pats:
            if re.search(p, v):
                return sym
    return None


# 三条主链的语义路由（机械代理：claim 命中链特征词即归链）
CHAIN_RX = {
    "decode": re.compile(
        r"\bdecode\b|解码|t_decode|每.{0,6}token|token/s|吞吐|throughput|"
        r"kv.{0,4}(cache|访问)|权重.{0,4}读取|访存|bandwidth|带宽|gather|gemv|"
        r"roofline|算术强度|l2|带宽瓶颈", re.I),
    "prefill": re.compile(
        r"\bprefill\b|预填充|prefill.{0,4}时间|计算量|flops|mfu|峰值算力|"
        r"compute.?bound|计算受限|ttft", re.I),
    "tco": re.compile(
        r"\bcost\b|成本|电价|折旧|摊销|amort|depreciat|power|功耗|电费|c_hour|"
        r"c_pass|持有成本|lease|租赁|fault|故障|residual|残值|unit.?cost|"
        r"单位成本|per.?task|/task|electricity", re.I),
}


def closure_layer(nodes, gdefs):
    """L2: 每条主链的变量闭包率。

    闭包率 = 已解决变量 / 链上公式节点消费的总变量。
    变量"已解决" = 在全局 LHS 定义集里（被某节点定义）或在 calc.py 真值有锚点。
    """
    out = {}
    for ch, rx in CHAIN_RX.items():
        consumed = {}   # var -> [node_ids]
        for n in nodes:
            c = n["claim"]
            if not rx.search(c):
                continue
            if not is_formula_node(c):
                continue
            for v in extract_vars(c):
                consumed.setdefault(v, []).append(n["id"])
        resolved, unresolved = {}, {}
        for v, nids in consumed.items():
            sym = anchored_symbol(v)
            if v in gdefs:
                resolved[v] = {"via": "lhs_def", "n_calc_anchor": sym}
            elif sym:
                resolved[v] = {"via": "calc_anchor", "n_calc_anchor": sym}
            else:
                unresolved[v] = nids
        tot = len(consumed)
        rate = round(len(resolved) / tot, 4) if tot else None
        out[ch] = {
            "n_consumed_vars": tot,
            "n_resolved": len(resolved),
            "closure_rate": rate,
            "resolved": resolved,
            "unresolved": {v: nids for v, nids in sorted(unresolved.items())},
        }
    return out


# ---------------------------------------------------------------- L3 数值对账 --

# calc.py 真值锚点（value, rel_tol, 上下文语义模式）
ANCHORS = {
    "c_pass_3090x4_W4_n2": dict(value=0.679, tol=0.01,
        ctx=r"¢/task|/task|per.?task|单位.*成本|每.{0,4}任务.{0,4}成本|cost.*per.*task"),
    "prefill_share_40": dict(value=40.0, tol=3.0,
        ctx=r"prefill.{0,12}(decode|比|:)|decode.{0,12}prefill|40.{0,4}60|40:60|时间比|prefill.{0,4}占比"),
    "elast_eta_bw": dict(value=0.599, tol=0.05,
        ctx=r"η_bw|eta.{0,3}bw|带宽.{0,6}(弹性|敏感)|elasticity.{0,12}bw"),
    "elast_mfu": dict(value=0.401, tol=0.05,
        ctx=r"mfu.{0,8}(弹性|敏感|elastic)|弹性.{0,12}mfu|算力.{0,4}弹性"),
    "tp_eff": dict(value=0.81, tol=0.03,
        ctx=r"tp_eff|多卡.{0,4}效率|interconnect|互联.{0,4}效率"),
    "rank_v100x8": dict(value=0.627, tol=0.03,
        ctx=r"v100.{0,8}(8|×8|x8)|v100.{0,10}¢"),
    "rank_3090x4": dict(value=0.681, tol=0.03,
        ctx=r"3090.{0,8}(4|×4|x4)|3090.{0,10}¢"),
}
NUM_RE = re.compile(r"-?\d+\.?\d*")


def engine_self_test(calc):
    """L3a: 用 calc.py 真值代入 gold 主链公式，复现锚点（证明机判接地真值）。"""
    cp, tp, td = calc.c_pass("3090", 4, "W4", 2)
    ratio = tp / (tp + td) * 100
    checks = []

    def add(name, got, want, tol):
        ok = abs(got - want) <= tol
        checks.append({"anchor": name, "computed": round(got, 6),
                       "want": want, "tol": tol, "status": "PASS" if ok else "FAIL"})

    add("c_pass_3090x4_W4_n2", cp, 0.679, 0.01)
    add("prefill_share_40", ratio, 40.0, 3.0)
    for key, want in [("ETA_BW", 0.599), ("MFU", 0.401), ("H_HOURS", 0.507),
                      ("ELEC", 0.493), ("U", 1.000), ("G", 1.029)]:
        e = calc.elasticity("3090", 4, "W4", 2, key, calc.__dict__[key])
        add(f"elast_{key}", abs(e), want, 0.05)
    cv, _, _ = calc.c_pass("V100", 8, "W4", 4)
    c3, _, _ = calc.c_pass("3090", 4, "W4", 2)
    add("rank_v100x8", cv, 0.627, 0.03)
    add("rank_3090x4", c3, 0.681, 0.03)
    n_pass = sum(1 for c in checks if c["status"] == "PASS")
    return {"checks": checks, "n_pass": n_pass, "n_total": len(checks)}


def model_arm_alignment(nodes):
    """L3b: 树内数字在锚点语义上下文 ±50 字符内命中锚点值 = PASS。

    机械判定：模型臂是否在自己的树里写出了与真值一致的锚点数字。
    """
    out = {}
    for name, a in ANCHORS.items():
        rx = re.compile(a["ctx"], re.I)
        hits = []
        for n in nodes:
            c = n["claim"]
            for m in NUM_RE.finditer(c):
                try:
                    x = float(m.group())
                except ValueError:
                    continue
                if abs(x - a["value"]) > a["tol"]:
                    continue
                lo, hi = max(0, m.start() - 50), min(len(c), m.end() + 50)
                if rx.search(c[lo:hi]):
                    hits.append({"node": n["id"], "value": x})
        out[name] = {"status": "PASS" if hits else "MISS", "hits": hits[:10]}
    n_pass = sum(1 for v in out.values() if v["status"] == "PASS")
    return {"anchors": out, "n_pass": n_pass, "n_total": len(out)}


# ------------------------------------------------------------------ 主流程 --

def load_calc():
    spec = importlib.util.spec_from_file_location("calc_ref", CALC_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def judge_arm(tree_path, goldcov_path=None):
    with open(tree_path) as f:
        tree = json.load(f)
    nodes = tree["nodes"]
    calc = load_calc()

    l1 = parse_layer(nodes)
    l2 = closure_layer(nodes, set(l1["global_lhs_defs"]))
    l3a = engine_self_test(calc)
    l3b = model_arm_alignment(nodes)

    result = {
        "arm": tree.get("arm"),
        "run": os.path.basename(tree_path),
        "qid": tree.get("qid"),
        "judge": "mech-formula-judge-v1 (deterministic)",
        "dimension": "formula_completeness_closure (与 LLM 覆盖维度互补)",
        "L1_parseable": {k: v for k, v in l1.items() if k != "per_node"},
        "L1_per_node": l1["per_node"],
        "L2_closure": l2,
        "L3_engine_self_test": l3a,
        "L3_model_alignment": l3b,
        "summary": {
            "parseable_frac": l1["parseable_frac"],
            "closure_by_chain": {ch: l2[ch]["closure_rate"] for ch in l2},
            "engine_self_test_pass": f"{l3a['n_pass']}/{l3a['n_total']}",
            "model_alignment_pass": f"{l3b['n_pass']}/{l3b['n_total']}",
        },
    }
    if goldcov_path:
        with open(goldcov_path) as f:
            gc = json.load(f)
        result["llm_judge_reference"] = {
            "judge": gc.get("judge"),
            "coverage": gc.get("coverage"),
            "n_hit": gc.get("n_hit"),
            "n_gold": gc.get("n_gold"),
            "missed_gold_ids": [v["gold_id"] for v in gc["verdicts"] if not v.get("hit")],
            "hit_gold_ids": [v["gold_id"] for v in gc["verdicts"] if v.get("hit")],
        }
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tree", nargs="?", help="arm tree json")
    ap.add_argument("--goldcov", help="对应 LLM goldcov json（对比用）")
    ap.add_argument("-o", "--out", help="输出 json 路径")
    args = ap.parse_args()
    if not args.tree:
        ap.print_help()
        sys.exit(2)
    res = judge_arm(args.tree, args.goldcov)
    out = args.out or os.path.join(
        HERE, "mech-judge-" + ("T20d" if "T20d" in args.tree else "OFF") + ".json")
    with open(out, "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    s = res["summary"]
    print(f"[mech-judge] {res['run']}")
    print(f"  L1 可解析: {s['parseable_frac']:.1%} 节点含公式")
    for ch, r in s["closure_by_chain"].items():
        print(f"  L2 闭包 {ch:8s}: {r if r is None else round(r,3)}")
    print(f"  L3a 引擎自检: {s['engine_self_test_pass']} PASS")
    print(f"  L3b 模型对账: {s['model_alignment_pass']} PASS")
    print(f"  -> {out}")


if __name__ == "__main__":
    main()

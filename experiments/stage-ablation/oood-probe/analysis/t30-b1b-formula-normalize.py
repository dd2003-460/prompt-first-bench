#!/usr/bin/env python3
"""T30 B1b: 模型树公式抽取 + sympy 归一化, 量归一化失败率 [待测量]。
同时核 gold 等式计数矛盾 (B1a 说 12, diff 数出 13)。
零 LLM, 纯机械, 只读已落盘 r1/r2/r3 + gold。纯分析脚本 (spec §78 归 analysis/)。
"""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # oood-probe/
GOLD = HERE / "gold-52-011367e12.json"

import sympy
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations,
    implicit_multiplication_application,
)
TRANSFORMS = standard_transformations + (implicit_multiplication_application,)

HAVE_LATEX = False
try:
    from sympy.parsing.latex import parse_latex
    HAVE_LATEX = True
except Exception:
    parse_latex = None


def strip_tex(s: str) -> str:
    s = s.replace("\\cdot", "*").replace("\\times", "*")
    s = s.replace("\\div", "/").replace("\\approx", "=").replace("\\equiv", "=")
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)", s)
    s = re.sub(r"\\(left|right|,|;|!|quad|qquad)", "", s)
    greek = {"alpha": "alpha", "beta": "beta", "lambda": "lam", "mu": "mu",
             "eta": "eta", "rho": "rho", "sigma": "sigma", "tau": "tau"}
    for k, v in greek.items():
        s = s.replace("\\" + k, v)
    s = re.sub(r"\\[a-zA-Z]+", "", s)
    s = s.replace("∈", "").replace("∉", "")
    s = s.replace("≪", "<").replace("≫", ">").replace("≤", "<=").replace("≥", ">=")
    s = s.replace("→", "").replace("⇒", "")
    s = s.replace("−", "-").replace("·", "*")
    s = re.sub(r"\[[^\]]*\]", "", s)
    s = re.sub(r"[^\x00-\x7F]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def try_parse(expr: str):
    if not expr or len(expr) < 2:
        return False, "empty"
    body = expr
    if "=" in expr and "<=" not in expr and ">=" not in expr:
        body = expr.split("=")[-1].strip()
    if not body:
        return False, "empty-body"
    for cand, tag in ((body, "plain"), (body.replace("^", "**"), "starstar")):
        try:
            sympy.parse_expr(cand, transformations=TRANSFORMS)
            return True, tag
        except Exception:
            pass
    if HAVE_LATEX:
        try:
            parse_latex(body)
            return True, "latex"
        except Exception:
            return False, "all-failed"
    return False, "all-failed"


def is_equation(formula: str) -> bool:
    f = formula.strip()
    if not f:
        return False
    if "≪" in f or "≫" in f or "→" in f or "⇒" in f:
        return False
    return "=" in f


def main():
    g = json.load(open(GOLD))["nodes"]
    eq_nodes = [(n["id"], n.get("label", ""), (n.get("formula") or "").strip())
                for n in g if (n.get("formula") or "").strip()]
    eq_eq = [x for x in eq_nodes if is_equation(x[2])]
    eq_non = [x for x in eq_nodes if not is_equation(x[2])]
    print("=== gold 公式节点核对 ===")
    print(f"带公式节点总数: {len(eq_nodes)}  等式: {len(eq_eq)}  非等式: {len(eq_non)}")
    for nid, lab, f in eq_non:
        print(f"  [非等式] {nid} {lab[:20]} :: {f[:55]}")
    gold_parse = {}
    for nid, lab, f in eq_eq:
        body = strip_tex(f.split("=")[-1].strip() if "=" in f else f)
        ok, how = try_parse(body)
        gold_parse[nid] = {"label": lab, "raw": f, "norm": body, "ok": ok, "how": how}
        print(f"  [{'OK' if ok else 'XX'}|{how}] {nid} {lab[:18]} :: {body[:50]}")
    gold_ok = sum(1 for v in gold_parse.values() if v["ok"])
    print(f"  gold 等式可解析: {gold_ok}/{len(eq_eq)}")

    runs = {}
    for rep in (1, 2, 3):
        d = json.load(open(HERE / f"sm-realtask-defclosure-27b-r{rep}.json"))
        nodes = d["nodes"]
        with_f = [n for n in nodes if (n.get("formula") or "").strip()]
        results = []
        for n in with_f:
            ok, how = try_parse(n["formula"].strip())
            results.append({"id": n["id"], "ok": ok, "how": how, "raw": n["formula"][:80]})
        n_ok = sum(1 for r in results if r["ok"])
        hows = {}
        for r in results:
            hows[r["how"]] = hows.get(r["how"], 0) + 1
        runs[f"r{rep}"] = {
            "total_nodes": len(nodes), "with_formula": len(with_f),
            "parseable": n_ok, "unparseable": len(with_f) - n_ok,
            "fail_rate": round((len(with_f) - n_ok) / max(len(with_f), 1), 3),
            "how_breakdown": hows, "have_latex_parser": HAVE_LATEX,
        }
        print(f"\n=== 模型树 r{rep} ===")
        print(f"  带公式节点: {len(with_f)}/{len(nodes)}  可解析: {n_ok}/{len(with_f)}  失败率: {runs[f'r{rep}']['fail_rate']:.1%}")
        print(f"  解析方式: {hows}")
        for r in [x for x in results if not x["ok"]][:5]:
            print(f"    [FAIL] {r['id']}: {r['raw']}")

    out = {"gold": {"total_formula_nodes": len(eq_nodes), "equations": len(eq_eq),
                    "non_equations": len(eq_non), "equation_parseable": gold_ok,
                    "detail": gold_parse},
           "runs": runs,
           "note": "T30 B1b 归一化失败率实测 + gold 等式计数矛盾核对"}
    outp = HERE / "t30-b1b-formula-normalize.json"
    json.dump(out, open(outp, "w"), ensure_ascii=False, indent=2)
    print(f"\n[written] {outp.name}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""T30 B1c+B2a MVP: 变量身份保留归一化 + 单候选推导链机械 diff。
B1c: 下标整体→单符号 (c_{pass}→c_pass), 希腊字母映射, 中文→X 占位 (带空格防粘连)。
B2a MVP: 每个 gold 真等式 × covered_map 语义映射的模型公式, sympy diff 分类:
  equal / needs_mapping / residual / parse_fail / no_mapping。
零 LLM, 纯机械, 只读已落盘 r1/r2/r3 + gold + goldcov。
"""
import json, re
from pathlib import Path
import warnings; warnings.filterwarnings("ignore")
import sympy
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application
T = standard_transformations + (implicit_multiplication_application,)

HERE = Path(__file__).resolve().parent.parent
GOLD = HERE / "gold-52-011367e12.json"

GREEK = {"lambda": "lam", "alpha": "al", "beta": "be", "eta": "et",
         "rho": "ro", "sigma": "sg", "mu": "mu", "tau": "ta", "pi": "pi"}
APPROX_MARK = ("≈", "≪", "≫", "→", "⇒")
CONST_IDS = {"N-3.2.8"}


def is_true_equation(f: str) -> bool:
    f = f.strip()
    if not f or any(m in f for m in APPROX_MARK):
        return False
    if f.split("=")[0].strip() == "M" and "瘦" in f:
        return False
    return "=" in f


def normalize(s: str) -> str:
    """变量身份保留归一化: 下标→单符号, 希腊→ASCII, 中文→X (带空格)。"""
    s = s.replace("\\cdot", "*").replace("\\times", "*").replace("\\div", "/")
    s = s.replace("−", "-").replace("·", "*").replace("≈", "=")
    s = s.replace("×", "*").replace("÷", "/")
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)", s)
        s = re.sub(r"([A-Za-z])_\{([^{}]+)\}", r"\1_\2", s)
    for k, v in GREEK.items():
        s = s.replace("\\" + k, v)
    s = re.sub(r"\\(left|right|,|;|!|quad|qquad|text)\{?", " ", s)
    s = re.sub(r"\\[a-zA-Z]+", " ", s)
    s = re.sub(r"\[[^\]]*\]", " ", s)              # 占位方括号
    s = re.sub(r"[\u4e00-\u9fff]+", " X ", s)      # 中文→X (带空格防粘连)
    s = re.sub(r"[^\x00-\x7F]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_one(expr: str):
    """expr: 'name = body' 或 'body'。返回 (ok, sympy_obj_or_None, varset)。"""
    body = expr.split("=")[-1].strip() if "=" in expr else expr.strip()
    body = normalize(body)
    if not body:
        return False, None, set()
    for cand in (body, body.replace("^", "**")):
        try:
            o = parse_expr(cand, transformations=T)
            return True, o, set(o.free_symbols)
        except Exception:
            pass
    return False, None, set()


def classify_pair(g_obj, g_vars, m_obj, m_vars):
    if g_obj is None or m_obj is None:
        return "parse_fail"
    if g_vars == m_vars:
        try:
            if sympy.simplify(sympy.expand(g_obj - m_obj)) == 0:
                return "equal"
        except Exception:
            pass
        return "residual"
    # 变量集不同: 交集非空 = 部分对齐, 空 = 完全没对上
    inter = g_vars & m_vars
    if not inter:
        return "needs_mapping(disjoint)"
    return f"needs_mapping(inter={len(inter)}/{len(g_vars)}gold)"


def main():
    g = json.load(open(GOLD))["nodes"]
    gm = {n["id"]: n for n in g}
    gold_eq = [n for n in g if is_true_equation((n.get("formula") or "").strip())]
    print(f"gold 真结构等式: {len(gold_eq)} (B2 分母)")

    out_rows = []
    for rep in (1, 2, 3):
        d = json.load(open(HERE / f"sm-realtask-defclosure-27b-r{rep}.json"))
        mm = {n["id"]: n for n in d["nodes"]}
        cov = json.load(open(HERE / f"sm-realtask-defclosure-27b-r{rep}-goldcov.json"))["covered_map"]
        print(f"\n=== r{rep} B2a MVP (单候选=covered_map 语义映射) ===")
        counts = {}
        for gn in gold_eq:
            gid = gn["id"]
            g_ok, g_obj, g_vars = parse_one(gn["formula"])
            mid = cov.get(gid)
            if not mid or mid not in mm:
                cls = "no_mapping"
                m_raw, m_vars = None, set()
            else:
                mf = (mm[mid].get("formula") or "").strip()
                m_ok, m_obj, m_vars = parse_one(mf)
                m_raw = mf
                cls = classify_pair(g_obj, g_vars, m_obj, m_vars)
            counts[cls.split("(")[0]] = counts.get(cls.split("(")[0], 0) + 1
            out_rows.append({"rep": rep, "gold_id": gid, "gold_label": gn.get("label", ""),
                             "gold_raw": gn["formula"], "gold_parse": g_ok,
                             "gold_vars": sorted(map(str, g_vars)),
                             "model_id": mid, "model_raw": (m_raw or "")[:100],
                             "model_vars": sorted(map(str, m_vars)), "class": cls})
            print(f"  [{cls:28s}] {gid:10s} {gn.get('label','')[:16]:16s} → {mid} {g_ok}")
        print(f"  汇总: {counts}")

    outp = HERE / "t30-b2a-mvp-diff.json"
    json.dump({"n_gold_equations": len(gold_eq), "rows": out_rows,
               "note": "B2a MVP: 单候选推导链 (covered_map 语义映射), 零 LLM"},
              open(outp, "w"), ensure_ascii=False, indent=2)
    print(f"\n[written] {outp.name}")


if __name__ == "__main__":
    main()

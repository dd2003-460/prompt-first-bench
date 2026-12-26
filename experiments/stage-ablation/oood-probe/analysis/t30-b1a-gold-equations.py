#!/usr/bin/env python3
"""T30 B1a 定死版: gold 16 公式节点三档分类 + 真结构等式的 sympy 可解析性。
下标整体替换成单符号 (c_{pass}→c_pass) 保留变量身份, 再 parse。
零 LLM, 纯机械, 只读 gold。落盘 t30-b2-gold-equations.json = B2 分母地基。
"""
import json, re
from pathlib import Path
import warnings; warnings.filterwarnings("ignore")
import sympy
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application
T = standard_transformations + (implicit_multiplication_application,)

HERE = Path(__file__).resolve().parent.parent
GOLD = HERE / "gold-52-011367e12.json"

CONST_IDS = {"N-3.2.8"}          # 常量标注 (M=1 瘦GEMM)
APPROX_MARK = ("≈", "≪", "≫", "→", "⇒")  # 近似/不等式/箭头

def classify(f: str):
    if not f.strip():
        return "empty"
    if any(m in f for m in APPROX_MARK):
        return "approx"          # 近似/不等式/箭头标注
    if f.split("=")[0].strip() in ("M",) and "瘦" in f:
        return "const"           # 常量标注
    if "=" in f:
        return "equation"
    return "other"

def flatten_subscript(s: str) -> str:
    """c_{pass} → c_pass ;  λ_raw → lam_raw (希腊字母映射)。下标整体拼成单符号。"""
    greek = {"lambda": "lam", "alpha": "al", "beta": "be", "eta": "et",
             "rho": "ro", "sigma": "sg", "mu": "mu", "tau": "ta", "pi": "pi"}
    # 希腊字母
    for k, v in greek.items():
        s = s.replace("\\" + k, v)
    # 下标: X_{abc} → X_abc ; X_a → X_a
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r"([A-Za-z])_\{([^{}]+)\}", r"\1_\2", s)
    # 中文标签 → 拼音占位 (用下标里的英文; 纯中文标签映射到 label 占位)
    s = s.replace("×", "*").replace("÷", "/").replace("·", "*").replace("−", "-")
    s = s.replace("≈", "=")
    s = re.sub(r"\[[^\]]*\]", "", s)
    # 中文词 → 用正则删掉 (结构等式里中文是变量名, 替换成 X 占位)
    s = re.sub(r"[\u4e00-\u9fff]+", "X", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def parse_body(body: str):
    body = body.strip()
    if not body:
        return False, "empty"
    for cand in (body, body.replace("^", "**")):
        try:
            parse_expr(cand, transformations=T)
            return True, "ok"
        except Exception:
            pass
    return False, "fail"

g = json.load(open(GOLD))["nodes"]
rows = []
for n in g:
    f = (n.get("formula") or "").strip()
    if not f:
        continue
    cat = classify(f)
    ok, how = (False, "n/a")
    norm = ""
    if cat == "equation":
        # 取等号右边 (左边可能是省略的 = xxx 或 name = xxx)
        rhs = f.split("=")[-1].strip()
        norm = flatten_subscript(rhs)
        ok, how = parse_body(norm)
    rows.append({"id": n["id"], "label": n.get("label", ""), "raw": f,
                 "class": cat, "normalized": norm, "parse_ok": ok, "how": how})

eq = [r for r in rows if r["class"] == "equation"]
eq_ok = [r for r in eq if r["parse_ok"]]
print("=== gold 16 公式节点三档分类 ===")
for r in rows:
    mark = {"equation": "EQ", "const": "CONST", "approx": "APPROX", "other": "OTHER", "empty": "EMPTY"}[r["class"]]
    extra = f"  parse={'OK' if r['parse_ok'] else 'XX'}" if r["class"] == "equation" else ""
    print(f"  [{mark:6s}] {r['id']:12s} {r['raw'][:48]}{extra}")
print(f"\n真结构等式 (B2 分母): {len(eq)}")
print(f"  其中 sympy 可解析 (下标→单符号后): {len(eq_ok)}")
for r in eq:
    if not r["parse_ok"]:
        print(f"    [PARSE-FAIL] {r['id']}: {r['normalized']}")

out = {"gold_formula_nodes": len(rows),
       "classes": {"equation": len(eq),
                   "const": sum(1 for r in rows if r["class"] == "const"),
                   "approx": sum(1 for r in rows if r["class"] == "approx"),
                   "other": sum(1 for r in rows if r["class"] == "other")},
       "b2_denominator": len(eq),
       "b2_equations_parseable": len(eq_ok),
       "rows": rows,
       "note": "T30 B1a 定死版: B2 分母=真结构等式数 (非 12/13/11 旧口径)"}
outp = HERE / "t30-b2-gold-equations.json"
json.dump(out, open(outp, "w"), ensure_ascii=False, indent=2)
print(f"\n[written] {outp.name}  B2 分母={len(eq)}")

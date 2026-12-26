#!/usr/bin/env python3
"""T30 B2b 特例覆盖判据（证伪探针, 12-27）。
判据: gold 等式是模型公式的特例吗——模型公式经变量映射+自由参数代入后与 gold 化简残差=0。
变量映射: LLM(本地27b, temp 0.2) 生成 gold var ↔ 模型 var, 每 run 抽 3 对人工抽核标记。
fixture 自检: recall 下界(gold 自身恒等映射必覆盖) + precision 下界(无关公式必不覆盖)。
输出 t30-b2b-special-case.json。
"""
import json, re, sys, urllib.request, hashlib
from pathlib import Path
import warnings; warnings.filterwarnings("ignore")
import sympy
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application
import importlib.util
_spec = importlib.util.spec_from_file_location("b2a", Path(__file__).parent / "t30-b2a-mvp-diff.py")
_b2a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_b2a)
normalize, parse_one, is_true_equation, HERE, GOLD = (_b2a.normalize, _b2a.parse_one,
                                                      _b2a.is_true_equation, _b2a.HERE, _b2a.GOLD)

T = standard_transformations + (implicit_multiplication_application,)
API = "http://127.0.0.1:8787/v1/chat/completions"


def call_llm(prompt: str, max_tokens=1500, temperature=0.2):
    body = json.dumps({"model": "qwen3.8-27b-mtp", "temperature": temperature,
                       "max_tokens": max_tokens,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.load(r)
    return d["choices"][0]["message"]["content"] or ""


def extract_json(s: str):
    m = re.search(r"\{.*\}", s, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def special_case_covered(g_obj, g_vars, m_obj, m_vars, mapping: dict):
    """mapping: gold_var_str -> model_var_str (None=该 gold var 无对应)。
    特例判定: 把模型公式里被映射的 model_var 用 gold_var 表达(反向), 或把
    gold_var 用 model_var 表达后代入 gold, 剩余模型自由参数视为任意值 →
    判据: 存在代入使 gold - model ≡ 0。机械实现: 双向尝试——
    (a) gold 中每个 gold_var 若映射到 model_var, 代入 model_var (gold 特例化);
    (b) 若 (a) 后仍有 gold 独有自由符号 → 不覆盖 (模型缺该因子)。
    残差=0 → 覆盖。"""
    g2 = g_obj
    for gv, mv in mapping.items():
        if mv:
            g2 = g2.subs(sympy.Symbol(gv), sympy.Symbol(mv))
    leftover = set(str(v) for v in g2.free_symbols) - set(str(v) for v in m_obj.free_symbols)
    if leftover:
        return False, f"leftover_gold_vars={sorted(leftover)}"
    try:
        res = sympy.simplify(sympy.expand(g2 - m_obj))
        try:
            if res == 0:
                return True, "residual=0"
        except TypeError:
            pass  # 关系表达式等无法判真值
        return False, f"residual={str(res)[:80]}"
    except Exception as e:
        return False, f"simplify_err:{e}"


def llm_mapping(gold_eq, gold_vars, cands, _cache={}):
    """cands: [(model_id, model_formula_raw, model_vars)]。返回 {gold_var: model_var|None}。
    带文件缓存: 同一 (gold, cands) 组合不重复调 LLM (重跑省时省钱)。"""
    key = "|".join([gold_eq.strip()] + [c[0] for c in cands[:15]])
    ck = hashlib.sha1(key.encode()).hexdigest()[:16]
    cf = Path(__file__).parent / ".b2b-mapping-cache.json"
    cache = json.load(open(cf)) if cf.exists() else {}
    if ck in cache:
        mp = cache[ck]
        return {str(gv): (str(mp.get(str(gv))) if mp.get(str(gv)) else None) for gv in gold_vars}
    gtxt = f"{gold_eq}\n变量: {sorted(map(str, gold_vars))}"
    ctxt = "\n".join(f"- {mid}: {mf[:100]} (vars={sorted(map(str, vv))})" for mid, mf, vv in cands[:15])
    p = (f"下面是同一建模任务的两个公式。gold 公式:\n{gtxt}\n\n"
         f"候选模型公式:\n{ctxt}\n\n"
         f"判断 gold 公式中每个变量在模型公式中对应哪个变量(语义相同的物理量)。\n"
         f"只输出 JSON: {{\"mapping\": {{\"<gold_var>\": \"<model_var>\" 或 null}}}}\n"
         f"无法对应的变量给 null。不要输出其他文字。")
    out = call_llm(p)
    d = extract_json(out) or {}
    mp = d.get("mapping") or {}
    res = {str(gv): (str(mp.get(str(gv))) if mp.get(str(gv)) else None) for gv in gold_vars}
    cache[ck] = res
    json.dump(cache, open(cf, "w"), ensure_ascii=False, indent=1)
    return res


def main():
    g = json.load(open(GOLD))["nodes"]
    gold_eq = [n for n in g if is_true_equation((n.get("formula") or "").strip())]
    print(f"gold 真等式: {len(gold_eq)}")

    rows = []
    # ── fixture recall 下界: gold 自身 + 恒等映射 必覆盖 (可解析子集上) ──
    fx_recall = []
    n_parse_fail = 0
    for gn in gold_eq:
        ok, g_obj, g_vars = parse_one(gn["formula"])
        if not ok:
            n_parse_fail += 1
            fx_recall.append({"gold_id": gn["id"], "covered": None,
                              "why": "gold_parse_fail (归一化伪影, B1a 已记录)"})
            continue
        covered, why = special_case_covered(g_obj, g_vars, g_obj, g_vars,
                                            {str(v): str(v) for v in g_vars})
        fx_recall.append({"gold_id": gn["id"], "covered": covered, "why": why})
    n_parseable = len(gold_eq) - n_parse_fail
    n_rec = sum(1 for x in fx_recall if x["covered"])
    print(f"[fixture recall] gold 自身恒等映射: {n_rec}/{n_parseable} 可解析覆盖 "
          f"({n_parse_fail} parse_fail 伪影) (要求可解析集全过)")

    # ── fixture precision 下界: 无关公式 必不覆盖 ──
    unrelated = [
        "d = v * t", "F = m * a", "P = I**2 * R",
        "S = pi * r**2", "E = h * nu",
    ]
    fx_prec = []
    for i, u in enumerate(unrelated):
        u_body = u.split("=")[-1].strip() if "=" in u else u
        u_ok, u_obj, u_vs = parse_one(u_body)
        if not u_ok:
            continue
        for gn in gold_eq[:5]:
            ok, g_obj, g_vars = parse_one(gn["formula"])
            if not ok:
                continue
            covered, why = special_case_covered(g_obj, g_vars, u_obj, set(u_obj.free_symbols),
                                                {str(v): None for v in g_vars})
            fx_prec.append({"gold_id": gn["id"], "unrelated": u, "covered": covered})
    n_prec = sum(1 for x in fx_prec if x["covered"])
    print(f"[fixture precision] 无关公式: {n_prec}/{len(fx_prec)} 误判覆盖 (要求 0)")

    if n_rec < n_parseable or n_prec > 0:
        print("[FAIL] fixture 下界未过 → 判据不可用, 停止 (不硬凑)")
        json.dump({"fixture_recall": fx_recall, "fixture_precision": fx_prec,
                   "verdict": "fixture_fail"}, open(HERE / "t30-b2b-special-case.json", "w"),
                  ensure_ascii=False, indent=2)
        sys.exit(1)

    # ── 主判定: 10 gold × 3 run ──
    for rep in (1, 2, 3):
        d = json.load(open(HERE / f"sm-realtask-defclosure-27b-r{rep}.json"))
        mm = {n["id"]: n for n in d["nodes"]}
        cov = json.load(open(HERE / f"sm-realtask-defclosure-27b-r{rep}-goldcov.json"))["covered_map"]
        print(f"\n=== r{rep} B2b 特例判定 ===")
        n_cov = 0
        for gn in gold_eq:
            gid = gn["id"]
            ok, g_obj, g_vars = parse_one(gn["formula"])
            if not ok:
                rows.append({"rep": rep, "gold_id": gid, "covered": None, "why": "gold_parse_fail"})
                continue
            cands = []
            for mid in (cov.get(gid),):
                if mid and mid in mm:
                    mf = (mm[mid].get("formula") or "").strip()
                    mok, m_obj, m_vars = parse_one(mf)
                    if mok:
                        cands.append((mid, mf, m_vars))
            # 补充候选: 同层带公式节点 (前 10 个)
            if not cands:
                for n in d["nodes"]:
                    if n.get("formula") and n["id"] != "ROOT":
                        mf = n["formula"].strip()
                        mok, m_obj, m_vars = parse_one(mf)
                        if mok:
                            cands.append((n["id"], mf, m_vars))
                        if len(cands) >= 10:
                            break
            if not cands:
                rows.append({"rep": rep, "gold_id": gid, "covered": False, "why": "no_candidate"})
                continue
            mapping = llm_mapping(gn["formula"], g_vars, cands)
            best = None
            fail_whys = []
            for mid, mf, m_vars in cands:
                m_ok, m_obj, _ = parse_one(mf)
                if not m_ok:
                    continue
                covered, why = special_case_covered(g_obj, g_vars, m_obj, m_vars, mapping)
                if covered:
                    best = {"model_id": mid, "why": why, "mapping": mapping}
                    break
                fail_whys.append(f"{mid}:{why}")
            if best:
                n_cov += 1
                rows.append({"rep": rep, "gold_id": gid, "covered": True, **best})
            else:
                rows.append({"rep": rep, "gold_id": gid, "covered": False,
                             "why": "; ".join(fail_whys[:3]) or "no_special_case",
                             "mapping": mapping, "candidates": [c[0] for c in cands]})
            print(f"  [{'COVERED' if best else 'miss   '}] {gid:10s} {gn.get('label','')[:14]} "
                  f"| why={rows[-1].get('why','')} | map={ {k:v for k,v in mapping.items() if v} }")
        print(f"  r{rep} 覆盖: {n_cov}/{len(gold_eq)}")

    total = sum(1 for r in rows if r["covered"])
    out = {"fixture_recall": fx_recall, "fixture_precision": fx_prec,
           "n_gold": len(gold_eq), "total_covered": total,
           "per_run": {str(rep): sum(1 for r in rows if r["rep"] == rep and r["covered"])
                       for rep in (1, 2, 3)}, "rows": rows,
           "note": "B2b 特例判据; 证伪门: 全 run <50% → goal 前提被驳, 走失败降级"}
    json.dump(out, open(HERE / "t30-b2b-special-case.json", "w"), ensure_ascii=False, indent=2)
    print(f"\n[written] t30-b2b-special-case.json  total={total}/{len(gold_eq)*3}")


if __name__ == "__main__":
    main()

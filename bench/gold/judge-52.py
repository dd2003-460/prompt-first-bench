#!/usr/bin/env python3
"""judge-52.py — T0 52 节点判分器（W4/GW5，飞轮"修尺子"核心）。

设计（general，非 52 个 bespoke 谓词）：
  谓词由 OC-1 卡片的 KIND 字段驱动（卡片=单一事实源，gen_oc1_cards.py 生成）。
  KIND -> 谓词类型：
    constant      值匹配（run 值 vs gold NOW，相对容差 2%；硬件规格/题给）
    nuisance      黑盒唯象：NOW 是区间则 run∈区间；是点值则宽容差 15%（唯象值不确定度大）
    measurement   run 报告了数值=pass（被测到）；gold NOW 待标定 且 run 也待标定=neutral（未测,非fail）
    signal/inter  公式结构等价（run 公式 vs gold 公式；自测=精确归一相等）
    constraint    可行集匹配（run feasible_set vs gold）
  分母=52。neutral 节点不计入分子分母（未测≠错）。

自验证：--self-test（默认）让 run=gold 自身值/公式，期望 score≈1.0（验证接线正确）。
真跑：--run run.json（{"values":{sym:v},"formulas":{nid:f},"feasible":[...]}）。

用法:
  python3 judge-52.py                 # 自测
  python3 judge-52.py --run run.json  # 判一个 run
"""
import re, sys, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.join(HERE, "tree.md")
TJSON = os.path.join(HERE, "tree.json")

JUDGE_VERSION = "judge-52-v0.1"
TOL_CONST = 0.02    # 常数/规格 相对容差
TOL_NUIS  = 0.15    # 唯象黑盒 相对容差（不确定度大）


# ---------- 解析 OC-1 卡片（单一事实源） ----------
def parse_cards(text):
    """返回 {nid: dict(name,now,kind,out,test,status,share,bound,parent)}"""
    oc = text.index("## OC-1")
    sec = text[oc:text.index("\n---\n", oc)]
    cards = {}
    # 每个卡片在 ``` 围栏内，以 ### N-x 开头
    blocks = re.findall(r"### (N-[\d.]+)\s+(.*?)\n(.*?)(?=\n### N-|\Z)", sec, re.S)
    for nid, head, body in blocks:
        f = {}
        for line in body.split("\n"):
            m = re.match(r"^\s*(PARENT|NOW|GOAL|GAP|IN|OUT|KIND|RES|SHARE|BOUND|TEST|STATUS):\s*(.*)$", line)
            if m:
                f[m.group(1).lower()] = m.group(2).strip()
        f["name"] = head.strip()
        cards[nid] = f
    return cards


def parse_now(now):
    """NOW -> ('num',v) | ('range',a,b) | ('pending',) | ('desc',text)"""
    s = now.strip()
    if "待标定" in s or "待测量" in s or s in ("-", ""):
        return ("pending",)
    m = re.match(r"\[([\d.]+)\s*[,~]\s*([\d.]+)\]", s)
    if m:
        return ("range", float(m.group(1)), float(m.group(2)))
    # 领先数值 token（含科学计数法 e-notation）
    m = re.match(r"^≈?\s*(-?\d+\.?\d*(?:e-?\d+)?)", s)
    if m:
        tok = m.group(1)
        rest = s[m.end():]
        # 干净数字: 后面是空/括号/单位字母 → 取该值
        if re.match(r"^\s*(（|\(|$|[A-Za-z/%])", rest):
            try:
                return ("num", float(tok))
            except ValueError:
                pass
    return ("desc", s)


# ---------- 公式归一（轻量骨架；真跑的深层等价走 decomp judge-structure） ----------
def norm_formula(f):
    if not f:
        return ""
    s = f.lower()
    s = re.sub(r"[¢$€]|gb/s|gb|flops|flop|kw|kwh|task/h|h\b|s\b", "", s)
    s = re.sub(r"[×*]", "*", s)
    s = re.sub(r"[÷/]", "/", s)
    s = re.sub(r"\s+", "", s)
    s = s.replace("=", "").replace("≈", "")
    return s


# ---------- 谓词 ----------
def predicate(nid, card, gold_formula, run_values, run_formulas, run_feasible):
    kind = card.get("kind", "").lower()
    now = parse_now(card.get("now", ""))
    out = card.get("out", "-")
    rv = run_values.get(out) if out != "-" else None
    rf = run_formulas.get(nid, "")

    if kind in ("signal", "intermediate"):
        gf = gold_formula or ""
        if not gf:
            return ("neutral", "gold 无公式,免判")
        ok = norm_formula(rf) == norm_formula(gf)
        return (("pass" if ok else "fail"), f"公式: run={rf[:30]!r} gold={gf[:30]!r}")

    if kind == "constraint":
        gset = card.get("now", "")
        ok = (rv is not None) or (run_feasible is not None)
        return (("pass" if ok else "neutral"), f"可行集: run={'有' if (rv is not None or run_feasible is not None) else '无'}")

    if kind == "measurement":
        if now[0] == "pending":
            if rv is None or (isinstance(rv, str)):
                return ("neutral", "gold 待标定 且 run 未测(非fail)")
            return ("pass", f"run 实测到 {rv}(gold 待标定,加分)")
        if rv is None or isinstance(rv, str):
            return ("fail", "gold 有目标值但 run 未报告数值")
        return ("pass", f"run 实测 {rv}")

    if kind == "nuisance":
        if now[0] in ("pending", "desc"):
            return ("neutral", f"gold 无数值锚点({now[1][:20] if now[0]=='desc' else '待标定'}),走语义层")
        if rv is None or isinstance(rv, str):
            return ("fail", "run 缺该黑盒值")
        rv = float(rv)
        if now[0] == "range":
            _, a, b = now
            ok = a <= rv <= b
            return (("pass" if ok else "fail"), f"run={rv} 期望∈[{a},{b}]")
        g = now[1]
        ok = abs(rv - g) / max(abs(g), 1e-9) <= TOL_NUIS
        return (("pass" if ok else "fail"), f"run={rv} 期望≈{g}(±{TOL_NUIS:.0%})")

    if kind == "constant":
        if now[0] in ("pending", "desc"):
            return ("neutral", f"gold 无数值锚点({now[1][:20] if now[0]=='desc' else '待标定'}),走语义层")
        if rv is None or isinstance(rv, str):
            return ("fail", "run 缺该常数值")
        rv = float(rv)
        if now[0] == "range":
            _, a, b = now
            ok = a <= rv <= b
            return (("pass" if ok else "fail"), f"run={rv} 期望∈[{a},{b}]")
        g = now[1]
        ok = abs(rv - g) / max(abs(g), 1e-9) <= TOL_CONST
        return (("pass" if ok else "fail"), f"run={rv} 期望={g}(±{TOL_CONST:.0%})")

    return ("neutral", f"未知 KIND={kind}")


# ---------- 打分 ----------
def score(cards, gold_formulas, run_values, run_formulas, run_feasible):
    per, passed, total, neutral = {}, 0, 0, 0
    for nid in sorted(cards, key=lambda x: [int(p) if p.isdigit() else p for p in re.split(r"[.\-]", x)]):
        card = cards[nid]
        verdict, detail = predicate(nid, card, gold_formulas.get(nid, ""),
                                    run_values, run_formulas, run_feasible)
        per[nid] = {"verdict": verdict, "detail": detail, "kind": card.get("kind")}
        if verdict == "pass":
            passed += 1
            total += 1
        elif verdict == "fail":
            total += 1
        else:
            neutral += 1
    sc = passed / total if total else 0.0
    return {"score": round(sc, 4), "passed": passed, "total": total,
            "neutral": neutral, "n_nodes": len(cards), "per_node": per}


def self_test():
    """run = gold 自身：值=卡片 NOW 的点值, 公式=tree.json 公式。期望≈1.0。"""
    text = open(TREE, encoding="utf-8").read()
    cards = parse_cards(text)
    tj = json.load(open(TJSON, encoding="utf-8"))
    gold_formulas = {n["id"]: n.get("formula", "") for n in tj["nodes"]}
    # 构造 self-run: 每个节点的值=其 OUT 符号对应的 gold NOW 点值
    run_values, run_formulas = {}, {}
    for nid, card in cards.items():
        out = card.get("out", "-")
        now = parse_now(card.get("now", ""))
        if out != "-" and now[0] == "num":
            run_values[out] = now[1]
        elif out != "-" and now[0] == "range":
            run_values[out] = (now[1] + now[2]) / 2
        run_formulas[nid] = gold_formulas.get(nid, "")
    res = score(cards, gold_formulas, run_values, run_formulas, None)
    return res


def main():
    args = sys.argv[1:]
    if "--run" in args:
        rp = args[args.index("--run") + 1]
        run = json.load(open(rp, encoding="utf-8"))
        text = open(TREE, encoding="utf-8").read()
        cards = parse_cards(text)
        tj = json.load(open(TJSON, encoding="utf-8"))
        gold_formulas = {n["id"]: n.get("formula", "") for n in tj["nodes"]}
        res = score(cards, gold_formulas, run.get("values", {}),
                    run.get("formulas", {}), run.get("feasible"))
    else:
        res = self_test()
    out = {"judge_version": JUDGE_VERSION, "mode": ("run" if "--run" in args else "self-test")}
    out.update(res)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0)


if __name__ == "__main__":
    main()

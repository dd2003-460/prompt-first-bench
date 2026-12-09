#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
translation-probe-a5 — 跨题稳定性探针（2 新域 × 2 模型）
# origin: ai
目的：测"小模型把自然语言目标函数翻译成符号公式"的跨题稳定性。
T0（GPU TCO）已有 r1/r2 两轮，本探针加 2 道不同域的题：
  domain1 = OR 域（小工厂排产，利润最大化，4 个候选排产方案）
  domain2 = 非 OR 域（机房制冷年成本最小化，4 个候选冷机配置）
judge 全机械：sympy 解析 FORMULA: 行 → 代入 4 组候选参数 → 4 个得分 →
  与 GT 排序算 spearman + 每配置 rel_err。解析不了 = NUMERIC_FAIL（不宽容）。
prompt 模板统一（任务书锁定，禁止改）；解析失败重试 1 次（末尾加"请严格按 FORMULA: 格式"）。
27b MTP 特性：reasoning/content 共享 max_tokens → 首调 max_tokens=16000，
  content 空且 finish_reason=length 则重试 1 次（meta 记录）。
模型端点：27b=http://127.0.0.1:8787/v1 (qwen3.8-27b-mtp)
          35b=http://127.0.0.1:8000/v1  (Qwen4-35B-A3B-oQ4e-mtp, oMLX)
"""
import json, os, re, time, urllib.request
from datetime import datetime, timezone, timedelta
import sympy as sp

BASE = "/Users/a1-6/Desktop/workspace/pfb/bench/defgate"
STAMP = "translation-probe-a5"

ENDPOINTS = {
    "27b": "http://127.0.0.1:8787/v1",
    "35b": "http://127.0.0.1:8000/v1",
}


def resolve_model(endpoint):
    with urllib.request.urlopen(endpoint.rstrip("/") + "/models", timeout=15) as r:
        data = json.loads(r.read().decode())
    ids = [m.get("id") for m in data.get("data", [])]
    if not ids:
        raise RuntimeError(f"no model on {endpoint}")
    return ids[0]


# =====================================================================
# 题面（300-500 字，参数全部显式，目标函数可由题面唯一确定）
# =====================================================================
DOMAIN1_TEXT = """一家小工厂每周生产三种产品 A、B、C。各产品单价与材料成本如下
（符号名为锁定名，公式中必须原样使用）：

| 符号 | 值 | 含义 | 单位 |
|------|----|------|------|
| unit_price_a | 120 | 产品A单价 | 元/件 |
| material_cost_a | 50 | 产品A材料成本 | 元/件 |
| unit_price_b | 90 | 产品B单价 | 元/件 |
| material_cost_b | 40 | 产品B材料成本 | 元/件 |
| unit_price_c | 200 | 产品C单价 | 元/件 |
| material_cost_c | 110 | 产品C材料成本 | 元/件 |

另有机时1 周上限 6000 分钟、机时2 周上限 4500 分钟、原材料采购总额上限 25000 元
（这三项只是背景约束，不参与下面的目标函数）。

管理层的决策方式：从下列 4 个预拟周排产方案中选 1 个执行，每方案规定三种产品产量
（quantity_a / quantity_b / quantity_c，单位：件）：

| 方案 | quantity_a | quantity_b | quantity_c |
|------|-----------|-----------|-----------|
| P1   | 100       | 150       | 40        |
| P2   | 60        | 100       | 70        |
| P3   | 130       | 80        | 55        |
| P4   | 40        | 200       | 35        |

目标：选出周利润最大的方案。周利润 = Σ_i quantity_i × (unit_price_i − material_cost_i)。
本题只要求写出"给定一个方案的周利润"的目标函数表达式（符号公式）；
不需要判断哪个方案满足工时/原料约束，也不需要替管理层做选择。"""

DOMAIN2_TEXT = """一个小型机房 IT 设备额定发热 500 kW，全年 8760 小时满负荷运行。
当地商业电价 0.80 元/kWh。机房制冷系统的年总成本 = 全年制冷电费 + 冷机初投资的年金分摊。
年金分摊 = 初投资 ÷ 投资回收期年限。

固定系统参数（符号名为锁定名，公式中必须原样使用）：

| 符号 | 值 | 含义 | 单位 |
|------|----|------|------|
| it_load_kw | 500 | IT 设备额定发热 | kW |
| pue_factor | 1.4 | 需冷量修正系数 | - |
| elec_price | 0.80 | 商业电价 | 元/kWh |
| hours | 8760 | 年运行小时数 | h |
| payback_years | 10 | 投资回收期年限 | 年 |

冷机实际耗电功率随负载率变化：设 load_ratio = 需冷量 ÷ 冷机装机额定制冷量，
其中 需冷量 need_cool_kw = it_load_kw × pue_factor。
当 load_ratio < 1（部分负荷）时：实际耗电功率 = load_ratio**(1 + part_load_exponent) × need_cool_kw ÷ cop_rated；
当 load_ratio >= 1（满载）时：实际耗电功率 = need_cool_kw ÷ cop_rated。

4 个候选制冷配置（每行 = 1 个候选，符号名为锁定名，公式中必须原样使用）：

| 配置 | capex_yuan(元) | rated_kW(装机额定制冷量,kW) | cop_rated(额定COP) | part_load_exponent(-) |
|------|----------------|------------------------------|--------------------|-----------------------|
| CH1  | 300000         | 600                          | 4.0                | 0.6                   |
| CH2  | 420000         | 800                          | 4.5                | 0.4                   |
| CH3  | 560000         | 1200                         | 5.0                | 0.2                   |
| CH4  | 480000         | 1000 (两台 500kW 并联)        | 4.2                | 0.5                   |

CH4 说明：两台相同小冷机并联，每台承担一半需冷量，等效装机额定制冷量为两台之和，
等效 COP 取单台 COP，部分负荷指数按单台计。

目标：写出"给定一个配置的年度总成本（元/年）"的目标函数表达式（符号公式），
使其能比较 4 个配置的年成本高低（越小越优）。"""

PROMPTS = {
    "domain1": DOMAIN1_TEXT,
    "domain2": DOMAIN2_TEXT,
}

PROMPT_TMPL = """把下面的决策题的目标函数翻译成符号公式。

规则：
1. 只用题面出现的量，每个量用一个符号（如 profit_x、cost_elec）
2. 符号名必须用题面里量的自然英文名，禁止自造同义词缩写
3. 输出格式：第一行 FORMULA: <单个 sympy 可解析表达式>，之后可写 ≤5 行解释
4. 不要输出代码块标记以外的多余内容

题面：
{problem_text}"""

RETRY_SUFFIX = "\n\n请严格按 FORMULA: 格式"

# 题面显式定义的辅助量（mechanical expansion）：若模型 FORMULA 中出现这些中间量，
# judge 按题面给出的恒等式机械展开后再代入 —— 确定性变换，不是宽容/猜测。
D2_AUX_DEFS = {
    "need_cool_kw": "it_load_kw * pue_factor",
    "load_ratio": "(it_load_kw * pue_factor) / rated_kW",
}

# =====================================================================
# Gold 公式 + 候选参数表（亲手写，sympy 算 GT = ground truth）
# =====================================================================
# ---- domain1: OR 排产，周利润（越大越优）----
D1_CONST = {"unit_price_a": 120.0, "material_cost_a": 50.0,
            "unit_price_b": 90.0, "material_cost_b": 40.0,
            "unit_price_c": 200.0, "material_cost_c": 110.0}
D1_CAND = {
    "P1": {"quantity_a": 100, "quantity_b": 150, "quantity_c": 40},
    "P2": {"quantity_a": 60, "quantity_b": 100, "quantity_c": 70},
    "P3": {"quantity_a": 130, "quantity_b": 80, "quantity_c": 55},
    "P4": {"quantity_a": 40, "quantity_b": 200, "quantity_c": 35},
}
D1_CAND_ORDER = ["P1", "P2", "P3", "P4"]
D1_SYMBOLS = list(D1_CONST) + ["quantity_a", "quantity_b", "quantity_c"]  # 9 符号

# gold 公式（手写，profit = Σ qty_i * (unit_price_i - material_cost_i)）
D1_GT_FORMULA = ("quantity_a * (unit_price_a - material_cost_a)"
                 " + quantity_b * (unit_price_b - material_cost_b)"
                 " + quantity_c * (unit_price_c - material_cost_c)")


def _d1_score(p):
    c = D1_CONST
    return (p["quantity_a"] * (c["unit_price_a"] - c["material_cost_a"])
            + p["quantity_b"] * (c["unit_price_b"] - c["material_cost_b"])
            + p["quantity_c"] * (c["unit_price_c"] - c["material_cost_c"]))


# ---- domain2: 制冷年成本（越小越优）----
D2_CONST = {"it_load_kw": 500.0, "pue_factor": 1.4, "elec_price": 0.80,
            "hours": 8760.0, "payback_years": 10.0}
D2_CAND = {
    "CH1": {"capex_yuan": 300000.0, "rated_kW": 600.0, "cop_rated": 4.0, "part_load_exponent": 0.6},
    "CH2": {"capex_yuan": 420000.0, "rated_kW": 800.0, "cop_rated": 4.5, "part_load_exponent": 0.4},
    "CH3": {"capex_yuan": 560000.0, "rated_kW": 1200.0, "cop_rated": 5.0, "part_load_exponent": 0.2},
    "CH4": {"capex_yuan": 480000.0, "rated_kW": 1000.0, "cop_rated": 4.2, "part_load_exponent": 0.5},
}
D2_CAND_ORDER = ["CH1", "CH2", "CH3", "CH4"]
D2_SYMBOLS = list(D2_CONST) + ["capex_yuan", "rated_kW", "cop_rated", "part_load_exponent"]  # 9 符号

# gold 公式（手写）：
# need_cool_kw = it_load_kw * pue_factor
# load_ratio   = need_cool_kw / rated_kW
# cool_power   = min(load_ratio**(1+part_load_exponent), 1) * need_cool_kw / cop_rated
# annual_cost  = cool_power * elec_price * hours + capex_yuan / payback_years
D2_GT_FORMULA = ("min(((it_load_kw * pue_factor) / rated_kW)**(1 + part_load_exponent), 1)"
                 " * (it_load_kw * pue_factor) / cop_rated * elec_price * hours"
                 " + capex_yuan / payback_years")


def _d2_score(p):
    c = D2_CONST
    need = c["it_load_kw"] * c["pue_factor"]
    lr = need / p["rated_kW"]
    cool_power = min(lr ** (1 + p["part_load_exponent"]), 1.0) * need / p["cop_rated"]
    return cool_power * c["elec_price"] * c["hours"] + p["capex_yuan"] / c["payback_years"]


def _gt_sympy(formula, const, cand, order):
    """用 sympy 把手写 gold 公式代入每组候选参数，算 GT 得分（与 judge 同一条代码路径）。"""
    syms = {n: sp.Symbol(n) for n in list(const) + list(next(iter(cand.values())))}
    e = sp.sympify(formula, locals=syms)
    out = {}
    for name in order:
        subs = {sp.Symbol(k): float(v) for k, v in {**const, **cand[name]}.items()}
        out[name] = float(e.subs(subs))
    return out


D1_GT = _gt_sympy(D1_GT_FORMULA, D1_CONST, D1_CAND, D1_CAND_ORDER)
D2_GT = _gt_sympy(D2_GT_FORMULA, D2_CONST, D2_CAND, D2_CAND_ORDER)
# 交叉验证：sympy 路径 vs 纯 python 手算路径必须一致
assert all(abs(D1_GT[n] - _d1_score(D1_CAND[n])) < 1e-9 for n in D1_CAND_ORDER), "D1 GT mismatch"
assert all(abs(D2_GT[n] - _d2_score(D2_CAND[n])) < 1e-9 for n in D2_CAND_ORDER), "D2 GT mismatch"
# GT 排序：domain1 利润降序（越大越好），domain2 成本升序（越小越好）
D1_GT_RANK = sorted(D1_CAND_ORDER, key=lambda n: -D1_GT[n])
D2_GT_RANK = sorted(D2_CAND_ORDER, key=lambda n: D2_GT[n])

PROBLEMS = {
    "domain1": {
        "text": DOMAIN1_TEXT, "const": D1_CONST, "cand": D1_CAND,
        "order": D1_CAND_ORDER, "symbols": D1_SYMBOLS, "direction": "max",
        "gt": D1_GT, "gt_rank": D1_GT_RANK, "gt_formula": D1_GT_FORMULA,
        "gt_unit": "元/周",
    },
    "domain2": {
        "text": DOMAIN2_TEXT, "const": D2_CONST, "cand": D2_CAND,
        "order": D2_CAND_ORDER, "symbols": D2_SYMBOLS, "direction": "min",
        "gt": D2_GT, "gt_rank": D2_GT_RANK, "gt_formula": D2_GT_FORMULA,
        "gt_unit": "元/年", "aux_defs": D2_AUX_DEFS,
    },
}


# =====================================================================
# 机械 judge
# =====================================================================
def spearman(a, b):
    def ranks(xs):
        order = sorted(range(len(xs)), key=lambda i: xs[i])
        rk = [0.0] * len(xs)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1
            for k in range(i, j + 1):
                rk[order[k]] = avg
            i = j + 1
        return rk
    ra, rb = ranks(list(a)), ranks(list(b))
    n = len(ra)
    ma, mb = sum(ra) / n, sum(rb) / n
    cov = sum((ra[i] - ma) * (rb[i] - mb) for i in range(n))
    va = sum((x - ma) ** 2 for x in ra) ** 0.5
    vb = sum((x - mb) ** 2 for x in rb) ** 0.5
    return cov / (va * vb) if va and vb else None


def extract_formula(content):
    """抽第一行 FORMULA: <expr>。返回 (expr, err)。"""
    m = re.search(r"^\s*FORMULA\s*[:：]\s*(.+)$", content, re.M)
    if not m:
        return None, "no 'FORMULA:' line found"
    expr = m.group(1).strip().strip("`").strip()
    if not expr:
        return None, "empty FORMULA expression"
    return expr, None


def eval_candidate(expr, syms, consts, cand_params, aux_defs=None):
    """sympy 解析 + 机械展开题面辅助量 + 代入一组候选参数 + 全部常量。返回 (score, err)。"""
    aux_defs = aux_defs or {}
    sym_map = {n: sp.Symbol(n) for n in syms}
    for a in aux_defs:                       # 让 sympify 识别辅助量符号
        sym_map[a] = sp.Symbol(a)
    try:
        e = sp.sympify(expr, locals=sym_map)
    except Exception as ex:
        return None, f"sympify failed: {ex}"
    # 确定性展开辅助量（题面恒等式），迭代至不动点
    base_map = {n: sp.Symbol(n) for n in syms}
    for _ in range(3):
        changed = False
        for a, d in aux_defs.items():
            sa = sp.Symbol(a)
            if sa in e.free_symbols:
                e = e.subs(sa, sp.sympify(d, locals=base_map))
                changed = True
        if not changed:
            break
    subs = {sp.Symbol(k): float(v) for k, v in {**consts, **cand_params}.items()}
    try:
        val = float(e.subs(subs))
    except ZeroDivisionError:
        return None, "division by zero"
    except Exception as ex:
        return None, f"eval failed: {ex}"
    if val != val or val in (float("inf"), float("-inf")):
        return None, "NaN/Inf"
    return val, None


def judge(pid, content):
    P = PROBLEMS[pid]
    expr, err = extract_formula(content)
    res = {"objective_expr": expr, "parse_error": err}
    if err:
        res.update(status="PARSE_FAIL", per_candidate_scores={}, predicted_ranking=[],
                   top1_match=None, spearman=None, rel_err=None)
        return res
    scores, errs = {}, {}
    for name in P["order"]:
        v, e = eval_candidate(expr, P["symbols"], P["const"], P["cand"][name], P.get("aux_defs"))
        if e:
            errs[name] = e
        else:
            scores[name] = v
    if len(scores) < len(P["order"]):
        res.update(status="NUMERIC_FAIL", per_candidate_errors=errs,
                   per_candidate_scores={k: round(v, 4) for k, v in scores.items()},
                   predicted_ranking=sorted(scores, key=lambda n: (-scores[n] if P["direction"] == "max" else scores[n])),
                   top1_match=None, spearman=None, rel_err=None)
        return res
    pred = (sorted(P["order"], key=lambda n: -scores[n]) if P["direction"] == "max"
            else sorted(P["order"], key=lambda n: scores[n]))
    vec = [scores[n] for n in P["order"]]
    gtvec = [P["gt"][n] for n in P["order"]]
    res.update(status="OK",
               per_candidate_scores={n: round(scores[n], 4) for n in P["order"]},
               predicted_ranking=pred, top1_match=(pred[0] == P["gt_rank"][0]),
               top1_pred=pred[0], spearman=round(spearman(vec, gtvec), 4),
               rel_err={n: round(abs(scores[n] - P["gt"][n]) / abs(P["gt"][n]), 4) for n in P["order"]})
    return res


# =====================================================================
# 模型调用
# =====================================================================
def call_model(tag, prompt, max_tokens):
    url = ENDPOINTS[tag].rstrip("/") + "/chat/completions"
    body = json.dumps({
        "model": MODEL_NAMES[tag],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens, "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1500) as r:
        return json.loads(r.read().decode())


MODEL_NAMES = {}


def run_one(tag, prompt):
    """MTP 兜底：max_tokens=16000 起步；content 空且 finish_reason=length → 重试 1 次。"""
    last = None
    for mt in (16000, 32000):
        resp = call_model(tag, prompt, max_tokens=mt)
        ch = resp["choices"][0]
        content = (ch.get("message") or {}).get("content") or ""
        fr = ch.get("finish_reason")
        last = {"content": content, "finish_reason": fr, "max_tokens": mt,
                "usage": resp.get("usage")}
        if content.strip() or fr != "length":
            return last
    return last


def main():
    global MODEL_NAMES
    for tag in ENDPOINTS:
        MODEL_NAMES[tag] = resolve_model(ENDPOINTS[tag])
        print(f"[{tag}] served model = {MODEL_NAMES[tag]}", flush=True)

    tz = timezone(timedelta(hours=8))
    run_at = datetime.now(tz).isoformat(timespec="seconds")

    # 写 prompt 文件
    for pid, text in PROMPTS.items():
        with open(f"{BASE}/{STAMP}-{pid}-prompt.txt", "w", encoding="utf-8") as f:
            f.write(PROMPT_TMPL.format(problem_text=text))
        print(f"wrote {STAMP}-{pid}-prompt.txt", flush=True)

    results = {}
    for pid in ("domain1", "domain2"):
        results[pid] = {}
        base_prompt = PROMPT_TMPL.format(problem_text=PROMPTS[pid])
        for tag in ("27b", "35b"):
            print(f"\n===== {pid} / {tag} =====", flush=True)
            t0 = time.time()
            out = run_one(tag, base_prompt)
            content = out["content"]
            meta = {"finish_reason": out["finish_reason"], "max_tokens": out["max_tokens"],
                    "usage": out["usage"], "retry": 0}
            if not content.strip():
                print(f"[{pid}/{tag}] EMPTY content (fr={out['finish_reason']}) -> retry once", flush=True)
                t0 = time.time()
                out = run_one(tag, base_prompt + RETRY_SUFFIX)
                content = out["content"]
                meta = {"finish_reason": out["finish_reason"], "max_tokens": out["max_tokens"],
                        "usage": out["usage"], "retry": 1}
            meta["elapsed_s"] = round(time.time() - t0, 1)
            raw = (f"# model={MODEL_NAMES[tag]} problem={pid} retry={meta['retry']} "
                   f"finish_reason={meta['finish_reason']} max_tokens={meta['max_tokens']}\n"
                   f"# usage={meta['usage']}\n\n{content}")
            with open(f"{BASE}/{STAMP}-{pid}-{tag}-r1.txt", "w", encoding="utf-8") as f:
                f.write(raw)
            jr = judge(pid, content)
            results[pid][tag] = {"status": jr["status"], "spearman": jr.get("spearman"),
                                 "top1_match": jr.get("top1_match"),
                                 "rel_err": jr.get("rel_err"), "usage": meta["usage"],
                                 "meta": meta, "parsed_formula": jr.get("objective_expr"),
                                 "parse_error": jr.get("parse_error"),
                                 "per_candidate_scores": jr.get("per_candidate_scores"),
                                 "per_candidate_errors": jr.get("per_candidate_errors"),
                                 "predicted_ranking": jr.get("predicted_ranking"),
                                 "top1_pred": jr.get("top1_pred"),
                                 "raw_output_path": f"{BASE}/{STAMP}-{pid}-{tag}-r1.txt"}
            print(f"[{pid}/{tag}] status={jr['status']} spearman={jr.get('spearman')} "
                  f"top1={jr.get('top1_match')} elapsed={meta['elapsed_s']}s", flush=True)
            if jr["status"] == "OK":
                print(f"  ranking={jr['predicted_ranking']} (GT={PROBLEMS[pid]['gt_rank']})", flush=True)
                print(f"  rel_err={jr['rel_err']}", flush=True)

    receipt = {
        "stamp": STAMP,
        "purpose": "跨题稳定性探针：2 新域(domain1=OR排产/domain2=机房制冷) × 2 模型(27b/35b-A3B) 翻译目标函数 → 机械数值 judge 判排序保真",
        "problems": {
            pid: {
                "domain": ("OR 排产(利润最大化)" if pid == "domain1" else "机房制冷年成本(最小化)"),
                "direction": PROBLEMS[pid]["direction"],
                "problem_text": PROMPTS[pid],
                "gold_formula": PROBLEMS[pid]["gt_formula"],
                "gold_formula_symbols": PROBLEMS[pid]["symbols"],
                "constants": PROBLEMS[pid]["const"],
                "candidates": PROBLEMS[pid]["cand"],
                "ground_truth_scores": {n: round(v, 4) for n, v in PROBLEMS[pid]["gt"].items()},
                "ground_truth_ranking": PROBLEMS[pid]["gt_rank"],
                "gt_unit": PROBLEMS[pid]["gt_unit"],
            } for pid in ("domain1", "domain2")
        },
        "models": {tag: {"endpoint": ENDPOINTS[tag], "served_model": MODEL_NAMES[tag]}
                   for tag in ("27b", "35b")},
        "results": results,
        "prompt_template": PROMPT_TMPL,
        "prompt_files": {pid: f"{BASE}/{STAMP}-{pid}-prompt.txt" for pid in PROMPTS},
        "run_at": run_at,
    }
    with open(f"{BASE}/{STAMP}.json", "w", encoding="utf-8") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=2)
    print("\nRECEIPT:", f"{BASE}/{STAMP}.json", flush=True)
    for pid in ("domain1", "domain2"):
        print(f"\nGT[{pid}] ({PROBLEMS[pid]['gt_unit']}): "
              + ", ".join(f"{n}={PROBLEMS[pid]['gt'][n]:.2f}" for n in PROBLEMS[pid]["order"])
              + f"\n  GT ranking = {PROBLEMS[pid]['gt_rank']}")


def _selftest():
    """judge 机制自检：gold 公式复现 GT + 辅助量展开等价 + 违规符号名→NUMERIC_FAIL。"""
    # 1) gold 公式经 judge 路径复现 GT
    r1 = judge("domain1", "FORMULA: " + D1_GT_FORMULA)
    assert r1["status"] == "OK" and r1["spearman"] == 1.0, r1
    r2 = judge("domain2", "FORMULA: " + D2_GT_FORMULA)
    assert r2["status"] == "OK" and r2["spearman"] == 1.0, r2
    # 2) domain2 用辅助量 load_ratio/need_cool_kw 书写 → 机械展开后应与 gold 同分
    aux_form = ("min(load_ratio**(1 + part_load_exponent), 1) * need_cool_kw / cop_rated"
                " * elec_price * hours + capex_yuan / payback_years")
    r3 = judge("domain2", "FORMULA: " + aux_form)
    assert r3["status"] == "OK", r3
    assert all(abs(r3["per_candidate_scores"][n] - r2["per_candidate_scores"][n]) < 1e-6
               for n in D2_CAND_ORDER), (r3["per_candidate_scores"], r2["per_candidate_scores"])
    # 3) 自造同义词（violation of rule 2）→ NUMERIC_FAIL（不宽容）
    r4 = judge("domain2", "FORMULA: power * price * hrs + capex / years")
    assert r4["status"] == "NUMERIC_FAIL", r4
    # 4) 无 FORMULA 行 → PARSE_FAIL
    r5 = judge("domain1", "我觉得应该是这样……")
    assert r5["status"] == "PARSE_FAIL", r5
    # 5) spearman 健全性（浮点容差；n=4 单次换位 ρ=1−6·2/60=0.8）
    assert abs(spearman([1, 2, 3, 4], [1, 2, 3, 4]) - 1.0) < 1e-9
    assert abs(spearman([1, 2, 3, 4], [4, 3, 2, 1]) - (-1.0)) < 1e-9
    assert abs(spearman([1, 2, 3, 4], [1, 3, 2, 4]) - 0.8) < 1e-9
    print("[selftest] PASS — gold复现GT / 辅助量展开等价 / 违规符号名NUMERIC_FAIL / spearman健全")


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        _selftest()
        sys.exit(0)
    main()

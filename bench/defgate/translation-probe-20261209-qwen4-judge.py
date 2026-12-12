#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
translation-probe-20261208 — 双模型 T0 翻译探针（27b vs 35B-A3B）
# origin: ai
管线假设探针：小 LLM 把自然语言题目翻译成参数化目标函数，数值交给机械 judge。
- T0 题目原文（逐字）: pfb/bench/questions/q0-deploy-27b.txt
- ground truth 公式: pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py (commit a460c4124)
- 显卡 spec: projects/decomp/bench/data-measured/specs.md + knowledgebase/hardware/datacenter-cards.json
  + calc.py HARDWARE 表（3090/V100 价格口径以 calc.py 为准，与其排名结论同源）
judge 全机械：sympy 解析目标函数 → 代入 spec → 排序 → 与 GT 排序比对（top1 / Spearman / 相对误差）。
"""
import json, re, sys, time, urllib.request
from datetime import datetime, timezone, timedelta

BASE = "/Users/a1-6/Desktop/workspace/pfb/bench/defgate"
STAMP = "translation-probe-20261209-qwen4"

MODELS = {
    "27b": {"url": "http://127.0.0.1:8787/v1/chat/completions",
            "model": "qwen3.8-27b-mtp"},
    # Qwen4 臂：oMLX 端口 8000，模型名运行时动态查 /v1/models（不硬编码，
    # 因为 oMLX 加载后的 served name 取决于加载参数）。
    "qwen4": {"url": "http://127.0.0.1:8000/v1/chat/completions",
              "model": None},
}


def resolve_qwen4_model():
    """查 oMLX /v1/models，取名字含 Qwen4 的 served model。"""
    import urllib.request
    with urllib.request.urlopen("http://127.0.0.1:8000/v1/models", timeout=15) as r:
        data = json.loads(r.read().decode())
    names = [m.get("id") for m in data.get("data", [])]
    for nm in names:
        if "qwen4" in nm.lower():
            return nm
    raise RuntimeError(f"no Qwen4 model served on :8000, got: {names}")

# ---------------- T0 题目原文（逐字复制自 q-t0.txt，未做任何改写） ----------------
T0_QUESTION = """下面这个任务，请按上面的方式拆：

我要在本地跑一个 27B 规模的语言模型做一类固定任务。
请帮我判断：在常见的候选硬件里，哪一种每完成一个任务的成本最低。

任务画像（每个任务）：
  上下文里有一段长期不变的前缀，可以被缓存
  缓存命中的 token : 新输入 token : 输出 token ≈ 90 : 9 : 1
  单次上下文总长 64K token

硬约束：
  每个并发流的解码速度不低于 20 token/s

另外，这类任务有一个"做对了没有"的判定，目前的通过率不是 100%。
做不对的任务要重做。

**注意**：此 prompt 不指定候选硬件列表和权重精度，由 subagent 自行调研。"""

# ---------------- 探针约定（补充条件，非题目改写） ----------------
SPEC_TABLE = """| gpu | mem_gb | bw_gbps | tflops_fp16 | price_usd | tdp_w |
|-----|--------|---------|-------------|-----------|-------|
| 3090 | 24 | 936 | 71 | 1050 | 350 |
| 4090 | 24 | 1008 | 174.5 | 1600 | 450 |
| 5090 | 32 | 1792 | 209.5 | 2700 | 575 |
| V100 | 32 | 900 | 125 | 2500 | 250 |"""

CONST_TABLE = """| name | value | 含义 | 单位 |
|------|-------|------|------|
| prefill_flops | 594 | 单任务 prefill 计算量 | TFLOP |
| out_tok | 655 | 单任务输出 token 数 | token |
| w_gb | 14.0 | 权重体积（W4 量化） | GB |
| kv_gb | 24.7 | 每流 KV cache @64K | GB |
| n | 1 | 并发流数 | - |
| n_cards | 1 | 每候选卡数 | - |
| mfu | 0.45 | 算力利用率 MFU | - |
| eta_bw | 0.80 | 有效带宽系数 | - |
| tp_eff | 0.81 | 多卡互联效率 | - |
| u | 0.35 | 整机利用率 | - |
| g_pass | 0.68 | 任务通过率 | - |
| host_price | 2000 | 主机价 | USD |
| resid | 0.40 | 期末残值率 | - |
| p_fail | 0.20 | 三年故障概率 | - |
| H | 26280 | 摊销小时数 | h |
| elec | 0.12 | 电价 | USD/kWh |
| host_power_w | 300 | 主机功耗 | W |"""

PROMPT = f"""【T0 题目原文】
{T0_QUESTION}

【探针约定——本次翻译探针的补充条件，不是对题目的修改】
候选硬件 spec 表（每行 = 一个候选，单卡系统；符号名为锁定名，公式中必须原样使用）：
{SPEC_TABLE}

负载/系统常量表（固定值，公式中可直接引用）：
{CONST_TABLE}

【翻译任务】
把上面 T0 题目翻译成参数化目标函数：
1. 参数清单：显式列出目标函数用到的全部参数（符号 | 含义 | 单位，每行一个）。
   符号必须用上面两张表的原有名字，禁止自造同义词。
2. 目标函数：写出目标函数表达式。口径：c_pass = 每通过任务的成本，单位 cent/task
   （美元/小时 除以 每小时通过任务数，再乘以 100 换成 cent），越小越好。
   每小时通过任务数 = 每小时原始任务数 × 通过率 g_pass；
   每小时原始任务数 = 3600 / 单任务耗时（秒）。
3. 约束：把题目硬约束写成不等式（只能用给定参数表达的部分；无法表达的写 NONE）。

【表达式规则】
- 只用 ASCII 运算符 + - * / ** ，禁止其他函数、禁止中文变量名。
- 单位自洽：时间 s、钱 USD、带宽 GB/s、算力 TFLOP/s、容量 GB、功耗 W。
- 严格按三段格式输出，不要输出任何其他文字：
===PARAMETERS===
（符号 | 含义 | 单位，每行一个）
===OBJECTIVE===
c_pass = <表达式>
===CONSTRAINTS===
（每行一个不等式，或 NONE）"""


def call_model(cfg, max_tokens=8000, timeout=900):
    body = json.dumps({
        "model": cfg["model"],
        "messages": [{"role": "user", "content": PROMPT}],
        "max_tokens": max_tokens, "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = urllib.request.Request(cfg["url"], data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def run_one(tag):
    """跑一个模型，带 MTP 兜底重试策略。返回 (content, attempts, meta)."""
    cfg = MODELS[tag]
    for mt in (8000, 32000):
        resp = call_model(cfg, max_tokens=mt)
        ch = resp["choices"][0]
        content = (ch.get("message") or {}).get("content") or ""
        fr = ch.get("finish_reason")
        meta = {"max_tokens": mt, "finish_reason": fr,
                "usage": resp.get("usage")}
        if content.strip() or fr != "length":
            return content, 1 if mt == 8000 else 2, meta
        # content 空且 finish_reason=length → 提 max_tokens 重试一次
    return content, 2, meta


# ---------------- ground truth（gold 公式，calc.py a460c4124 同款，逐行照抄其口径） ----------------
GT_CONST = dict(host_price=2000.0, resid=0.40, H=26280.0, p_fail=0.20,
                prefill_flops=594.0, out_tok=655.0, w_gb=14.0, kv_gb=24.7,
                n=1, n_cards=1, mfu=0.45, eta_bw=0.80, tp_eff=0.81,
                u=0.35, g_pass=0.68, elec=0.12, host_power_w=300.0)

GPUS = {
    "3090": dict(mem_gb=24, bw_gbps=936.0, tflops_fp16=71.0, price_usd=1050.0, tdp_w=350.0),
    "4090": dict(mem_gb=24, bw_gbps=1008.0, tflops_fp16=174.5, price_usd=1600.0, tdp_w=450.0),
    "5090": dict(mem_gb=32, bw_gbps=1792.0, tflops_fp16=209.5, price_usd=2700.0, tdp_w=575.0),
    "V100": dict(mem_gb=32, bw_gbps=900.0, tflops_fp16=125.0, price_usd=2500.0, tdp_w=250.0),
}


def gt_c_pass(spec):
    """gold 公式（calc.py c_pass() 的单卡 n=1 W4 口径），返回 cent/task。"""
    c = GT_CONST
    gpu_price = spec["price_usd"] * c["n_cards"]
    amort = (gpu_price + c["host_price"] - gpu_price * c["resid"]) / c["H"]
    elec = (c["n_cards"] * spec["tdp_w"] + c["host_power_w"]) / 1000.0 * c["elec"]
    fail = c["p_fail"] * gpu_price / c["H"]
    c_hour = amort + elec + fail
    t_prefill = c["prefill_flops"] / (c["n_cards"] * spec["tflops_fp16"] * c["mfu"] * c["tp_eff"])
    t_decode = c["out_tok"] * (c["w_gb"] + c["n"] * c["kv_gb"]) / (c["n_cards"] * spec["bw_gbps"] * c["eta_bw"] * c["tp_eff"])
    t_task = t_prefill + t_decode / c["n"]
    lam = 3600.0 / t_task
    return c_hour / (c["u"] * lam * c["g_pass"]) * 100.0


GT_SCORES = {g: gt_c_pass(s) for g, s in GPUS.items()}
GT_RANKING = sorted(GT_SCORES, key=lambda g: GT_SCORES[g])  # 成本升序 = 好在前


# ---------------- 机械解析 + 求值 ----------------
def extract_objective(content):
    """抽 ===OBJECTIVE=== 段的 c_pass 表达式。返回 (expr_str, err)."""
    m = re.search(r"===OBJECTIVE===(.*?)===CONSTRAINTS===", content, re.S)
    seg = m.group(1) if m else None
    if seg is None:
        # 退化：全文找 c_pass = ...
        m2 = re.search(r"c_pass\s*[:=]\s*(.+)", content)
        if not m2:
            return None, "no OBJECTIVE section and no 'c_pass =' found"
        seg = m2.group(1)
    # 去掉注释行，拼接多行
    lines = [l for l in seg.splitlines()
             if l.strip() and not l.lstrip().startswith("#")]
    joined = " ".join(l.strip() for l in lines)
    m3 = re.search(r"c_pass\s*[:=]\s*(.*)$", joined)
    if not m3:
        return None, f"no 'c_pass =' in OBJECTIVE segment: {joined[:200]!r}"
    expr = m3.group(1).strip().rstrip(".")
    return expr, None


def sympy_eval(expr, gpu_spec):
    """sympy 解析 + 代入一张卡的 spec + 全部常量。返回 (score, err)."""
    import sympy as sp
    sym_names = list(gpu_spec.keys()) + list(GT_CONST.keys())
    syms = {n: sp.Symbol(n) for n in sym_names}
    try:
        e = sp.sympify(expr, locals=syms)
    except Exception as ex:
        return None, f"sympify failed: {ex}"
    subs = {sp.Symbol(k): float(v) for k, v in {**gpu_spec, **GT_CONST}.items()}
    try:
        val = float(e.subs(subs))
    except ZeroDivisionError:
        return None, "division by zero"
    except Exception as ex:
        return None, f"eval failed: {ex}"
    if val != val or val in (float("inf"), float("-inf")):
        return None, "NaN/Inf"
    if val <= 0:
        return None, f"non-positive score {val}"
    return val, None


def spearman(a, b):
    """a,b: 两个长度相同的序列（同一组 GPU 的两个打分向量），返回 Spearman rho。"""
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


def judge_model(tag, content, attempts, meta):
    expr, err = extract_objective(content)
    res = {"tag": tag, "attempts": attempts, "meta": meta,
           "objective_expr": expr, "parse_error": err}
    if err:
        res.update(status="PARSE_FAIL", per_gpu_scores={}, predicted_ranking=[],
                   top1_match=None, spearman=None, rel_err=None)
        return res
    scores, errs = {}, {}
    for g, spec in GPUS.items():
        v, e = sympy_eval(expr, spec)
        if e:
            errs[g] = e
        else:
            scores[g] = v
    if len(scores) < len(GPUS):
        res.update(status="NUMERIC_FAIL", objective_expr=expr,
                   per_gpu_errors=errs, per_gpu_scores=scores,
                   predicted_ranking=sorted(scores, key=scores.get),
                   top1_match=None, spearman=None, rel_err=None)
        return res
    pred = sorted(scores, key=lambda g: scores[g])  # 成本升序
    gs = [scores[g] for g in GPUS]
    gtvec = [GT_SCORES[g] for g in GPUS]
    res.update(
        status="OK",
        per_gpu_scores={g: round(scores[g], 6) for g in GPUS},
        predicted_ranking=pred,
        top1_match=(pred[0] == GT_RANKING[0]),
        top1_pred=pred[0],
        spearman=round(spearman(gs, gtvec), 4),
        rel_err={g: round(abs(scores[g] - GT_SCORES[g]) / GT_SCORES[g], 4)
                 for g in GPUS},
    )
    return res


def main():
    MODELS["qwen4"]["model"] = resolve_qwen4_model()
    print(f"[qwen4] served model = {MODELS['qwen4']['model']}", flush=True)
    tz = timezone(timedelta(hours=8))
    run_at = datetime.now(tz).isoformat(timespec="seconds")
    with open(f"{BASE}/{STAMP}-prompt.txt", "w", encoding="utf-8") as f:
        f.write(PROMPT)

    results = {}
    for tag in ("27b", "qwen4"):
        t0 = time.time()
        content, attempts, meta = run_one(tag)
        meta["elapsed_s"] = round(time.time() - t0, 1)
        with open(f"{BASE}/{STAMP}-{tag}-r1.txt", "w", encoding="utf-8") as f:
            f.write(f"# model={MODELS[tag]['model']} attempts={attempts} "
                    f"finish_reason={meta['finish_reason']} max_tokens={meta['max_tokens']}\n"
                    f"# usage={meta['usage']}\n\n{content}")
        results[tag] = judge_model(tag, content, attempts, meta)
        print(f"[{tag}] status={results[tag]['status']} "
              f"attempts={attempts} elapsed={meta['elapsed_s']}s", flush=True)
        if results[tag]["status"] == "OK":
            print(f"[{tag}] ranking={results[tag]['predicted_ranking']} "
                  f"top1_match={results[tag]['top1_match']} "
                  f"spearman={results[tag]['spearman']}")

    receipt = {
        "models": {
            tag: {
                "attempts": r["attempts"],
                "raw_output_path": f"{BASE}/{STAMP}-{tag}-r1.txt",
                "parsed_formula": r.get("objective_expr"),
                "per_gpu_scores": r.get("per_gpu_scores"),
                "predicted_ranking": r.get("predicted_ranking"),
                "top1_match": r.get("top1_match"),
                "spearman": r.get("spearman"),
                "rel_err_vs_gt": r.get("rel_err"),
                "status": r["status"],
                "meta": r["meta"],
            } for tag, r in results.items()
        },
        "ground_truth": {
            "ranking": GT_RANKING,
            "scores_cent_per_task": {g: round(v, 4) for g, v in GT_SCORES.items()},
            "formula": "c_pass = c_hour/(u*(3600/t_task)*g_pass)*100; "
                       "c_hour = amort+elec+fail; t_task = t_prefill + t_decode/n; "
                       "(单卡 n=1, W4, 口径逐行照抄 calc.py)",
            "source_file": "pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py "
                           "(pfb commit a460c4124)",
        },
        "gpus": {g: s for g, s in GPUS.items()},
        "problem_source": "pfb/bench/questions/q0-deploy-27b.txt (逐字)",
        "prompt_used": f"{BASE}/{STAMP}-prompt.txt",
        "run_at": run_at,
    }
    with open(f"{BASE}/{STAMP}.json", "w", encoding="utf-8") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=2)
    print("RECEIPT:", f"{BASE}/{STAMP}.json")
    print(json.dumps(receipt["ground_truth"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

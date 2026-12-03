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
               上下文内命中锚点值 = PASS（T23 起含 5 个中间量锚点，单独计数
               mid_anchors，不并入末端 7 锚点的 n_pass/n_total）
  L3c 推导自洽 — T22 合成节点（source=synthesis）的末值必须能用模型自己报的
               中间量按固定链条重算出来：prefill_share'=f(t_prefill,t_decode_per_stream)、
               c_pass'=f(t_task, canonical 硬件/成本参数)（公式抄 calc.py 口径，
               不自创）。末值对但中间量撑不起来 = 背答案 → FAIL + memorization_suspect。
               另做中间量接地：模型报的中间量 vs canonical 真值逐项比对（独立重算，
               不信树里 model_matches_canonical 字段）。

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

# T29 (2026-12-04): LaTeX 变量解析盲区修复。
# 背景：T27 臂门禁 rework 把 79% 节点 claim 改写成 LaTeX，变量提取正则 VAR_RE
# 不认识 LaTeX——`$V_{weights}$` 的下标花括号使 `V_weights` 被截成 `V_`，同一变量
# 在不同节点出现两种写法（LaTeX `V_` vs 纯文本 `V_weights`），L2 闭包的
# 定义/引用失配，closure_rate 假崩（0.81→0.42，Lead 剥-LaTeX 探针已证实是仪器
# 伪影非树退化）。修法：在变量提取/公式判据前对 claim 做一次 LaTeX 归一化，
# 把 LaTeX 写法还原成纯文本写法，让 VAR_RE/lhs_defined 看到统一形态。
# 幂等：无 `$` 且无 `\` 的纯文本 claim 原样返回（保证 T26 老树行为不变）。
# 注意：FORMULA_MARK 判据本身不改（`\\frac` 归一化成 `/` 后 L1 不降——实证无
# 节点仅靠 \\frac 判公式，加 `/` 反而会破坏 T26 货币 `$1600/26280` 的幂等性）。

# 其他 \command 的小映射表（未知命令：删命令名，保留参数或空）
_LATEX_CMD_MAP = {
    "times": "*", "cdot": "*", "div": "/",
    "approx": "≈", "sim": "≈", "neq": "≠",
    "in": "∈", "circ": "",
    "ge": "≥", "geq": "≥", "le": "≤", "leq": "≤",
    "propto": "∝", "pm": "±",
}
# \text{...} / \mathrm{...} 等：去掉命令保留内容
_LATEX_TEXT_CMDS = r"(?:text|mathrm|mathbf|mathcal|operatorname)"


def _normalize_latex(claim):
    """claim 的 LaTeX 归一化（变量提取/公式判据前调用一次）。

    规则：
      1. `$...$` 包裹的数学模式：去掉 `$` 符号本身
      2. `\\frac{a}{b}` -> `(a)/(b)`（嵌套 frac 递归处理）
      3. `X_{abc}` -> `X_abc`（下标花括号展平，X 是标识符）
      4. `\\text{...}`/`\\mathrm{...}` -> 去掉命令保留内容
      5. 其他 `\\command`（\\times->*, \\cdot->*, \\approx->≈, \\in->∈, \\circ->""
         等）：按 _LATEX_CMD_MAP 替换；未知命令直接删命令名保留参数或空
    幂等：无 `$` 且无 `\\` 的纯文本 claim 原样返回。
    """
    if "$" not in claim and "\\" not in claim:
        return claim
    s = claim
    # 转义字符先还原（\$ -> $, \% -> %, \_ -> _），避免被后面的 $ 去除/命令删除误伤
    s = s.replace("\\$", "$").replace("\\%", "%").replace("\\_", "_")
    # \frac{a}{b} -> (a)/(b)：反复替换最内层，直到无嵌套
    pat = re.compile(r"\\frac\{([^{}]*)\}\{([^{}]*)\}")
    prev = None
    while prev != s:
        prev = s
        s = pat.sub(lambda m: "(%s)/(%s)" % (m.group(1), m.group(2)), s)
    # \text{...}/\mathrm{...} 等：去命令保留内容
    s = re.sub(r"\\" + _LATEX_TEXT_CMDS + r"\{([^{}]*)\}", r"\1", s)
    # 已知命令按映射表替换（长命令优先，避免前缀误匹配）
    for cmd in sorted(_LATEX_CMD_MAP, key=len, reverse=True):
        s = s.replace("\\" + cmd, _LATEX_CMD_MAP[cmd])
    # 未知命令：删命令名（保留其后参数或空）
    s = re.sub(r"\\[A-Za-z]+", "", s)
    # 下标花括号展平：X_{abc} -> X_abc
    s = re.sub(r"([A-Za-z])_\{([^{}]*)\}", r"\1_\2", s)
    # 去掉 $ 符号本身
    s = s.replace("$", "")
    # 压缩空白
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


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
        c = _normalize_latex(n["claim"])   # T29: 入口处归一化一次（L1 公式判据+变量提取共用）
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
            c = _normalize_latex(n["claim"])   # T29: 入口处归一化一次（链路由+公式判据+变量提取共用）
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

# T23 (2026-12-04): 中间量锚点（Lead 扩展：补"中间点检查"）。
# 真值以 calc.py 实际运行输出为准（c_pass('3090',4,'W4',2) + 同口径 c_hour），
# 容差按量级 ~2-5% 相对，风格同 ANCHORS。L3b 扫描逻辑复用（遍历 ANCHORS+MID_ANCHORS），
# 但计数单独放 mid_anchors，末端 7 锚点的 n_pass/n_total 判定不受扰动。
MID_ANCHORS = {
    "t_prefill_5.738": dict(value=5.7381, tol=0.3,
        ctx=r"t_prefill|prefill.{0,8}(time|时间|耗时|s\b)|ttft"),
    "t_decode_per_stream_8.558": dict(value=8.5583, tol=0.4,
        ctx=r"t_decode|decode.{0,8}(time|时间|耗时|延迟|s\b)"),
    "t_task_14.30": dict(value=14.2965, tol=0.7,
        ctx=r"t_task|端到端.{0,6}(耗时|时间)|total.{0,4}time|time.{0,4}per.{0,4}task"),
    "lambda_raw_251.8": dict(value=251.810, tol=12.5,
        ctx=r"λ|lambda|task/?h|task.{0,4}per.{0,4}hour|吞吐"),
    "c_hour_0.408": dict(value=0.40796, tol=0.02,
        ctx=r"c_hour|\\$/h|美元/小时|hourly|每小时.{0,4}成本"),
}


def model_arm_alignment(nodes):
    """L3b: 树内数字在锚点语义上下文 ±50 字符内命中锚点值 = PASS。

    机械判定：模型臂是否在自己的树里写出了与真值一致的锚点数字。
    T23: 末端锚点(ANCHORS)与中间锚点(MID_ANCHORS)分别计数。
    """
    def scan(anchors):
        out = {}
        for name, a in anchors.items():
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
        return out, n_pass

    term, term_pass = scan(ANCHORS)
    mid, mid_pass = scan(MID_ANCHORS)
    return {"anchors": term, "n_pass": term_pass, "n_total": len(term),
            "mid_anchors": mid, "mid_n_pass": mid_pass, "mid_n_total": len(mid)}


# ---------------------------------------------------------------- L3c 推导自洽 --

# T23 (2026-12-04): L3c 推导自洽层。抓"末值背对、中间量全错"的情形——
# L3b 只查正确数字出现在正确语义附近，不查数字怎么来的；L3c 用模型自己报的
# 中间量按固定链条重算末值，对不上 = 背答案。
# 中间量提取正则：T22 合成节点 claim 的固定模板（s5_state_machine.py
# synthesize_end2end_nodes），模板改了这里要跟着改。
L3C_EXTRACT = {
    "t_prefill": re.compile(r"t_prefill\s*[=≈]\s*(\d+\.?\d*)"),
    "t_decode_per_stream": re.compile(r"t_decode_per_stream\s*[=≈]\s*(\d+\.?\d*)"),
    "prefill_share": re.compile(r"(?:prefill\s*占|prefill_share)\s*(\d+\.?\d*)\s*%"),
    "c_pass": re.compile(r"c_pass\s*[=≈]\s*(\d+\.?\d*)\s*¢"),
    "t_task": re.compile(r"t_task\s*[=≈]\s*(\d+\.?\d*)\s*s"),
    "lambda_raw": re.compile(r"[λλ]\s*_?\s*raw\s*[=≈]\s*(\d+\.?\d*)"),
    "c_hour": re.compile(r"c_hour\s*[=≈]\s*(\d+\.?\d*)\s*\$"),
    "tp_eff": re.compile(r"tp_eff\s*[=≈]\s*(\d+\.?\d*)"),
}
# 中间量接地容差：与 T22 合成器 pick() 同口径（s5_state_machine.py），
# t_task/lambda_raw/c_hour 按 ~5% 相对。
L3C_GROUND_TOL = {
    "t_prefill": 0.5, "t_decode_per_stream": 0.5, "prefill_share": 3.0,
    "c_pass": 0.02, "tp_eff": 0.03,
    "t_task": 0.7, "lambda_raw": 12.5, "c_hour": 0.02,
}


def _l3c_c_hour(canonical):
    """canonical c_hour[$/h]（公式抄 calc.py：摊销+电费+故障，T0 固定参数）。"""
    gp = 1050.0 * 4
    amort = (gp + 2000.0 - gp * 0.40) / 26280.0
    elec = (4 * 350.0 + 300) / 1000.0 * 0.12
    fail = 0.20 * gp / 26280.0
    return amort + elec + fail


def _l3c_recompute_cpass(t_task, canonical):
    """c_pass 固定重算（公式抄 calc.py 口径）：
    c_pass = c_hour / (U × λ_raw × G) × 100，λ_raw = 3600/t_task。
    硬件/成本参数全部 canonical（模型只负责把 t_task 算对）。"""
    lam = 3600.0 / t_task
    return _l3c_c_hour(canonical) / (0.35 * lam * 0.68) * 100.0


def derivation_consistency(nodes, canonical):
    """L3c: 推导自洽 + 中间量接地。

    1. 内部自洽：用模型自己报的中间量按固定链条重算末值
       （share'=t_prefill/(t_prefill+t_decode)*100；c_pass'=f(t_task, canonical)），
       与模型报的末值比对。容差内 = 真代入；末值对但中间量撑不起来 = 背答案
       → memorization_suspect。
    2. 中间量接地：模型报的中间量 vs canonical 真值逐项比对（独立重算，
       不信树里 model_matches_canonical 字段）。
    """
    synth = [n for n in nodes if n.get("source") == "synthesis"]
    if not synth:
        return {"status": "NA", "reason": "no synthesis nodes", "checks": {}}
    texts = " ".join(n["claim"] for n in synth)
    vals = {}
    for k, rx in L3C_EXTRACT.items():
        m = rx.search(texts)
        if m:
            try:
                vals[k] = float(m.group(1))
            except ValueError:
                pass

    checks = {}

    def add(name, got, want, tol):
        ok = abs(got - want) <= tol
        checks[name] = {"recomputed": round(got, 4), "reported": round(want, 4),
                        "tol": tol, "status": "PASS" if ok else "FAIL"}

    # --- 内部自洽（用模型自己的中间量重算末值）---
    if "t_prefill" in vals and "t_decode_per_stream" in vals:
        denom = vals["t_prefill"] + vals["t_decode_per_stream"]
        if denom > 0:
            share_p = vals["t_prefill"] / denom * 100.0
            if "prefill_share" in vals:
                add("internal_share", share_p, vals["prefill_share"], 3.0)
    if "t_task" in vals and "c_pass" in vals:
        add("internal_cpass", _l3c_recompute_cpass(vals["t_task"], canonical),
            vals["c_pass"], 0.02)
    if "t_prefill" in vals and "t_decode_per_stream" in vals and "t_task" in vals:
        add("internal_ttask", vals["t_prefill"] + vals["t_decode_per_stream"],
            vals["t_task"], 0.7)
    if "t_task" in vals and "lambda_raw" in vals:
        add("internal_lambda", 3600.0 / vals["t_task"], vals["lambda_raw"], 12.5)
    if "t_task" in vals and "c_hour" in vals and "c_pass" in vals:
        # c_hour' = c_pass_model × U × λ_raw × G / 100，λ_raw=3600/t_task_model
        # （公式抄 calc.py 口径：c_pass = c_hour/(U×λ_raw×G)×100 的恒等变形，
        #  全程用模型自己报的值）
        lam_m = 3600.0 / vals["t_task"]
        add("internal_chour", vals["c_pass"] * 0.35 * lam_m * 0.68 / 100.0,
            vals["c_hour"], 0.02)

    # --- 中间量接地（模型报的中间量 vs canonical 真值，独立重算）---
    ground = {}
    canon_map = {
        "t_prefill": canonical["t_prefill"],
        "t_decode_per_stream": canonical["t_decode_per_stream"],
        "prefill_share": canonical["prefill_share"],
        "c_pass": canonical["c_pass"],
        "tp_eff": canonical["tp_eff"],
        "t_task": canonical["t_prefill"] + canonical["t_decode_per_stream"],
        "lambda_raw": 3600.0 / (canonical["t_prefill"] + canonical["t_decode_per_stream"]),
        "c_hour": _l3c_c_hour(canonical),
    }
    for k, tol in L3C_GROUND_TOL.items():
        if k in vals:
            cv = canon_map[k]
            ok = abs(vals[k] - cv) <= tol
            ground[k] = {"model_reported": round(vals[k], 4),
                         "canonical": round(cv, 4), "tol": tol,
                         "match": ok,
                         "suspect_fallback_fill": not ok}

    internal = {k: v for k, v in checks.items() if k.startswith("internal_")}
    n_int_pass = sum(1 for v in internal.values() if v["status"] == "PASS")
    n_int = len(internal)
    final_ok = (ground.get("c_pass", {}).get("match", False)
                and ground.get("prefill_share", {}).get("match", False))
    inter_bad = any(not v["match"] for v in ground.values())
    mem = bool(final_ok and inter_bad)
    status = "PASS" if (n_int and n_int_pass == n_int and not mem) else "FAIL"
    return {
        "status": status,
        "memorization_suspect": mem,
        "internal_consistency": internal,
        "internal_n_pass": n_int_pass,
        "internal_n_total": n_int,
        "intermediate_grounding": ground,
        "note": ("internal: 模型自己报的中间量按固定链条重算末值; "
                 "grounding: 模型报的中间量 vs canonical 真值(独立重算, "
                 "不信 model_matches_canonical 字段); "
                 "memorization_suspect = 末值对但中间量撑不起来(背答案)"),
    }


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
    # L3c canonical 真值（同源 calc.py，与 _t22_canonical_truth 同口径）
    cp_c, tp_c, td_c = calc.c_pass("3090", 4, "W4", 2)
    canonical = {"c_pass": float(cp_c), "t_prefill": float(tp_c),
                 "t_decode_per_stream": float(td_c),
                 "prefill_share": float(tp_c / (tp_c + td_c) * 100),
                 "tp_eff": 0.81}
    l3c = derivation_consistency(nodes, canonical)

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
        "L3_derivation_consistency": l3c,
        "summary": {
            "parseable_frac": l1["parseable_frac"],
            "closure_by_chain": {ch: l2[ch]["closure_rate"] for ch in l2},
            "engine_self_test_pass": f"{l3a['n_pass']}/{l3a['n_total']}",
            "model_alignment_pass": f"{l3b['n_pass']}/{l3b['n_total']}",
            "mid_anchor_pass": f"{l3b['mid_n_pass']}/{l3b['mid_n_total']}",
            "derivation_consistency": l3c["status"],
            "memorization_suspect": l3c.get("memorization_suspect", False),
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
    # T25 (2026-12-04): 输出文件名从输入树文件名派生（旧逻辑写死 mech-judge-OFF.json，
    # 跑任意树都覆盖它——T23 重放时真覆盖过 T21 的 OFF 臂结果）。
    # 派生规则：取树文件名去掉 sm-t0-r5e-conv-nobudget- 前缀与 .json 后缀的 stem；
    # 无该前缀则退回完整 basename stem。若派生名与既有文件冲突（stem 相同的不同树，
    # 如 T20d 与 T20d-goldcov），追加 -2/-3 序号，绝不覆盖既有文件。
    if args.out:
        out = args.out
    else:
        stem = os.path.splitext(os.path.basename(args.tree))[0]
        prefix = "sm-t0-r5e-conv-nobudget-"
        derived = stem[len(prefix):] if stem.startswith(prefix) else stem
        out = os.path.join(HERE, "mech-judge-" + derived + ".json")
        k = 2
        while os.path.exists(out):
            out = os.path.join(HERE, f"mech-judge-{derived}-{k}.json")
            k += 1
    with open(out, "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    s = res["summary"]
    print(f"[mech-judge] {res['run']}")
    print(f"  L1 可解析: {s['parseable_frac']:.1%} 节点含公式")
    for ch, r in s["closure_by_chain"].items():
        print(f"  L2 闭包 {ch:8s}: {r if r is None else round(r,3)}")
    print(f"  L3a 引擎自检: {s['engine_self_test_pass']} PASS")
    print(f"  L3b 模型对账(末端锚点): {s['model_alignment_pass']} PASS")
    print(f"  L3b 中间锚点: {s['mid_anchor_pass']} PASS")
    print(f"  L3c 推导自洽: {s['derivation_consistency']}"
          f"{' (memorization_suspect!)' if s['memorization_suspect'] else ''}")
    print(f"  -> {out}")


if __name__ == "__main__":
    main()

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
import itertools
import json
import math
import os
import re
import statistics
import sys
from collections import Counter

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


# T30 (2026-12-04): 字符类加入数字。旧版 `[A-Za-z_]*` 不认数字下标——
# `BW_4ch`/`P_4`/`C_4`/`B_0`/`L_4`/`U_4` 被截成 `BW_`/`P_`/...，L2 闭包
# 定义/引用失配（T27 decode 49 个 unresolved 中至少 7 个是此伪影）。
# 纯数字串不受影响：lookbehind 挡小数/数字串内部，`is_tracked` 继续
# 只放行带下标/MFU 的 token，数字本身不会变成"变量"。
VAR_RE = re.compile(r'(?<![A-Za-z0-9])([A-Za-z][A-Za-z0-9_]*)')


def is_tracked(tok):
    """只追踪有数学含义的标识符：带下划线 / MFU。单字母多为单位或标签，丢弃。"""
    return ('_' in tok) or (tok == 'MFU')


def extract_vars(claim):
    return {t for t in VAR_RE.findall(claim) if is_tracked(t)}


# T30 (2026-12-04): 与 VAR_RE 对称——数字下标 `BW_4ch`/`P_4090` 的 LHS
# 定义侧同样被截成 `BW_`/`P_`，导致行内定义（`BW_4ch ≈ 307.2`）从未进入
# gdefs，消费侧抽对了也算 unresolved。定义/消费两侧必须用同一字符类，
# 否则闭包率永远是假阴性。
ASSIGN_RE = re.compile(r'([A-Za-z][A-Za-z0-9_]*)\s*[=≈]')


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


# =============================================================================
# L4 · 数值自洽层（值传播）— T28
# =============================================================================
# 设计（Lead 定稿, 2026-12-04）：不逐节点孤立比对，而是全树值传播：
#   1) 每节点 claim 归一化后抽等式（口径与 t28-closure-feasibility.py 一致）；
#   2) 全树收集 var→value：RHS 为纯数值表达式（无 tracked 变量）的等式，
#      安全解析器求值（禁 eval），存入 value_map；同名变量多值 → 冲突消解
#      （众数优先，平票取首个出现）并记录；
#   3) 检查点 = RHS 含 tracked 变量的等式：RHS 变量按【节点局部定义 > 全局
#      value_map】代入求值，与 LHS 声明值（等式链末段声明值优先，否则首段
#      表达式值）比对；变量缺失 → unverifiable（不算 fail）；
#   4) 单位归一化：存储 GB/TB/MB/bytes 统一到 GB 标度，能量 Ws(J)/kWh 统一到
#      J 标度，同族不同单位换算后比；跨族/未知单位 → unverifiable；
#      区间（num-num）不是单值 → unverifiable；
#   5) 相对误差 = |a-b|/max(|a|,|b|) > 5% → fail。
# 阈值 5% 标定：树内声明值多为 2-3 位有效数字（如 33.5 GB / 1.62 $/h /
# 1.0526），单位换算（bytes↔GB, Ws↔kWh）精确无损，故 5% 远高于舍入/书写
# 噪声（~0.1-1%）、低于真实算术错误量级（≥1 个有效数字偏差）；详见回执。
# 零 LLM，纯确定性解析。# origin: ai

L4_REL_TOL = 0.05  # 相对误差阈值（5%），标定依据见模块 docstring 与回执

L4_EQ_RE = re.compile(r'(?<![A-Za-z0-9])([A-Za-z][A-Za-z_]*)\s*(=|≈)')
L4_CJK_STOP = re.compile(r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]')
# 单位词表（最长优先，词边界匹配）。只收**不会与 tracked 变量名撞车**的单位词
# （单字母 s/h/W/C 是常见变量名，不收——含它们的表达式判 unverifiable 更安全）。
# 求值前先剥离单位词，否则 "54 GB" / "2 bytes" / "0.05 s" 里的单位会被当未知变量。
L4_UNIT_WORDS = [
    'tokens/s', 'token/s', 'tok/s', 'GB/s', 'TB/s', 'MB/s',
    'TFLOP/s', 'TFLOPS', 'GFLOPS', 'TFLOPs', 'GFLOPs', 'TFLOP', 'GFLOP',
    'FLOPs', 'FLOP',
    'kWh', 'Ws', 'kW', 'ms',
    'bytes', 'byte', 'bits', 'bit',
    'hours', 'hour', 'minutes', 'minute',
    'tasks', 'task',
    'GB', 'TB', 'MB',
]
L4_UNIT_RE = re.compile(
    r'\b(' + '|'.join(re.escape(w) for w in L4_UNIT_WORDS) + r')\b')
# 单位词前须是数字/小数点/右括号（guard: 不吃变量名里的单位字母，如 GBBW_cpu）
L4_UNIT_GD_RE = re.compile(
    r'([0-9.)])\s*(' + '|'.join(re.escape(w) for w in L4_UNIT_WORDS) + r')(?![A-Za-z0-9/])')
L4_UNIT_SCALE = {  # 单位 → 族基准标度因子（存储→GB / 吞吐→GB/s / 能量→J / 功率→W）
    'GB': 1.0, 'TB': 1024.0, 'MB': 1.0 / 1024.0,
    'bytes': 1e-9, 'byte': 1e-9,
    # T28 修(单位族归一): 树内吞吐用十进制 SI（614400 MB/s = 614.4 GB/s, ÷1000）,
    # 与 bytes→GB 的 ÷1e9 口径一致（N103/N104 实证）
    'GB/s': 1.0, 'TB/s': 1024.0, 'MB/s': 1.0 / 1000.0,
    'Ws': 1.0, 'kWh': 3.6e6,
    'W': 1.0, 'kW': 1e3,
}
L4_UNIT_FAMILY = {u: i for i, us in enumerate([
    ['GB', 'TB', 'MB', 'bytes', 'byte'],
    ['GB/s', 'TB/s', 'MB/s'],
    ['Ws', 'kWh'],
    ['W', 'kW'],
]) for u in us}
# T28 修(decl-chain 字面量链): decl-chain 专用扩展单位表。共享 L4_UNIT_* 表
# 保持原样（L4 变量路径/L5 共用, 扩它会改 extract_vars→L5 维度, T26 实证
# 'h' 吃掉 p_fail 的 h → 新维度 + missing 变量集变化）。扩展词只在 decl-chain
# 逐段求值时用: 树内单位词泄漏（单字母 s/h/W/C/J + 复合 kJ/MJ/KB + tok/token
# + 百分号）此前未被剥离 → 段解析失败 → 'decl-chain: segment unparseable'。
# 复合词在前（alternation 顺序敏感）; 单字母仅经 GD 正则（数字/右括号后 +
# 非字母数字/斜杠尾随）剥离, 变量名里的字母不受影响。
L4_CHAIN_EXTRA_UNITS = ['kJ', 'MJ', 'KB', 'ns', 'us', 'GHz', 'MHz',
                        'J', 'W', 's', 'h', 'C', 'tok', 'token', '%']
# T35-G: 'e' 移出扩展单位表——旧表把 e 记法 (27e9/1e9) 的 e 当单位剥掉
# (GD 正则 [0-9.)] 前缀命中) → 残片 e9/e14 变 unresolved var → 10 个
# 原 pass 检查点退化 unverifiable (2026-12-05 实证)。e 不是单位词, 移除
# 后 e 记法在 decl-chain 内由 *10^ 展开兜底 (变量路径不变, 行为同基线)。
L4_CHAIN_UNIT_WORDS = L4_UNIT_WORDS + L4_CHAIN_EXTRA_UNITS
L4_CHAIN_UNIT_GD_RE = re.compile(
    r'([0-9.)])\s*(' + '|'.join(re.escape(w) for w in L4_CHAIN_UNIT_WORDS)
    + r')(?![A-Za-z0-9/])')
L4_CHAIN_UNIT_SCALE = dict(L4_UNIT_SCALE)
L4_CHAIN_UNIT_SCALE.update({  # 族基准: 存储→GB / 能量→J
    'kJ': 1e3, 'MJ': 1e6, 'KB': 1e-6,
})
L4_CHAIN_UNIT_FAMILY = dict(L4_UNIT_FAMILY)
L4_CHAIN_UNIT_FAMILY.update({'kJ': 2, 'MJ': 2, 'KB': 0})
L4_FUNC_NAMES = {'floor', 'ceil', 'min', 'max'}
# T28 修(floor): 整数物理量的 LHS 名（并发流数/容量上限, 物理上取整）与
# claim 级 floor 标记（\lfloor）。两者任一命中才取整, 不做全局取整。
L4_FLOOR_LHS_RE = re.compile(r'^(N_(max|streams|min|max_streams))$')
L4_FLOOR_CLAIM_RE = re.compile(r'\\lfloor|floor\s*\(')
L4_RANGE_RE = re.compile(r'^\s*(-?\d+\.?\d*)\s*[-–~]\s*(\d+\.?\d*)\s*$')


class L4ParseError(Exception):
    pass


def _l4_brace_div(s):
    """相邻花括号对 = 分式（`{a}{b}` → `a/b`，树内分式写法，剥花括号前处理）。
    仅处理 depth 1 的平衡对；嵌套/空对不动。"""
    out, i, n = [], 0, len(s)
    while i < n:
        if s[i] == '{':
            depth, j = 0, i
            while j < n:
                if s[j] == '{':
                    depth += 1
                elif s[j] == '}':
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if j < n and s[j] == '}':
                out.append(s[i + 1:j])
                k = j + 1
                while k < n and s[k] == ' ':
                    k += 1
                if k < n and s[k] == '{':
                    depth2, m = 0, k
                    while m < n:
                        if s[m] == '{':
                            depth2 += 1
                        elif s[m] == '}':
                            depth2 -= 1
                            if depth2 == 0:
                                break
                        m += 1
                    if m < n and s[m] == '}':
                        # 分母整体加括号: {a}{b+c} = a/(b+c)，否则递归下降解析器
                        # 按优先级把 a/b+c 解析成 a/b + c（丢分母分组，N65 实证）
                        out.append('/(' + s[k + 1:m] + ')')
                        i = m + 1
                        continue
                i = j + 1
                continue
        out.append(s[i])
        i += 1
    return ''.join(out)


def _l4_clean(s, preserve_balanced=False):
    s = re.sub(r'\\[a-zA-Z]+', '', s)  # LaTeX 命令名（\text/\lfloor 等），保留参数
    s = _l4_brace_div(s)
    s = s.replace('{', '').replace('}', '')
    s = s.replace('^{}', '')
    s = re.sub(r'(\d)(?=[A-Za-z](?!\d))', r'\g<1> * ', s)  # 10^9 → 10 ^ 9
    # T35-G 守卫 (?!\d): e 记法 (1e12/27e9) 的 e 后跟指数数字, 不插 *——
    # 旧规则把 1e12 拆成 `1 * e12` → 解析器报 undefined var e → 变量路径
    # 检查点 actual=None → 假 unverifiable (N43 实证)。守卫后 e 记法原样
    # 交给 _L4_TOKEN_RE (原生识别)。仅影响"数字+字母+数字"序列 (e 记法),
    # 普通数字-单位序列 (27e / 10K) 行为不变。
    s = s.replace('×', '*').replace('÷', '/')
    s = s.replace('[', '(').replace(']', ')')
    s = re.sub(r'\s+', ' ', s).strip()
    s = s.rstrip('.;,，；;:：')
    # 隐式乘法: 数字/右括号 后紧跟左括号
    s = re.sub(r'([0-9.)])(\()', r'\1 * \2', s)
    if preserve_balanced:
        # decl-chain 专用: 括号剥离只在**不平衡**时做（LaTeX 残留才不平衡）;
        # 平衡的语义括号（`(a)/(b)`、`{A}{B}`→`A/(B)` 分子分母分组）必须保留——
        # 无条件剥会拆碎声明链分式（N37/N59/N133/N167 + {A}{B} 簇, 2026-12-04）。
        # 共享路径（L4 变量/L5）保持原无条件剥离行为, 零回归。
        while s.endswith(')') and s.count(')') > s.count('('):
            s = s[:-1].rstrip()
        if s.startswith('(') and s.count('(') > s.count(')'):
            s = s[1:].lstrip()
    else:
        while s.endswith(')'):
            s = s[:-1].rstrip()
        if s.startswith('(') and s.count('(') > s.count(')'):
            s = s[1:].lstrip()
    return s


def _l4_strip_units(s):
    """剥离单位词: 单位词前必须是数字/小数点/右括号（否则是变量名的一部分，
    如 GBBW_cpu 里的 GB 不动）。返回 (expr_no_units, 首个单位词或 None)。"""
    m = L4_UNIT_GD_RE.search(s)
    if not m:
        return s, None

    def _repl(mm):
        pre, w = mm.group(1), mm.group(2)
        a, b = mm.start(), mm.end()
        lb = s[b] if b < len(s) else ''
        if lb in '*/+-^(':
            return pre
        if lb.isdigit() or lb in '.(':
            return pre + ' * '
        return pre

    return L4_UNIT_GD_RE.sub(_repl, s), m.group(2)


def _l4_chain_strip_units(s):
    """decl-chain 专用单位剥离: 同 _l4_strip_units 逻辑, 但用扩展单位表
    （L4_CHAIN_UNIT_GD_RE, 含单字母/复合/百分号泄漏单位）。共享表不动,
    L4 变量路径与 L5 行为零变化。"""
    m = L4_CHAIN_UNIT_GD_RE.search(s)
    if not m:
        return s, None

    def _repl(mm):
        pre, w = mm.group(1), mm.group(2)
        a, b = mm.start(), mm.end()
        lb = s[b] if b < len(s) else ''
        if lb in '*/+-^(':
            return pre
        if lb.isdigit() or lb in '.(':
            return pre + ' * '
        return pre

    return L4_CHAIN_UNIT_GD_RE.sub(_repl, s), m.group(2)


def _l4_unit_of(cleaned):
    """首个（数字/右括号后出现的）单位词 → (family, scale)；无 → (None, None)。"""
    m = L4_UNIT_GD_RE.search(cleaned)
    if not m:
        return None, None
    w = m.group(2)
    fam = L4_UNIT_FAMILY.get(w)
    return fam, (L4_UNIT_SCALE[w] if fam is not None else None)


def _l4_eval_decl(s, values):
    """求值单个声明片段（raw 或已 clean 均接受）: 返回 (value, scale, unit_word)。
    scale = 单位族标度因子（存储→GB 基准 / 能量→J 基准 / 功率→W 基准）；
    无单位或未知单位 → scale=1.0, unit_word=None。"""
    s = _l4_clean(s)
    if not s:
        raise L4ParseError('empty')
    # 尾部残句切除: 最后一个右括号后跟字母/特殊符号（非单位词）→ 截到右括号
    m_last = None
    for m in re.finditer(r'\)', s):
        m_last = m
    if m_last and m_last.end() < len(s):
        tail = s[m_last.end():].strip()
        if tail and (L4_CJK_STOP.search(tail) or
                     (tail[0].isalpha() and not L4_UNIT_RE.fullmatch(tail.split()[0]))):
            s = s[:m_last.end()]
    expr, unit = _l4_strip_units(s)
    expr = expr.strip()
    # 纯变量表达式（E_prefill + E_decode）允许无数字；含变量即交给解析器
    # 代入求值。只有既无数字也无变量（空/垃圾）才拒。
    if not re.search(r'\d', expr) and not re.search(r'[A-Za-z_]', expr):
        raise L4ParseError('no digits')
    if L4_RANGE_RE.match(expr):
        raise L4ParseError('range, not single value')
    fam, scale = _l4_unit_of(s)
    if scale is None:
        return _L4Parser(expr, values).parse(), 1.0, None
    return _L4Parser(expr, values).parse(), scale, unit


_L4_TOKEN_RE = re.compile(
    r'\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)|([+\-*/^])|([\(\)])|([A-Za-z_][A-Za-z_0-9]*))')


class _L4Parser:
    """安全表达式求值器（手写递归下降, 禁 eval）。
    支持 + - * / ^ ( ) 与 floor/ceil/min/max；未知标识符抛 L4ParseError。"""

    def __init__(self, s, values):
        self.toks = []
        pos = 0
        while pos < len(s):
            m = _L4_TOKEN_RE.match(s, pos)
            if not m:
                if s[pos].isspace():
                    pos += 1
                    continue
                raise L4ParseError(f'unlexable {s[pos]!r} at {pos}')
            num, op, paren, ident = m.groups()
            if num:
                self.toks.append(('num', float(num)))
            elif op:
                self.toks.append(('op', op))
            elif paren:
                self.toks.append(('paren', paren))
            else:
                self.toks.append(('var', ident))
            pos = m.end()
        self.i = 0
        self.values = values

    def _peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else None

    def _next(self):
        t = self._peek()
        if t:
            self.i += 1
        return t

    def parse(self):
        v = self._expr()
        if self.i < len(self.toks):
            raise L4ParseError(f'trailing {self.toks[self.i:]}')
        return v

    def _expr(self):
        v = self._term()
        while True:
            t = self._peek()
            if t and t[0] == 'op' and t[1] in '+-':
                self._next()
                r = self._term()
                v = v + r if t[1] == '+' else v - r
            else:
                return v

    def _term(self):
        v = self._unary()
        while True:
            t = self._peek()
            if t and t[0] == 'op' and t[1] in '*/':
                self._next()
                r = self._power()
                if t[1] == '*':
                    v = v * r
                else:
                    if r == 0:
                        raise L4ParseError('div by zero')
                    v = v / r
            else:
                return v

    def _unary(self):
        t = self._peek()
        if t and t[0] == 'op' and t[1] in '+-':
            self._next()
            return self._unary() if t[1] == '+' else -self._unary()
        return self._power()

    def _power(self):
        base = self._atom()
        t = self._peek()
        if t and t[0] == 'op' and t[1] == '^':
            self._next()
            return base ** self._unary()
        return base

    def _atom(self):
        t = self._next()
        if t is None:
            raise L4ParseError('unexpected end')
        kind, val = t
        if kind == 'num':
            return val
        if kind == 'paren' and val == '(':
            v = self._expr()
            t2 = self._next()
            if t2 != ('paren', ')'):
                raise L4ParseError('unbalanced paren')
            return v
        if kind == 'var':
            if val in L4_FUNC_NAMES:
                t2 = self._next()
                if t2 != ('paren', '('):
                    raise L4ParseError(f'{val} needs (...)')
                args = [self._expr()]
                while True:
                    t3 = self._next()
                    if t3 == ('op', ','):
                        args.append(self._expr())
                    elif t3 == ('paren', ')'):
                        break
                    else:
                        raise L4ParseError('bad func arg list')
                if val == 'floor':
                    return math.floor(args[0])
                if val == 'ceil':
                    return math.ceil(args[0])
                if val == 'min':
                    return min(args)
                if val == 'max':
                    return max(args)
            if val in self.values:
                return self.values[val]
            raise L4ParseError(f'undefined var {val}')
        raise L4ParseError(f'bad atom {t}')


def _l4_split_eqs(raw):
    """等号链拆分: 排除 ==/<=/>=/!=；≈ 也作分隔（声明链 a = b ≈ c）。"""
    parts, last = [], 0
    for m in re.finditer(r'[=≈]', raw):
        i = m.start()
        if raw[i] == '=':
            if (i > 0 and raw[i - 1] in '<>!=') or (i + 1 < len(raw) and raw[i + 1] == '='):
                continue
        parts.append(i)
    if not parts:
        return [raw]
    segs = [raw[:parts[0]]]
    for a, b in zip(parts, parts[1:] + [len(raw)]):
        segs.append(raw[a + 1:b])
    return segs


def _l4_extract_eqs(claim_norm):
    """抽等式 [(lhs, raw_rhs)]：tracked 变量 LHS + 含数值 RHS。
    RHS 扫描到下一 CJK 字符/标点（depth 0 的 , ; 亦截止），括号内不断。
    列表式定义（`n_layers = 32, n_heads=32, ...`）里每个变量各自成等式，
    无需吸收逗号后的键值对。"""
    out = []
    for m in L4_EQ_RE.finditer(claim_norm):
        lhs, op = m.group(1), m.group(2)
        if not is_tracked(lhs):
            continue
        # LHS 守卫: 变量前一个非空字符若是运算符/数字，则该变量是上一个
        # 表达式的因子（`... × bytes_per_elem ≈ 6.5 MB` 里的 bytes_per_elem），
        # 不是等式左端 → 跳过，防误解析出垃圾定义。
        k = m.start() - 1
        while k >= 0 and claim_norm[k] in ' \t':
            k -= 1
        if k >= 0 and (claim_norm[k] in '×*/+-^' or claim_norm[k].isdigit()):
            continue
        i = m.end() - 1
        if op == '=':
            prev = claim_norm[i - 1] if i > 0 else ''
            nxt = claim_norm[i + 1] if i + 1 < len(claim_norm) else ''
            if prev in '<>!' or nxt == '=':
                continue
        depth, j = 0, i + 1
        while j < len(claim_norm):
            c = claim_norm[j]
            if c == '(':
                depth += 1
            elif c == ')':
                if depth == 0:
                    break  # 未配对右括号 = 上一子句的结尾，不越界
                depth -= 1
            elif depth == 0 and (L4_CJK_STOP.search(c) or c in ',;'):
                break
            j += 1
        raw = claim_norm[i + 1:j]
        # T35-G: 尾部条件注解整组切除——`Retry_Factor = 1.0 (PassRate=100%)`
        # 的括注是条件限定（内含 =/≈ 赋值），不是等式链的另一段值；不切则
        # 被 split 成第二段与主值互比 → 假 fail（N73: 1.0 vs 100.0 实证）。
        # 守卫: 仅当**括号前是纯字面量**（数字/小数, 无单位词）且括号组
        # 平衡且含 =/≈ 才切——`1738 Ws (H100, P_success=0.8, ...)` (N131)
        # 括号前有单位词 → 不切, 保持基线行为（其检查点维持 unverifiable,
        # 不因本修失去覆盖）。
        while True:
            k = raw.rfind('(')
            if k < 0:
                break
            depth, m2 = 0, k
            while m2 < len(raw):
                if raw[m2] == '(':
                    depth += 1
                elif raw[m2] == ')':
                    depth -= 1
                    if depth == 0:
                        break
                m2 += 1
            if m2 < len(raw) and depth == 0 and m2 == len(raw) - 1 and \
                    ('=' in raw[k:m2 + 1] or '≈' in raw[k:m2 + 1]) and \
                    re.fullmatch(r'\s*-?\d+\.?\d*\s*', raw[:k]):
                raw = raw[:k].rstrip()
                continue
            break
        if not re.search(r'\d', raw):
            continue
        out.append((lhs, raw))
    return out


def _l4_check_consistency(act_val, act_unit, exp_val, exp_unit):
    """比对 actual（RHS 代入求值）与 expected（LHS 定义/声明值）:
    返回 (rel_err, verdict, note)。单位不一致（两边单位族已知且不同）→
    归一化不了 → unverifiable（任务书约束）；单侧单位缺失按裸数值比。"""
    if act_val is None or exp_val is None:
        return None, 'unverifiable', 'value missing'
    af = L4_UNIT_FAMILY.get(act_unit) if act_unit else None
    ef = L4_UNIT_FAMILY.get(exp_unit) if exp_unit else None
    # 单位不一致（两边单位族已知且不同）→ 归一化不了 → unverifiable（任务书约束）。
    # 一侧无量纲（None）一侧有单位 → 按裸数值比（树内大量 `V_weights GB` 式
    # 声明值不带单位，单位缺失是书写习惯而非单位冲突）。
    if af is not None and ef is not None and af != ef:
        return None, 'unverifiable', f'unit mismatch: {act_unit} vs {exp_unit}'
    # scale[u] = 1 单位 u 含多少族基准单位 → 乘 scale 归一到族基准
    a = act_val * (L4_UNIT_SCALE[act_unit] if act_unit in L4_UNIT_SCALE else 1.0)
    b = exp_val * (L4_UNIT_SCALE[exp_unit] if exp_unit in L4_UNIT_SCALE else 1.0)
    denom = max(abs(a), abs(b))
    rel = 0.0 if denom < 1e-30 else abs(a - b) / denom
    if rel <= L4_REL_TOL:
        return rel, 'pass', ''
    # T28 修(单位族归一): 一侧无单位且裸比超阈 → 在另一侧单位族内推断无单位侧
    # 的单位。树内表达式侧常省略单位: 8*4800*8*2=614400 实为 MB/s 却声明
    # 614.4 GB/s; 2*32*32*128*64000*2=33554432000 实为 bytes 却声明 33.5 GB
    # (N8/N103/N104 实证)。仅当族内恰有一个单位(按标度去重)能在 5% 内吻合才
    # 采信推断; 零个或多个命中 → 保持裸比 fail（1000x/1e9x 缺口通常是单位族
    # 省略而非算术错, 但推断必须唯一才可信, 防把真 1000x 算术错当单位换算吞掉）。
    if af is None and ef is not None:
        irel, inote = _l4_infer_unit(act_val, exp_val, exp_unit, 'actual')
        if inote:
            return irel, 'pass', inote
    elif ef is None and af is not None:
        irel, inote = _l4_infer_unit(exp_val, act_val, act_unit, 'expected')
        if inote:
            return irel, 'pass', inote
    return rel, 'fail', ''


def _l4_infer_unit(unitless_val, unitful_val, unitful_unit, side):
    """无单位侧单位推断: 逐一尝试有单位侧同族的每个单位, 恰好一个单位
    (按标度因子去重, bytes/byte 等别名合并) 使两侧 5% 内吻合 → 采信,
    返回 (归一后 rel, note); 零个或多个命中 → 不推断, 返回 (None, '')。"""
    fam = L4_UNIT_FAMILY[unitful_unit]
    b = unitful_val * L4_UNIT_SCALE[unitful_unit]
    hits = {}
    for u, sc in L4_UNIT_SCALE.items():
        if L4_UNIT_FAMILY.get(u) != fam:
            continue
        a = unitless_val * sc
        denom = max(abs(a), abs(b))
        if denom < 1e-30:
            continue
        rel = abs(a - b) / denom
        if rel <= L4_REL_TOL:
            hits[sc] = (u, rel)
    if len(hits) == 1:
        u, rel = next(iter(hits.values()))
        return rel, f'inferred {side} unit {u}'
    return None, ''


def _l4_chain_eval_seg(s, check_range=True):
    """decl-chain 单段字面量求值（T28 修: 逐段算术, 增强 decl-chain 解析）。
    只做 _l4_clean/_l4_eval_decl 之上的预处理, 不改共享管线:
      ① 比较注解 `> X` 截掉（N137）; ② e 记法原样保留（T35-G: 旧 *10^
      展开破坏 / 绑定致假 fail, _L4_TOKEN_RE 原生识别）;
      ③ 每量后缀 /token /hour 剥掉（保留基单位）; ④ % 后缀 → *0.01;
      ⑤ 尾随注释切除: 首个 '(' 后含字母/中文 → 截到该 '(' 前;
      ⑥ 不平衡括号补齐（`a)/(b` → `(a)/(b`, N37/N59; `(...` 补右括号, N92）。
    check_range=False 时首段不做区间判定（`24-13.5` 是减法不是区间, N45/N63）。
    返回 (value, unit_word) 或抛 L4ParseError; 含真未解析变量（字母序列
    ≥2 且不在单位表）→ 抛 L4ParseError('unresolved var <name>')。"""
    s = s.strip()
    # 比较注解 (> 20 token/s 等): 声明链里 > 后是比较对象, 非等式值 → 截掉
    # (N137 `22.8 token/s > 20 token/s`)。守卫: > 后须是 空格+文字——
    # 防误伤 10^9 的上标（clean 后写作 `10 ^ 9`, > 后紧跟数字, N165/N166 实证）。
    gm = re.search(r'>\s+[A-Za-z\u4e00-\u9fff]', s)
    if gm:
        s = s[:gm.start()]
    # T35-G: e 记法展开为**括号整体** `(\1*10^(\2))`——旧展开 `\1*10^\2`
    # 破坏 / 的绑定 (`X / 1e9` → `X / 1 * 10^9` = X*1e9, N78/N114-116/
    # N122-123/N142-143 假 fail 实证: actual 偏大 1e18~1e19 倍)。括号整体
    # 保住除数绑定; 同时覆盖小数尾数 (3.11e14) 与带符号指数 (4e-7)。
    # 变量路径 (_l4_eval_decl) 不经此处, 由 _l4_clean 的 (?\d) 守卫 +
    # _L4_TOKEN_RE 原生 e 记法兜底。
    s = re.sub(r'(\d+\.?\d*)[eE]([+-]?\d+)', r'(\1*10^(\2))', s)
    # 每量后缀 (/token /hour /h 等): 数量后缀, 非单位族 → 剥掉保留基单位
    # (N36 `8.75 J/token` → 基单位 J; N77 `1.62/hour` → 1.62)。
    # 不含 /s: 吞吐单位 GB/s、token/s 以 /s 结尾, 剥掉会破坏单位。
    s = re.sub(r'\s*/\s*(?:hours|hour|minutes|minute|tasks|task|tokens|token|tok|h)\s*$', '', s)
    s = re.sub(r'%\s*$', '* 0.01', s)
    # 摄氏度后缀: 77.5^C / 77.5°C → 77.5 (N111)。^C 是温度单位, 非幂运算。
    s = re.sub(r'\^\s*C\b', '', s)
    s = re.sub(r'°\s*C\b', '', s)
    for m in re.finditer(r'\(', s):
        tail = s[m.start():]
        if re.search(r'[A-Za-z\u4e00-\u9fff]', tail):
            # 守卫: 仅当 '(' 前已有完整值（数字/单位字母/%/. 结尾）才切注释。
            # 开头的数学括号（`(1/0.95 - 1) * 1280 Ws`, N165/N166）前无值 →
            # 不切, 否则整段被截成空串 → 'unexpected end' 回归。
            pre = s[:m.start()].rstrip()
            if pre and pre[-1] in '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.%':
                s = s[:m.start()]
                break
    c = _l4_clean(s, preserve_balanced=True)
    # clean 在数字与单位间插 *（0.05s → 0.05 * s）, 单位剥离 lookbehind
    # ([0-9.)]) 匹配不上中间 * → s 残留成未定义变量（N120-122/N161/N50）。
    # 删单位前的孤立 *（单字母 s/W 等本就不当变量, 与既有口径一致）。
    _u_alt = '|'.join(re.escape(w) for w in sorted(L4_CHAIN_UNIT_WORDS,
                                                   key=len, reverse=True))
    c = re.sub(r'\*\s*(?=' + _u_alt + r'(?![A-Za-z0-9/]))', '', c)
    e, _u = _l4_chain_strip_units(c)
    # 括号平衡须在 clean 后做: _l4_clean 会剥掉所有尾随 ')'（`while
    # s.endswith(')')`）, 连平衡的也剥（`(1/0.95 - 1) * 1280` → 丢右括号,
    # N165/N166 实证）。clean 前补括号会被 clean 再次破坏。
    d = e.count('(') - e.count(')')
    if d < 0:
        e = '(' * (-d) + e
    elif d > 0:
        e = e + ')' * d
    if check_range and L4_RANGE_RE.match(e):
        raise L4ParseError('range, not single value')
    ids = [t for t in re.findall(r'[A-Za-z_][A-Za-z_0-9]*', e)
           if t not in L4_FUNC_NAMES]
    bad = [t for t in ids if len(t) >= 2 and t not in L4_CHAIN_UNIT_WORDS]
    if bad:
        raise L4ParseError('unresolved var ' + bad[0])
    v = _L4Parser(e, {}).parse()
    unit = None
    m = L4_CHAIN_UNIT_GD_RE.search(c)
    if m:
        unit = m.group(2)
    return v, unit


def _l4_chain_infer(unitless_val, unitful_val, unitful_unit):
    """decl-chain 无单位侧单位推断（镜像 _l4_infer_unit, 用扩展单位表）:
    逐一尝试有单位侧同族的每个单位, 恰好一个（按标度因子去重）使两侧
    5% 内吻合 → 采信该单位; 零个或多个命中 → 不推断, 返回 None。"""
    fam = L4_CHAIN_UNIT_FAMILY[unitful_unit]
    b = unitful_val * L4_CHAIN_UNIT_SCALE[unitful_unit]
    hits = {}
    for u, sc in L4_CHAIN_UNIT_SCALE.items():
        if L4_CHAIN_UNIT_FAMILY.get(u) != fam:
            continue
        a = unitless_val * sc
        denom = max(abs(a), abs(b))
        if denom < 1e-30:
            continue
        if abs(a - b) / denom <= L4_REL_TOL:
            hits[sc] = u
    return next(iter(hits.values())) if len(hits) == 1 else None


def _l4_chain_cmp(vals):
    """decl-chain 各段值两两比对: 单位族一致 → 按族基准归一比; 一侧无单位
    且裸比超阈 → 在该侧单位族内唯一推断单位（同 _l4_check_consistency 口径,
    N103/N134 实证依赖此推断）; 两侧单位族均已知且不同 → 该对 unverifiable。
    返回 (verdict, note, 最大 rel 或 None)。"""
    worst = 0.0
    for (va, ua), (vb, ub) in itertools.combinations(vals, 2):
        fa = L4_CHAIN_UNIT_FAMILY.get(ua) if ua else None
        fb = L4_CHAIN_UNIT_FAMILY.get(ub) if ub else None
        if fa is not None and fb is not None and fa != fb:
            return 'unverifiable', f'unit mismatch: {ua} vs {ub}', None
        a = va * (L4_CHAIN_UNIT_SCALE[ua] if ua in L4_CHAIN_UNIT_SCALE else 1.0)
        b = vb * (L4_CHAIN_UNIT_SCALE[ub] if ub in L4_CHAIN_UNIT_SCALE else 1.0)
        denom = max(abs(a), abs(b))
        rel = 0.0 if denom < 1e-30 else abs(a - b) / denom
        if rel > L4_REL_TOL:
            if fa is None and fb is not None:
                ui = _l4_chain_infer(va, vb, ub)
                if ui:
                    a2 = va * L4_CHAIN_UNIT_SCALE[ui]
                    rel = abs(a2 - b) / max(abs(a2), abs(b))
            elif fb is None and fa is not None:
                ui = _l4_chain_infer(vb, va, ua)
                if ui:
                    b2 = vb * L4_CHAIN_UNIT_SCALE[ui]
                    rel = abs(a - b2) / max(abs(a), abs(b2))
        worst = max(worst, rel)
    if worst <= L4_REL_TOL:
        return 'pass', '', worst
    return 'fail', '', worst


def l4_value_consistency(nodes, perturb_var=None, perturb_factor=2.0):
    """L4 值传播主入口。perturb_var 非 None 时对该全局值注入扰动（仪器自检）。"""
    norm = {n['id']: _normalize_latex(n['claim']) for n in nodes}
    eqs_by_node = {n['id']: _l4_extract_eqs(norm[n['id']]) for n in nodes}

    # ---- pass 1: 纯数值定义收集（value_map 来源）----
    pure = {}  # var -> [(node_id, raw, value, unit)]
    for nid in sorted(eqs_by_node):
        for lhs, raw in eqs_by_node[nid]:
            if extract_vars(raw) - {lhs}:
                continue
            segs = _l4_split_eqs(raw)
            cand = None
            for seg in (segs[-1], segs[0]):
                try:
                    cand = _l4_eval_decl(seg, {})
                    break
                except L4ParseError:
                    continue
            if cand is None:
                continue
            pure.setdefault(lhs, []).append((nid, raw, cand[0], cand[2]))

    # ---- 冲突消解: 众数优先（按 (值,单位) 计票），平票取单位非空（纯数值段
    # 带单位 = 干净来源），再平票取首个出现。跨分支同名异量（V_weights 同时
    # 当权重 GB 与带宽需求 GB/s）无法无歧义分离，取众数并在 conflicts 留痕。
    # ----
    gmap, gunit, conflicts = {}, {}, {}
    for var, lst in pure.items():
        counts = {}
        for idx, (nid, raw, v, u) in enumerate(lst):
            key = (round(v, 9), u)
            counts.setdefault(key, [0, idx])[0] += 1
        best_key = max(counts.items(),
                       key=lambda kv: (kv[1][0], kv[0][1] is not None, -kv[1][1]))[0]
        gmap[var] = best_key[0]
        gunit[var] = best_key[1]
        if len(counts) > 1:
            conflicts[var] = [{'node': x[0], 'value': x[2], 'unit': x[3],
                               'raw': x[1][:80]} for x in lst]

    if perturb_var and perturb_var in gmap:
        gmap[perturb_var] = gmap[perturb_var] * perturb_factor

    # ---- pass 1.5 (T28): 链式符号求值 ----
    # 瓶颈: 大量节点是符号定义（<var> = <含其他变量的表达式>），pass 1 只收
    # 纯数值定义 → 下游检查点缺操作数 → unverifiable。这里把符号定义也收集
    # 进来，迭代定点求解: 表达式里所有变量都已入 gmap 时求出该 var 的值加入
    # gmap，反复到不动点（≤50 轮, 超限停止并记日志）。
    # 规则: 纯数值定义优先（已在 gmap 的变量不被符号定义覆盖）；符号定义对
    # 同一变量解出多个值 → 记入 conflicts 且不进 gmap（下游检查点走现有
    # missing 机制标 unverifiable, 不用错值强判）。
    sym_defs = {}  # var -> [(node_id, raw)]
    for nid in sorted(eqs_by_node):
        for lhs, raw in eqs_by_node[nid]:
            if lhs in pure:
                continue
            rhs_vars = extract_vars(_l4_strip_units(_l4_clean(raw))[0]) - {lhs}
            if not rhs_vars:
                continue
            sym_defs.setdefault(lhs, []).append((nid, raw))
    sym_conflicted = set()
    sym_adopted = {}  # var -> (nid, v, u)（后轮出现异值时降级 conflict）
    n_sym_rounds = 0
    progress = False
    for _rd in range(50):
        n_sym_rounds = _rd + 1
        progress = False
        for var, lst in sorted(sym_defs.items()):
            if var in gmap or var in sym_conflicted:
                continue
            vals = {}
            for nid, raw in lst:
                try:
                    v, _sc, u = _l4_eval_decl(_l4_split_eqs(raw)[0], gmap)
                except L4ParseError:
                    continue
                vals.setdefault((round(v, 9), u), (nid, v, u, raw))
            if var in sym_adopted:
                # 后轮新解出的值与已采纳值不一致 → 多源冲突: 撤出 gmap,
                # 下游检查点走 missing 机制标 unverifiable（不用错值强判）
                if any(k != (round(sym_adopted[var][1], 9), sym_adopted[var][2])
                       for k in vals):
                    sym_conflicted.add(var)
                    del gmap[var], gunit[var]
                    conflicts[var] = conflicts.get(var, []) + [
                        {'node': nid, 'value': v, 'unit': u, 'raw': raw[:80],
                         'src': 'symbolic'}
                        for (nid, v, u, raw) in vals.values()]
                continue
            if not vals:
                continue
            if len(vals) > 1:
                sym_conflicted.add(var)
                conflicts[var] = conflicts.get(var, []) + [
                    {'node': nid, 'value': v, 'unit': u, 'raw': raw[:80],
                     'src': 'symbolic'} for (nid, v, u, raw) in vals.values()]
                continue
            (nid, v, u, _raw) = next(iter(vals.values()))
            gmap[var], gunit[var] = v, u
            sym_adopted[var] = (nid, v, u)
            progress = True
        if not progress:
            break
    if n_sym_rounds == 50 and progress:
        print('[l4] symbolic fixed-point: 50-round cap hit, stopping '
              f'({len(sym_conflicted)} conflicted, '
              f'{sum(1 for v in sym_defs if v in gmap)} resolved)',
              file=sys.stderr)

    # ---- pass 2: 逐节点检查点 ----
    # 语义（任务书）：actual = 含变量的 RHS 表达式代入 value_map 求值；
    # expected = LHS 的值（节点局部纯数值定义 > 全局 value_map），LHS 无定义
    # 则用等式链末段声明的数值。rel_err > 5% → fail。
    details, fails = [], []
    n_cp = n_pass = n_fail = n_unv = 0
    var_ref = Counter()
    for n in nodes:
        nid = n['id']
        local, local_units = {}, {}
        # T28 修(等式抽取边界): 记录同节点内被赋多个不同值的 LHS（互斥场景
        # 分支, 如 N45 的 FP16/INT8/INT4 各分支 N_streams=0/0/1）
        local_vals = {}
        for lhs, raw in eqs_by_node[nid]:
            rhs_vars = extract_vars(_l4_strip_units(_l4_clean(raw))[0]) - {lhs}
            if rhs_vars:
                continue
            segs = _l4_split_eqs(raw)
            for seg in (segs[-1], segs[0]):
                try:
                    v, _sc, u = _l4_eval_decl(seg, local)
                    local[lhs] = v
                    local_units[lhs] = u
                    local_vals.setdefault(lhs, set()).add(round(v, 9))
                    break
                except L4ParseError:
                    continue
        multi_local = {v for v, s in local_vals.items() if len(s) > 1}
        for lhs, raw in eqs_by_node[nid]:
            rhs_vars = extract_vars(_l4_strip_units(_l4_clean(raw))[0]) - {lhs}
            # 上标变体归一: P_success1 ← P_success^{1}（纯数字后缀 = 同一量的
            # 第 k 个取值）。非数字后缀（V_weights^{INT4} 是另一物理量）不归一，
            # 保持 unverifiable——宁缺勿假。同时改写表达式本身。
            base_ctx = set(gmap) | set(local)
            variant_map = {}
            for v in sorted(rhs_vars, key=len, reverse=True):
                hit = next((b for b in base_ctx if b != v and v.startswith(b)
                            and v[len(b):].isdigit()), None)
                if hit:
                    variant_map[v] = hit
            rhs_vars = {variant_map.get(v, v) for v in rhs_vars}
            segs = _l4_split_eqs(raw)
            # T28 修(floor): 整数物理量（并发流数/容量上限, N_max/N_streams 等）
            # 或 claim 显式含 floor（\lfloor）时, RHS 求值后向下取整再比——
            # 流数物理上取整是隐式约定（N127: floor(66.5/33.5)=1）。
            # 仅对这两类触发, 不做全局取整（防吞掉非整数的真算术错）。
            floor_rhs = bool(L4_FLOOR_LHS_RE.search(lhs) or
                             L4_FLOOR_CLAIM_RE.search(n['claim']))
            if not rhs_vars:
                # ---- 声明链检查点: 纯数值等式链 `a = expr ≈ declared`。
                # actual = 首段表达式值, expected = 末段声明值（同节点内自洽,
                # 不依赖 value_map）。T26 的变量检查点全缺操作数, 声明链是该树
                # 唯一可通电的检查点类型。单段等式无独立声明值 → 跳过。
                if len(segs) < 2:
                    continue
                # T28 修(等式抽取边界): 条件分支内等式——同一节点内该 LHS 被
                # 多个互斥场景分支赋了不同值（N45: FP16 分支 N_streams=0,
                # INT4 分支 =1）→ 分支条件不可判定 → unverifiable 不强判。
                # 仍是检查点（只是判 unverifiable）, n_cp 照常计, 总数不变。
                n_cp += 1
                if lhs in multi_local:
                    n_unv += 1
                    details.append({'id': nid, 'eq': f'{lhs} = {raw[:90]}',
                                    'verdict': 'unverifiable', 'actual': None,
                                    'actual_unit': None, 'expected': None,
                                    'expected_unit': None, 'rel_err_pct': None,
                                    'note': 'conditional branch: LHS multi-value'})
                    continue
                # T28 修(decl-chain 逐段算术): 每段用扩展单位表 + 括号/注释/
                # 科学计数法/百分号/比较注解 预处理逐段求值, 各段值两两在
                # rel_tol 内一致 → pass(带各段值); 不一致 → fail(带各段值);
                # 某段含真未解析命名变量 → unverifiable 'unresolved var <name>'。
                # 首段 check_range=False（`24-13.5` 是减法, N45/N63）。
                chain_vals, chain_err = [], None
                for si, sg in enumerate(segs):
                    try:
                        v, u = _l4_chain_eval_seg(sg, check_range=(si > 0))
                    except L4ParseError as ex:
                        if 'unresolved var' in str(ex):
                            chain_err = str(ex)
                            break
                        chain_err = 'segment unparseable'
                        break
                    chain_vals.append((v, u))
                if chain_err is not None:
                    n_unv += 1
                    details.append({'id': nid, 'eq': f'{lhs} = {raw[:90]}',
                                    'verdict': 'unverifiable', 'actual':
                                    chain_vals[0][0] if chain_vals else None,
                                    'actual_unit': chain_vals[0][1] if chain_vals else None,
                                    'expected': None, 'expected_unit': None,
                                    'rel_err_pct': None,
                                    'note': 'decl-chain: ' + chain_err})
                    continue
                if floor_rhs and chain_vals:
                    chain_vals[0] = (math.floor(chain_vals[0][0]),
                                     chain_vals[0][1])
                verdict, note, worst_rel = _l4_chain_cmp(chain_vals)
                n_pass += verdict == 'pass'
                n_fail += verdict == 'fail'
                n_unv += verdict == 'unverifiable'
                seg_txt = ' | '.join(f'{v:g}{(" "+u) if u else ""}'
                                     for v, u in chain_vals)
                rec = {'id': nid, 'eq': f'{lhs} = {raw[:90]}', 'verdict': verdict,
                       'actual': chain_vals[0][0], 'actual_unit': chain_vals[0][1],
                       'expected': chain_vals[-1][0], 'expected_unit': chain_vals[-1][1],
                       'rel_err_pct': round(worst_rel * 100, 3) if worst_rel is not None else None,
                       'note': (note or 'decl-chain') + (f' [segs: {seg_txt}]' if len(chain_vals) > 2 else '')}
                details.append(rec)
                if verdict == 'fail':
                    fails.append(rec)
                continue
            n_cp += 1
            for v in rhs_vars:
                var_ref[v] += 1
            ctx = dict(gmap)
            ctx.update(local)
            missing = sorted(v for v in rhs_vars if v not in ctx)
            if lhs in rhs_vars:
                # LHS 变量出现在自己的 RHS（如 `V_kv = ... V_kv ...` 的叙述性
                # 复用）→ actual 与 expected 同源，比对无信息量 → unverifiable
                n_unv += 1
                details.append({'id': nid, 'eq': f'{lhs} = {raw[:90]}',
                                'verdict': 'unverifiable', 'actual': None,
                                'actual_unit': None, 'expected': None,
                                'expected_unit': None, 'rel_err_pct': None,
                                'note': 'lhs var appears in own rhs'})
                continue
            # actual: 首段（含变量的表达式）代入求值（上标变体改写为基数名）。
            # T28 修(单位族归一): 先剥单位再 clean——原序 clean 后单位词留在
            # 表达式里（`... 2 bytes`）导致解析失败 → actual=None → 漏检。
            actual = None
            try:
                seg0u, act_unit_w = _l4_strip_units(segs[0])
                seg0 = _l4_clean(seg0u)
                for var, base in variant_map.items():
                    seg0 = re.sub(r'\b' + re.escape(var) + r'\b', base, seg0)
                actual = _l4_eval_decl(seg0, ctx)
                if act_unit_w and actual[2] is None:
                    actual = (actual[0], actual[1], act_unit_w)
            except L4ParseError:
                pass
            # T28 修(等式抽取边界): 恒等式——RHS 所有变量成对抵消（N_new/N_new,
            # 分子分母各出现一次）→ 表达式恒等于 1, 与 LHS 绑定哪个值无关。
            # 原逻辑误绑全局 gmap 值（A_prefill←11）→ 恒等式被误判 fail。
            # 恒等式无信息量 → unverifiable。在 clean 后的表达式上统计（clean
            # 前段含单位词/注释, 会误收标识符）。
            if actual is not None:
                parity = Counter()
                for vt in re.findall(r'[A-Za-z_][A-Za-z_0-9]*', seg0):
                    if vt in L4_FUNC_NAMES:
                        continue
                    parity[vt] += 1
                if parity and all(c == 2 for c in parity.values()):
                    n_unv += 1
                    details.append({'id': nid, 'eq': f'{lhs} = {raw[:90]}',
                                    'verdict': 'unverifiable', 'actual':
                                    actual[0], 'actual_unit': actual[2],
                                    'expected': None, 'expected_unit': None,
                                    'rel_err_pct': None,
                                    'note': 'identity: rhs vars cancel'})
                    continue
            if actual is not None and floor_rhs:
                actual = (math.floor(actual[0]), actual[1], actual[2])
            # expected: 全局 value_map 优先（跨节点众数 = 树的共识值）；局部
            # 定义常由本节点同一等式链派生（A_prefill=N_new/N_new=1.0），用作
            # expected 会与 actual 同源 → 恒 pass，无信息量。LHS 无全局定义
            # → 等式链末段声明值（单段等式无独立声明值 → 保持 None →
            # unverifiable，避免 actual 与自身比对恒 pass）。
            if lhs in gmap:
                exp_val, exp_unit = gmap[lhs], gunit[lhs]
            else:
                exp_val, exp_unit = local.get(lhs), local_units.get(lhs)
            if exp_val is None and len(segs) > 1:
                # 声明链取值: 末段可能是单位换算尾（1497 Ws ≈ 0.000416 kWh），
                # 直接拿末段会比出假 fail。优先取与 actual 同单位族（或无量纲）
                # 的末段声明；actual 单位未知时退回末段。
                act_unit_chk = actual[2] if actual else None
                act_fam = L4_UNIT_FAMILY.get(act_unit_chk) if act_unit_chk else None
                cands = []
                for seg in segs[1:]:
                    try:
                        cands.append(_l4_eval_decl(seg, ctx))
                    except L4ParseError:
                        continue
                if cands:
                    same = [c for c in cands
                            if (L4_UNIT_FAMILY.get(c[2]) if c[2] else None)
                            in (act_fam, None)]
                    pick = (same or cands)[-1]
                    exp_val, _sc, exp_unit = pick
            rel, verdict, note = _l4_check_consistency(
                actual[0] if actual else None, actual[2] if actual else None,
                exp_val, exp_unit)
            if missing:
                verdict, rel, note = 'unverifiable', None, 'missing: ' + ','.join(missing)
            n_pass += verdict == 'pass'
            n_fail += verdict == 'fail'
            n_unv += verdict == 'unverifiable'
            rec = {'id': nid, 'eq': f'{lhs} = {raw[:90]}', 'verdict': verdict,
                   'actual': actual[0] if actual else None,
                   'actual_unit': actual[2] if actual else None,
                   'expected': exp_val, 'expected_unit': exp_unit,
                   'rel_err_pct': (round(rel * 100, 3) if rel is not None else None),
                   'note': note}
            details.append(rec)
            if verdict == 'fail':
                fails.append(rec)

    n_nodes = len(nodes)
    n_eq_nodes = sum(1 for v in eqs_by_node.values() if v)
    return {
        'layer': 'L4_value_consistency',
        'method': 'value-propagation: 全树纯数值定义→value_map, 检查点RHS代入求值与LHS声明值比对',
        'rel_tol': L4_REL_TOL,
        'stats': {
            'n_nodes': n_nodes,
            'eq_nodes': n_eq_nodes,
            'checkpoints': n_cp,
            'pass': n_pass,
            'fail': n_fail,
            'unverifiable': n_unv,
            'coverage_pct': round(100.0 * (n_pass + n_fail) / n_cp, 1) if n_cp else None,
            'fail_rate_pct': round(100.0 * n_fail / n_cp, 1) if n_cp else None,
        },
        'value_map': {v: {'value': gmap[v], 'unit': gunit[v],
                          'n_sources': len(pure.get(v, []) or sym_defs.get(v, [])),
                          'src': 'numeric' if v in pure else 'symbolic'}
                      for v in sorted(gmap)},
        'conflicts': conflicts,
        'var_ref_top': var_ref.most_common(15),
        'fails': fails,
        'details': details,
    }


def l4_injection_selftest(nodes):
    """仪器自检: 对 value_map 中被下游引用最多的变量依次注入 ×2 扰动,
    重跑 L4, 任一变量必须出现 ≥1 个下游检查点新增 fail。
    候选按引用次数降序尝试（前 5 个）：最高频变量若下游全是 unverifiable
    （缺值），尺子在该支路本来就没通电，换下一支路再试——这是自检的
    目的（证明尺子能抓），不是死磕某一个变量。"""
    base = l4_value_consistency(nodes)
    refcnt = dict(base['var_ref_top'])
    cand = [v for v in refcnt if v in base['value_map']]
    if not cand:
        return {'passed': False, 'reason': 'no value_map var referenced by checkpoints'}
    attempts = []
    for var in cand[:5]:
        pert = l4_value_consistency(nodes, perturb_var=var, perturb_factor=2.0)
        base_verdict = {d['id'] + '|' + d['eq']: d['verdict'] for d in base['details']}
        new_fails = [f for f in pert['fails']
                     if base_verdict.get(f['id'] + '|' + f['eq']) != 'fail']
        flipped = [d for d in pert['details']
                   if base_verdict.get(d['id'] + '|' + d['eq'])
                   and base_verdict[d['id'] + '|' + d['eq']] != d['verdict']]
        attempts.append({'var': var,
                         'orig_value': base['value_map'][var]['value'],
                         'perturbed_value': pert['value_map'][var]['value'],
                         'downstream_refs': refcnt[var],
                         'new_fails': len(new_fails),
                         'flipped': len(flipped)})
        if new_fails:
            return {
                'passed': True,
                'perturbed_var': var,
                'perturb_factor': 2.0,
                'orig_value': base['value_map'][var]['value'],
                'perturbed_value': pert['value_map'][var]['value'],
                'downstream_refs': attempts[-1]['downstream_refs'],
                'baseline_fail': base['stats']['fail'],
                'perturbed_fail': pert['stats']['fail'],
                'new_fails': new_fails[:10],
                'flipped': [{'id': d['id'], 'eq': d['eq'],
                             'from': base_verdict[d['id'] + '|' + d['eq']],
                             'to': d['verdict'],
                             'rel_err_pct': d['rel_err_pct']} for d in flipped[:10]],
                'attempts': attempts,
                'reason': None,
            }
    return {
        'passed': False,
        'perturbed_var': None,
        'perturb_factor': 2.0,
        'baseline_fail': base['stats']['fail'],
        'attempts': attempts,
        'reason': 'injection not caught on any candidate — ruler not energized',
    }


# =============================================================================
# L5 · 维度级正交/完备层 — T28
# =============================================================================
# 设计（t28-l5-nonoverlap-criterion-20261204.md 定型）：维度 = 归一化变量名
# （复用 _normalize_latex + L4 的等式抽取/求值/单位归一）。
#   正交（硬判 fail）：同维度两定义节点 同 LHS ∧ 归一化数值集合完全相同
#     = 冗余（对级别判据的维度退化特例）；数值不同 = 合法场景对比。
#     数值集合取节点 claim 的全部数值（非仅该 LHS 绑定值）——同 LHS 同绑定值
#     但 claim 数值集不同 = 场景参数变了（N139/N140: A_prefill 11 vs 1.0），
#     是正当对比结构，不是冗余。T27 实证: 该口径 0 冗余（正对照）。
#   完备（软 flag，仅离散维度）：distinct 数值 ≤8 且均为数值型 → 离散；
#     排序后相邻间隔 > 3×中位间隔 → suspicious_gap（带位置），不 fail。
#   负对照（仪器自检）：内存复制 N7 为 N7_dup 注入重跑，必须报冗余。
# 零 LLM，纯确定性。# origin: ai

L5_GAP_RATIO = 3.0   # 相邻间隔 > 3×中位间隔 → suspicious_gap
L5_DISCRETE_MAX = 8  # distinct 数值 ≤8 且全数值型 → 离散维度
L5_OP_RE = re.compile(r'[+\-*/^×÷]')  # 数值定义判据: RHS 含算术运算符


def _l5_collect(nodes):
    """复用 L4 提取链: 归一化→抽等式→纯数值 RHS 求值→单位归一。
    返回 (dims, lhs_by_node, nums_by_node, numeric_bind):
      dims: var -> {nid: frozenset(归一化数值)}（该节点绑定到该维度的值）
      lhs_by_node: nid -> 该节点 LHS 定义的 tracked 变量集
      nums_by_node: nid -> frozenset(claim 全部数值)（正交判据用）
      numeric_bind: (var, nid) -> bool（该绑定 RHS 含算术运算符=数值定义；
        纯字面量赋值=条件分支/场景标签, 如 P_success=0.8 / R_overhead=0.5）"""
    norm = {n['id']: _normalize_latex(n['claim']) for n in nodes}
    eqs = {n['id']: _l4_extract_eqs(norm[n['id']]) for n in nodes}
    dims, lhs_by_node, nums_by_node, numeric_bind = {}, {}, {}, {}
    for nid, c in norm.items():
        lhs_by_node[nid] = lhs_defined(c)
        nums_by_node[nid] = frozenset(float(x) for x in NUM_RE.findall(c))
        for lhs, raw in eqs[nid]:
            if extract_vars(raw) - {lhs}:
                continue
            vals = set()
            for seg in (_l4_split_eqs(raw)[-1], _l4_split_eqs(raw)[0]):
                try:
                    v, _sc, u = _l4_eval_decl(seg, {})
                except L4ParseError:
                    continue
                vals.add(round(v * (L4_UNIT_SCALE[u] if u in L4_UNIT_SCALE else 1.0), 9))
            if vals:
                dims.setdefault(lhs, {}).setdefault(nid, frozenset())
                dims[lhs][nid] = dims[lhs][nid] | frozenset(vals)
                # 数值定义判据: RHS 含算术运算符(剥掉单个前导符号, 防 -5 误判)。
                # 纯字面量赋值(场景/条件标签)无运算符 → 非数值维度。
                core = raw.strip()
                if core[:1] in ('+', '-'):
                    core = core[1:]
                numeric_bind[(lhs, nid)] = numeric_bind.get((lhs, nid), False) \
                    or bool(L5_OP_RE.search(core))
    return dims, lhs_by_node, nums_by_node, numeric_bind


def l5_dimensional(nodes):
    """L5 主入口: 按归一化变量名聚合维度, 每维度 正交硬判 + 数值维度完备 gap flag。
    数值维度(numeric_dim)=至少一个绑定 RHS 含算术运算符（数值参与公式运算）；
    纯条件分支/场景标签赋值(如精度 FP16/INT4、P_success 工作点取值)排除出 gap 检测,
    正交冗余检查不受影响。"""
    dims, lhs_by_node, nums_by_node, numeric_bind = _l5_collect(nodes)
    par = {n['id']: tuple(n.get('parent_ids') or ()) for n in nodes}
    redundant_pairs, dim_records = [], []
    for var in sorted(dims):
        binders = dims[var]
        n_distinct = len(set().union(*binders.values()))
        discrete = n_distinct <= L5_DISCRETE_MAX
        # 数值维度: 至少一个绑定 RHS 含算术运算符(数值参与公式运算)。
        # 纯条件分支/场景标签赋值(如 P_success=0.8 / 精度 FP16)→ 非数值, 排除 gap 检测。
        numeric_dim = any(numeric_bind.get((var, nid), False) for nid in binders)
        # 正交硬判: 同父兄弟 ∧ 共享 LHS ∧ claim 归一化数值集合完全相同 = 冗余
        red = []
        for a, b in itertools.combinations(sorted(binders), 2):
            if not (par[a] and par[a] == par[b]):
                continue
            if var in lhs_by_node[a] and var in lhs_by_node[b] \
                    and nums_by_node[a] == nums_by_node[b]:
                shared = sorted(binders[a] & binders[b])
                red.append({'pair': [a, b], 'shared_values': shared})
        redundant_pairs.extend(
            dict(p, **{'variable': var}) for p in red)
        # 完备软 flag: 仅数值维度, 排序后相邻间隔 > 3×中位间隔
        gaps = []
        if numeric_dim:
            sv = sorted(set().union(*binders.values()))
            if len(sv) >= 3:
                iv = [sv[i + 1] - sv[i] for i in range(len(sv) - 1)]
                med = statistics.median(iv)
                if med > 0:
                    for i, g in enumerate(iv):
                        if g > L5_GAP_RATIO * med:
                            gaps.append({'between': [sv[i], sv[i + 1]],
                                         'gap': round(g, 9),
                                         'median_interval': round(med, 9)})
        dim_records.append({
            'variable': var,
            'n_binders': len(binders),
            'n_distinct_values': n_distinct,
            'discrete': discrete,
            'numeric_dim': numeric_dim,
            'values': sorted(set().union(*binders.values())),
            'redundant_pairs': red,
            'suspicious_gaps': gaps,
        })
    return {
        'layer': 'L5_dimensional',
        'method': ('dimensional: 维度=归一化变量名, 正交硬判(同父兄弟+同LHS+'
                   'claim数值集合相同=冗余fail), 完备软flag(仅数值维度: 至少一个'
                   '绑定RHS含算术运算符; 相邻间隔>'
                   f'{L5_GAP_RATIO}×中位间隔→suspicious_gap; 纯场景/条件标签维度排除)'),
        'n_dimensions': len(dim_records),
        'n_redundant_pairs': len(redundant_pairs),
        'redundant_pairs': redundant_pairs,
        'n_suspicious_gaps': sum(len(d['suspicious_gaps']) for d in dim_records),
        'dimensions': dim_records,
    }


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
    # T28 (2026-12-04): L4 数值自洽层（值传播）— 纯新增字段，L1/L2/L3 零变化
    l4 = l4_value_consistency(nodes)
    # T28 (2026-12-04): L5 维度级正交/完备层 — 纯新增字段，L1-L4 零变化
    l5 = l5_dimensional(nodes)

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
        "L4_value_consistency": l4,
        "L5_dimensional": l5,
        "summary": {
            "parseable_frac": l1["parseable_frac"],
            "closure_by_chain": {ch: l2[ch]["closure_rate"] for ch in l2},
            "engine_self_test_pass": f"{l3a['n_pass']}/{l3a['n_total']}",
            "model_alignment_pass": f"{l3b['n_pass']}/{l3b['n_total']}",
            "mid_anchor_pass": f"{l3b['mid_n_pass']}/{l3b['mid_n_total']}",
            "derivation_consistency": l3c["status"],
            "memorization_suspect": l3c.get("memorization_suspect", False),
            "l4_value_consistency": {
                "checkpoints": l4["stats"]["checkpoints"],
                "pass": l4["stats"]["pass"],
                "fail": l4["stats"]["fail"],
                "unverifiable": l4["stats"]["unverifiable"],
                "coverage_pct": l4["stats"]["coverage_pct"],
            },
            "l5_dimensional": {
                "n_dimensions": l5["n_dimensions"],
                "n_redundant_pairs": l5["n_redundant_pairs"],
                "n_suspicious_gaps": l5["n_suspicious_gaps"],
            },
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
    l4s = s.get("l4_value_consistency")
    if l4s:
        print(f"  L4 数值自洽: {l4s['pass']} pass / {l4s['fail']} fail / "
              f"{l4s['unverifiable']} unverifiable (共 {l4s['checkpoints']} 检查点, "
              f"覆盖率 {l4s['coverage_pct']}%)")
    print(f"  -> {out}")


if __name__ == "__main__":
    main()

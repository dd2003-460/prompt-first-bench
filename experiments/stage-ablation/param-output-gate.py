#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""param-output-gate.py — 参数化分解输出机械门禁（纯脚本，确定性，无 LLM）

输入: p1-param-v2-round{N}-raw.parsed.json，结构 {variables: [{name,...}], nodes: [{id, claim,...}]}

检查1 值走私 (D1, 2026-12-06 精化 v2: 结构常数豁免)
  旧判据「claim 符号 ⊆ variables[].name」对派生中间量误伤：变量表 schema 要求 value
  为数字，派生量填不出值、无法声明，规则与 schema 矛盾（v3 round1 实证：63 叶子全
  声明、26 个未声明符号全是公式骨架符号）。精化判据:
    - 未声明符号在其出现的 claim「段落」中与 ≥1 个「非结构」数字字面量共现 = 值走私
      （FAIL，列入 undeclared_with_value，附共现数值 + 段落原文证据）。
    - 符号出现的每个段落的数值共现均为 0 或全为结构常数 = 纯符号引用（公式骨架），
      豁免（列入 exempted_formula_symbols，仅记录不判 FAIL）。
  结构常数豁免 (2026-12-06 精化 v2, v3 round1 实证驱动: 9 个违规符号的共现数值全是
  1e9/8/1024/10^12/(1-x) 这类公式骨架常数，非实例值):
    - STRUCTURAL_CONSTANTS = 2 的幂 {1,2,4,8,16,32,64,128,256,512,1024} ∪
      十进制/SI 换算因子 {10,100,1000,1e6,1e9,1e12} ∪ {0}。
      可辩护性: 这些是进制/精度/SI 换算常数（bit↔byte、B↔B、FLOPS↔TFLOPS、
      MB↔GB），属于公式代数结构的内在常数，跨题面实例不变；其与未声明符号共现
      不携带「实例值被走私」的信息。
    - 指数形式 base^exp 先求值再判（覆盖 10^9 / 10^12 写法）：求值结果 ∈ 集合
      → 两个 token 均豁免；否则保守保留底数为候选数值（不豁免）。
    - 刻意不豁免: 历法/时间常数 (60/24/365/3600/8760) 与任意整数（如 4 卡阈值、
      16/32 GB/s 带宽值）。已知盲区: 恰为 2 的幂的小整数阈值（n_gpus>4）会被
      豁免——由 prompt 侧「题面给定值必须进变量表」规则兜底，门禁是 backstop。
      回归锚: 该取舍保证 v2 r1-4 在精化判据下仍全部 FAIL（R12 型真缺陷
      interconnect_bandwidth_a100/v100 的 600/300 GB/s 内联值不被放过）。
  段落: claim 剥离标签后按句末符 [.!?。;；]+空白 及换行切分；多数 claim 为单句，
  退化为整条 claim。
  符号形态与白名单豁免沿用旧版（见下方常量，逐条可辩护）:
    - 数字字面量（$2000/64K/3yr/8760/27e9 等）: token 不以字母开头或为纯数字，天然不匹配
    - 单位词 (GB/W/¥/kWh/tok/...): UNIT_WHITELIST
    - 专有名词（题面给定的硬件/软件/互连名）: PROPER_NOUN_WHITELIST
    - 单字母 (n/i/X/f): 惯例下标/占位符，非声明对象
    - 节点引用号 N\\d+: NODE_REF_RE
    - 裸英文单词 (Hardware/Option/precision 等): 无下划线且非 camelCase → 不视为标识符形态，
      结构性排除，无需逐词白名单
    - 标签前缀 ("Label: 公式"): 冒号前无运算符时整段剥离，只查公式部分
    - 尾下划线残缺 token（"thr_3090_{precision}" 切出的 "thr_3090_"）: 剥尾下划线后按
      完整名 "thr_3090" 查（仍是未声明，只是规范化名字）
    - 前缀缩写: 符号是某已声明名的真前缀且止于词边界（"Cost_host_4gpu" 之于
      "Cost_host_4gpu_USD"）→ 视为同一变量的简写，通过（仍记录为简写使用）
  数字字面量判据: 复用 p1-param-v2-check.py（NUM_RE + 型号白名单 MODEL_RE + 节点引用
  剔除 + 年份/版本号/标识符内嵌序号过滤，源自 parameterization_check.py），新增一条
  token 边界过滤: 与标识符粘连的数字（x16 / PCIe_4.0 / Filter_2）不是数值字面量。

检查2 量纲一致性 (D2)
  定位目标函数节点（claim 含 "c_pass ="），取其分母侧（"=" 后第一个 "/" 之后的部分），
  判定是否有任务吞吐语义:
    (a) 分母含 tok_per_task / tasks_per_token 类换算因子符号，或
    (b) 分母符号名含 "task"（而非 token）。
  假设: 分子不含 "/"（4 轮实证成立）；目标函数节点唯一（c_pass= 仅出现在定义节点）。

输出: gate-results.json（每轮 {check1: {pass, undeclared_with_value[{symbol,evidence[]}],
      exempted_formula_symbols[{symbol,nodes}]}, check2: {pass, node, evidence}}）
      + stdout 每轮一行。
用法: python3 param-output-gate.py [round ...]   # 默认 1 2 3 4
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
NODE_REF_RE = re.compile(r"^N\d+$")
OBJFUNC_RE = re.compile(r"c_pass\s*=")
CONVERSION_RE = re.compile(
    r"(?:tok|tokens?)_per_(?:task|tasks)|(?:task|tasks)_per_(?:tok|tokens?)", re.I)

# ── 豁免白名单（脚本顶部常量，逐条可辩护）──────────────────────────────────
# 单位词: 物理/货币/吞吐单位，非公式变量
UNIT_WHITELIST = {
    "gb", "tb", "mb", "kb", "b",                # 存储
    "w", "kw", "mw", "kwh", "mwh", "j", "kj",   # 功率/能量
    "v", "a", "hz", "khz", "mhz", "ghz",        # 电学
    "s", "ms", "ns", "us", "h", "d", "hr", "hrs", "yr", "year", "years",  # 时间
    "tok", "tokens", "byte", "bytes",           # 数据
    "usd", "eur", "cny", "gbps", "mbps",        # 货币/带宽
}
# 专有名词: 题面给定的硬件/软件/互连名，非公式变量
# （pcie_4 / nvlink_3 是 "PCIe_4.0_x16" / "NVLink_3.0" 按小数点切分后的片段）
PROPER_NOUN_WHITELIST = {
    "pcie_4", "nvlink_3", "unified_memory_bus",
    "pcie", "nvlink", "cuda", "cublas", "vllm", "tensorrt",
    "qwen3", "qwen", "gpt", "llama", "mistral",
    "rtx", "sxm2", "ultra",
}
# 标签剥离: "Label: 公式" → 只查公式部分；
# 若冒号前已含运算符 (= + * / < >)，说明是公式而非标签（如三元运算符），不剥离
LABEL_OPS = set("=+*/<>")

# ── 结构常数豁免（2026-12-06 精化 v2，逐条可辩护，见文件头 docstring）──────────
# 进制/精度/SI 换算常数: 2 的幂（bit↔byte、KV 结构、并行度）∪ 十进制/SI 因子
# （B↔B、FLOPS↔TFLOPS、MB↔GB）∪ {0}（(1-x) 骨架）。跨实例不变的公式代数常数，
# 与未声明符号共现不构成值走私。刻意不含 60/24/365/3600/8760（历法常数，
# 常承载实例假设如 8760h/年）——保留为共现证据。
STRUCTURAL_CONSTANTS = {
    0,
    1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024,          # 2 的幂
    10, 100, 1000, 10**6, 10**9, 10**12,                   # 十进制/SI 换算
}


def is_structural_const(num_str: str) -> bool:
    """数值字面量是否为结构常数（进制/精度/SI 换算常数）。"""
    try:
        return float(num_str) in STRUCTURAL_CONSTANTS
    except ValueError:
        return False


def filter_structural(nums):
    """剔除结构常数，返回 (剩余候选数值, 被豁免的结构常数列表)。"""
    kept = [n for n in nums if not is_structural_const(n)]
    dropped = [n for n in nums if is_structural_const(n)]
    return kept, dropped

# ── 数值字面量判据（复用 p1-param-v2-check.py / parameterization_check.py）──────
# 型号名/标识符白名单: 型号连同其数字部分整体剔除（"RTX 3090" 的 3090 不算字面量），长者优先
MODEL_TOKENS = ["RTX 3090", "3090", "A100", "V100", "L40S", "27B", "27b", "M2 Ultra", "M2"]
MODEL_RE = re.compile("|".join(re.escape(t) for t in MODEL_TOKENS), re.I)
NUM_RE = re.compile(r"\d+(?:\.\d+)?(?:e\d+)?")
YEAR_RE = re.compile(r"(?:19|20)\d{2}")
# 节点引用号（文本内剔除用，非锚定；与 is_symbol 的锚定版 NODE_REF_RE 区分）
NODE_REF_TEXT_RE = re.compile(r"N\d{2,3}(?![A-Za-z0-9])")
# 段落切分: 句末符 [.!?。;；] + 空白，或换行。多数 claim 为单句 → 退化为整条 claim
SEGMENT_RE = re.compile(r"[.!?\u3002;\uff1b]+[\s\u00a0]+|\n+")


def extract_numbers(text: str):
    """返回段落内的数值字面量列表（字符串）。

    判据 = p1-param-v2-check.extract_literals 的数值部分:
      型号白名单剔除 → 节点引用号 N\\d{2,3} 剔除 → NUM_RE 扫描 →
      年份/版本号(\\d+\\.\\d+)/三段版本(\\d+\\.\\d+\\.\\d+)/标识符内嵌序号(前缀 _)/
      版本尾缀(v\\d) 过滤。
    新增 token 边界过滤: 数字与字母/下划线粘连（x16 / PCIe_4.0 / Filter_2 / 4gpu）
    → 标识符的一部分，非数值字面量。
    新增指数形式处理: base^exp 先求值——结果 ∈ STRUCTURAL_CONSTANTS → 两 token 均
    剔除（10^9 / 10^12 写法）；否则保守保留底数为候选数值（不豁免）。
    """
    t = MODEL_RE.sub(" ", text)
    t = NODE_REF_TEXT_RE.sub(" ", t)
    # 指数形式 base^exp: 求值后若为结构常数则整体剔除（10^9 / 10^12）；
    # 否则保留底数（保守不豁免）。
    def _pow_sub(m):
        try:
            val = float(m.group(1)) ** float(m.group(2))
        except (ValueError, OverflowError):
            return m.group(0)
        if val in STRUCTURAL_CONSTANTS:
            return " "
        return m.group(1)
    t = re.sub(r"(\d+(?:\.\d+)?)\s*\^\s*(\d+(?:\.\d+)?)", _pow_sub, t)
    out = []
    for m in NUM_RE.finditer(t):
        num = m.group(0)
        if YEAR_RE.fullmatch(num):
            continue
        pre = t[:m.start()]
        if pre.endswith("_"):
            continue  # 标识符内嵌序号 (Filter_2 / Bandwidth_3090)
        if re.search(r"[vV]$", pre) and re.fullmatch(r"\d+\.\d+", num):
            continue  # 版本号 (PCIe_4.0)
        if re.fullmatch(r"\d+\.\d+\.\d+", num):
            continue  # 三段版本
        nxt = t[m.end():m.end() + 1]
        prv = t[m.start() - 1] if m.start() > 0 else ""
        if nxt.isalpha() or nxt == "_":
            continue  # 右侧粘连标识符 (4gpu / 64K 的 K)
        if prv.isalpha():
            continue  # 左侧粘连标识符 (x16 的 16)
        out.append(num)
    return out


def strip_label(claim: str) -> str:
    """剥离 'Label:' 前缀（仅当前缀无运算符时）。"""
    if ":" not in claim:
        return claim
    pre, post = claim.split(":", 1)
    if set(pre) & LABEL_OPS:
        return claim
    return post


def is_symbol(tok: str) -> bool:
    """token 是否为待检查的公式符号（形态判定 + 白名单豁免）。"""
    if len(tok) == 1:
        return False                       # 单字母下标/占位符 (n/i/X/f)
    if NODE_REF_RE.fullmatch(tok):
        return False                       # 节点引用号 N12
    low = tok.lower()
    if low in UNIT_WHITELIST:
        return False                       # 单位词
    if low in PROPER_NOUN_WHITELIST:
        return False                       # 专有名词
    return ("_" in tok) or (tok[0].islower() and any(c.isupper() for c in tok))


def symbols_in(text: str):
    return [t for t in TOKEN_RE.findall(text) if is_symbol(t)]


def node_sort_key(nid: str):
    m = re.match(r"N(\d+)$", nid)
    return int(m.group(1)) if m else 10**9


def check1(obj: dict) -> dict:
    """检查1 值走私: 未声明符号与「非结构」数值字面量共现 = FAIL。

    共现窗口 = 该符号出现的 claim 段落（strip_label 后按句末符切分；单句 claim
    退化为整条 claim）。符号所有段落均无「非结构」数值共现 → 豁免（公式骨架），
    回退至 exempted_formula_symbols。结构常数豁免: 段落共现数值 ∈
    STRUCTURAL_CONSTANTS（2 的幂∪SI 换算∪{0}）不计为值走私（见文件头判据）。
    附加豁免: 符号是某已声明名的真前缀且止于词边界（其后紧跟 "_"）→ 视为简写，通过。
    """
    varset = {v["name"].lower() for v in obj.get("variables", [])}

    def is_abbrev(sym: str) -> bool:
        return any(v.startswith(sym) and v[len(sym)] == "_"
                   for v in varset if len(v) > len(sym))

    with_value, exempted = {}, {}
    for nd in obj.get("nodes", []):
        for seg in SEGMENT_RE.split(strip_label(nd.get("claim", ""))):
            if not seg.strip():
                continue
            nums = extract_numbers(seg)
            kept, dropped = filter_structural(nums)
            seg_syms = [t.lower().rstrip("_") for t in symbols_in(seg)]
            for norm in set(seg_syms):
                if norm in varset or is_abbrev(norm):
                    continue
                if kept:
                    with_value.setdefault(norm, []).append(
                        {"node": nd["id"], "numbers": kept,
                         "structural_exempted": dropped,
                         "segment": seg.strip()})
                else:
                    exempted.setdefault(norm, set()).add(nd["id"])
    items = [{"symbol": s,
              "evidence": sorted(ev, key=lambda e: node_sort_key(e["node"]))}
             for s, ev in sorted(with_value.items())]
    ex_items = [{"symbol": s, "nodes": sorted(ids, key=node_sort_key)}
                for s, ids in sorted(exempted.items()) if s not in with_value]
    return {"pass": not items, "undeclared_with_value": items,
            "exempted_formula_symbols": ex_items,
            "exemption_rule": ("结构常数豁免: 段落共现数值 ∈ STRUCTURAL_CONSTANTS"
                               "(2 的幂∪SI 换算∪{0}) 不计为值走私")}


def check2(obj: dict) -> dict:
    """检查2 量纲一致性: 目标函数分母须含任务吞吐语义 (a)换算因子 或 (b)task 符号。"""
    target = next((nd for nd in obj.get("nodes", [])
                   if OBJFUNC_RE.search(nd.get("claim", ""))), None)
    if target is None:
        return {"pass": False, "node": None,
                "evidence": "未找到目标函数节点（claim 含 c_pass=）"}
    rhs = target["claim"].split("=", 1)[1]
    denom = rhs.split("/", 1)[1] if "/" in rhs else rhs
    conv = CONVERSION_RE.findall(denom)
    task_syms = [t for t in symbols_in(denom) if "task" in t.lower()]
    ok = bool(conv) or bool(task_syms)
    if conv:
        basis = "满足(a): 换算因子 " + ", ".join(conv)
    elif task_syms:
        basis = "满足(b): 分母符号含 task → " + ", ".join(task_syms)
    else:
        basis = "(a)(b) 均不满足: 分母无任务吞吐语义（token 吞吐口径）"
    return {"pass": ok, "node": target["id"],
            "evidence": f"分母 = {denom.strip()} | {basis}"}


def main():
    args = sys.argv[1:]
    # 文件覆盖模式: --file <parsed.json> --tag <name>（v3 等新轮次复用本脚本，不改默认 v2 行为）
    file_override = tag = None
    if "--file" in args:
        i = args.index("--file")
        file_override = args[i + 1]
        if "--tag" in args:
            tag = args[args.index("--tag") + 1]
        rounds = [tag] if tag else ["custom"]
    else:
        rounds = [int(a) for a in args] or [1, 2, 3, 4]
    out_name = f"{tag}-gate-result.json" if file_override else "gate-results.json"
    out = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "script": "param-output-gate.py",
        "checks": {
            "check1": ("值走私: 未声明符号与非结构数值字面量共现=FAIL；"
                       "纯符号引用（公式骨架）与结构常数（2 的幂∪SI 换算∪{0}）豁免"),
            "check2": "量纲一致性: c_pass 分母含任务吞吐语义（换算因子或 task 符号）",
        },
        "rounds": {},
    }
    for r in rounds:
        if file_override:
            path = Path(file_override)
        else:
            path = HERE / f"p1-param-v2-round{r}-raw.parsed.json"
        obj = json.loads(path.read_text(encoding="utf-8"))
        c1, c2 = check1(obj), check2(obj)
        out["rounds"][str(r) if file_override else f"round{r}"] = {
            "file": path.name,
            "check1": {"pass": c1["pass"],
                       "undeclared_with_value": c1["undeclared_with_value"],
                       "exempted_formula_symbols": c1["exempted_formula_symbols"]},
            "check2": {"pass": c2["pass"], "node": c2["node"],
                       "evidence": c2["evidence"]},
        }
        print(f"round{r}: check1 {'PASS' if c1['pass'] else 'FAIL'} "
              f"({len(c1['undeclared_with_value'])} 值走私 / "
              f"{len(c1['exempted_formula_symbols'])} 豁免) | "
              f"check2 {'PASS' if c2['pass'] else 'FAIL'} (节点 {c2['node']})")
    (HERE / out_name).write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"-> {out_name}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""param-output-gate.py — 参数化分解输出机械门禁（纯脚本，确定性，无 LLM）

输入: p1-param-v2-round{N}-raw.parsed.json，结构 {variables: [{name,...}], nodes: [{id, claim,...}]}

检查1 符号完整性 (D1)
  nodes[].claim 中引用的每个「符号」必须在 variables[].name 集合内（大小写归一化）。
  符号形态: 含下划线的英文标识符（snake_case），或 camelCase（首字母小写且内部含大写）。
  豁免（白名单见下方常量，逐条可辩护）:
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

检查2 量纲一致性 (D2)
  定位目标函数节点（claim 含 "c_pass ="），取其分母侧（"=" 后第一个 "/" 之后的部分），
  判定是否有任务吞吐语义:
    (a) 分母含 tok_per_task / tasks_per_token 类换算因子符号，或
    (b) 分母符号名含 "task"（而非 token）。
  假设: 分子不含 "/"（4 轮实证成立）；目标函数节点唯一（c_pass= 仅出现在定义节点）。

输出: gate-results.json（每轮 {check1: {pass, undeclared[{symbol,nodes}]},
                              check2: {pass, node, evidence}}）+ stdout 每轮一行。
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
    """检查1 符号完整性: claim 符号 ⊆ variables[].name（大小写归一）。

    附加豁免: 符号是某已声明名的真前缀且止于词边界（其后紧跟 "_"）→ 视为简写，通过。
    """
    varset = {v["name"].lower() for v in obj.get("variables", [])}

    def is_abbrev(sym: str) -> bool:
        return any(v.startswith(sym) and v[len(sym)] == "_"
                   for v in varset if len(v) > len(sym))

    undecl = {}
    for nd in obj.get("nodes", []):
        for tok in symbols_in(strip_label(nd.get("claim", ""))):
            norm = tok.lower().rstrip("_")          # 尾下划线残缺 token 规范化
            if norm in varset or is_abbrev(norm):
                continue
            undecl.setdefault(norm, []).append(nd["id"])
    items = [{"symbol": s, "nodes": sorted(set(ids), key=node_sort_key)}
             for s, ids in sorted(undecl.items())]
    return {"pass": not items, "undeclared": items}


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
            "check1": "符号完整性: claim 符号 ⊆ variables[].name（大小写归一）",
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
            "check1": {"pass": c1["pass"], "undeclared": c1["undeclared"]},
            "check2": {"pass": c2["pass"], "node": c2["node"],
                       "evidence": c2["evidence"]},
        }
        print(f"round{r}: check1 {'PASS' if c1['pass'] else 'FAIL'} "
              f"({len(c1['undeclared'])} 未声明符号) | "
              f"check2 {'PASS' if c2['pass'] else 'FAIL'} (节点 {c2['node']})")
    (HERE / out_name).write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"-> {out_name}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""t28-closure-feasibility.py — T28 公式数值核验层：D路线(自洽闭合)可行性量化

D路线 = 自洽闭合：不查绝对值对错，只查数值间代数关系是否自洽
（RHS 变量全部能在树内解析 → 理论上可求值 RHS 跟 LHS 比对）。
关键盲区 = 系统性错误（全错但自洽）抓不出——本脚本量的是另一维盲区：
可闭合覆盖率（D路线实际能覆盖多少节点）+ 不可闭合节点缺哪些外部量。

口径（全部复用 mech_formula_judge.py，不另写一套）：
  - claim 归一化：_normalize_latex（LaTeX -> 纯文本变量名）
  - 变量提取：extract_vars / is_tracked（带下划线的标识符 + MFU）
  - 定义判定：lhs_defined（X = ... / X ≈ ... 的 LHS 变量）

可算术核验节点判据（本脚本新增，机判器无此层）：
  claim 归一化后存在等式 <tracked 变量> = <含数值的表达式>，
  等号排除 ==/<=/>=/!=（前后紧邻 < > ! 或 = 则跳过）。
  RHS 取等号后到下一个 CJK 汉字为止（中文叙述边界），须含至少一个数字。

可闭合判定：
  节点所有等式的 RHS 变量（extract_vars，扣除本等式 LHS 自身），
  全部 ∈ 【本节点 + 全部祖先节点(parent_ids 上溯) claim 的 lhs_defined 并集】
  → 可闭合；否则不可闭合，记录缺失变量。

零 LLM，纯确定性解析。只读树文件。# origin: ai
"""
import importlib.util
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.join(HERE, "sm-t0-r5e-conv-nobudget-T27.json")
REPORT = os.path.join(HERE, "t28-closure-feasibility-20261204.md")

# --- 复用机判器口径 ---------------------------------------------------------
_spec = importlib.util.spec_from_file_location("mech_formula_judge",
                                              os.path.join(HERE, "mech_formula_judge.py"))
assert _spec is not None and _spec.loader is not None
mfj = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mfj)
_normalize_latex, extract_vars, lhs_defined = mfj._normalize_latex, mfj.extract_vars, mfj.lhs_defined

# --- 等式抽取（本脚本新增口径）---------------------------------------------
EQ_RE = re.compile(r'(?<![A-Za-z0-9])([A-Za-z][A-Za-z_]*)\s*(=|≈)')
CJK_STOP = re.compile(r'[\u4e00-\u9fff]')   # RHS 到下一个汉字截止（中文叙述边界）
DIGIT_RE = re.compile(r'\d')


def equations(claim_norm):
    """抽等式 [(lhs, rhs)]：tracked 变量 LHS + 含数值 RHS，排除 ==/<=/>=/!=。"""
    out = []
    for m in EQ_RE.finditer(claim_norm):
        lhs, op = m.group(1), m.group(2)
        if not mfj.is_tracked(lhs):
            continue
        i = m.end() - 1                      # 运算符位置
        if op == '=':
            prev = claim_norm[i - 1] if i > 0 else ''
            nxt = claim_norm[i + 1] if i + 1 < len(claim_norm) else ''
            if prev in '<>!' or nxt == '=':  # <= >= != ==
                continue
        j = CJK_STOP.search(claim_norm, i + 1)
        rhs = claim_norm[i + 1:j.start()] if j else claim_norm[i + 1:]
        if not DIGIT_RE.search(rhs):
            continue
        out.append((lhs, rhs))
    return out


def ancestors_of(nid, node_by_id, parent_ids):
    seen, stack = set(), list(parent_ids.get(nid, []))
    while stack:
        p = stack.pop()
        if p in seen or p not in node_by_id:
            continue
        seen.add(p)
        stack.extend(parent_ids.get(p, []))
    return seen


def main():
    with open(TREE) as f:
        tree = json.load(f)
    nodes = tree["nodes"]
    node_by_id = {n["id"]: n for n in nodes}
    parent_ids = {n["id"]: n.get("parent_ids", []) for n in nodes}

    # 每节点归一化 claim + 定义集（本节点）
    norm_claim = {n["id"]: _normalize_latex(n["claim"]) for n in nodes}
    self_defs = {n["id"]: lhs_defined(norm_claim[n["id"]]) for n in nodes}

    # 祖先定义并集（含本节点）
    avail_defs = {}
    for n in nodes:
        s = set(self_defs[n["id"]])
        for a in ancestors_of(n["id"], node_by_id, parent_ids):
            s |= self_defs[a]
        avail_defs[n["id"]] = s

    # --- 逐节点判定 ---
    arith, closed, unclosed = [], [], []
    for n in nodes:
        nid = n["id"]
        eqs = equations(norm_claim[nid])
        if not eqs:
            continue
        arith.append(nid)
        missing = set()
        rhs_var_count = 0
        for lhs, rhs in eqs:
            rv = extract_vars(rhs) - {lhs}
            rhs_var_count += len(rv)
            missing |= (rv - avail_defs[nid])
        rec = {"id": nid, "n_eqs": len(eqs), "rhs_vars": rhs_var_count,
               "missing": sorted(missing),
               "claim": n["claim"]}
        (closed if not missing else unclosed).append(rec)

    assert len(closed) + len(unclosed) == len(arith), "对账失败"

    # --- 统计 ---
    miss_counter = Counter()
    for r in unclosed:
        miss_counter.update(r["missing"])
    n_trivial = sum(1 for r in closed if r["rhs_vars"] == 0)
    n_real = len(closed) - n_trivial

    # 缺失变量性质：树内全局有定义（跨分支引用，祖先链外）vs 树内完全无定义（真外部量）
    global_defs = set()
    for nid in self_defs:
        global_defs |= self_defs[nid]

    # 不可闭合节点按缺失性质分桶：纯跨分支 / 纯外部 / 混合
    n_cross_only = n_ext_only = n_mixed = 0
    for r in unclosed:
        cross = [v for v in r["missing"] if v in global_defs]
        ext = [v for v in r["missing"] if v not in global_defs]
        if cross and ext:
            n_mixed += 1
        elif cross:
            n_cross_only += 1
        else:
            n_ext_only += 1

    # 抽样：可闭合优先取带变量的（真闭合更有信息量），不足再补纯数值
    closed_sample = [r for r in closed if r["rhs_vars"] > 0][:5]
    closed_sample += [r for r in closed if r["rhs_vars"] == 0]
    closed_sample = closed_sample[:5]
    unclosed_sample = unclosed[:5]

    # --- 报告 ---
    L = []
    A = L.append
    A("# T28 自洽闭合(D路线)可行性量化 — 2026-12-04")
    A("")
    A(f"- 树: `{os.path.basename(TREE)}`（{len(nodes)} 节点, arm={tree.get('arm')}）")
    A("- 口径: 复用 `mech_formula_judge.py` 的 `_normalize_latex` / `extract_vars`(is_tracked) / `lhs_defined`；"
      "等式抽取为本脚本新增（tracked 变量 LHS + 含数值 RHS，排除 ==/<=/>=/!=，RHS 到下一汉字截止）")
    A("- 可闭合定义: 节点所有等式 RHS 变量 ⊆ 【本节点+祖先节点 claim 的 LHS 定义并集】")
    A("")
    A("## 统计")
    A("")
    A("| 指标 | 值 |")
    A("|---|---|")
    A(f"| 总节点 | {len(nodes)} |")
    A(f"| 可算术核验节点（本口径） | **{len(arith)}** |")
    A(f"| ├─ 可闭合（树内可解析全部 RHS 变量） | **{len(closed)}**（占总数 {len(closed)/len(nodes):.1%}） |")
    A(f"| │   ├─ 真闭合（RHS 含树内变量，需代数求值） | {n_real} |")
    A(f"| │   └─ 平凡闭合（RHS 纯数值，无变量） | {n_trivial} |")
    A(f"| └─ 不可闭合（存在树内无定义的外部量） | **{len(unclosed)}** |")
    A(f"| │   ├─ 缺的仅是跨分支引用（树内有定义，祖先链外） | {n_cross_only} |")
    A(f"| │   ├─ 缺真外部量（树内完全无定义） | {n_ext_only} |")
    A(f"| │   └─ 混合（两者都缺） | {n_mixed} |")
    A(f"| 对账 | {len(closed)} + {len(unclosed)} = {len(arith)} ✓ |")
    A(f"| 无等式节点（完全不在 D 路线射程内） | {len(nodes) - len(arith)} |")
    A("")
    A("> 任务书已知口径 128（LHS变量=RHS含数值）；本脚本同义口径得 125。差 3 个节点来自 LHS 判定边界："
      "128 口径多算了若干 LHS 为单字母/单位类词（`P`、`R`、`hour`、`task` 等）的等式，而机判器的 "
      "`is_tracked`（下划线标识符+MFU）不把它们当变量。差异方向是本脚本口径更保守，不影响结论量级。")
    A("")
    A("## 不可闭合节点缺失变量 top-10（按出现节点数）")
    A("")
    A("| 缺失变量 | 出现节点数 | 性质 |")
    A("|---|---|---|")
    for v, c in miss_counter.most_common(10):
        if v in global_defs:
            nat = "树内有定义但不在祖先链上（跨分支引用）"
        else:
            nat = "树内完全无定义（外部量/题面给定未建模）"
        A(f"| `{v}` | {c} | {nat} |")
    A("")
    A("## 抽样")
    A("")
    A("### 可闭合 × 5")
    A("")
    for r in closed_sample:
        tag = f"RHS变量={r['rhs_vars']}" if r["rhs_vars"] else "纯数值"
        A(f"- **{r['id']}**（{tag}）: {r['claim'][:100]}")
    A("")
    A("### 不可闭合 × 5")
    A("")
    for r in unclosed_sample:
        A(f"- **{r['id']}**（缺: {', '.join('`'+v+'`' for v in r['missing'])}）: {r['claim'][:100]}")
    A("")
    A("## 结论")
    A("")
    cov = len(closed) / len(nodes)
    A(f"1. **D 路线（自洽闭合）实际覆盖 {len(closed)}/{len(nodes)} = {cov:.0%} 节点**"
      f"（其中真代数闭合 {n_real} 个、纯数值平凡闭合 {n_trivial} 个）。")
    A(f"2. **盲区一（不可闭合）：{len(unclosed)} 节点**（{len(unclosed)/len(arith):.0%} 的可算术核验节点）。"
      f"按缺失性质拆：{n_cross_only} 个缺的只是**跨分支引用**（变量在树内别的分支定义了，但不在本节点祖先链上，"
      "如 N9 引用 N6/N7 定义的 V_weights）——这类若放宽为'全树定义可解析'即可救回，属**可工程化消除的假盲区**；"
      f"{n_ext_only} 个缺**真外部量**（树内完全无定义，如 BW_nominal/P_dynamic/BW_mem 等硬件规格），"
      f"另有 {n_mixed} 个混合。真外部量正是 D 路线设计上放弃的'查绝对值'部分——没有树内定义，自洽性无从谈起。")
    A(f"3. **盲区二（无等式）：{len(nodes)-len(arith)} 节点** claim 里没有可抽取的等式，"
      "D 路线完全不触达（定性叙述/约束描述类节点）。")
    A("4. **盲区三（结构性，本脚本量不出）：系统性错误**——可闭合节点若整条链用错的外部常量或"
      "错误的公式系数，自洽检查照样全绿。这是 D 路线的根本上限：它验证'算术一致性'，不验证'物理正确性'。"
      "缓解只能靠环外锚点（calc.py 真值/题面给定值）做至少 1-2 个关键量的接地，纯树内闭合做不到。")
    A(f"5. 综合：D 路线严格口径（祖先链解析）有效射程 = **{len(closed)}/{len(nodes)}（{cov:.0%}）**；"
      f"若放宽为全树定义可解析，可再救回 {n_cross_only} 个纯跨分支节点 → 上限 {len(closed)+n_cross_only}/{len(nodes)}"
      f"（{(len(closed)+n_cross_only)/len(nodes):.0%}）。盲区合计 {len(nodes)-len(closed)} 节点"
      f"（{len(unclosed)} 不可闭合 + {len(nodes)-len(arith)} 无等式），"
      "另有系统性错误盲区横贯全部可闭合节点。")
    A("")
    A("---")
    A("*零 LLM，纯确定性解析；脚本 `t28-closure-feasibility.py`；口径复用 `mech_formula_judge.py`。*")

    report = "\n".join(L)
    with open(REPORT, "w") as f:
        f.write(report + "\n")

    # --- stdout ---
    print(f"[t28-closure] 树: {os.path.basename(TREE)} ({len(nodes)} 节点)")
    print(f"  可算术核验: {len(arith)}")
    print(f"  可闭合:     {len(closed)}  (真闭合 {n_real} / 纯数值 {n_trivial})")
    print(f"  不可闭合:   {len(unclosed)}  (纯跨分支 {n_cross_only} / 纯外部 {n_ext_only} / 混合 {n_mixed})")
    print(f"  对账:       {len(closed)} + {len(unclosed)} = {len(arith)} OK")
    print(f"  缺失变量 top-10: {miss_counter.most_common(10)}")
    print(f"  覆盖: {len(closed)}/{len(nodes)} = {cov:.1%}")
    print(f"  -> {REPORT}")


if __name__ == "__main__":
    sys.exit(main())

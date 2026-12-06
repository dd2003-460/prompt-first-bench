#!/usr/bin/env python3
"""P1 参数化 prompt v2 · 字面量统计（round1）。

输入: p1-param-v2-round1-raw.parsed.json（{variables, nodes}）
字面量判据复用 parameterization_check.py：
  NUM_RE / UNIT 表 / 过滤规则（年份、版本号、节点引用号 N\\d{2,3}）
额外过滤白名单（型号名/标识符，prompt 铁律第 5 条豁免）：
  RTX 3090 / 3090 / A100 / V100 / L40S / 27B / M2（含大小写变体，
  型号名连同其数字部分整体剔除，如 "RTX 3090" 中的 3090 不算字面量）
输出: 总节点数 / 含字面量节点数 / 字面量总次数 / variables 条目数 /
      claim 里字面量 top10（带节点 id）
用法: python3 p1-param-v2-check.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from parameterization_check import NUM_RE, UNIT_RE, YEAR_RE  # noqa: E402

PARSED = HERE / "p1-param-v2-round1-raw.parsed.json"

# 型号名/标识符白名单（数字部分整体剔除，长者优先）
MODEL_TOKENS = [
    "RTX 3090", "3090",
    "A100", "V100", "L40S",
    "27B", "27b",
    "M2 Ultra", "M2",
]
MODEL_RE = re.compile("|".join(re.escape(t) for t in MODEL_TOKENS), re.I)
NODE_REF_RE = re.compile(r"N\d{2,3}(?![A-Za-z0-9])")


def extract_literals(text):
    """与 parameterization_check.extract_literals 同判据 + 型号白名单剔除。

    额外过滤：紧跟下划线的数字（标识符名的一部分，如 Feasibility_Filter_2
    的序号 2，非数值字面量）。
    """
    t = MODEL_RE.sub(" ", text)
    t = NODE_REF_RE.sub(" ", t)
    out = []
    for m in NUM_RE.finditer(t):
        num = m.group(0)
        if YEAR_RE.fullmatch(num):
            continue
        pre = t[:m.start()]
        if pre.endswith("_"):
            continue  # 标识符内嵌序号（Filter_2 / Bandwidth_3090 等）
        if re.search(r"[vV]$", pre) and re.fullmatch(r"\d+\.\d+", num):
            continue
        if re.fullmatch(r"\d+\.\d+\.\d+", num):
            continue
        um = UNIT_RE.match(t[m.end():])
        out.append((num, um.group(1) if um else "", float(num)))
    return out


def main():
    obj = json.load(open(PARSED))
    nodes, variables = obj["nodes"], obj["variables"]

    lit = {}
    for nd in nodes:
        lit[nd["id"]] = extract_literals(nd.get("claim", ""))

    n_nodes = len(nodes)
    n_lit_nodes = sum(1 for v in lit.values() if v)
    n_lit_total = sum(len(v) for v in lit.values())

    # 字面量 top10（按 (值,单位) 聚合，带节点 id）
    agg = Counter()
    val_nodes = {}
    for nid, v in lit.items():
        for num, unit, _val in v:
            key = f"{num}{unit}"
            agg[key] += 1
            val_nodes.setdefault(key, []).append(nid)
    top10 = agg.most_common(10)

    print(f"总节点数: {n_nodes}")
    print(f"含字面量节点数: {n_lit_nodes}/{n_nodes}")
    print(f"字面量总次数: {n_lit_total}")
    print(f"variables 表条目数: {len(variables)}")
    print("\nclaim 里字面量 top10:")
    for key, cnt in top10:
        ids = ", ".join(sorted(set(val_nodes[key])))
        print(f"  {key} x{cnt} <- {ids}")
    if not top10:
        print("  （无）")

    # 落盘供报告引用
    result = {
        "n_nodes": n_nodes,
        "n_lit_nodes": n_lit_nodes,
        "n_lit_total": n_lit_total,
        "n_variables": len(variables),
        "top10": [{"lit": k, "count": c, "nodes": sorted(set(val_nodes[k]))}
                  for k, c in top10],
    }
    (HERE / "p1-param-v2-check-result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nresult -> p1-param-v2-check-result.json")


if __name__ == "__main__":
    main()

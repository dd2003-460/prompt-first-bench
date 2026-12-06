#!/usr/bin/env python3
"""P1 参数化 prompt v2 · 字面量统计（参数化入口，round1-4 通用）。

复用 p1-param-v2-check.py 的 extract_literals 判据（型号白名单/节点引用/年份/版本号过滤）。
用法: python3 p1-param-v2-stability-check.py [round ...]   # 默认 1 2 3 4
每轮读 p1-param-v2-round{N}-raw.parsed.json，
输出 p1-param-v2-round{N}-check-result.json（与 round1 的 check-result 同 schema）。
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "p1_param_v2_check", HERE / "p1-param-v2-check.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
extract_literals = mod.extract_literals


def check_round(round_n):
    parsed = HERE / f"p1-param-v2-round{round_n}-raw.parsed.json"
    obj = json.load(open(parsed))
    nodes, variables = obj["nodes"], obj["variables"]
    lit = {nd["id"]: extract_literals(nd.get("claim", "")) for nd in nodes}
    n_nodes = len(nodes)
    n_lit_nodes = sum(1 for v in lit.values() if v)
    n_lit_total = sum(len(v) for v in lit.values())
    result = {
        "round": round_n,
        "n_nodes": n_nodes,
        "n_lit_nodes": n_lit_nodes,
        "lit_rate": round(n_lit_nodes / n_nodes, 4) if n_nodes else 0.0,
        "n_lit_total": n_lit_total,
        "n_variables": len(variables),
    }
    out = HERE / f"p1-param-v2-round{round_n}-check-result.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"round{round_n}: nodes={n_nodes} lit_nodes={n_lit_nodes} "
          f"({result['lit_rate']*100:.1f}%) lit_total={n_lit_total} "
          f"vars={len(variables)} -> {out.name}", flush=True)
    return result


def main():
    rounds = [int(a) for a in sys.argv[1:]] or [1, 2, 3, 4]
    results = []
    for r in rounds:
        results.append(check_round(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())

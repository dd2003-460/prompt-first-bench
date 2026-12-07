#!/usr/bin/env python3
"""A3 门禁：rework-gate。

扫 gap-registry.yaml 中 node 以指定前缀开头的缺口；
存在 status ∈ {open, partially_resolved, frontier} 且未触发过重做
（rework.attempted != true，缺失视为 false）的条目 → 打印命中条目并 exit 1；
否则 exit 0。

用法：python3 rework-gate.py <node-prefix> [--registry <path>]
缺省 registry = 仓内 modules/G-think-mechanism/rsi-pilot/gap-registry.yaml
（相对本脚本所在仓根解析）。
"""
import argparse
import sys
from pathlib import Path

import yaml

BLOCKING = {"open", "partially_resolved", "frontier"}
HERE = Path(__file__).resolve().parent
DEFAULT_REGISTRY = HERE.parents[2] / "modules/G-think-mechanism/rsi-pilot/gap-registry.yaml"


def load_gaps(path: Path) -> list:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data.get("gaps") or []


def main() -> int:
    ap = argparse.ArgumentParser(description="rework gate: 未重做的阻塞缺口存在则 exit 1")
    ap.add_argument("node_prefix", help="node 前缀（如 q9-budget-scan）")
    ap.add_argument("--registry", default=str(DEFAULT_REGISTRY), help="gap-registry.yaml 路径")
    args = ap.parse_args()

    reg = Path(args.registry)
    if not reg.exists():
        print(f"ERROR: registry 不存在: {reg}")
        return 2

    hits = []
    for g in load_gaps(reg):
        node = str(g.get("node", ""))
        if not node.startswith(args.node_prefix):
            continue
        status = g.get("status")
        if status not in BLOCKING:
            continue
        rework = g.get("rework") or {}
        if rework.get("attempted") is True:
            continue
        hits.append(g)

    if hits:
        print(f"HIT: {len(hits)} 个未重做的阻塞缺口 (prefix={args.node_prefix}, registry={reg})")
        for g in hits:
            print(f"  - {g.get('id')}  node={g.get('node')}  status={g.get('status')}  "
                  f"rework_attempts={g.get('rework_attempts', 0)}")
            print(f"    statement: {str(g.get('statement') or g.get('title') or '')[:120]}")
        return 1

    print(f"OK: prefix={args.node_prefix} 无未重做的阻塞缺口 (registry={reg})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

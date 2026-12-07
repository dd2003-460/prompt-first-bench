#!/usr/bin/env python3
"""C1 judge 钩子：从 judge 回执提取失败/缺口项，登记进 gap-registry.yaml。

判定规则（回执中非通过项）：
- checks 段：值非 True 且非"全通过"表述（含 mismatch/missing/fail/0.0 等退化标记）的项
- metrics 段：值为数值且 < 1.0 的项（如 cohen_kappa=0.0 退化项）；
  字符串值含退化标记（degenerate/undefined）的项
- 节点（kind 含 structure 且 score < 1 的节点）：回执若有 nodes 段则逐项查

生成的条目符合扩展 schema（schema-extended.md）：
  id 接续 G15+（扫现有台账取最大序号+1），status=open，evidence 引回执路径，
  无 rework / rework_attempts（缺省=未重做，合法）。

用法：python3 register-from-receipt.py <receipt.json> [--dry-run] [--registry <path>]
--dry-run 只打印将追加的条目，不落盘。
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DEFAULT_REGISTRY = HERE.parents[2] / "modules/G-think-mechanism/rsi-pilot/gap-registry.yaml"
DEGENERATE_MARKERS = ("degenerate", "undefined", "mismatch", "missing", "fail")


def next_id(gaps: list) -> str:
    mx = 0
    for g in gaps:
        m = re.match(r"G(\d+)", str(g.get("id", "")))
        if m:
            mx = max(mx, int(m.group(1)))
    return f"G{mx + 1}"


def extract_failures(receipt: dict) -> list:
    """返回 [(label, detail)] 失败/缺口项列表。"""
    out = []
    checks = receipt.get("checks") or {}
    for k, v in checks.items():
        if v is True:
            continue
        sv = str(v).lower()
        # "0 mismatches" 类表述是"零错误"=通过；只有非零 mismatch 才算失败
        if "mismatch" in sv and not sv.startswith("0 mismatch"):
            out.append((f"checks.{k}", str(v)))
        elif any(m in sv for m in ("degenerate", "undefined", "missing", "fail")):
            out.append((f"checks.{k}", str(v)))
    metrics = receipt.get("metrics") or {}
    for k, v in metrics.items():
        if k.endswith("_note"):
            continue  # note 是伴随说明，不单独成项；其宿主指标若失败会带上 note
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v < 1.0:
            note = metrics.get(f"{k}_note", "")
            out.append((f"metrics.{k}", f"{v} {note}".strip()))
    nodes = receipt.get("nodes") or []
    kind = str(receipt.get("kind", ""))
    if "structure" in kind:
        for n in nodes:
            score = n.get("score")
            if isinstance(score, (int, float)) and score < 1:
                out.append((f"nodes.{n.get('id', '?')}", f"score={score}"))
    return out


def build_entry(gid: str, receipt_path: Path, label: str, detail: str, receipt: dict) -> dict:
    node = f"judge-receipt/{Path(receipt_path).stem}"
    return {
        "id": gid,
        "status": "open",
        "registered": datetime.date.today().isoformat(),
        "title": f"judge 回执缺口: {label} = {detail[:80]}",
        "node": node,
        "statement": f"回执 {receipt_path.name} (kind={receipt.get('kind')}) 中 {label} 非通过: {detail}",
        "why_unrefutable": "回执为一手判分记录，该项未通过/退化，修复与否未验证",
        "settles_with": "修复后重跑该 bench 并出新回执，对应项恢复通过",
        "evidence": str(receipt_path),
        "refs": [str(receipt_path)],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="从 judge 回执登记缺口进 gap-registry")
    ap.add_argument("receipt")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    args = ap.parse_args()

    rpath = Path(args.receipt)
    if not rpath.exists():
        print(f"ERROR: 回执不存在: {rpath}")
        return 2
    receipt = json.loads(rpath.read_text(encoding="utf-8"))
    failures = extract_failures(receipt)
    if not failures:
        print(f"OK: {rpath.name} 无可登记失败项 (kind={receipt.get('kind')})")
        return 0

    reg = Path(args.registry)
    data = yaml.safe_load(reg.read_text(encoding="utf-8")) if reg.exists() else {"gaps": []}
    gaps = data.setdefault("gaps", [])
    gid = next_id(gaps)

    print(f"# register-from-receipt: {rpath}")
    print(f"  kind={receipt.get('kind')}  识别失败项 {len(failures)} 条  新 id 起于 {gid}")
    new_entries = []
    base = int(gid[1:])
    for i, (label, detail) in enumerate(failures):
        e = build_entry(f"G{base + i}", rpath, label, detail, receipt)
        new_entries.append(e)
        print(f"  - {e['id']}  {label} = {detail[:100]}")

    if args.dry_run:
        print("\n[dry-run] 未落盘。将追加条目:")
        print(yaml.safe_dump(new_entries, allow_unicode=True, sort_keys=False))
        return 0

    gaps.extend(new_entries)
    reg.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"\nWROTE: 追加 {len(new_entries)} 条到 {reg}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

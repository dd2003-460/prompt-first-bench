#!/usr/bin/env python3
"""B3 lineage 回放：打印某次记忆写入的引用链。

lineage.jsonl 每行:
  {event_id, ts, write_id, target_file, content_sha, exposure_runs: [str]}
exposure_runs 非空 = 该写入被后续 run 采纳过；空 = 未被采纳。

用法：python3 replay-lineage.py <write_id> [--lineage <path>]
缺省 lineage = 本目录 lineage.jsonl。
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_LINEAGE = HERE / "lineage.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser(description="回放某 write_id 的引用链")
    ap.add_argument("write_id")
    ap.add_argument("--lineage", default=str(DEFAULT_LINEAGE))
    args = ap.parse_args()

    path = Path(args.lineage)
    if not path.exists():
        print(f"ERROR: lineage 文件不存在: {path}")
        return 2

    records = []
    for line in path.read_text(encoding="utf-8").strip().splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        if rec.get("write_id") == args.write_id:
            records.append(rec)

    if not records:
        print(f"NOT FOUND: write_id={args.write_id} 在 {path} 中无记录")
        return 1

    print(f"# lineage 回放: write_id={args.write_id}  ({len(records)} 条记录)")
    for rec in records:
        exposures = rec.get("exposure_runs") or []
        print(f"\n## event {rec.get('event_id')}  ts={rec.get('ts')}")
        print(f"   target_file: {rec.get('target_file')}")
        print(f"   content_sha: {rec.get('content_sha')}")
        if exposures:
            print(f"   状态: 被采纳 (exposure_runs={len(exposures)})")
            print(f"   引用链:")
            for run in exposures:
                print(f"     - {run}")
        else:
            print("   状态: 未被采纳 (exposure_runs 为空)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

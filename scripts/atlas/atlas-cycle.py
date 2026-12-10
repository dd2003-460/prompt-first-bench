#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""atlas-cycle.py — idea-lit-atlas W4 幂等周期脚本.

Pipeline (idempotent, safe to re-run):
  1. arxiv_incr.py  — 增量抓取 arXiv (dedup via state/last_seen.json)
  2. match.py       — 全量重算 BM25 links (INSERT OR REPLACE)
  3. 打印 summary (新增 papers / links 总数 / 是否有增量)

Exit codes:
  0 = 正常 (无论有无增量)
  1 = 子步骤失败
  2 = 有新增量 (供 cron 判断是否需要唤醒 agent 语义复核)

Usage: python3 atlas-cycle.py [--max-new 20] [--dry-run]
"""
import subprocess
import sys
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "atlas.sqlite"


def run_step(cmd):
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    tail = "\n".join(r.stdout.splitlines()[-5:])
    print(f"[step] {' '.join(cmd[2:]) if len(cmd) > 2 else cmd[1]} -> rc={r.returncode}")
    if tail:
        print(tail)
    if r.returncode != 0:
        print(r.stderr[-2000:], file=sys.stderr)
    return r.returncode


def main():
    args = sys.argv[1:]
    extra = []
    if "--max-new" in args:
        i = args.index("--max-new")
        extra += ["--max-new", args[i + 1]]
    if "--dry-run" in args:
        extra.append("--dry-run")

    # 1. 增量抓取
    before = 0
    if DB.exists():
        c = sqlite3.connect(DB)
        before = c.execute("select count(*) from papers").fetchone()[0]
        c.close()

    rc = run_step([sys.executable, "arxiv_incr.py"] + extra)
    if rc != 0:
        print("FAIL: arxiv_incr")
        return 1

    # 2. 重算 links (幂等)
    rc = run_step([sys.executable, "match.py"])
    if rc != 0:
        print("FAIL: match")
        return 1

    # 3. summary
    c = sqlite3.connect(DB)
    after = c.execute("select count(*) from papers").fetchone()[0]
    n_links = c.execute("select count(*) from links").fetchone()[0]
    n_ideas_linked = c.execute("select count(distinct idea_id) from links").fetchone()[0]
    c.close()
    added = after - before
    print(f"\nSUMMARY: papers {before}->{after} (+{added}), links={n_links}, ideas_with_links={n_ideas_linked}")
    return 2 if added > 0 else 0


if __name__ == "__main__":
    sys.exit(main())

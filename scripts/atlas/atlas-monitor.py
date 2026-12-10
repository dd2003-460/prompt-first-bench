#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""atlas-monitor.py — cron monitor 入口: 跑增量 cycle, 只输出确定性摘要.

供 cron monitor 使用: 输出与上次相同 -> 跳过 agent; 有新增量 -> 唤醒 agent 语义复核.
输出刻意不含时间戳 (确定性要求)。
"""
import subprocess
import sys
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "atlas.sqlite"


def main():
    before = 0
    if DB.exists():
        c = sqlite3.connect(DB)
        before = c.execute("select count(*) from papers").fetchone()[0]
        c.close()

    r = subprocess.run([sys.executable, "arxiv_incr.py", "--max-new", "20"],
                       cwd=HERE, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"INCR_FAIL rc={r.returncode}")
        print(r.stderr[-500:])
        return 1

    r = subprocess.run([sys.executable, "match.py"], cwd=HERE, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"MATCH_FAIL rc={r.returncode}")
        print(r.stderr[-500:])
        return 1

    c = sqlite3.connect(DB)
    after = c.execute("select count(*) from papers").fetchone()[0]
    n_links = c.execute("select count(*) from links").fetchone()[0]
    n_ideas = c.execute("select count(distinct idea_id) from links").fetchone()[0]
    c.close()
    print(f"papers={after} added={after - before} links={n_links} ideas_linked={n_ideas}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

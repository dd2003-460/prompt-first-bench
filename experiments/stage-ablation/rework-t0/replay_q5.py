#!/usr/bin/env python3
"""replay_q5.py — 用已有 run 的回放验证 Q5 general 门禁（12-11，不跑模型）。

判据：paircq（V100 以成本维度排除）Q5 应 fire V100，旧 Q4 不 fire；
pairctl / ret-q4 对照臂看 Q5 的 fire 模式是否与排除行一致。
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from counter_questions import (build_counter_questions, q_exclusion_recheck,
                               _mentioned_hws, _selected_hws)


def replay(run_dir):
    entries = [json.loads(l) for l in open(os.path.join(run_dir, "transcript.jsonl"))]
    print(f"\n== {os.path.basename(run_dir)} ==")
    for e in entries:
        rnd = e["round"]
        rf = os.path.join(run_dir, f"round-{rnd}.md")
        text = open(rf, encoding="utf-8").read() if os.path.exists(rf) else ""
        v = e.get("verdict", {})
        rc = e.get("retrieval_calls")
        mentioned = _mentioned_hws(text)
        selected = _selected_hws(text, winner=v.get("winner"))
        not_sel = sorted(mentioned - selected)
        q4 = q_exclusion_recheck(text)
        # 生产路径：build_counter_questions 传 winner，Q5 在其中
        qs = build_counter_questions(v, rc, text)
        q5_fired = any(q.startswith("例外搜索自检") for q in qs)
        print(f"r{rnd}: pass={v.get('pass')} winner={v.get('winner')} "
              f"not_selected={not_sel} Q4={'FIRE' if q4 else '-'} Q5={'FIRE' if q5_fired else '-'}")
        if q5_fired:
            q5 = next(q for q in qs if q.startswith("例外搜索自检"))
            print("   Q5:", q5[:180].replace("\n", " "))


if __name__ == "__main__":
    root = os.path.join(BASE, "results-d1")
    for name in sys.argv[1:] or ["ret-q4-paircq", "ret-q4-pairctl", "ret-q4"]:
        d = os.path.join(root, name)
        if os.path.isdir(d):
            replay(d)
        else:
            print(f"\n== {name}: 目录不存在, 跳过 ==")

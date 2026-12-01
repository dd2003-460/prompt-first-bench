"""Q3-v2 graph01 臂: 同题面(Q3-v2)过 graph01 状态机, 输出 factors+sub → to-official-run.py 转 nodes → 官方 scorer。
目的: trade 结论(bare>>graph recall)在 Q3 域的第二数据点。"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import graph01

HERE = os.path.dirname(os.path.abspath(__file__))
goal = open("/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/q3v2-question.txt").read().strip()
t0 = time.time()
res = graph01.decompose({"goal": goal, "trace": [], "reworks": 0})
factors, gaps = res.get("factors", []), res.get("gaps", [])
out = {"goal": goal, "factors": factors, "gaps": gaps, "llm_stop": res.get("llm_stop", False),
       "trace": res.get("trace", []),
       "wall_sec": round(time.time()-t0,1), "arm": "graph01_q3v2"}
fp = os.path.join(HERE, "result-q3v2.json")
json.dump(out, open(fp,"w"), ensure_ascii=False, indent=1)
print(f"[done] {len(factors)} factors, {out['wall_sec']}s -> {fp}")

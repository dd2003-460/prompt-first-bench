"""Probe: re-invoke a terminal graph045 thread. Does it restart cleanly?
Tests channel carryover (trace/conclusions/reworks) across a second invoke."""
import json, os, sys, sqlite3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import graph045
from langgraph.checkpoint.sqlite import SqliteSaver

DB = "_probe_ckpt.sqlite"
for ext in ("", "-shm", "-wal"):
    if os.path.exists(DB + ext): os.remove(DB + ext)

FK = ("k1\t预算买体量不买质量\ts1,s2\tcoverage 轴不可测需声明;"
      "k2\tcond_depth 长度免疫\ts2\t仅相对有效;"
      "k3\t三臂规格密度高\ts1,s2\t同族判官注记")
CHAIN = "\n".join("## [s%d]\nstep %d output\n" % (i, i) for i in range(1, 5))
os.environ.update({"GOAL": "probe", "ARTIFACT_SLUG": "probe", "FORCE_FIXED": "1",
                   "FIXED_CONCLUSIONS": FK})

def mk_input():
    return {"goal": "probe", "chain": CHAIN, "conclusions": [], "reworks": 0, "trace": []}

with SqliteSaver.from_conn_string(DB) as ck:
    app = graph045.build_graph(ck)
    cfg = {"configurable": {"thread_id": "probe-045"}}
    # Run 1
    app.invoke(mk_input(), cfg)
    st1 = app.get_state(cfg)
    v1 = dict(st1.values)
    print("RUN1 next=%s" % (st1.next,))
    print("RUN1 trace=%s" % (v1.get("trace"),))
    print("RUN1 reworks=%s n_concl=%d" % (v1.get("reworks"), len(v1.get("conclusions", []))))
    # Run 2: re-invoke SAME terminal thread with fresh input
    app.invoke(mk_input(), cfg)
    st2 = app.get_state(cfg)
    v2 = dict(st2.values)
    print("RUN2 next=%s" % (st2.next,))
    print("RUN2 trace=%s" % (v2.get("trace"),))
    print("RUN2 reworks=%s n_concl=%d" % (v2.get("reworks"), len(v2.get("conclusions", []))))
    print("RUN2 trace_last=%s" % (v2.get("trace", [])[-1] if v2.get("trace") else None,))

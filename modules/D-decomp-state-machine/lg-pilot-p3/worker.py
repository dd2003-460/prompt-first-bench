"""worker: 跑一张图到终态(或崩溃后 resume), 落盘终态 JSON。
env: GRAPH_MODULE(graph025|graph045), THREAD, DB, RESULT, GOAL, EVIDENCE_FILE, CHAIN_FILE
"""
import json, os, sqlite3, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
gm = __import__(os.environ["GRAPH_MODULE"])
from langgraph.checkpoint.sqlite import SqliteSaver

DB, THREAD, RESULT = os.environ["DB"], os.environ["THREAD"], os.environ["RESULT"]
GOAL = os.environ.get("GOAL", "")
with SqliteSaver.from_conn_string(DB) as ck:
    app = gm.build_graph(ck)
    cfg = {"configurable": {"thread_id": THREAD}}
    con = sqlite3.connect(DB)
    try:
        n = con.execute("select count(*) from checkpoints where thread_id=?", (THREAD,)).fetchone()[0]
    except Exception:
        n = 0
    con.close()
    if os.environ["GRAPH_MODULE"] == "graph025":
        ev = open(os.environ["EVIDENCE_FILE"]).read() if os.environ.get("EVIDENCE_FILE") else ""
        inp = None if n > 0 else {"goal": GOAL, "evidence": ev, "claims": [], "reworks": 0, "trace": []}
    else:
        ch = open(os.environ["CHAIN_FILE"]).read() if os.environ.get("CHAIN_FILE") else ""
        inp = None if n > 0 else {"goal": GOAL, "chain": ch, "conclusions": [], "reworks": 0, "trace": []}
    app.invoke(inp, cfg)
    st = app.get_state(cfg)
    vals = dict(st.values)
    vals["__interrupt__"] = [i.value for i in (st.interrupts or [])]
    vals["__next__"] = list(st.next)
with open(RESULT, "w") as f:
    json.dump(vals, f, ensure_ascii=False)
print("DONE", file=sys.stderr)

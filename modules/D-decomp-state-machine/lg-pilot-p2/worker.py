"""worker: 跑一张图到终态(或崩溃后 resume), 落盘终态 JSON。
env: GRAPH_MODULE(graph01|graph03), THREAD, DB, RESULT, GOAL, EVIDENCE
driver 经验(phase2 验证): 终态用 get_state().values; SqliteSaver 必须 with; 新库 checkpoints 缺表容错。
"""
import json, os, sqlite3, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
gm = __import__(os.environ["GRAPH_MODULE"])
import journal as jmod
from langgraph.checkpoint.sqlite import SqliteSaver

DB, THREAD, RESULT = os.environ["DB"], os.environ["THREAD"], os.environ["RESULT"]
GOAL = os.environ.get("GOAL", "")
JPATH = os.environ.get("JOURNAL") or os.path.join(os.path.dirname(os.path.abspath(__file__)), f"journal-{THREAD}.jsonl")
jr = jmod.Journal(JPATH, THREAD)
CB = [jmod.JournalCallback(jr)]
with SqliteSaver.from_conn_string(DB) as ck:
    app = gm.build_graph(ck)
    cfg = {"configurable": {"thread_id": THREAD}, "callbacks": CB,
           "recursion_limit": int(os.environ.get("GRAPH_RECURSION_LIMIT", "200"))}
    con = sqlite3.connect(DB)
    try:
        n = con.execute("select count(*) from checkpoints where thread_id=?", (THREAD,)).fetchone()[0]
    except Exception:
        n = 0
    con.close()
    if os.environ["GRAPH_MODULE"] == "graph01":
        inp = None if n > 0 else {"goal": GOAL, "evidence": os.environ.get("EVIDENCE", ""), "retrieved_gaps": [], "ext_zero_gaps": [], "trace": [], "reworks": 0, "factors": [], "gaps": []}
    else:
        inp = None if n > 0 else {"goal": GOAL, "evidence": os.environ.get("EVIDENCE", "(无)"), "trace": [], "reworks": 0, "steps": []}
    app.invoke(inp, cfg)
    st = app.get_state(cfg)
    vals = dict(st.values)
    vals["__interrupt__"] = [i.value for i in (st.interrupts or [])]
    vals["__next__"] = list(st.next)
with open(RESULT, "w") as f:
    json.dump(vals, f, ensure_ascii=False)
print("DONE", file=sys.stderr)

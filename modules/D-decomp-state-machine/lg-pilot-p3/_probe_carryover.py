"""Probe 2: does re-invoke reset channels NOT in the input? (carryover risk)
Simulates: run1 sets unverified_refs/repair_stage; run2 input omits them.
If they carry over -> infinite rollback bug. Fix = include them in input."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import graph045
from langgraph.checkpoint.sqlite import SqliteSaver

DB = "_probe_ckpt2.sqlite"
for ext in ("", "-shm", "-wal"):
    if os.path.exists(DB + ext): os.remove(DB + ext)
FK = ("k1\tx\ts1\tr;k2\ty\ts2\tr;k3\tz\ts1,s2\tr")
CHAIN = "\n".join("## [s%d]\nout\n" % i for i in (1, 2))
os.environ.update({"GOAL": "p2", "ARTIFACT_SLUG": "p2", "FORCE_FIXED": "1",
                   "FIXED_CONCLUSIONS": FK, "INJECT_MISSING_VERIFICATION": "1"})

def inp(with_reset):
    d = {"goal": "p2", "chain": CHAIN, "conclusions": [], "reworks": 0, "trace": []}
    if with_reset:
        d["unverified_refs"] = []; d["repair_stage"] = None
    return d

with SqliteSaver.from_conn_string(DB) as ck:
    app = graph045.build_graph(ck)
    cfg = {"configurable": {"thread_id": "t"}}
    # Run 1: injection active
    app.invoke(inp(False), cfg)
    v1 = dict(app.get_state(cfg).values)
    print("RUN1 repair_stage=%r unverified=%r last=%s" % (
        v1.get("repair_stage"), v1.get("unverified_refs"), v1.get("trace", [])[-1]))
    # Run 2: injection OFF, input OMITS unverified_refs/repair_stage (carryover test)
    os.environ.pop("INJECT_MISSING_VERIFICATION")
    app.invoke(inp(False), cfg)
    v2 = dict(app.get_state(cfg).values)
    print("RUN2(no-reset) repair_stage=%r unverified=%r last=%s" % (
        v2.get("repair_stage"), v2.get("unverified_refs"), v2.get("trace", [])[-1]))
    # Run 3: injection OFF, input INCLUDES reset fields
    app.invoke(inp(True), cfg)
    v3 = dict(app.get_state(cfg).values)
    print("RUN3(reset)   repair_stage=%r unverified=%r last=%s" % (
        v3.get("repair_stage"), v3.get("unverified_refs"), v3.get("trace", [])[-1]))

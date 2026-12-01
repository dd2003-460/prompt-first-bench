"""driver: A 正常 / B 崩溃恢复 / C 环转。用法: python3 pilot-run.py [A|B|C]"""
import json
import os
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "ckpt.sqlite")
THREAD = "probe-" + sys.argv[1] if len(sys.argv) > 1 else "probe-A"
RESULT = os.path.join(HERE, f"result-{sys.argv[1] if len(sys.argv) > 1 else 'A'}.json")

CHILD = """
import json, os, sys
sys.path.insert(0, {here!r})
from graph import build
from langgraph.checkpoint.sqlite import SqliteSaver
with SqliteSaver.from_conn_string({db!r}) as ck:
    app = build().compile(checkpointer=ck)
    cfg = {{"configurable": {{"thread_id": {thread!r}}}}}
    import sqlite3 as _sq
    _con = _sq.connect({db!r})
    _n = _con.execute("select count(*) from checkpoints where thread_id=?", ({thread!r},)).fetchone()[0]
    _con.close()
    # 新线程=带 goal 启动; 已有 checkpoint=invoke(None) 从断点续跑(不带输入, 避免输入覆盖 checkpoint 状态)
    _inp = None if _n > 0 else {{"goal": os.environ.get("GOAL", "X")}}
    app.invoke(_inp, cfg)
    final = app.get_state(cfg).values
with open({result!r}, "w") as f:
    json.dump(final, f, ensure_ascii=False)
print("DONE", file=sys.stderr)
"""


def run_child(timeout):
    code = CHILD.format(here=HERE, db=DB, thread=THREAD, result=RESULT)
    p = subprocess.Popen([sys.executable, "-c", code], stderr=subprocess.PIPE,
                         stdout=subprocess.DEVNULL, env=os.environ.copy())
    t0 = time.time()
    while time.time() - t0 < timeout:
        if p.poll() is not None:
            break
        time.sleep(0.5)
    return p


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "A"
    os.environ["GOAL"] = "把本地27B的autoresearch系统做成可发表benchmark"
    if tag == "A":
        p = run_child(600)
        ok = os.path.exists(RESULT)
        st = json.load(open(RESULT)) if ok else {}
        tr = st.get("trace", [])
        a_pass = ok and tr.count("decompose") == 1 and st.get("reworks", 0) == 0 and tr[-1] == "gate:PASS"
        print(f"A_PASS={a_pass} trace_len={len(tr)} reworks={st.get('reworks')}")
        print("TRACE:", " | ".join(tr))
    elif tag == "B":
        if os.path.exists(RESULT):
            os.remove(RESULT)
        import sqlite3
        def ck_count():
            c = sqlite3.connect(DB)
            try:
                return c.execute("select count(*) from checkpoints where thread_id=?", (THREAD,)).fetchone()[0]
            finally:
                c.close()
        ck_before = ck_count()
        p = run_child(5)          # 5s ≈ decompose+challenge 已完成、search 中途 → kill 真打在跑动进程上(全图~9s)
        if p.poll() is None:
            p.send_signal(signal.SIGKILL)
            p.wait()
        time.sleep(1)
        p2 = run_child(600)        # 同 thread_id 重启, 应从断点续跑
        ck_after = ck_count()
        ok = os.path.exists(RESULT)
        st = json.load(open(RESULT)) if ok else {}
        tr = st.get("trace", [])
        seen = {}
        for t in tr:
            seen[t.split(":")[0]] = seen.get(t.split(":")[0], 0) + 1
        dup = {k: v for k, v in seen.items() if v > 1}
        # 续跑=trace 恰好 5 条无重复; 全新重跑=7 条有重复。ck_before>=3 保证 kill 前确有节点落盘(否则测成全新启动, 判歧义)
        b_pass = ok and not dup and len(tr) == 5 and tr[-1] == "gate:PASS" and ck_before >= 3
        print(f"B_PASS={b_pass} trace_len={len(tr)} node_counts={seen} ck_before={ck_before} ck_added={ck_after - ck_before}")
        print("TRACE:", " | ".join(tr))
    elif tag == "C":
        os.environ["FORCE_FAIL_FIRST"] = "1"
        p = run_child(900)
        ok = os.path.exists(RESULT)
        st = json.load(open(RESULT)) if ok else {}
        tr = st.get("trace", [])
        c_pass = ok and sum(1 for t in tr if t.startswith("challenge")) >= 2 \
            and any(t == "gate:FAIL" for t in tr) and tr[-1] == "gate:PASS"
        print(f"C_PASS={c_pass} challenges={sum(1 for t in tr if t.startswith('challenge'))} reworks={st.get('reworks')}")
        print("TRACE:", " | ".join(tr))


if __name__ == "__main__":
    main()

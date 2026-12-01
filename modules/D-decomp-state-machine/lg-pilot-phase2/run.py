"""driver: 阶段 2 四场景 A 正常END / B 崩溃续跑 / C 环转 / D 中断。用法: python3 run.py [A|B|C|D]

复用探针(lg-pilot/pilot-run.py)三条 driver 经验:
  1. 终态用 app.get_state(cfg).values (此版本 app.invoke 返回初始输入/中断载荷, 不可信)
  2. SqliteSaver.from_conn_string 是上下文管理器, 必须 with
  3. 崩溃 kill 按 checkpoint 数>=3 触发(不按墙钟); 全新库 checkpoints 缺表容错
8787 单飞: 子进程内节点串行, 每节点至多 1 次 LLM 调用。
"""
import json
import os
import signal
import sqlite3
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "ckpt.sqlite")
THREAD = "phase2-" + (sys.argv[1] if len(sys.argv) > 1 else "A")
RESULT = os.path.join(HERE, f"result-{sys.argv[1] if len(sys.argv) > 1 else 'A'}.json")

GOAL = "调研本地 27B autoresearch 系统的预算控制机制：有限推理预算如何在研究子任务间分配，本地 repo 已有哪些相关工作/结论"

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
    try:
        _n = _con.execute("select count(*) from checkpoints where thread_id=?", ({thread!r},)).fetchone()[0]
    except Exception:
        _n = 0   # 全新库: checkpoints 表首次写 checkpoint 前不存在 → 按全新启动
    _con.close()
    _inp = None if _n > 0 else {{"goal": os.environ.get("GOAL", ""), "trace": [], "reworks": 0, "gaps": []}}
    out = app.invoke(_inp, cfg)
    st = app.get_state(cfg)
    vals = dict(st.values)
    vals["__interrupt__"] = [i.value for i in (st.interrupts or [])]
    vals["__next__"] = list(st.next)
with open({result!r}, "w") as f:
    json.dump(vals, f, ensure_ascii=False)
print("DONE", file=sys.stderr)
"""


def ck_count():
    c = sqlite3.connect(DB)
    try:
        return c.execute("select count(*) from checkpoints where thread_id=?", (THREAD,)).fetchone()[0]
    except Exception:
        return 0   # 缺表(全新库) = 0
    finally:
        c.close()


def spawn(env_extra=None):
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    return subprocess.Popen([sys.executable, "-c", CHILD.format(here=HERE, db=DB, thread=THREAD, result=RESULT)],
                            stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL, env=env)


def wait_done(p, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if p.poll() is not None:
            return True
        time.sleep(0.5)
    return False


def load():
    if not os.path.exists(RESULT):
        return None
    with open(RESULT) as f:
        return json.load(f)


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "A"
    os.environ["GOAL"] = GOAL
    # 按场景分 slug: 各场景 thread 独立, 笔记不互相污染(A=真实 goal 主产物)
    os.environ["GOAL_SLUG"] = {"A": "budget-control-local", "B": "budget-crash",
                               "C": "budget-cycle", "D": "budget-interrupt"}[tag]
    if os.path.exists(RESULT):
        os.remove(RESULT)

    if tag == "A":
        # A 正常 END: 真实 LLM plan + 真本地检索, 无注入
        p = spawn()
        done = wait_done(p, 900)
        if p.poll() is None:
            p.kill(); p.wait()
        st = load()
        tr = (st or {}).get("trace", [])
        # 正常结束 = 末态 gate:PASS 或 gate:END-CAP(LLM 缺口若含外查词停在 interrupt 属机制正确, 不算 A 失败, 但要求无中断)
        a_pass = (done and st is not None and tr and tr[-1] in ("gate:PASS", "gate:END-CAP")
                  and st.get("__next__", ["end"]) == [] and not st.get("__interrupt__"))
        print(f"A_PASS={a_pass} trace_len={len(tr)} reworks={st.get('reworks') if st else None}")
        print("TRACE:", " | ".join(tr))

    elif tag == "B":
        # B 崩溃续跑: FIXED_TERMS 确定性首轮(无 LLM, 快), kill 按 ck>=3 触发
        p = spawn({"FIXED_TERMS": "budget=300,inst-v2,拐点", "SEARCH_SLEEP": "2.0"})
        killed = False
        t_kill = time.time()
        while time.time() - t_kill < 120:
            # kill 判据: ck>=3(探针经验值: 有断点可续) 且 笔记 section>=1(=kill 落在 search 执行期间;
            # 杀在 plan 期间会让重启全量重跑, trace 无 skip 行, 幂等不可观测)。
            # SEARCH_SLEEP 放慢 search 保证该窗口足够宽。重启后 search 重跑, 已写 section skip 不重写。
            npb = os.path.join(HERE, "research-notes", os.environ["GOAL_SLUG"] + ".md")
            nsec_now = 0
            if os.path.exists(npb):
                with open(npb) as f:
                    cb = f.read()
                nsec_now = sum(cb.count(f"## [{g}]") for g in ("g1", "g2", "g3"))
            if ck_count() >= 3 and nsec_now >= 1:
                p.send_signal(signal.SIGKILL)
                p.wait()
                killed = True
                break
            if p.poll() is not None:
                break           # 自己跑完了 → 没杀成, 本次无效
            time.sleep(0.05)
        if not killed and p.poll() is None:
            p.kill(); p.wait()
        time.sleep(1)
        ck_at_restart = ck_count()
        if os.path.exists(RESULT):
            os.remove(RESULT)
        p2 = spawn({"FIXED_TERMS": "budget=300,inst-v2,拐点", "SEARCH_SLEEP": "2.0"})
        done2 = wait_done(p2, 300)
        if p2.poll() is None:
            p2.kill(); p2.wait()
        st = load()
        tr = (st or {}).get("trace", [])
        # 续跑判据: 无完全重复的 trace 条目(全新重跑=每条出现2次) + 总长 6
        # (plan:fixed 1 + search:g1/g2/g3 3 + verify 1 + gate:PASS 1) + 末态 gate:PASS
        dup = {t for t in tr if tr.count(t) > 1}
        # 笔记不重复写: 笔记里每个缺口 section 恰好 1 次
        np = os.path.join(HERE, "research-notes", os.environ["GOAL_SLUG"] + ".md")
        nsec = 0
        if os.path.exists(np):
            with open(np) as f:
                content = f.read()
            for gid in ("g1", "g2", "g3"):
                nsec += content.count(f"## [{gid}]")
        b_pass = (killed and done2 and st is not None and not dup and len(tr) == 6
                  and tr[-1] == "gate:PASS" and ck_at_restart >= 3
                  and len((st.get("gaps") or [])) == 3 and nsec == 3)
        print(f"B_PASS={b_pass} killed={killed} ck_at_restart={ck_at_restart} trace_len={len(tr)} dup={sorted(dup)} note_sections={nsec}")
        print("TRACE:", " | ".join(tr))

    elif tag == "C":
        # C 环转: 注入缺口 gi(首轮严格词查不到→pending, 二轮 REWORK_TERM 宽松词查到→filled)
        # + external 缺口 ge(验证环转后停在 interrupt 的优先级逻辑; 本场景主判环转)
        p = spawn({
            "FIXED_TERMS": "budget=300,inst-v2",
            "INJECT_GAP": "gi|G6截断对照的长度介导截断伪影结论|长度介导的截断伪影|local",
            "REWORK_TERM": "长度介导",
        })
        done = wait_done(p, 900)
        if p.poll() is None:
            p.kill(); p.wait()
        st = load()
        tr = (st or {}).get("trace", [])
        np = os.path.join(HERE, "research-notes", os.environ["GOAL_SLUG"] + ".md")
        gi_filled = False
        if os.path.exists(np):
            with open(np) as f:
                content = f.read()
            gi_filled = "## [gi]" in content and "来源:" in content.split("## [gi]", 1)[1].split("## [", 1)[0]
        plans = sum(1 for t in tr if t.startswith("plan:"))
        fails = sum(1 for t in tr if t.startswith("gate:FAIL"))
        c_pass = (done and st is not None and fails >= 1 and plans >= 2 and gi_filled
                  and any(t.startswith("search:gi:filled") for t in tr)
                  and tr and tr[-1] in ("gate:PASS", "gate:END-CAP"))
        print(f"C_PASS={c_pass} plans={plans} gate_FAILs={fails} gi_filled={gi_filled} reworks={st.get('reworks') if st else None}")
        print("TRACE:", " | ".join(tr))

    elif tag == "D":
        # D 中断: 注入 external 缺口(本地确实查不到), 无 pending → gate 首轮即 interrupt
        # (resume 带值续跑已用 scratch/lg-int-micro3.py 微测试单独验证; 此处保持末态=interrupt 满足验收)
        p = spawn({
            "FIXED_TERMS": "budget=300",
            "INJECT_GAP": "ge|预算控制已发表的论文与外部文献结论|ZZZSENTINEL-NOLOCAL|external",
        })
        done = wait_done(p, 300)
        if p.poll() is None:
            p.kill(); p.wait()
        st = load()
        tr = (st or {}).get("trace", [])
        # interrupt 中止节点 → gate 的返回(含 gate:INTERRUPT trace)不落盘;
        # 末态判据: __interrupt__ 非空 + __next__=['gate'] + trace 停在 verify
        d_pass = (done and st is not None and tr and st.get("__interrupt__")
                  and st.get("__next__") == ["gate"] and tr[-1].startswith("verify:"))
        print(f"D_PASS={d_pass} next={st.get('__next__') if st else None}")
        print("INTERRUPT:", (st or {}).get("__interrupt__"))
        print("TRACE:", " | ".join(tr))
    else:
        print(f"unknown scenario {tag}; use A|B|C|D")
        sys.exit(2)


if __name__ == "__main__":
    main()

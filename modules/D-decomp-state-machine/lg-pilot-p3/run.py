"""driver: P3 八场景 (02.5/04.5 各 A 正常 / B 崩溃续跑 / C 环转 / D 中断)。
用法: python3 run.py [all|025-A|025-B|025-C|025-D|045-A|045-B|045-C|045-D]
判定汇总落 result-p3.json。kill 时机: 轮询产物 section 出现(=kill 落在确定性节点写盘窗口)。
"""
import json, os, signal, sqlite3, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "ckpt.sqlite")
RESULT = os.path.join(HERE, "result.json")
EV = os.path.join(HERE, "fixtures", "evidence.md")
CH = os.path.join(HERE, "fixtures", "chain.md")
GOAL025 = "预算控制研究-交叉核验"
GOAL045 = "预算控制研究-最终复核"

FC = ("c1\tok\t三臂覆盖率来源独立且一致;"
      "c2\tok\t长度伪影两来源交叉确认;"
      "c3\tok\t可发表 claim 由两报告共同支撑")
FK = ("k1\t预算买体量不买质量\t§2,§4\tcoverage 轴不可测需声明;"
      "k2\tcond_depth 长度免疫\t§2\t仅相对有效;"
      "k3\t三臂规格密度高\t§2,§4\t同族判官注记")

SCENARIOS = {
    "025-A": dict(mod="graph025", goal=GOAL025, env={"FORCE_FIXED":"1","FIXED_CLAIMS":FC,"ARTIFACT_SLUG":"a-normal"},
                  art="output/02.5-crosscheck-a-normal.md", ids=["c1","c2","c3"]),
    "025-B": dict(mod="graph025", goal=GOAL025, env={"FORCE_FIXED":"1","FIXED_CLAIMS":FC,"ARTIFACT_SLUG":"b-crash","NODE_SLEEP":"2.0"},
                  art="output/02.5-crosscheck-b-crash.md", ids=["c1","c2","c3"]),
    "025-C": dict(mod="graph025", goal=GOAL025, env={"FORCE_FIXED":"1","FIXED_CLAIMS":FC,"INJECT_CONTRADICTION":"1","ARTIFACT_SLUG":"c-cycle"},
                  art="output/02.5-crosscheck-c-cycle.md", ids=["c1","c2","c3"]),
    "025-D": dict(mod="graph025", goal=GOAL025, env={"FORCE_FIXED":"1","FIXED_CLAIMS":FC,"INJECT_SINGLE_SOURCE":"1","ARTIFACT_SLUG":"d-interrupt"},
                  art="output/02.5-crosscheck-d-interrupt.md", ids=["c1","c2","c3"]),
    "045-A": dict(mod="graph045", goal=GOAL045, env={"FORCE_FIXED":"1","FIXED_CONCLUSIONS":FK,"ARTIFACT_SLUG":"a-normal"},
                  art="output/04.5-finalreview-a-normal.md", ids=["k1","k2","k3"]),
    "045-B": dict(mod="graph045", goal=GOAL045, env={"FORCE_FIXED":"1","FIXED_CONCLUSIONS":FK,"ARTIFACT_SLUG":"b-crash","NODE_SLEEP":"2.0"},
                  art="output/04.5-finalreview-b-crash.md", ids=["k1","k2","k3"]),
    "045-C": dict(mod="graph045", goal=GOAL045, env={"FORCE_FIXED":"1","FIXED_CONCLUSIONS":FK,"INJECT_DANGLING_REF":"1","ARTIFACT_SLUG":"c-cycle"},
                  art="output/04.5-finalreview-c-cycle.md", ids=["k1","k2","k3"]),
    "045-D": dict(mod="graph045", goal=GOAL045, env={"FORCE_FIXED":"1","FIXED_CONCLUSIONS":FK,"INJECT_REGIME":"1","ARTIFACT_SLUG":"d-interrupt"},
                  art="output/04.5-finalreview-d-interrupt.md", ids=["k1","k2","k3"]),
}

def ck_count(thread):
    c = sqlite3.connect(DB)
    try:
        return c.execute("select count(*) from checkpoints where thread_id=?", (thread,)).fetchone()[0]
    except Exception:
        return 0
    finally:
        c.close()

def spawn(sc, thread):
    env = os.environ.copy()
    env.update({"GRAPH_MODULE": sc["mod"], "THREAD": thread, "DB": DB, "RESULT": RESULT,
                "GOAL": sc["goal"], "EVIDENCE_FILE": EV, "CHAIN_FILE": CH})
    env.update(sc["env"])
    return subprocess.Popen([sys.executable, os.path.join(HERE, "worker.py")],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)

def wait_done(p, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if p.poll() is not None: return True
        time.sleep(0.3)
    return False

def load():
    if not os.path.exists(RESULT): return None
    with open(RESULT) as f: return json.load(f)

def sec_counts(path, ids):
    if not os.path.exists(path): return {}
    content = open(path).read()
    return {i: content.count("## [%s]" % i) for i in ids}

def clean(sc):
    if os.path.exists(RESULT): os.remove(RESULT)
    ap = os.path.join(HERE, sc["art"])
    if os.path.exists(ap): os.remove(ap)

def run_scenario(tag):
    sc = SCENARIOS[tag]
    thread = "p3-%s" % tag
    clean(sc)
    ap = os.path.join(HERE, sc["art"])
    res = {"scenario": tag}
    if tag.endswith("-A"):
        p = spawn(sc, thread)
        done = wait_done(p, 600)
        if p.poll() is None: p.kill(); p.wait()
        st = load(); tr = (st or {}).get("trace", [])
        secs = sec_counts(ap, sc["ids"])
        ok = (done and st is not None and tr and tr[-1] == "gate:PASS"
              and st.get("__next__") == [] and not st.get("__interrupt__")
              and st.get("reworks") == 0 and all(v == 1 for v in secs.values()))
        res["pass"] = ok
        res.update(trace=tr, artifacts=secs, reworks=(st or {}).get("reworks"))
    elif tag.endswith("-B"):
        p = spawn(sc, thread)
        killed, t0 = False, time.time()
        while time.time() - t0 < 90:
            if sec_counts(ap, sc["ids"]):
                p.send_signal(signal.SIGKILL); p.wait(); killed = True; break
            if p.poll() is not None: break
            time.sleep(0.05)
        if not killed and p.poll() is None: p.kill(); p.wait()
        time.sleep(1)
        ck_at_restart = ck_count(thread)
        if os.path.exists(RESULT): os.remove(RESULT)
        p2 = spawn(sc, thread)
        done2 = wait_done(p2, 300)
        if p2.poll() is None: p2.kill(); p2.wait()
        st = load(); tr = (st or {}).get("trace", [])
        dup = sorted({t for t in tr if tr.count(t) > 1})
        secs = sec_counts(ap, sc["ids"])
        ok = (killed and done2 and st is not None and not dup and tr and tr[-1] == "gate:PASS"
              and ck_at_restart >= 1 and all(v == 1 for v in secs.values()))
        res["pass"] = ok
        res.update(killed=killed, ck_at_restart=ck_at_restart, dup=dup, trace=tr, artifacts=secs)
    elif tag.endswith("-C"):
        p = spawn(sc, thread)
        done = wait_done(p, 600)
        if p.poll() is None: p.kill(); p.wait()
        st = load(); tr = (st or {}).get("trace", [])
        fails = [t for t in tr if t.startswith("gate:FAIL")]
        secs = sec_counts(ap, sc["ids"])
        ok = (done and st is not None and len(fails) == 1 and tr and tr[-1] == "gate:PASS"
              and st.get("reworks") == 1 and all(v == 1 for v in secs.values()))
        res["pass"] = ok
        res.update(gate_FAILs=len(fails), trace=tr, artifacts=secs, reworks=(st or {}).get("reworks"))
    elif tag.endswith("-D"):
        p = spawn(sc, thread)
        done = wait_done(p, 300)
        if p.poll() is None: p.kill(); p.wait()
        st = load(); tr = (st or {}).get("trace", [])
        ok = (done and st is not None and st.get("__interrupt__") and st.get("__next__") == ["gate"])
        res["pass"] = ok
        res.update(interrupt=(st or {}).get("__interrupt__"), nxt=(st or {}).get("__next__"), trace=tr)
    return res

# P7: PIPE-* 管线场景(非 worker 场景), 转发 pipeline.py; PIPE-E env 叠加注入
# INJECT_MISSING_VERIFICATION=1(04.5 证据链断->回退 03), 其余沿用 PIPE-A 确定性配置
# P6b-fix: PIPE-P 叠加 INJECT_PERSISTENT_PENDING=1(02 g2 零命中->phenomenological)
PIPE_SCEN = {"PIPE-A": {}, "PIPE-D": {}, "PIPE-E": {"INJECT_MISSING_VERIFICATION": "1"},
             "PIPE-P": {"INJECT_PERSISTENT_PENDING": "1"}}

def main():
    tags = sys.argv[1] if len(sys.argv) > 1 else "all"
    if tags in PIPE_SCEN:
        extra = ["--resume"] if "--resume" in sys.argv else []
        env = os.environ.copy(); env.update(PIPE_SCEN[tags])
        sys.exit(subprocess.run([sys.executable, os.path.join(HERE, "pipeline.py"), tags] + extra,
                                env=env).returncode)
    todo = list(SCENARIOS) if tags == "all" else [tags]
    out = {}
    for t in todo:
        r = run_scenario(t)
        out[t] = r
        print("%s_PASS=%s" % (t, r["pass"]))
        print("  TRACE:", " | ".join(r.get("trace", [])))
    with open(os.path.join(HERE, "result-p3.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("ALL:", {k: v["pass"] for k, v in out.items()})

if __name__ == "__main__":
    main()

"""driver: P2 八场景 (01/03 各 A 正常 / B 崩溃续跑 / C 环转 / D 中断)。
用法: python3 run.py [all|01-A|01-B|01-C|01-D|03-A|03-B|03-C|03-D]
判定汇总落 result-p2.json。kill 时机: 轮询产物 section 出现(=kill 落在确定性节点写盘窗口), 不按墙钟。
"""
import json, os, signal, sqlite3, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "ckpt.sqlite")
RESULT = os.path.join(HERE, "result.json")
GOAL01 = "设计一个本地文献调研流程"
GOAL02 = "调研 GPU kernel 性能与成本的关键指标"
GOAL03 = "基于已核验证据制定行动计划"
EVIDENCE = "§1 本地 repo 有 IDEA-INDEX 33 条; §2 8787 是本地 proxy; §3 phase2 四场景全 PASS"
GOAL_HW = "调研性价比最高的本地部署qwen3.8-27b的硬件系统(预算维度: 整机价格/功耗/噪音, 并发>=6, 24h稳定)"
EV_HW = "§1 qwen3.8-27b 为 27B MoE 模型, NVFP4 量化后权重约 15GB; §2 4xV100 SXM2 16GB 单机可承载, 功耗限 180W; §3 本地 8787 为 vLLM 推理端点, max_model_len=262144; §4 并发>=6 时 decode 吞吐约 175 tok/s 峰值, 继续升并发吞吐下降"

FF = ("f1\t目标分析\t\t理解问题域与成功标准;"
      "f2\t信息来源\t本地repo,文献索引\t;"
      "f3\t检索流程\t\t查询设计与去重;"
      "f4\t质量核验\t\t来源独立性与引用有效性")
# P10: coverage 场景专用 FIXED_FACTORS (不动原 FF)。GOAL_HW 括号维度词(经 _goal_dims 提取):
# ['24h稳定','噪音','并发>=6'] (整机价格/功耗 属 _GENERIC_DIMS 被排除)。
FF_G = ("h1\t硬件选型\t整机价格,功耗预算\t;"          # 覆盖 24h稳定/并发>=6, 故意漏 噪音
        "h2\t稳定性验证\t24h稳定压测\t;"
        "h3\t并发容量\t并发>=6吞吐评估\t")
FF_H = ("h1\t硬件选型\t整机价格,功耗预算\t;"
        "h2\t稳定性与噪音\t24h稳定压测,噪音抑制\t;"    # 全覆盖三维
        "h3\t并发容量\t并发>=6吞吐评估\t")
FS = ("s1\t收集本地素材\t\t素材清单\t数量与来源标注\tagent;"
      "s2\t整理证据\ts1\t证据表\t每条证据有来源\tagent;"
      "s3\t撰写结论\ts2\t结论稿\t结论全部有引用\tagent;"
      "s4\t独立核验\t\t核验报告\t第二来源交叉\tagent")

SCENARIOS = {
    "01-A": dict(mod="graph01", goal=GOAL01, env={"FORCE_FIXED":"1","FIXED_FACTORS":FF,"ARTIFACT_SLUG":"a-normal"},
                 art="output/01-decomposition-a-normal.md", ids=["f1","f2","f3","f4"]),
    "01-B": dict(mod="graph01", goal=GOAL01, env={"FORCE_FIXED":"1","FIXED_FACTORS":FF,"ARTIFACT_SLUG":"b-crash","NODE_SLEEP":"2.0"},
                 art="output/01-decomposition-b-crash.md", ids=["f1","f2","f3","f4"]),
    "01-C": dict(mod="graph01", goal=GOAL01, env={"FORCE_FIXED":"1","FIXED_FACTORS":FF,"INJECT_BAD_FACTOR":"1","ARTIFACT_SLUG":"c-cycle"},
                 art="output/01-decomposition-c-cycle.md", ids=["f1","f2","f3","f4"]),
    "01-D": dict(mod="graph01", goal=GOAL01, env={"FORCE_FIXED":"1","FIXED_FACTORS":FF,"INJECT_BASIS_GAP":"1","ARTIFACT_SLUG":"d-interrupt"},
                 art="output/01-decomposition-d-interrupt.md", ids=["f1","f2","f3","f4"]),
    # P6a: 02 搜索子图 (plan→search→verify→gate 带环, 真 rg 检索 fixtures/)
    "02-A": dict(mod="graph02", goal=GOAL02, env={"FORCE_FIXED":"1","ARTIFACT_SLUG":"a-normal"},
                 art="output/02-search-a-normal.md", ids=["g1","g2","g3"]),
    "02-B": dict(mod="graph02", goal=GOAL02, env={"FORCE_FIXED":"1","ARTIFACT_SLUG":"b-crash","NODE_SLEEP":"2.0"},
                 art="output/02-search-b-crash.md", ids=["g1","g2","g3"]),
    "02-C": dict(mod="graph02", goal=GOAL02, env={"FORCE_FIXED":"1","INJECT_PENDING":"1","ARTIFACT_SLUG":"c-cycle"},
                 art="output/02-search-c-cycle.md", ids=["g1","g2","g3"]),
    "02-D": dict(mod="graph02", goal=GOAL02, env={"FORCE_FIXED":"1","INJECT_EXTERNAL":"1","ARTIFACT_SLUG":"d-interrupt"},
                 art="output/02-search-d-interrupt.md", ids=["g1","g2","g3"]),
    "02-E": dict(mod="graph02", goal=GOAL02, env={"FORCE_FIXED":"1","INJECT_PERSISTENT_PENDING":"1","ARTIFACT_SLUG":"e-phenom"},
                 art="output/02-search-e-phenom.md", ids=["g1","g2","g3"]),
    "03-A": dict(mod="graph03", goal=GOAL03, env={"FORCE_FIXED":"1","FIXED_STEPS":FS,"ARTIFACT_SLUG":"a-normal"},
                 art="output/03-actions-a-normal.md", ids=["s1","s2","s3","s4"]),
    "03-B": dict(mod="graph03", goal=GOAL03, env={"FORCE_FIXED":"1","FIXED_STEPS":FS,"ARTIFACT_SLUG":"b-crash","NODE_SLEEP":"2.0"},
                 art="output/03-actions-b-crash.md", ids=["s1","s2","s3","s4"]),
    "03-C": dict(mod="graph03", goal=GOAL03, env={"FORCE_FIXED":"1","FIXED_STEPS":FS,"INJECT_BAD_STEP":"1","ARTIFACT_SLUG":"c-cycle"},
                 art="output/03-actions-c-cycle.md", ids=["s1","s2","s3","s4"]),
    "03-D": dict(mod="graph03", goal=GOAL03, env={"FORCE_FIXED":"1","FIXED_STEPS":FS,"INJECT_USER_STEP":"1","ARTIFACT_SLUG":"d-interrupt"},
                 art="output/03-actions-d-interrupt.md", ids=["s1","s2","s3","s4"]),
    # P9a: 01-F gap_retrieve 闭环激活 (INJECT_LOCAL_GAP+GAP_RETRIEVE+offline, 全确定性)
    "01-F": dict(mod="graph01", goal=GOAL01, env={"FORCE_FIXED":"1","FIXED_FACTORS":FF,"INJECT_LOCAL_GAP":"1","GAP_RETRIEVE":"1","RETRIEVE_OFFLINE":"1","ARTIFACT_SLUG":"f-gapretrieve"},
                 art="output/01-decomposition-f-gapretrieve.md", ids=["f1","f2","f3","f4"]),
    # P10: 01-G coverage-missing 触发 (FF_G 故意漏 GOAL_HW 括号维度'噪音'; FORCE_FIXED 每轮重注入同因素,
    # 机械层每轮命中 → gate:FAIL rework 路径, zero-progress 先到终态 gate:END-STOP)
    "01-G": dict(mod="graph01", goal=GOAL_HW, env={"FORCE_FIXED":"1","FIXED_FACTORS":FF_G,"RETRIEVE_OFFLINE":"1","ARTIFACT_SLUG":"g-coverage-missing"},
                 art="output/01-decomposition-g-coverage-missing.md", ids=[]),
    # P10: 01-H coverage 全覆盖 PASS (FF_H 覆盖 GOAL_HW 全部括号维度词; 行为与 01-A 等价 PASS 路径)
    "01-H": dict(mod="graph01", goal=GOAL_HW, env={"FORCE_FIXED":"1","FIXED_FACTORS":FF_H,"RETRIEVE_OFFLINE":"1","ARTIFACT_SLUG":"h-coverage-ok"},
                 art="output/01-decomposition-h-coverage-ok.md", ids=[]),
    # E 场景: 真实 LLM 大目标(不设 FORCE_FIXED, 走 decompose/challenge 真实 LLM 路径)。
    # 软判定: 跑到合法终态 + 记录 challenge 行为, 不断言 gate:PASS(LLM 行为不确定)。
    "01-E": dict(mod="graph01", goal=GOAL_HW, env={"ARTIFACT_SLUG":"e-biggoal"},
                 art="output/01-decomposition-e-biggoal.md", ids=[]),
    "03-E": dict(mod="graph03", goal=GOAL_HW, env={"ARTIFACT_SLUG":"e-biggoal","EVIDENCE":EV_HW},
                 art="output/03-actions-e-biggoal.md", ids=[]),
}

def ck_count(thread):
    c = sqlite3.connect(DB)
    try:
        return c.execute("select count(*) from checkpoints where thread_id=?", (thread,)).fetchone()[0]
    except Exception:
        return 0
    finally:
        c.close()

def jcount(path):
    if not os.path.exists(path): return 0
    with open(path) as f: return sum(1 for l in f if l.strip())

def jread(path):
    if not os.path.exists(path): return []
    import json as _j
    with open(path) as f: return [_j.loads(l) for l in f if l.strip()]

def spawn(sc, thread, extra=None):
    env = os.environ.copy()
    env.update({"GRAPH_MODULE": sc["mod"], "THREAD": thread, "DB": DB, "RESULT": RESULT, "GOAL": sc["goal"], "EVIDENCE": EVIDENCE})
    env.update(sc["env"])
    if extra: env.update(extra)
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

def clean(sc, tag):
    if os.path.exists(RESULT): os.remove(RESULT)
    ap = os.path.join(HERE, sc["art"])
    if os.path.exists(ap): os.remove(ap)
    jp = os.path.join(HERE, "journal-p2-%s.jsonl" % tag)
    if os.path.exists(jp): os.remove(jp)
    # 清该 thread 的 stale checkpoint (2026-12-01: B 场景曾因旧 thread resume 到脏状态挂掉)
    con = sqlite3.connect(DB)
    try:
        con.execute("delete from checkpoints where thread_id=?", ("p2-" + tag,))
        con.commit()
    except Exception:
        pass
    finally:
        con.close()

def run_scenario(tag):
    sc = SCENARIOS[tag]
    thread = "p2-%s" % tag
    clean(sc, tag)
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
        # journal 独立性验证: 崩溃前后两次 run 的事件都在同一 append-only 文件,
        # seq 单调递增, 末条=gate:exit (崩溃后 resume 完成)。不卡行数(kill 时机不定)。
        jp = os.path.join(HERE, "journal-p2-%s.jsonl" % tag)
        jrecs = jread(jp)
        jseqs = [r["seq"] for r in jrecs]
        jok = (len(jrecs) >= 3 and jseqs == sorted(jseqs) and len(set(jseqs)) == len(jseqs)
               and jrecs[-1]["event"] == "exit" and jrecs[-1]["node"] == "gate")
        ok = (killed and done2 and st is not None and not dup and tr and tr[-1] == "gate:PASS"
              and ck_at_restart >= 1 and all(v == 1 for v in secs.values()) and jok)
        res["pass"] = ok
        res.update(killed=killed, ck_at_restart=ck_at_restart, dup=dup, journal_lines=len(jrecs), journal_ok=jok, trace=tr, artifacts=secs)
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
    elif tag == "02-E":
        # P6a-2: 02 搜索穷尽→唯象因子 PHENOM-PASS (确定性 FORCE_FIXED, 3 轮: FAIL/FAIL/PHENOM-PASS)
        p = spawn(sc, thread)
        done = wait_done(p, 300)
        if p.poll() is None: p.kill(); p.wait()
        st = load(); tr = (st or {}).get("trace", [])
        last = tr[-1] if tr else ""
        fails = [t for t in tr if t.startswith("gate:FAIL")]
        secs = sec_counts(ap, sc["ids"])
        phenom_mark = ("status: phenomenological" in open(ap).read()) if os.path.exists(ap) else False
        ok = (done and st is not None and last.startswith("gate:PHENOM-PASS")
              and len(fails) == 2 and st.get("reworks") == 2
              and all(v == 1 for v in secs.values()) and phenom_mark)
        res["pass"] = ok
        res.update(gate_FAILs=len(fails), last=last, reworks=(st or {}).get("reworks"),
                   phenom_marked=phenom_mark, trace=tr, artifacts=secs)
    elif tag == "01-F":
        # P9a: gap_retrieve 闭环激活 (INJECT_LOCAL_GAP+GAP_RETRIEVE+offline, 确定性)
        # 硬判定: 闭环跑通(gl 检索命中非零) + evidence 含检索片段(比初始 EVIDENCE 追加)
        #        + 收敛 gate:PASS + ≤2 轮 reworks (注入 gap 检索后不产新 gap, 应 1 轮收敛)
        p = spawn(sc, thread)
        done = wait_done(p, 300)
        if p.poll() is None: p.kill(); p.wait()
        st = load(); tr = (st or {}).get("trace", [])
        did_line = next((t for t in tr if t.startswith("gap_retrieve:did=")), "")
        did_ok = ("'gl'" in did_line) and ("'gl': 0" not in did_line)
        ev = (st or {}).get("evidence", "")
        ev_ok = len(ev) > len(EVIDENCE)  # 初始 evidence=EVIDENCE(run.py:82 传入), 追加检索片段才变长
        reworks = (st or {}).get("reworks", 0)
        ok = (done and st is not None and did_ok and ev_ok
              and tr and tr[-1] == "gate:PASS" and reworks <= 2)
        res["pass"] = ok
        res.update(did_line=did_line, evidence_len=len(ev), reworks=reworks, trace=tr)
    elif tag == "01-G":
        # P10: coverage-missing 触发 (确定性: FORCE_FIXED 每轮重注入 FF_G, 机械层每轮命中,
        # gate:FAIL 走到 rework 路径; 同因素重注入 → zero-progress(zpc>=2) 先到, 终态 gate:END-STOP)
        p = spawn(sc, thread)
        done = wait_done(p, 300)
        if p.poll() is None: p.kill(); p.wait()
        st = load(); tr = (st or {}).get("trace", [])
        last = tr[-1] if tr else ""
        fails = [t for t in tr if t.startswith("gate:FAIL")]
        cov_tr = [t for t in tr if "coverage-missing" in t]
        cov_fail = [fi for fi in (st or {}).get("fail_items", []) if fi.startswith("f:coverage-missing")]
        reworks = (st or {}).get("reworks", 0)
        ok = (done and st is not None and cov_tr and cov_fail
              and len(fails) >= 1 and reworks >= 1 and last.startswith("gate:END"))
        res["pass"] = ok
        res.update(last=last, gate_FAILs=len(fails), reworks=reworks,
                   coverage_trace=cov_tr, coverage_fail=cov_fail, trace=tr)
    elif tag == "01-H":
        # P10: coverage 全覆盖 PASS (行为与 01-A 等价: gate:PASS, reworks=0, 无 coverage-missing)
        p = spawn(sc, thread)
        done = wait_done(p, 300)
        if p.poll() is None: p.kill(); p.wait()
        st = load(); tr = (st or {}).get("trace", [])
        last = tr[-1] if tr else ""
        cov_tr = [t for t in tr if "coverage-missing" in t]
        reworks = (st or {}).get("reworks", 0)
        ok = (done and st is not None and last == "gate:PASS" and reworks == 0
              and not cov_tr and st.get("__next__") == [] and not st.get("__interrupt__"))
        res["pass"] = ok
        res.update(last=last, reworks=reworks, coverage_trace=cov_tr, trace=tr)
    elif tag.endswith("-E"):
        # 真实 LLM 大目标: 软判定 = 跑到合法终态(PASS/END-*/INTERRUPT)且无崩溃
        p = spawn(sc, thread)
        done = wait_done(p, 900)
        if p.poll() is None: p.kill(); p.wait()
        st = load(); tr = (st or {}).get("trace", [])
        last = tr[-1] if tr else ""
        # interrupt 终态: gate 调 interrupt() 抛信号暂停, 不进 trace, 由 __interrupt__ 标记
        legal_end = (last.startswith(("gate:PASS","gate:END-STOP","gate:END-CAP","gate:INTERRUPT"))
                     or bool((st or {}).get("__interrupt__")))
        n_factors = len((st or {}).get("factors",[])) if tag.startswith("01") else len((st or {}).get("steps",[]))
        n_chall = len((st or {}).get("challenges",[]))
        reworks = (st or {}).get("reworks")
        ok = (done and st is not None and legal_end)
        res["pass"] = ok
        res.update(done=done, last=last, reworks=reworks, n_items=n_factors,
                   n_challenges=n_chall, challenges=(st or {}).get("challenges",[]),
                   trace=tr)
    return res

def main():
    tags = sys.argv[1] if len(sys.argv) > 1 else "all"
    todo = list(SCENARIOS) if tags == "all" else [tags]
    out = {}
    for t in todo:
        r = run_scenario(t)
        out[t] = r
        print("%s_PASS=%s" % (t, r["pass"]))
        print("  TRACE:", " | ".join(r.get("trace", [])))
    with open(os.path.join(HERE, "result-p2.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("ALL:", {k: v["pass"] for k, v in out.items()})

if __name__ == "__main__":
    main()

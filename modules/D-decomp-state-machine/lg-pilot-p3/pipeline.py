"""P6b: 全管线串联 01 -> 02 -> 02.5 -> 03 -> 04.5 (P6a 02 搜索子图接入, 04 留图外)。
用法: python3 pipeline.py PIPE-A|PIPE-D|PIPE-E|PIPE-P [--resume]
- 单一状态文件: GOAL=pipeline-test, ARTIFACT_SLUG=pipe -> output/lg-status-pipe.json
  (02/02.5/04.5 图内 _sw() 自动写; 01/03 由本文件在每阶段前后补写)
- 阶段桥接: 4 个确定性映射函数(顶部), 不经 LLM; 02 检索产物(gaps+sources)
  经 bridge_02_to_025 成为 02.5 的证据输入(替换原图外固定桥接 bridge_01_to_025)
- FORCE_FIXED: 4 组固定 payload 在下方常量, 全链不调 LLM
- resume 语义: output/pipeline-state-pipe.json 记 {stage_index, completed, ctx}
  (ctx = 已完成阶段的桥接中间产物, 跨进程恢复时不重跑 01/02.5 图)。
  PIPE-D: 02.5 注入 single_source -> interrupt -> 落盘状态; --resume 恢复,
  模拟 arena 外查完成(RESUME_FIX_SINGLE_SOURCE=1, c2 补第二来源)后 02.5 gate 放行,
  03 -> 04.5 跑完。断点用 SqliteSaver(ckpt-pipeline.sqlite, 同 run.py 模式),
  call1/call2 可跨独立进程。
  注: 本版本 langgraph Command(resume=None) 触发 pregel 内部 UnboundLocalError,
  必须传非 None resume 值(值不被图消费, 仅作恢复信号)。
"""
import json, os, sqlite3, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lg-pilot-p2"))
import graph01, graph02, graph025, graph03, graph045
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from lg_status import StatusWriter

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)  # 图内 _write_artifact 用相对 "output/"
GOAL = "pipeline-test"
STATUS_PATH = os.path.join(HERE, "output", "lg-status-pipe.json")
STATE_PATH = os.path.join(HERE, "output", "pipeline-state-pipe.json")
CKPT_DB = os.path.join(HERE, "ckpt-pipeline.sqlite")
ARTIFACTS = ["output/01-decomposition-pipe.md", "output/02.5-crosscheck-pipe.md",
             "output/03-actions-pipe.md", "output/04.5-finalreview-pipe.md"]

# ---- FORCE_FIXED 确定性 payload (4 组, 格式照各图解析器) ----
FF = ("f1\t目标分析\t\t理解问题域与成功标准;"
      "f2\t信息来源\t本地repo,文献索引\t;"
      "f3\t检索流程\t\t查询设计与去重;"
      "f4\t质量核验\t\t来源独立性与引用有效性")
FC_BASE = ("c1\tok\t三臂覆盖率来源独立且一致;"
           "c2\tok\t长度伪影两来源交叉确认;"
           "c3\tok\t可发表 claim 由两报告共同支撑;"
           "c4\tok\t引用有效性核验通过")
# P6b: 02 入链后 02.5 证据标记来自 02 检索产物(g1..g3), FIXED_CLAIMS 必须由
# 02 桥接 claims 确定性派生(id 与证据标记一致, 状态沿用 02.5 解析器契约
# ok/single-source/phenomenological), 不再用图外固定 c1..c4。
def _fc_from_claims(claims):
    return ";".join("%s\t%s\t%s" % (c["id"], c["status"], c.get("explanation", "") or "02 检索产物桥接")
                    for c in claims) or FC_BASE
FS = ("s1\t收集本地素材\t\t素材清单\t数量与来源标注\tagent;"
      "s2\t整理证据\ts1\t证据表\t每条证据有来源\tagent;"
      "s3\t撰写结论\ts2\t结论稿\t结论全部有引用\tagent;"
      "s4\t独立核验\t\t核验报告\t第二来源交叉\tagent")
FK = ("k1\t预算买体量不买质量\ts1,s2\tcoverage 轴不可测需声明;"
      "k2\tcond_depth 长度免疫\ts2\t仅相对有效;"
      "k3\t三臂规格密度高\ts1,s2\t同族判官注记")

# ---- 阶段桥接 (确定性, 不经 LLM; 映射依据各图实际 schema) ----
def bridge_01_to_02(factors):
    """01 factors -> 02 gaps (graph02 plan 输入; FORCE_FIXED 下 plan 用内部
    FIXED_GAPS, 此产物作上下文留痕)。factor 实际 schema: id/name/status/sub/note:
    name -> gap.text, sub(证据来源线索) -> gap.query, kind=local。"""
    return [{"id": "g%d" % (i + 1), "text": f.get("name", ""),
             "query": ", ".join(f.get("sub", [])) or f.get("name", ""),
             "kind": "local", "status": "pending", "sources": []}
            for i, f in enumerate(factors)]

def bridge_02_to_025(gaps, inject_single_source=False):
    """02 gaps+sources -> 02.5 (evidence 文本 + claims)。
    每 gap 一节 ## [gid](与 02 工件同 id, 供 02.5 _claim_markers 提取);
    sources 数定 status: >=2 源=ok, 1 源=single-source, 0 源=不进 claims 记 gap;
    0 源且 status==phenomenological(P6a-2 搜索穷尽标记) -> 进 claims 带
    status=phenomenological(下游契约: 不得当 missing-source 错误处理)。
    源计数用真实源 real=len(sources)(fixture 命中); query 行仅作 evidence
    展示(展示≠计数, P6b-fix: 旧版把 query 计入致 phenom 分支永不可达)。
    inject_single_source: PIPE-D 首轮注入单源 claim 触发 02.5 gate interrupt。"""
    lines, claims, dropped = [], [], []
    for g in gaps:
        srcs = list(g.get("sources", []))
        q = g.get("query", "")
        if q and q not in srcs:
            srcs = ["query: %s" % q] + srcs
        lines.append("## [%s] %s\n- query: %s\n- sources: %s\n"
                     % (g["id"], g.get("text", ""), q,
                        ", ".join(srcs) or "(零命中)"))
        real = len(list(g.get("sources", [])))
        if real >= 2:
            st = "ok"
        elif real == 1:
            st = "single-source"
        elif g.get("status") == "phenomenological":
            st = "phenomenological"
        else:
            dropped.append(g["id"]); continue
        claims.append({"id": g["id"], "text": g.get("text", ""),
                       "sources": list(srcs), "status": st})
    if inject_single_source and claims:
        # PIPE-D: 注入单源 claim 触发 02.5 gate interrupt(确定性, 首个 claim)
        claims[0]["status"] = "single-source"
    return "\n".join(lines), claims, dropped

def bridge_025_to_03(claims):
    """02.5 通过核验的 claims -> 03 evidence 文本 (graph03 入口要求 str)。"""
    return "\n".join("## [%s] %s (核验: %s)" % (c["id"], c.get("text", ""), c.get("status", "ok"))
                     for c in claims)

def bridge_03_to_045(steps):
    """03 steps -> 04.5 (conclusions + chain 文本)。
    step.output -> conclusion.text; refs 用 step.id (chain 按 ## [sid] 分节,
    满足 04.5 _section_markers 校验, 无悬空引用)。"""
    cons = [{"id": "k%d" % (i + 1), "text": s.get("output", ""),
             "refs": [s["id"]], "risk": "仅单链支撑, 待独立核验"} for i, s in enumerate(steps)]
    chain = "\n".join("## [%s]\n%s\n" % (s["id"], s.get("output", "")) for s in steps)
    return cons, chain

STAGES = [
    dict(key="01", mod=graph01, thread="pipe-01", stage="01",
         env={"FIXED_FACTORS": FF},
         inp=lambda ctx: {"goal": GOAL, "trace": [], "reworks": 0, "factors": [], "gaps": []}),
    dict(key="02", mod=graph02, thread="pipe-02", stage="02",
         env={"RETRIEVE_OFFLINE": "1"},  # 回归 harness 锁 offline(L0 fixtures)保确定性;
         # 生产路径(worker 非 FORCE_FIXED)走 retriever 全级别真网络
         inp=lambda ctx: {"goal": GOAL, "gaps": ctx.get("gaps02", []),
                          "reworks": 0, "trace": []}),
    dict(key="02.5", mod=graph025, thread="pipe-025", stage="02.5",
         env={"FIXED_CLAIMS": None},  # run() 内由 _fc_from_claims(ctx claims) 运行时派生
         inp=lambda ctx: {"goal": GOAL, "evidence": ctx["ev025"], "claims": ctx.get("claims025", []),
                          "reworks": 0, "trace": []}),
    dict(key="03", mod=graph03, thread="pipe-03", stage="03",
         env={"FIXED_STEPS": FS},
         inp=lambda ctx: {"goal": GOAL, "evidence": ctx["ev03"], "trace": [],
                          "reworks": 0, "steps": []}),
    dict(key="04.5", mod=graph045, thread="pipe-045", stage="04.5",
         env={"FIXED_CONCLUSIONS": FK},
         inp=lambda ctx: {"goal": GOAL, "chain": ctx["chain045"], "conclusions": [],
                          "reworks": 0, "trace": []}),
]
BASE_ENV = {"GOAL": GOAL, "ARTIFACT_SLUG": "pipe", "FORCE_FIXED": "1",
            "RETRIEVE_OFFLINE": "1"}  # 02 检索固定 L0 本地 fixtures: 管线确定性, 不依赖网络
MAX_ROLLBACKS = 2  # P7: 跨阶段回退硬顶(防无限回退); 回退计数随 ps 落盘

def sw():
    return StatusWriter(GOAL, STATUS_PATH)

def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH) as f: ps = json.load(f)
    else:
        ps = {"stage_index": 0, "completed": [], "ctx": {}}
    ps.setdefault("rollbacks", 0)  # P7: 回退计数(跨进程 resume 安全)
    return ps

def save_state(ps):
    import tempfile
    fd2, tmp = tempfile.mkstemp(dir=os.path.dirname(STATE_PATH))
    with os.fdopen(fd2, "w") as f: json.dump(ps, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE_PATH)

def clean_fresh():
    for p in ARTIFACTS + [STATE_PATH, STATUS_PATH, CKPT_DB, CKPT_DB + "-shm", CKPT_DB + "-wal"]:
        if os.path.exists(p): os.remove(p)

def run(scenario, resume):
    os.environ.update(BASE_ENV)
    if not resume: clean_fresh()
    ps = load_state()
    if resume and not os.path.exists(STATE_PATH):
        print("PIPE-ERR: no pipeline state to resume from"); return 1
    ctx = ps.get("ctx", {})
    start_i = ps["stage_index"]  # 恢复起点(循环内 ps 会变, 比较须用起点)
    out = {"scenario": scenario, "resumed": resume, "stages": {}}
    with SqliteSaver.from_conn_string(CKPT_DB) as ck:  # 落盘断点, 跨进程 resume (同 run.py 模式)
        i = start_i
        while i < len(STAGES):
            st = STAGES[i]
            env = dict(BASE_ENV); env.update(st["env"])
            if st["key"] == "02.5":
                env["FIXED_CLAIMS"] = _fc_from_claims(ctx.get("claims025", []))
            if st["key"] == "02.5" and scenario == "PIPE-D" and resume and i == start_i:
                env["RESUME_FIX_SINGLE_SOURCE"] = "1"  # 外查已完成: 首个单源 claim 补第二来源
            if scenario == "PIPE-E":
                env["INJECT_MISSING_VERIFICATION"] = "1"  # P7: 注入 04.5 证据链断(回退 03)
            if scenario == "PIPE-P":
                env["INJECT_PERSISTENT_PENDING"] = "1"  # P6b-fix: 02 g2 走 BOGUS_QUERY 零命中->phenomenological
            os.environ.update(env)
            sw().update(st["stage"], "entry", trace_line="stage_start:%s" % st["key"])
            app = st["mod"].build_graph(ck)
            cfg = {"configurable": {"thread_id": st["thread"]}}
            if resume and i == start_i:
                app.invoke(Command(resume="arena 外查完成: 单源 claim 已补第二来源"), cfg)
            else:
                inp = st["inp"](ctx)
                if st["key"] == "04.5":
                    # P7: 04.5 证据链断信号输入(显式复位 repair_stage/unverified_refs, v2 硬约束防 carry over)
                    # 注入一次性: rollbacks==0 守卫, 回退重跑 04.5 时 unverified_refs=[](工件已补齐)
                    unverified = (["s2"] if os.environ.get("INJECT_MISSING_VERIFICATION") == "1"
                                  and ps.get("rollbacks", 0) == 0 else [])
                    inp["sources_map"] = {c["id"]: c.get("sources", [])
                                          for c in ctx.get("claims025", [])
                                          if c.get("status") != "phenomenological"}
                    inp["unverified_refs"] = unverified
                    inp["repair_stage"] = None
                app.invoke(inp, cfg)
            state = app.get_state(cfg)
            vals = dict(state.values)
            intr = [x.value for x in (state.interrupts or [])]
            if intr:
                ps["stage_index"] = i
                ps["completed"] = [s["key"] for s in STAGES[:i]]
                ps["ctx"] = ctx
                save_state(ps)
                sw().event("interrupt", "stage=%s %s" % (st["key"], intr[0]))
                out["interrupted_at"] = st["key"]
                out["interrupt_value"] = intr[0]
                out["state_file"] = {"stage_index": ps["stage_index"], "completed": ps["completed"]}
                print(json.dumps(out, ensure_ascii=False, indent=1))
                return 0
            # P7: 回退重跑时保留前次 trace(回退转换 04.5->03 在输出 trace 中可见)
            _prev_tr = out["stages"].get(st["key"], {}).get("trace", [])
            if st["key"] == "01":
                ctx["gaps02"] = bridge_01_to_02(vals["factors"])
                out["stages"]["01"] = {"n_factors": len(vals["factors"]), "trace": vals["trace"]}
                n = len(vals["factors"])
            elif st["key"] == "02":
                ev025, claims, dropped = bridge_02_to_025(
                    vals["gaps"], inject_single_source=(scenario == "PIPE-D" and not resume))
                ctx.update(ev025=ev025, claims025=claims, dropped025=dropped)
                out["stages"]["02"] = {"n_gaps": len(vals["gaps"]), "trace": vals["trace"]}
                n = len(vals["gaps"])
            elif st["key"] == "02.5":
                ctx["ev03"] = bridge_025_to_03(vals["claims"])
                out["stages"]["02.5"] = {"n_claims": len(vals["claims"]), "trace": vals["trace"]}
                n = len(vals["claims"])
            elif st["key"] == "03":
                cons045, chain045 = bridge_03_to_045(vals["steps"])
                ctx.update(cons045=cons045, chain045=chain045)
                out["stages"]["03"] = {"n_steps": len(vals["steps"]), "trace": vals["trace"]}
                n = len(vals["steps"])
            else:
                out["stages"]["04.5"] = {"n_conclusions": len(vals["conclusions"]),
                                         "conclusions": vals["conclusions"], "trace": vals["trace"]}
                n = len(vals["conclusions"])
            last = vals["trace"][-1] if vals.get("trace") else "?"
            if _prev_tr:
                out["stages"][st["key"]]["trace"] = _prev_tr + out["stages"][st["key"]]["trace"]
            # P7: 回退捕获(在 gate:PASS 检查前拦截 repair 信号; 目标由信号决定)
            rs = vals.get("repair_stage")
            if rs and rs in [s["key"] for s in STAGES]:
                rb = ps.get("rollbacks", 0)
                if rb < MAX_ROLLBACKS:
                    ps["rollbacks"] = rb + 1
                    os.environ.pop("INJECT_MISSING_VERIFICATION", None)  # 注入一次性(PIPE-E 回退后解除)
                    tgt = [s["key"] for s in STAGES].index(rs)
                    sw().event("gate_fail_rework",
                               "rollback %s -> %s (%d/%d)" % (st["key"], rs, rb + 1, MAX_ROLLBACKS))
                    ps["ctx"] = ctx
                    save_state(ps)
                    i = tgt
                    continue
                print("PIPE-ROLLBACK-CAP: stage %s rollback cap reached (%s)" % (st["key"], rs))
                return 1
            if not (last.startswith("gate:PASS") or last.startswith("gate:PHENOM-PASS")):  # PHENOM-PASS: 02 搜索穷尽(PIPE-P)
                print("PIPE-FAIL: stage %s ended %s" % (st["key"], last)); return 1
            sw().update(st["stage"], "gate", gap_count=0, rework_count=vals.get("reworks", 0),
                        trace_line="stage_done:%s" % st["key"],
                        summary="%s 完成: %d 项" % (st["stage"], n))
            sw().event("gate_pass", "stage=%s n=%d" % (st["key"], n))
            ps["stage_index"], ps["completed"] = i + 1, [s["key"] for s in STAGES[:i + 1]]
            ps["ctx"] = ctx
            save_state(ps)
            i += 1
    sw().event("done", "PIPE-A|PIPE-D|PIPE-E|PIPE-P 全链 01->02->02.5->03->04.5")
    out["rollbacks"] = ps.get("rollbacks", 0)  # P7: 回退计数(断言用)
    out["state_file"] = {"stage_index": ps["stage_index"], "completed": ps["completed"]}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0

def main():
    args = [a for a in sys.argv[1:]]
    scenario = next((a for a in args if a in ("PIPE-A", "PIPE-D", "PIPE-E", "PIPE-P")), None)
    if not scenario:
        print(__doc__); return 2
    return run(scenario, "--resume" in args)

if __name__ == "__main__":
    sys.exit(main())

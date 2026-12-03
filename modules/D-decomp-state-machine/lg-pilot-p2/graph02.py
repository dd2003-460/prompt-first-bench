"""P2 图 02: 信息调研带环图 (plan → search → verify → gate, 带环).
plan(LLM, FORCE_FIXED=固定payload): 拟缺口清单 + 每缺口检索词.
search(确定性): 真 rg 本地检索 fixtures/, 每缺口产出命中来源.
verify(确定性): 笔记覆盖核对 — 每缺口 sources>=1 即 covered, 否则 pending.
gate(确定性): 全 covered→PASS; 有 pending→回 plan(rework, 护栏 MAX_REWORKS=6 + 零进展2轮强停);
  缺口标 external 且本地零命中→interrupt(外查通道, arena 兜底).
"""
import json, os, subprocess, sys, time, urllib.request
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langgraph.types import interrupt
import retriever  # 检索引擎: 五级回退 (L0本地/L1结构化/L2社区/L3网页/L4 LLM兜底)

MAX_REWORKS = 6
ZERO_PROGRESS_LIMIT = 2
RG_TIMEOUT = 5
HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES_DIR = os.path.join(HERE, "fixtures")
BOGUS_QUERY = "ZZZ_NO_SUCH_TERM_12345"
FIXED_GAPS = [
    {"id": "g1", "text": "Roofline 拐点公式", "query": "roofline knee", "kind": "local"},
    {"id": "g2", "text": "NCU 带宽计数器", "query": "dram__throughput", "kind": "local"},
    {"id": "g3", "text": "能耗成本模型", "query": "energy_per_token", "kind": "local"},
]

class S(TypedDict, total=False):
    goal: str
    gaps: List[dict]
    reworks: int
    last_fill_delta: int
    zero_progress_count: int
    fail_items: List[str]
    prev_covered: int
    evidence: str   # 检索证据累积 (search 节点填充, pipeline 桥接 02.5 用)
    trace: List[str]

def llm(prompt, tag, max_tokens=1000):
    m = os.environ.get("MODEL") or "qwen3.8-27b-mtp"
    body = json.dumps({"model": m, "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0, "max_tokens": max_tokens}).encode()
    req = urllib.request.Request("http://127.0.0.1:8787/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())["choices"][0]["message"].get("content", "").strip()

def _parse_gaps(text):
    gaps = []
    for ln in text.splitlines():
        p = [x.strip() for x in ln.split("\t")]
        if len(p) >= 3 and p[0].lower().startswith("g"):
            kind = "external" if any(k in p[1] for k in ("文献", "arxiv", "外部")) else "local"
            gaps.append({"id": p[0], "text": p[1], "query": p[2], "kind": kind,
                         "status": "pending", "sources": []})
    return gaps

def _rg(query):
    """L0 本地缓存检索 (retriever 引擎, 默认 offline 只跑 fixtures/).
    返回命中来源列表 (兼容旧 search 节点的 sources 字段语义)."""
    frags = retriever.retrieve(query, "local")
    return [f["source"] for f in frags if f.get("source")]

def retrieve_for_gaps(gaps, levels=None):
    """对一组缺口跑多级检索, 返回 {gap_id: [frags]} + 聚合 evidence 文本.
    graph01 缺口闭环复用此函数: local 缺口第一级命中即止, external 缺口穷尽.
    levels 可传 None (按 env RETRIEVE_LEVELS/RETRIEVE_OFFLINE 决定)."""
    out, ev_parts = {}, []
    for g in gaps:
        q = g.get("query") or g.get("text", "")
        frags = retriever.retrieve(q, g.get("kind", "local"), levels=levels)
        out[g.get("id", "?")] = frags
        if frags:
            ev_parts.append(retriever.format_evidence(frags))
    return out, "\n".join(ev_parts)

def _append_phenom(ex, gid):
    marker = "## [%s]" % gid
    i = ex.find(marker)
    if i < 0:
        return ex
    j = ex.find("\n## [", i + 1)
    end = j if j >= 0 else len(ex)
    if "status: phenomenological" in ex[i:end]:
        return ex
    line = "- status: phenomenological（搜索穷尽，保留唯象因子）\n"
    return ex[:end] + line + ex[end:]

def _write_artifact(goal, gaps):
    os.makedirs("output", exist_ok=True)
    slug = os.environ.get("ARTIFACT_SLUG") or goal[:20].replace(" ", "-")
    path = "output/02-search-%s.md" % slug
    ex = open(path).read() if os.path.exists(path) else ""
    secs = []
    for g in gaps:
        s = "## [%s]" % g["id"]
        if s not in ex:
            src = ", ".join(g.get("sources", [])) or "(零命中)"
            secs.append("%s %s\n- query: %s\n- kind: %s\n- sources: %s\n"
                        % (s, g["text"], g.get("query", ""), g.get("kind", "local"), src))
    if secs:
        mode = "w" if not ex else "a"
        hdr = "# 02 Search: %s\n\n" % goal if not ex else ""
        open(path, mode).write(hdr + "\n".join(secs))
        ex = open(path).read()
    for g in gaps:
        if g.get("status") == "phenomenological":
            ex = _append_phenom(ex, g["id"])
    open(path, "w").write(ex)
    return path

def _sw():
    p3 = os.path.join(HERE, "..", "lg-pilot-p3")
    if p3 not in sys.path:
        sys.path.insert(0, p3)
    from lg_status import StatusWriter
    return StatusWriter(os.environ.get("GOAL", ""),
        os.path.join(HERE, "output", "lg-status-%s.json" % (os.environ.get("ARTIFACT_SLUG") or "main")))

def plan(state):
    goal, reworks = state.get("goal", ""), state.get("reworks", 0)
    trace = list(state.get("trace", []))
    if reworks >= MAX_REWORKS:
        trace.append("plan:FUSE-END"); return {"trace": trace}
    if os.environ.get("FORCE_FIXED") == "1":
        gaps = [dict(g) for g in FIXED_GAPS]
        if os.environ.get("INJECT_PENDING") == "1":
            for g in gaps:
                if g["id"] == "g2":
                    g["query"] = BOGUS_QUERY if reworks == 0 else FIXED_GAPS[1]["query"]
                    g["kind"] = "local"
            trace.append("plan:inject-pending reworks=%d" % reworks)
        if os.environ.get("INJECT_PERSISTENT_PENDING") == "1":
            for g in gaps:
                if g["id"] == "g2":
                    g["query"] = BOGUS_QUERY
                    g["kind"] = "local"
            trace.append("plan:inject-persistent reworks=%d" % reworks)
        if os.environ.get("INJECT_EXTERNAL") == "1":
            for g in gaps:
                if g["id"] == "g3":
                    g["kind"] = "external"; g["query"] = BOGUS_QUERY
            trace.append("plan:inject-external")
        trace.append("plan:fixed reworks=%d" % reworks)
    else:
        raw = llm("对目标拟缺口清单+每缺口检索词, 每行 g序号\t缺口描述\t检索词:\n目标: %s" % goal, "plan")
        gaps = _parse_gaps(raw)
        trace.append("plan:llm reworks=%d len=%d" % (reworks, len(raw)))
    for g in gaps:
        g["status"] = "pending"; g["sources"] = []
    trace.append("plan:round reworks=%d n=%d" % (reworks, len(gaps)))
    return {"gaps": gaps, "reworks": reworks, "trace": trace}

def search(state):
    gaps = state.get("gaps", [])
    trace = list(state.get("trace", []))
    ev_parts = []
    for g in gaps:
        frags = retriever.retrieve(g.get("query", ""), g.get("kind", "local"))
        g["sources"] = [f["source"] for f in frags if f.get("source")]
        if frags:
            ev_parts.append(retriever.format_evidence(frags))
    _write_artifact(state.get("goal", ""), gaps)
    _sl = float(os.environ.get("NODE_SLEEP", "0"))
    if _sl:
        time.sleep(_sl)
    trace.append("search:hits=%s" % {g["id"]: len(g["sources"]) for g in gaps})
    return {"gaps": gaps, "evidence": "\n".join(ev_parts), "trace": trace}

def verify(state):
    gaps = state.get("gaps", [])
    trace = list(state.get("trace", []))
    covered, fail = 0, []
    for g in gaps:
        if len(g.get("sources", [])) >= 1:
            g["status"] = "covered"; covered += 1
        else:
            g["status"] = "pending"; fail.append("pending=%s" % g["id"])
    prev = state.get("prev_covered", 0)
    delta = covered - prev
    zpc = (state.get("zero_progress_count", 0) + 1) if delta <= 0 else 0
    trace.append("verify:covered=%d/%d fail=%s" % (covered, len(gaps), fail))
    return {"gaps": gaps, "prev_covered": covered, "fail_items": fail,
            "last_fill_delta": delta, "zero_progress_count": zpc, "trace": trace}

def gate(state):
    trace = list(state.get("trace", []))
    reworks, fail = state.get("reworks", 0), state.get("fail_items", [])
    gaps, zpc = state.get("gaps", []), state.get("zero_progress_count", 0)
    ext_zero = [g["id"] for g in gaps if g.get("kind") == "external" and g.get("status") == "pending"]
    if ext_zero:
        trace.append("gate:INTERRUPT external=%s" % ext_zero)
        _sw().update("02", "gate", gap_count=len(ext_zero), rework_count=reworks,
                     trace_line="gate:INTERRUPT external=%s" % ext_zero)
        _sw().event("interrupt", "external=%s" % ext_zero)
        interrupt("外查通道(arena 兜底): 本地零命中 external=%s" % ext_zero)
        return {"trace": trace}
    if fail:
        if zpc >= ZERO_PROGRESS_LIMIT:
            phenom = [g["id"] for g in gaps if g.get("status") == "pending"]
            for g in gaps:
                if g.get("status") == "pending":
                    g["status"] = "phenomenological"
            trace.append("gate:PHENOM-PASS phenom=%s" % phenom)
            _write_artifact(state.get("goal", ""), gaps)
            _sw().update("02", "gate", gap_count=len(phenom), rework_count=reworks,
                         trace_line="gate:PHENOM-PASS phenom=%s" % phenom)
            _sw().event("phenom_pass", "ids=%s" % phenom)
            return {"gaps": gaps, "trace": trace}
        if reworks >= MAX_REWORKS:
            trace.append("gate:END-CAP"); return {"trace": trace}
        trace.append("gate:FAIL items=%s reworks=%d" % (fail, reworks))
        _sw().event("gate_fail_rework", "items=%s reworks=%d" % (fail, reworks))
        return {"reworks": reworks + 1, "trace": trace}
    trace.append("gate:PASS")
    _sw().update("02", "gate", gap_count=0, rework_count=reworks, trace_line="gate:PASS")
    _sw().event("gate_pass", "reworks=%d" % reworks)
    return {"trace": trace}

def route_after_gate(state):
    t = state.get("trace", [])
    return "plan" if (t and t[-1].startswith("gate:FAIL")) else END

def build_graph(checkpointer=None):
    g = StateGraph(S)
    g.add_node("plan", plan)
    g.add_node("search", search)
    g.add_node("verify", verify)
    g.add_node("gate", gate)
    g.set_entry_point("plan")
    g.add_edge("plan", "search")
    g.add_edge("search", "verify")
    g.add_edge("verify", "gate")
    g.add_conditional_edges("gate", route_after_gate, {"plan": "plan", END: END})
    return g.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    build_graph(); print("graph02 OK")

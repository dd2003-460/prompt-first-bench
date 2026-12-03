"""02.5 交叉核验带环图 (reviewer 模式: LLM 判证据充分性, 确定性核引用有效性)。
cross-check(LLM) -> contradiction(确定性) -> gate(确定性, 三层停止)
gate: single-source -> interrupt(arena 外查); 矛盾未解释 -> 环转; 全过 -> PASS。
"""
import json, os, re, time, urllib.request
from langgraph.graph import StateGraph, END
from typing import TypedDict, List
from langgraph.types import interrupt

MAX_REWORKS = 6
ZERO_PROGRESS_LIMIT = 2
LLM_URL = os.environ.get("LLM_URL", "http://127.0.0.1:8787/v1/chat/completions")
LLM_MODEL = os.environ.get("LLM_MODEL", "qwen3.8-27b-mtp")

class S(TypedDict, total=False):
    goal: str
    evidence: str
    claims: List[dict]
    reworks: int
    last_fill_delta: int
    zero_progress_count: int
    llm_stop: bool
    fail_items: List[str]
    trace: List[str]

def llm(prompt, tag):
    body = json.dumps({"model": LLM_MODEL, "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0, "max_tokens": 1500}).encode()
    req = urllib.request.Request(LLM_URL, data=body, headers={"Content-Type": "application/json"})
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read())
            c = d["choices"][0]["message"].get("content")
            if c: return c
        except Exception:
            time.sleep(2)
    return ""

def _claim_markers(ev):
    """从证据工件动态提取合法 claim 标记(## [xx]), 对齐 graph045 _section_markers 风格。
    不硬编码 id: 生产中证据标记任意, LLM 照抄证据标记, 校验列表必须与证据一致。"""
    return re.findall(r"^##\s*\[([^\]]+)\]", ev or "", re.M)

def _parse_claims(raw, valid_ids):
    claims, llm_stop = [], False
    for ln in raw.split("\n"):
        ln = ln.rstrip()
        if not ln.strip(): continue
        p = ln.split("\t")
        if p[0].strip() == "continue" and len(p) >= 2:
            llm_stop = (p[1].strip().lower() == "no")
            continue
        if len(p) >= 2 and p[0].strip() in valid_ids:
            st = p[1].strip()
            if st not in ("ok", "contradiction", "single-source", "phenomenological"): st = "ok"
            claims.append({"id": p[0].strip(), "status": st,
                           "explanation": p[2].strip() if len(p) > 2 else ""})
    return claims, llm_stop

def _validate(claims, valid_ids):
    fail, dropped = [], []
    seen = set()
    for c in claims:
        if c["id"] in seen: dropped.append(c["id"])
        seen.add(c["id"])
    missing = [i for i in valid_ids if i not in seen]
    if missing: fail.append("a:missing=%s" % missing)
    if dropped: fail.append("b:dup=%s" % dropped)
    bad_expl = [c["id"] for c in claims if c["status"] == "contradiction" and not c["explanation"]]
    if bad_expl: fail.append("c:contradiction-no-expl=%s" % bad_expl)
    valid = [c for c in claims if c["id"] not in dropped]
    return valid, sorted(set(dropped) | set(missing)), fail

def _write_artifact(goal, claims):
    os.makedirs("output", exist_ok=True)
    slug = os.environ.get("ARTIFACT_SLUG") or goal[:20].replace(" ", "-")
    path = "output/02.5-crosscheck-%s.md" % slug
    ex = open(path).read() if os.path.exists(path) else ""
    secs = []
    for c in claims:
        s = "## [%s]" % c["id"]
        if s not in ex:
            secs.append("%s (%s)\n- explanation: %s\n" % (s, c["status"], c["explanation"]))
    if secs:
        mode = "w" if not ex else "a"
        hdr = "# 02.5 Cross-Check: %s\n\n" % goal if not ex else ""
        open(path, mode).write(hdr + "\n".join(secs))
    return path

def cross_check(state):
    goal, reworks = state.get("goal", ""), state.get("reworks", 0)
    ev = state.get("evidence", "")
    trace = list(state.get("trace", []))
    cc = sum(1 for t in trace if t.startswith("cross-check:"))
    if cc >= 6:
        trace.append("cross-check:FUSE-END"); return {"trace": trace}
    fc = os.environ.get("FIXED_CLAIMS", "")
    llm_stop = False
    if fc and (reworks > 0 or os.environ.get("FORCE_FIXED")=="1"):
        claims = []
        for e in fc.split(";"):
            p = e.strip().split("\t")
            if len(p) >= 2:
                claims.append({"id": p[0].strip(), "status": p[1].strip(),
                               "explanation": p[2].strip() if len(p) > 2 else ""})
        trace.append("cross-check:fixed reworks=%d" % reworks)
    else:
        if reworks == 0:
            prompt = ("交叉核验以下证据工件的每条主张(来源是否独立/客观/准确, 矛盾是否解释)。\n"
                      "只输出证据中出现的每条主张, id沿用证据里的标记(如c1/c2/c3), 严格3列TAB分隔:\n"
                      "c1\t<状态: ok/contradiction/single-source/phenomenological>\t<解释一句话>\n"
                      "(phenomenological=搜索穷尽保留的唯象因子, 非缺陷, 不得判 single-source)\n"
                      "示例: c1\tsingle-source\t<指出为何单源/矛盾未解释>\n\n"
                      "证据工件:\n" + ev)
        else:
            pf = [t for t in trace if t.startswith("gate:FAIL")]
            fi = pf[-1] if pf else "?"
            prompt = ("交叉核验(返工轮, 上轮失败: %s)。对每条主张重新判断, 矛盾必须给出非空解释。\n"
                      "只输出证据中出现的每条主张, id沿用证据里的标记(如c1/c2/c3), 严格3列TAB分隔:\n"
                      "c1\t<状态: ok/contradiction/single-source/phenomenological>\t<解释一句话>\n"
                      "(phenomenological=搜索穷尽保留的唯象因子, 非缺陷, 不得判 single-source)\n"
                      "示例: c1\tcontradiction\t<说明矛盾点与解释>\n"
                      "最后追加: continue\tyes/no\t理由\n\n"
                      "证据工件:\n" % fi + ev)
        raw = llm(prompt, "cross-check")
        trace.append("cross-check:llm reworks=%d len=%d" % (reworks, len(raw)))
        claims, llm_stop = _parse_claims(raw, _claim_markers(ev) or [c["id"] for c in state.get("claims", [])] or ["c1", "c2", "c3"])
    # 注入(仅首轮, 两条路径共用)
    if os.environ.get("INJECT_SINGLE_SOURCE") == "1" and reworks == 0:
        for c in claims:
            if c["id"] == "c2":
                c["status"] = "single-source"; c["explanation"] = "仅单一来源"
        trace.append("cross-check:injected-single-source")
    if os.environ.get("INJECT_CONTRADICTION") == "1" and reworks == 0:
        for c in claims:
            if c["id"] == "c1":
                c["status"] = "contradiction"; c["explanation"] = ""
        trace.append("cross-check:injected-contradiction")
    return {"claims": claims, "reworks": reworks, "llm_stop": llm_stop, "trace": trace}

def contradiction(state):
    claims = state.get("claims", [])
    trace = list(state.get("trace", []))
    valid, dropped, fail = _validate(claims, _claim_markers(state.get("evidence", "")) or ["c1", "c2", "c3"])
    if dropped: trace.append("contradiction:dropped=%s" % dropped)
    prev = len(state.get("prev_claims", []))
    delta = len(valid) - prev if prev > 0 else len(valid)
    zpc = (state.get("zero_progress_count", 0) + 1) if delta <= 0 else 0
    trace.append("contradiction:n=%d fail=%s" % (len(valid), fail))
    _write_artifact(state.get("goal", ""), valid)
    _sl = float(os.environ.get("NODE_SLEEP", "0"))
    if _sl: time.sleep(_sl)
    return {"claims": valid, "prev_claims": valid, "fail_items": fail,
            "last_fill_delta": delta, "zero_progress_count": zpc, "trace": trace}

def _sw():
    from lg_status import StatusWriter
    return StatusWriter(os.environ.get("GOAL", ""), os.path.join(os.path.dirname(os.path.abspath(__file__)),
        "output", "lg-status-%s.json" % (os.environ.get("ARTIFACT_SLUG") or "main")))

def gate(state):
    trace = list(state.get("trace", []))
    reworks, fail = state.get("reworks", 0), state.get("fail_items", [])
    claims, llm_stop, zpc = state.get("claims", []), state.get("llm_stop", False), state.get("zero_progress_count", 0)
    ss = [c["id"] for c in claims if c.get("status") == "single-source"]
    if ss:
        trace.append("gate:INTERRUPT single_source=%s" % ss)
        _sw().update("02.5", "gate", gap_count=len(ss), rework_count=reworks, trace_line="gate:INTERRUPT single_source=%s" % ss)
        _sw().event("interrupt", "single_source=%s" % ss)
        rv = interrupt("arena 对抗核验(外查通道): %s" % ss)
        if rv is not None and os.environ.get("RESUME_FIX_SINGLE_SOURCE") == "1":
            # resume: arena 外查完成, 单源 claim 补第二来源(确定性)
            claims = [dict(c, status="ok", explanation="arena 外查补第二来源") if c.get("status") == "single-source" else dict(c) for c in claims]
            trace.append("gate:RESUME-FIX single_source=%s" % ss)
            ss = []
        if ss:
            return {"trace": trace}
    if fail:
        if llm_stop:
            trace.append("gate:END-STOP reason=llm-stop"); return {"trace": trace}
        if zpc >= ZERO_PROGRESS_LIMIT:
            trace.append("gate:END-STOP reason=zero-progress"); return {"trace": trace}
        if reworks >= MAX_REWORKS:
            trace.append("gate:END-CAP"); return {"trace": trace}
        trace.append("gate:FAIL items=%s reworks=%d" % (fail, reworks))
        _sw().event("gate_fail_rework", "items=%s reworks=%d" % (fail, reworks))
        return {"reworks": reworks + 1, "trace": trace}
    trace.append("gate:PASS")
    _sw().update("02.5", "gate", gap_count=0, rework_count=reworks, trace_line="gate:PASS")
    _sw().event("gate_pass", "reworks=%d" % reworks)
    return {"claims": claims, "trace": trace}

def route_after_gate(state):
    t = state.get("trace", [])
    return "cross-check" if (t and t[-1].startswith("gate:FAIL")) else END

def build_graph(checkpointer=None):
    g = StateGraph(S)
    g.add_node("cross-check", cross_check)
    g.add_node("contradiction", contradiction)
    g.add_node("gate", gate)
    g.set_entry_point("cross-check")
    g.add_edge("cross-check", "contradiction")
    g.add_edge("contradiction", "gate")
    g.add_conditional_edges("gate", route_after_gate, {"cross-check": "cross-check", END: END})
    return g.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    build_graph(); print("graph025 OK")

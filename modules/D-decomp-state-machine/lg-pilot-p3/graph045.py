"""04.5 最终复核带环图 (反方 reviewer 模式: LLM 判证据支持度, 确定性核引用有效性)。
final-review(LLM) -> regime-check(确定性) -> gate(确定性, 三层停止)
gate: regime 突变 -> interrupt(等 D); 悬空引用/无引用 -> 环转; 全过 -> PASS。
"""
import json, os, re, time, urllib.request
from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Optional
from langgraph.types import interrupt

MAX_REWORKS = 6
ZERO_PROGRESS_LIMIT = 2
LLM_URL = os.environ.get("LLM_URL", "http://127.0.0.1:8787/v1/chat/completions")
LLM_MODEL = os.environ.get("LLM_MODEL", "qwen3.8-27b-mtp")

class S(TypedDict, total=False):
    goal: str
    chain: str
    conclusions: List[dict]
    reworks: int
    last_fill_delta: int
    zero_progress_count: int
    llm_stop: bool
    fail_items: List[str]
    trace: List[str]
    sources_map: dict          # P7: claim->02 来源谱系 (pipeline 桥接透传)
    unverified_refs: List[str] # P7: 缺执行验证工件的 03 step id
    repair_stage: Optional[str]# P7: 回退边信号; None=无断点; "02"/"03"=目标阶段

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

def _section_markers(chain):
    return set(re.findall(r"^## \[(.+?)\]", chain, re.M))

def _parse_conclusions(raw):
    cons, llm_stop = [], False
    for ln in raw.split("\n"):
        ln = ln.rstrip()
        if not ln.strip(): continue
        p = ln.split("\t")
        if p[0].strip() == "continue" and len(p) >= 2:
            llm_stop = (p[1].strip().lower() == "no")
            continue
        if len(p) >= 4 and p[0].strip() in ("k1", "k2", "k3"):
            refs = [x.strip() for x in p[2].split(",") if x.strip()]
            cons.append({"id": p[0].strip(), "text": p[1].strip(),
                         "refs": refs, "risk": p[3].strip()})
    return cons, llm_stop

def _validate(cons, valid_markers):
    fail, dropped = [], []
    seen = set()
    for c in cons:
        if c["id"] in seen: dropped.append(c["id"])
        seen.add(c["id"])
    missing = [i for i in ("k1", "k2", "k3") if i not in seen]
    if missing: fail.append("a:missing=%s" % missing)
    if dropped: fail.append("b:dup=%s" % dropped)
    dangling = ["%s->%s" % (c["id"], r) for c in cons for r in c["refs"] if r not in valid_markers]
    if dangling: fail.append("c:dangling=%s" % dangling)
    no_ref = [c["id"] for c in cons if not c["refs"]]
    if no_ref: fail.append("d:no_ref=%s" % no_ref)
    no_risk = [c["id"] for c in cons if not c["risk"]]
    if no_risk: fail.append("e:no_risk=%s" % no_risk)
    valid = [c for c in cons if c["id"] not in dropped]
    return valid, sorted(set(dropped) | set(missing)), fail

def _write_artifact(goal, cons):
    os.makedirs("output", exist_ok=True)
    slug = os.environ.get("ARTIFACT_SLUG") or goal[:20].replace(" ", "-")
    path = "output/04.5-finalreview-%s.md" % slug
    ex = open(path).read() if os.path.exists(path) else ""
    secs = []
    for c in cons:
        s = "## [%s]" % c["id"]
        if s not in ex:
            secs.append("%s %s\n- refs: %s\n- risk: %s\n" % (s, c["text"], ", ".join(c["refs"]), c["risk"]))
    if secs:
        mode = "w" if not ex else "a"
        hdr = "# 04.5 Final Review: %s\n\n" % goal if not ex else ""
        open(path, mode).write(hdr + "\n".join(secs))
    return path

def final_review(state):
    goal, reworks = state.get("goal", ""), state.get("reworks", 0)
    chain = state.get("chain", "")
    trace = list(state.get("trace", []))
    fr = sum(1 for t in trace if t.startswith("final-review:"))
    if fr >= 6:
        trace.append("final-review:FUSE-END"); return {"trace": trace}
    fc = os.environ.get("FIXED_CONCLUSIONS", "")
    llm_stop = False
    if fc and (reworks > 0 or os.environ.get("FORCE_FIXED")=="1"):
        cons = []
        for e in fc.split(";"):
            p = e.strip().split("\t")
            if len(p) >= 4:
                cons.append({"id": p[0].strip(), "text": p[1].strip(),
                             "refs": [x.strip() for x in p[2].split(",") if x.strip()],
                             "risk": p[3].strip()})
        trace.append("final-review:fixed reworks=%d" % reworks)
    else:
        if reworks == 0:
            prompt = ("反方复核以下全链工件, 只输出 k1/k2/k3 三条关键结论(不要更多行)。\n"
                      "严格4列TAB分隔, id固定用k1/k2/k3, 每行一条:\n"
                      "k1\t<结论一句话>\t<支持该结论的段落标记,逗号分隔,如§2,§4>\t<风险一句话>\n"
                      "示例: k1\t<把结论压成一句话>\t§2\t<指出证据薄弱处>\n\n"
                      "全链工件:\n" + chain)
        else:
            pf = [t for t in trace if t.startswith("gate:FAIL")]
            fi = pf[-1] if pf else "?"
            prompt = ("反方复核(返工轮, 上轮失败: %s)。只输出 k1/k2/k3 三条, 每条必须引用工件内真实存在的段落标记, 不得悬空。\n"
                      "严格4列TAB分隔, id固定用k1/k2/k3, 每行一条:\n"
                      "k1\t<结论一句话>\t<支持段落标记,逗号分隔,如§2,§4>\t<风险一句话>\n"
                      "示例: k1\t<把结论压成一句话>\t§2\t<指出证据薄弱处>\n"
                      "最后追加: continue\tyes/no\t理由\n\n"
                      "全链工件:\n" % fi + chain)
        raw = llm(prompt, "final-review")
        trace.append("final-review:llm reworks=%d len=%d" % (reworks, len(raw)))
        cons, llm_stop = _parse_conclusions(raw)
    # 注入(仅首轮, 两条路径共用)
    if os.environ.get("INJECT_DANGLING_REF") == "1" and reworks == 0:
        for c in cons:
            if c["id"] == "k1":
                c["refs"] = ["§9"]
        trace.append("final-review:injected-dangling")
    return {"conclusions": cons, "reworks": reworks, "llm_stop": llm_stop, "trace": trace}

def regime_check(state):
    cons = state.get("conclusions", [])
    trace = list(state.get("trace", []))
    valid, dropped, fail = _validate(cons, _section_markers(state.get("chain", "")))
    if dropped: trace.append("regime-check:dropped=%s" % dropped)
    prev = len(state.get("prev_conclusions", []))
    delta = len(valid) - prev if prev > 0 else len(valid)
    zpc = (state.get("zero_progress_count", 0) + 1) if delta <= 0 else 0
    trace.append("regime-check:n=%d fail=%s" % (len(valid), fail))
    _write_artifact(state.get("goal", ""), valid)
    _sl = float(os.environ.get("NODE_SLEEP", "0"))
    if _sl: time.sleep(_sl)
    return {"conclusions": valid, "prev_conclusions": valid, "fail_items": fail,
            "last_fill_delta": delta, "zero_progress_count": zpc, "trace": trace}

def _sw():
    from lg_status import StatusWriter
    return StatusWriter(os.environ.get("GOAL", ""), os.path.join(os.path.dirname(os.path.abspath(__file__)),
        "output", "lg-status-%s.json" % (os.environ.get("ARTIFACT_SLUG") or "main")))

def _repair_stage(state):
    """P7: 04.5 证据链断判定(确定性): missing_source->02 / missing_verification->03。"""
    miss = sorted(c for c, s in (state.get("sources_map") or {}).items() if not s)
    if miss: return "02", "missing_source=%s" % miss
    unv = sorted(state.get("unverified_refs") or [])
    if unv: return "03", "missing_verification=%s" % unv
    return None, None

def gate(state):
    trace = list(state.get("trace", []))
    reworks, fail = state.get("reworks", 0), state.get("fail_items", [])
    llm_stop, zpc = state.get("llm_stop", False), state.get("zero_progress_count", 0)
    if os.environ.get("INJECT_REGIME") == "1":
        trace.append("gate:INTERRUPT regime")
        _sw().update("04.5", "gate", gap_count=0, rework_count=reworks, trace_line="gate:INTERRUPT regime")
        _sw().event("interrupt", "regime 突变/换基判断(不可逆, 等 D)")
        interrupt("regime 突变/换基判断(不可逆, 等 D)")
        return {"trace": trace}
    # P7: 证据链断判定(确定性第四分支, 在 fail 检查前): missing_source->02 / missing_verification->03
    rs, det = _repair_stage(state)
    if rs:
        trace.append("gate:REPAIR %s -> %s" % (det, rs))
        _sw().update("04.5", "gate", trace_line="gate:REPAIR %s->%s" % (det, rs))
        _sw().event("gate_fail_rework", "repair_stage=%s %s" % (rs, det))
        return {"repair_stage": rs, "trace": trace}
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
    _sw().update("04.5", "gate", gap_count=0, rework_count=reworks, trace_line="gate:PASS")
    _sw().event("gate_pass", "reworks=%d" % reworks)
    return {"trace": trace}

def route_after_gate(state):
    t = state.get("trace", [])
    return "final-review" if (t and t[-1].startswith("gate:FAIL")) else END

def build_graph(checkpointer=None):
    g = StateGraph(S)
    g.add_node("final-review", final_review)
    g.add_node("regime-check", regime_check)
    g.add_node("gate", gate)
    g.set_entry_point("final-review")
    g.add_edge("final-review", "regime-check")
    g.add_edge("regime-check", "gate")
    g.add_conditional_edges("gate", route_after_gate, {"final-review": "final-review", END: END})
    return g.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    build_graph(); print("graph045 OK")

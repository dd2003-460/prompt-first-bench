"""P2 图 03: 行动分解带环图 (step-gen → dep-check → gate).
LLM 只在 step-gen; dep-check/gate 确定性。
停止机制三层同 01。
"""
import json, os, time, urllib.request
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langgraph.types import interrupt

MAX_REWORKS = 6
ZERO_PROGRESS_LIMIT = 2

class S(TypedDict, total=False):
    goal: str
    evidence: str
    steps: List[dict]
    reworks: int
    last_fill_delta: int
    zero_progress_count: int
    llm_stop: bool
    fail_items: List[str]
    trace: List[str]

def llm(prompt, tag, max_tokens=2000):
    body = json.dumps({"model":"qwen3.8-27b-mtp","messages":[{"role":"system","content":"你是研究规划助手。严格按要求的格式输出，不要解释。"},{"role":"user","content":prompt}],"max_tokens":max_tokens,"temperature":0}).encode()
    req = urllib.request.Request("http://127.0.0.1:8787/v1/chat/completions",data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=300) as r:
        msg = json.loads(r.read())["choices"][0]["message"]
    c = msg.get("content")
    if c: return c.strip()
    rz = msg.get("reasoning") or ""
    tl = [ln.strip() for ln in rz.splitlines() if "\t" in ln]
    return "\n".join(tl[-8:]) if tl else rz.strip()[-300:]

def _parse_steps(text):
    steps, llm_stop = [], False
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln: continue
        parts = ln.split("\t")
        if parts[0].strip() == "continue" and len(parts)>=2:
            llm_stop = parts[1].strip().lower()=="no"
            continue
        if len(parts)>=6 and parts[0].strip() not in ("id",""):
            sid = parts[0].strip()
            deps = [d.strip() for d in parts[2].split(",") if d.strip()]
            owner = parts[5].strip()
            steps.append({"id":sid,"action":parts[1].strip(),"depends":deps,"output":parts[3].strip(),"accept":parts[4].strip(),"owner":owner})
    return steps, llm_stop

def _validate_steps(steps):
    fail = []
    ids = {s["id"] for s in steps}
    bad_owner = [s["id"] for s in steps if s["owner"] not in ("agent","user")]
    if bad_owner: fail.append(f"b:bad_owner={bad_owner}")
    no_accept = [s["id"] for s in steps if not s["accept"]]
    if no_accept: fail.append(f"c:no_accept={no_accept}")
    dangling = []
    for s in steps:
        for d in s["depends"]:
            if d not in ids: dangling.append(f"{s['id']}->{d}")
    if dangling: fail.append(f"d:dangling={dangling}")
    # Kahn topo sort for cycle detection
    if not dangling:
        indeg = {s["id"]:0 for s in steps}
        adj = {s["id"]:[] for s in steps}
        for s in steps:
            for d in s["depends"]:
                if d in adj: adj[d].append(s["id"]); indeg[s["id"]]+=1
        q = [n for n,v in indeg.items() if v==0]
        cnt = 0
        while q:
            n = q.pop(); cnt+=1
            for m in adj[n]:
                indeg[m]-=1
                if indeg[m]==0: q.append(m)
        if cnt < len(steps): fail.append("a:cycle")
    drop = set(bad_owner)|set(no_accept)|set(d.split("->")[0] for d in dangling)
    valid = [s for s in steps if s["id"] not in drop]
    return valid, sorted(drop), fail

def _write_artifact(goal, steps):
    os.makedirs("output", exist_ok=True)
    slug = os.environ.get("ARTIFACT_SLUG") or goal[:20].replace(" ","-")
    path = f"output/03-actions-{slug}.md"
    ex = open(path).read() if os.path.exists(path) else ""
    secs = []
    for s in steps:
        h = f"## [{s['id']}]"
        if h not in ex: secs.append(f"{h} {s['action']}\n- depends: {', '.join(s['depends'])}\n- output: {s['output']}\n- accept: {s['accept']}\n- owner: {s['owner']}\n")
    if secs:
        mode = "w" if not ex else "a"
        hdr = f"# 03 Actions: {goal}\n\n" if not ex else ""
        open(path, mode).write(hdr + "\n".join(secs))
    return path

def step_gen(state):
    goal, reworks = state.get("goal",""), state.get("reworks",0)
    ev = state.get("evidence", os.environ.get("EVIDENCE","(无)"))
    trace = list(state.get("trace",[]))
    sg = sum(1 for t in trace if t.startswith("step-gen:"))
    if sg >= 6:
        trace.append("step-gen:FUSE-END"); return {"trace":trace}
    fs = os.environ.get("FIXED_STEPS","")
    llm_stop = False
    if fs and (reworks > 0 or os.environ.get("FORCE_FIXED")=="1"):
        steps = []
        for e in fs.split(";"):
            p = e.strip().split("\t")
            if len(p)>=6:
                steps.append({"id":p[0].strip(),"action":p[1].strip(),"depends":[d.strip() for d in p[2].split(",") if d.strip()],"output":p[3].strip(),"accept":p[4].strip(),"owner":p[5].strip()})
        trace.append(f"step-gen:fixed reworks={reworks}")
    else:
        if reworks == 0:
            prompt = f"对目标做行动分解，严格行格式(TAB)：\nid\t动作\t依赖(逗号分隔id或空)\t产出\t验收方式\towner(agent/user)\n\n目标: {goal}\n证据: {ev}"
        else:
            pf = [t for t in trace if t.startswith("gate:FAIL")]
            fi = pf[-1] if pf else "?"
            prompt = f"行动分解(返工,上轮失败:{fi})，严格行格式：\nid\t动作\t依赖(逗号分隔id或空)\t产出\t验收方式\towner(agent/user)\n\n最后追加：\ncontinue\tyes/no\t理由\n\n目标: {goal}\n证据: {ev}"
        raw = llm(prompt,"step-gen")
        trace.append(f"step-gen:llm reworks={reworks} len={len(raw)}")
        steps, llm_stop = _parse_steps(raw)
    # 注入(两条路径共用)
    if os.environ.get("INJECT_BAD_STEP")=="1" and reworks==0 and steps:
        steps.append({"id":"sx","action":"引用不存在的步骤","depends":["s9"],"output":"x","accept":"","owner":"agent"})
        trace.append("step-gen:injected-bad")
    if os.environ.get("INJECT_USER_STEP")=="1":
        steps.append({"id":"su","action":"登录 ego-browser 账号","depends":[],"output":"登录态","accept":"页面显示已登录","owner":"user"})
        trace.append("step-gen:injected-user-step")
    # 生成节点不校验(校验归 dep-check)
    return {"steps":steps,"reworks":reworks,"llm_stop":llm_stop,"trace":trace}

def dep_check(state):
    steps = state.get("steps",[])
    trace = list(state.get("trace",[]))
    valid, dropped, fail = _validate_steps(steps)
    if dropped: trace.append(f"dep-check:dropped={dropped}")
    prev = len(state.get("prev_steps",[]))
    delta = len(valid)-prev if prev>0 else len(valid)
    zpc = (state.get("zero_progress_count",0)+1) if delta<=0 else 0
    trace.append(f"dep-check:n={len(valid)} fail={fail}")
    _write_artifact(state.get("goal",""), valid)
    _sl = float(os.environ.get("NODE_SLEEP","0"))
    if _sl: time.sleep(_sl)
    return {"steps":valid,"prev_steps":valid,"fail_items":fail,"last_fill_delta":delta,"zero_progress_count":zpc,"trace":trace}

def gate(state):
    trace = list(state.get("trace",[]))
    reworks, fail = state.get("reworks",0), state.get("fail_items",[])
    steps, llm_stop, zpc = state.get("steps",[]), state.get("llm_stop",False), state.get("zero_progress_count",0)
    us = [s["id"] for s in steps if s.get("owner")=="user"]
    if us:
        trace.append(f"gate:INTERRUPT user_steps={us}")
        interrupt(f"user 步骤需确认: {us}")
        return {"trace":trace}
    if fail:
        if llm_stop: trace.append("gate:END-STOP reason=llm-stop"); return {"trace":trace}
        if zpc >= ZERO_PROGRESS_LIMIT: trace.append("gate:END-STOP reason=zero-progress"); return {"trace":trace}
        if reworks >= MAX_REWORKS: trace.append("gate:END-CAP"); return {"trace":trace}
        trace.append(f"gate:FAIL items={fail} reworks={reworks}")
        return {"reworks":reworks+1,"trace":trace}
    trace.append("gate:PASS")
    return {"trace":trace}

def route_after_gate(state):
    t = state.get("trace",[])
    return "step-gen" if (t and t[-1].startswith("gate:FAIL")) else END

def build_graph(checkpointer=None):
    g = StateGraph(S)
    g.add_node("step-gen", step_gen)
    g.add_node("dep-check", dep_check)
    g.add_node("gate", gate)
    g.set_entry_point("step-gen")
    g.add_edge("step-gen","dep-check")
    g.add_edge("dep-check","gate")
    g.add_conditional_edges("gate", route_after_gate, {"step-gen":"step-gen",END:END})
    return g.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    build_graph(); print("graph03 OK")

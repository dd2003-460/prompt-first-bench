"""P2 图 03: 行动分解带环图 (step-gen → dep-check → gate).
LLM 只在 step-gen; dep-check/gate 确定性。
停止机制三层同 01。
"""
import json, os, re, time, urllib.request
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
    challenges: List[dict]
    locked: List[dict]      # 未被质疑的步骤, 定向rework时锁定原样保留
    rewrite_ids: List[str]  # 本轮需重写的步骤id
    expected_ids: List[str] # 定向rework后被质疑id, dep-check执法target-lost(消费后清)
    trace: List[str]

def llm(prompt, tag, max_tokens=2000, model=None):
    m = model or os.environ.get("MODEL") or "qwen3.8-27b-mtp"
    body = json.dumps({"model":m,"messages":[{"role":"system","content":"你是研究规划助手。严格按要求的格式输出，不要解释。"},{"role":"user","content":prompt}],"max_tokens":max_tokens,"temperature":0}).encode()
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

def _looks_no_defect(raw):
    """识别'无缺陷'真阴性散文, 用于格式漂移时区分跳过 vs 重排。"""
    neg = ("无缺陷","没有缺陷","未发现","无明显","无问题","合格","通过审查","无需返工","no defects","no issues")
    if not any(n in raw for n in neg): return False
    stripped = raw
    for n in neg: stripped = stripped.replace(n, "")
    pos = ("空心","缺失","悬空","环","覆盖","severity","high","medium","违反","错误","不足","遗漏","不一致","未覆盖","拍脑袋","顺序","owner")
    return not any(p in stripped for p in pos)

def _parse_challenges(text, valid_ids):
    """质疑按步骤id定位: 首列必须是产物中真实存在的步骤id。
    散文兜底: 首列不合规则, 从整行扫描首个出现的合法步骤id。"""
    out = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln: continue
        p = [x.strip() for x in ln.split("\t")]
        if len(p) < 4: continue
        sev = p[2].lower()
        if sev not in ("high","medium"): continue
        sid = p[0]
        if sid not in valid_ids:
            cand = re.findall(r"[A-Za-z]{1,2}\d+", p[3] + " " + p[0])
            sid = next((c for c in cand if c in valid_ids), None)
        if sid is None: continue
        out.append({"id":sid,"axis":p[1],"sev":sev,"text":p[3]})
    return out

def _rewrite_targets(chs, steps):
    """被质疑步骤 + 依赖闭包(质疑文本引用的其他步骤id)。"""
    ids = {s["id"] for s in steps}
    targets = set(c["id"] for c in chs if c["id"] in ids)
    for c in chs:
        for m in re.findall(r"[A-Za-z]{1,2}\d+", c["text"]):
            if m in ids: targets.add(m)
    return sorted(targets)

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
    expected_ids = None  # 定向rework时被质疑id, dep-check 执法 target-lost
    if fs and (reworks > 0 or os.environ.get("FORCE_FIXED")=="1"):
        steps = []
        for e in fs.split(";"):
            p = e.strip().split("\t")
            if len(p)>=6:
                steps.append({"id":p[0].strip(),"action":p[1].strip(),"depends":[d.strip() for d in p[2].split(",") if d.strip()],"output":p[3].strip(),"accept":p[4].strip(),"owner":p[5].strip()})
        trace.append(f"step-gen:fixed reworks={reworks}")
    else:
        chs = state.get("challenges",[])
        locked = state.get("locked",[])
        targets = state.get("rewrite_ids",[])
        if reworks == 0:
            prompt = f"对目标做行动分解，严格行格式(TAB)：\nid\t动作\t依赖(逗号分隔id或空)\t产出\t验收方式\towner(agent/user)\n\n目标: {goal}\n证据: {ev}"
            raw = llm(prompt,"step-gen")
            trace.append(f"step-gen:llm reworks={reworks} len={len(raw)}")
            steps, llm_stop = _parse_steps(raw)
        elif locked and targets:
            # 定向 rework: 只重写被质疑步骤, 锁定步骤原样保留
            pf = [t for t in trace if t.startswith("gate:FAIL")]
            fi = pf[-1] if pf else "?"
            lock_lines = "\n".join(
                f"{s['id']}\t{s['action']}\t{','.join(s['depends'])}\t{s['output']}\t{s['accept']}\t{s['owner']}" for s in locked)
            ch_block = "\n质疑者报告的缺陷(逐条修正, 不要回避):\n" + "\n".join(f"- [{c['sev']}] {c['axis']}: {c['text']}" for c in chs) + "\n"
            prompt = f"""行动分解(定向返工轮, 上轮问题:{fi})。
以下步骤已被质疑, 只需重写它们: {targets}
{ch_block}
以下步骤已通过审查, **锁定, 禁止修改或输出**:
{lock_lines}
修正要求: 只输出被质疑步骤的修正版(可增删/改依赖, 但依赖必须指向存在的步骤id, 不得成环); 保留原id, 新步骤用字母+数字id。
严格行格式(TAB分隔, 只输出被质疑步骤的行):
id\t动作\t依赖(逗号分隔id或空)\t产出\t验收方式(客观done判据, 必须从goal/证据推导, 禁止无出处数字)\towner(agent/user)

最后追加一行:
continue\tyes/no\t理由

目标: {goal}
证据: {ev}"""
            raw = llm(prompt,"step-gen")
            trace.append(f"step-gen:targeted reworks={reworks} targets={targets} len={len(raw)}")
            new_steps, llm_stop = _parse_steps(raw)
            kept = [s for s in locked if s["id"] not in {ns["id"] for ns in new_steps}]
            steps = kept + new_steps
            trace.append(f"step-gen:merged kept={[s['id'] for s in kept]} new={[s['id'] for s in new_steps]}")
            expected_ids = list(targets)
        else:
            pf = [t for t in trace if t.startswith("gate:FAIL")]
            fi = pf[-1] if pf else "?"
            ch_block = ""
            if chs:
                ch_block = "\n质疑者报告的缺陷(逐条修正, 不要回避):\n" + "\n".join(f"- [{c['sev']}] {c['axis']}: {c['text']}" for c in chs) + "\n"
            prompt = f"行动分解(返工,上轮失败:{fi})。{ch_block}严格行格式：\nid\t动作\t依赖(逗号分隔id或空)\t产出\t验收方式\towner(agent/user)\n\n最后追加：\ncontinue\tyes/no\t理由\n\n目标: {goal}\n证据: {ev}"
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
    out = {"steps":steps,"reworks":reworks,"llm_stop":llm_stop,"trace":trace}
    if expected_ids: out["expected_ids"] = expected_ids
    return out

def dep_check(state):
    steps = state.get("steps",[])
    trace = list(state.get("trace",[]))
    valid, dropped, fail = _validate_steps(steps)
    if dropped: trace.append(f"dep-check:dropped={dropped}")
    # 定向 rework 观察: 被质疑id未出现在结果中(被删除/合并)。
    # 定向 rework 允许增删步骤, id 消失是合法修正, 只记 trace 不硬 fail。
    # 删除步骤的依赖安全性由 _validate_steps 的悬空依赖检查承担。
    expected = state.get("expected_ids")
    consumed = {"expected_ids":None}
    if expected:
        lost = [i for i in expected if i not in {s["id"] for s in steps}]
        if lost:
            trace.append(f"dep-check:target-absorbed={lost}")
    # 定向 rework 回归校验: 锁定步骤必须原样保留
    locked = state.get("locked",[])
    if locked:
        cur = {s["id"]: s for s in valid}
        regressed = []
        for ls in locked:
            cs = cur.get(ls["id"])
            if cs is None:
                regressed.append(f"{ls['id']}:missing"); continue
            if (cs["action"] != ls["action"] or cs.get("depends") != ls.get("depends")
                    or cs.get("output") != ls.get("output") or cs.get("accept") != ls.get("accept")
                    or cs.get("owner") != ls.get("owner")):
                regressed.append(ls["id"])
        if regressed:
            fail.append(f"h:locked-regressed={regressed}")
            trace.append(f"dep-check:regression={regressed}")
    prev = len(state.get("prev_steps",[]))
    delta = len(valid)-prev if prev>0 else len(valid)
    zpc = (state.get("zero_progress_count",0)+1) if delta<=0 else 0
    # 粒度单调性闸: 仅对**全量重写** rework 生效(locked 为空)。
    # 定向 rework(locked 非空)允许增删被质疑步骤, 步骤数下降是合法修正, 只记 trace;
    # 删除步骤的依赖安全性由 _validate_steps 的悬空依赖检查承担。
    if prev > 0 and len(valid) < prev:
        if state.get("locked"):
            trace.append(f"dep-check:shrink(targeted-ok) {prev}->{len(valid)}")
        else:
            fail.append(f"j:collapse={prev}->{len(valid)}")
            trace.append(f"dep-check:collapse {prev}->{len(valid)}")
    trace.append(f"dep-check:n={len(valid)} fail={fail}")
    _write_artifact(state.get("goal",""), valid)
    _sl = float(os.environ.get("NODE_SLEEP","0"))
    if _sl: time.sleep(_sl)
    return {"steps":valid,"prev_steps":valid,"fail_items":fail,"last_fill_delta":delta,"zero_progress_count":zpc,"trace":trace,**consumed}

def challenge(state):
    """语义质疑节点(纯LLM层, 步骤无层级故无机械层): 攻击性审查, high 严重度并入 fail_items 触发 rework。
    gate 保持纯机械。"""
    goal, steps = state.get("goal",""), state.get("steps",[])
    ev = state.get("evidence", os.environ.get("EVIDENCE","(无)"))
    fail = list(state.get("fail_items",[]))
    trace = list(state.get("trace",[]))
    chs = []
    if not os.environ.get("FIXED_STEPS",""):
        slines = "\n".join(f"{s['id']}\t{s['action']}\tdeps={','.join(s['depends'])}\t产出={s['output']}\t验收={s['accept']}\towner={s['owner']}" for s in steps)
        prev = state.get("challenges",[])
        prev_block = ""
        if prev:
            prev_block = "\n上一轮质疑(本轮必须逐条回应: 已修正/仍成立):\n" + "\n".join(f"{c['id']}\t{c['axis']}\t{c['text']}" for c in prev) + "\n"
        raw = llm(f"""你是攻击性审查者。你的KPI是找出行动分解的缺陷: 找到缺陷=赢, 漏掉=输。不要客气, 不要补充新步骤, 只攻击。
目标原文: {goal}
证据: {ev}
行动分解产物:
{slines}
{prev_block}
逐条检查以下轴:
1. hollow-acceptance: 验收方式是无出处的拍脑袋判据, 或 goal 的硬约束在验收中消失
2. coverage: 步骤未覆盖 goal 暗示的必要环节(如缺核验/缺证据采集)
3. ordering: 依赖关系与动作逻辑不符(后置步骤依赖了尚未产生的产物)
4. owner-mismatch: 步骤的 owner 与其性质不符(需人工决策却标 agent, 或纯机械却标 user)
输出格式(严格, 每行 TAB 分隔, 首列必须是被质疑步骤的id, 禁止用ch序号):
步骤id\t轴名\tseverity(high/medium)\t缺陷描述(引用具体步骤id和文字, 涉及多个步骤时全部列出)
无缺陷的轴不输出""", "challenge", 1500, model=os.environ.get("CHALLENGER_MODEL") or None)
        if os.environ.get("CHALLENGE_DEBUG"):
            open(f"_challenge_raw_{state.get('reworks',0)}.txt","w").write(raw)
        chs = _parse_challenges(raw, {s["id"] for s in steps})
        if not chs and len(raw) > 80 and not _looks_no_defect(raw):
            raw2 = llm(f"""把以下审查意见整理成规定格式。不增删缺陷条目, 但每条必须判定severity(影响goal达成=high, 其余=medium)。每行TAB分隔, 首列必须是步骤id, 禁止ch序号:
步骤id\t轴名\tseverity(high/medium)\t缺陷描述
{raw[:1200]}""", "challenge-reformat", 1000, model=os.environ.get("CHALLENGER_MODEL") or None)
            if os.environ.get("CHALLENGE_DEBUG"):
                open(f"_challenge_reformat_{state.get('reworks',0)}.txt","w").write(raw2)
            chs = _parse_challenges(raw2, {s["id"] for s in steps})
            trace.append("challenge:reformat")
        highs = [c["id"] for c in chs if c["sev"]=="high"]
        if highs:
            fail.append(f"g:challenge-high={highs}")
        trace.append(f"challenge:llm n={len(chs)} high={highs}")
    # 定向 rework 划分: 被质疑步骤(+依赖闭包)重写, 其余锁定
    targets = _rewrite_targets(chs, steps) if chs else []
    locked = [s for s in steps if s["id"] not in set(targets)]
    trace.append(f"challenge:rewrite={targets} locked={[s['id'] for s in locked]}")
    _sl = float(os.environ.get("NODE_SLEEP","0"))
    if _sl: time.sleep(_sl)
    return {"fail_items":fail,"challenges":chs,"rewrite_ids":targets,"locked":locked,"trace":trace}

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
    g.add_node("challenge", challenge)
    g.add_node("gate", gate)
    g.set_entry_point("step-gen")
    g.add_edge("step-gen","dep-check")
    g.add_edge("dep-check","challenge")
    g.add_edge("challenge","gate")
    g.add_conditional_edges("gate", route_after_gate, {"step-gen":"step-gen",END:END})
    return g.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    build_graph(); print("graph03 OK")

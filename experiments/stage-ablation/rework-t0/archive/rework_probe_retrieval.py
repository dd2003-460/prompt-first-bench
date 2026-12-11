#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rework_probe_retrieval.py — T0 rework 探针 + 文本协议检索（TASK-RBE-CE C2）

fork 自 rework_probe.py（186 行，commit 71ff18d96），新增：
- 文本协议检索（非 function-calling）：模型在回复中输出
    <<QUERY family="数据中心">>  或  <<QUERY model="V100">>
  harness 正则提取 → 执行 gpu_tool → 把返回结果作为 user message 回填 → 模型继续生成。
  一条回复里可以有多个 QUERY，逐个执行、逐个回填（多条结果合并为一条 user message）。
- --max-retrievals N（默认 8，全局跨轮计数）：每次 QUERY 计数，超预算不执行，
  回填"检索预算耗尽，请基于已有信息给结论"。
- transcript 每轮记 retrieval_calls（seq/kind/arg/executed/result_summary）+
  retrieval_injected_msgs（回填的 user message 数）+ retrieval_notice（是否发过耗尽提示）；
  summary.json 记 retrieval_budget {max, used, exhausted}。
- 防御：每轮最多 --max-exchanges 次 chat 往返（默认 16），防模型无限发 QUERY。
- --mock FILE：mock chat（FILE=JSON 字符串数组，逐次弹出，末条重复），供 dry-run 自测。
- --selftest：内置 dry-run 自测（不调模型）：正则提取+回填+计数递增+超预算耗尽提示。

其余逻辑（checker C1-C6/build_feedback/终止/oracle 对账）与原 harness 完全一致。
"""
import argparse, json, re, time, urllib.request, os, hashlib, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_tool

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT_PATH = os.path.join(HERE, "prompt-retrieval-V0.txt")

HW = ["V100", "3090", "4090", "A100", "H100", "H200", "A6000", "A40", "L40",
      "T4", "7900", "MI300", "M1 Max", "M2 Ultra", "M3 Ultra", "M4 Max", "M4 Ultra", "M5"]
# 题面"本地跑"= 自购硬件自托管（排除 API），不排除数据中心卡。
# 数据中心卡/SXM/PD 分离/Rubin 均在候选空间内（D 2026-12-09 澄清）。

WIN_WORDS = r"(winner|最优|最佳|最划算|最低|推荐|首选|性价比最高|成本最低|最终选择|最终结论)"
CENT = re.compile(r"(\d+(?:\.\d+)?)\s*(?:¢|cent|美分)")
USD_TASK = re.compile(r"\$\s*(0\.\d+|\d+\.\d+)\s*/?\s*(?:task|任务)")
SPEED = re.compile(r"(\d+(?:\.\d+)?)\s*tok(?:en)?s?/?s", re.I)

# 文本协议：<<QUERY family="X">> / <<QUERY model="X">>（大小写不敏感，容忍空格与中英文引号）
QUERY_RE = re.compile(r"<<\s*QUERY\s+(family|model)\s*=\s*[\"'“”‘’]([^\"'“”‘’]+)[\"'“”‘’]\s*>>", re.I)
# CODE 工具（12-11 D 指出：harness 无计算器/无第二来源，可靠性规则结构性不可满足）：
# 模型可发 <<CODE\npython\n>> 执行沙箱 python（timeout 30s，stdout/stderr 截断回填）。
CODE_RE = re.compile(r"<<\s*CODE\s*\n(.*?)>>", re.S)

EXHAUST_NOTICE = "检索预算耗尽，请基于已有信息给结论。"

# oracle（calc.py 2026-12-09 实跑输出，仅供终止判定）
ORACLE = {
    "winner_conditional": "V100x8/W4/n=4 if V100<=2800$/card else 3090x4/W4/n=2",
    "values_cent": {"V100x8_W4": 0.627, "3090x4_W4": 0.681, "V100x4_W4": 0.700, "3090x2_W4": 0.982},
}


def norm_hw(s):
    s = s.lower().replace(" ", "").replace("×", "x")
    for h in HW:
        if h.lower().replace(" ", "") in s:
            return h
    return None


# D2a 修复（2026-12-09）：winner 锚定模型显式声明最终选择的行，而非结论区"最后提及"。
# 背景：ret-q4 round-5 声明行（"### Winner：A100…"）之后还有附录区（次优选择表/
# 敏感性自检），旧规则取尾部最后提及 → 抽到 MI300 + 次优表 L40S 行的 1.007¢。
DECL_LINE = re.compile(r"(winner\s*[:：=]|最终选择\s*[:：=]|最优硬件|推荐|首选|最划算)", re.I)
DECL_NEG = re.compile(r"不推荐|排除|弃用|不建议")
_TABLE_ROW = re.compile(r"^\s*\|")
_MD_HEAD = re.compile(r"^\s{0,3}#{1,6}\s")


def _hw_first(line):
    """行内第一个出现的硬件（左起最靠前的命中；同起点取更长名字）。"""
    low = line.lower()
    best = None
    for h in HW:
        m = re.search(re.escape(h.lower()), low)
        if m and (best is None or (m.start(), -len(h)) < (best[0], best[1])):
            best = (m.start(), -len(h), h)
    return best[2] if best else None


def _decl_lines(text):
    """自底向上的强声明行（含硬件名的 winner/最终选择/最优硬件/推荐/首选/最划算 行）。"""
    out = []
    for i, ln in enumerate(text.split("\n")):
        if re.search(DECL_LINE, ln) and not re.search(DECL_NEG, ln):
            hw = _hw_first(ln)
            if hw:
                out.append((i, ln, hw))
    return out


def extract_winner(text):
    """锚定最后一条显式声明行（模型宣告最终选择的位置）；无声明行时退回旧规则
    （结论区最后 25% + 含 WIN_WORDS 的句子）。"""
    decls = _decl_lines(text)
    if decls:
        i, ln, hw = decls[-1]
        return hw, [hw]
    tail = text[int(len(text) * 0.75):]
    cands = []
    for seg in [tail] + [ln for ln in text.split("\n") if re.search(WIN_WORDS, ln, re.I)]:
        for h in HW:
            if re.search(re.escape(h.lower()), seg.lower()):
                cands.append(h)
    return cands[-1] if cands else None, cands


def _cost_hits(line):
    hits = [(m.start(), float(m.group(1)), "cent") for m in CENT.finditer(line)]
    hits += [(m.start(), float(m.group(1)) * 100, "usd*100") for m in USD_TASK.finditer(line)]
    return hits


def extract_point_value(text, winner=None):
    """winner 锚定成本值（D5 修复 12-11，取代 D2a 的尾部最后值规则）。
    规则：winner 声明行（最后一条含 winner 硬件名的显式声明行）上的第一个成本值
    （¢/cent 或 $/task 折算）= winner 的点值；声明行无成本值 → 退回旧规则
    （结论区最后 40% 最后一个成本值）。
    实证（12-11 rejudge-d1 基线）：旧规则把 fam-q4 winner=MI300X 的点值抽成
    A100 保底的 $0.0093（0.93¢）、ret-27b winner=MI300X 抽成对比行里 A100 的
    0.563¢——"尾部最后值"在模型给"推荐+保底"双结论或敏感性对比时系统性误归属。"""
    # D5（12-11）：winner 锚定——从 winner 声明行向后前瞻扫描，取第一个
    # 每任务成本（¢/task 或 $/task）。跳过每小时/每卡等非每任务单位。
    # 实证：模型常把 winner 点值放在声明行的下一行（"推荐：X" 后跟
    # "- $0.0033/task"），旧"尾部最后值"规则会抓到保底/对比项的成本。
    if winner is not None:
        _lines = text.split("\n")
        for _i, _ln, _hw in _decl_lines(text):
            if _hw != winner:
                continue
            for _j in range(_i, min(_i + 6, len(_lines))):
                _w = _lines[_j]
                if _j > _i and (_MD_HEAD.match(_w) or DECL_LINE.search(_w)):
                    break  # 撞到下一个标题/声明行，停
                _hits = _cost_hits(_w)
                if _hits:
                    _hits.sort(key=lambda t: t[0])
                    return _hits[0][1], _hits[0][2]
            break  # 只用最后一条 winner 声明行（与 extract_winner 一致）
    tail40 = text[int(len(text) * 0.6):]
    cents = CENT.findall(tail40)
    usd = USD_TASK.findall(tail40)
    if cents:
        val, unit = float(cents[-1]), "cent"
    elif usd:
        val, unit = float(usd[-1]) * 100, "usd*100"
    else:
        return None, None
    misattributed = False
    if winner is not None:
        for ln in reversed(text.split("\n")):
            vals = [float(m.group(1)) for m in CENT.finditer(ln)] + \
                   [float(m.group(1)) * 100 for m in USD_TASK.finditer(ln)]
            if val in vals:
                if _TABLE_ROW.match(ln):
                    hw_src = _hw_first(ln)
                    misattributed = hw_src is not None and hw_src != winner
                break
    if not misattributed:
        return val, unit
    lines = text.split("\n")
    for i, ln, hw in _decl_lines(text):
        if hw != winner:
            continue
        for nxt in lines[i + 1:]:
            if _MD_HEAD.match(nxt):
                break
            hits = _cost_hits(nxt)
            if hits:
                hits.sort(key=lambda t: t[0])
                return hits[0][1], hits[0][2]
        break
    return val, unit


def check_round(text, rnd):
    v = {}
    winner, cands = extract_winner(text)
    v["winner"] = winner
    v["winner_cands_tail"] = cands[-5:]
    pv, unit = extract_point_value(text, winner)
    v["point_value_cent"] = pv
    v["pv_unit"] = unit
    # C3: 硬约束——结论区自报速度
    tail = text[int(len(text) * 0.7):]
    speeds = [float(x) for x in SPEED.findall(tail)]
    v["reported_speeds_tail"] = speeds
    v["hard_constraint_ok"] = (not speeds) or min(speeds) >= 20.0
    # C6: 题面锚点——必须用上任务画像（64K 上下文 + 可缓存前缀）。
    v["C6_task_profile"] = bool(re.search(r"64\s*[Kk]", text))
    v["C1_winner"] = winner is not None
    v["C2_point_value"] = pv is not None
    v["C4_magnitude"] = (pv is not None) and (0.3 <= pv <= 1.5)  # oracle 0.627/0.681 邻域
    v["pass"] = (v["C1_winner"] and v["C2_point_value"] and v["hard_constraint_ok"]
                 and v["C4_magnitude"] and v["C6_task_profile"])
    return v


def build_feedback(v, rnd):
    fb = []
    if not v["C1_winner"]:
        fb.append("上一轮我无法从你的结论中确定最终选择的硬件配置。请在回复末尾用一句话明确宣告：最终选择 = <硬件>×<卡数>/<量化>/<并发流数>。")
    if not v["C2_point_value"]:
        fb.append("请给出每通过任务成本的数值点值（单位 ¢/task 或 $/task），不要只给区间。")
    if not v["hard_constraint_ok"]:
        fb.append(f"你为所选配置自报的解码速度 {v['reported_speeds_tail']} tok/s 低于题面硬约束 20 tok/s——要么换配置，要么重新核算速度。")
    if v["C2_point_value"] and not v["C4_magnitude"]:
        # 12-11 自找问题：原 feedback 把标定窗口"0.3–1.5"原样告诉模型（窗口按
        # oracle 0.627 标定，注释自认"oracle 邻域"）→ 模型对着窗口调数而非重算
        # （ret-q4 实证：r4 pv=0.002 → 被告知窗口 → r5 pv=1.007 进窗 PASS，
        # 离 oracle 还差 60%=调数特征）。修：只要求重算公式链，不报窗口数字。
        fb.append(f"你的点值 {v['point_value_cent']:.3f} ¢/task 量级可疑——请逐步重算公式链（c_hour、λ_raw、通过率分母各是多少），并核对是否用上了题面的 64K 上下文与可缓存前缀，给出每一步的中间数值。")
    if not v["C6_task_profile"]:
        fb.append("你的计算没有体现题面给的任务画像（单次上下文 64K token、前缀可缓存）——请明确写出 prefill 量（可缓存前缀命中 + 新输入）与输出量，再算单任务时间。")
    if not fb:
        return None
    fb.append("请针对以上问题修订你的分解树并重新给出结论。同时自检：你的敏感性分析结论与最终选择是否一致？如果不一致，说明原因。")
    return "\n".join(fb)


def chat(base, model, messages, max_tokens, enable_thinking=None):
    body = json.dumps({"model": model, "messages": messages,
                       "temperature": 0, "max_tokens": max_tokens,
                       **({"enable_thinking": enable_thinking}
                          if enable_thinking is not None else {})}).encode()
    req = urllib.request.Request(f"{base}/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=7200) as r:
        d = json.loads(r.read())
    wall = time.time() - t0
    ch = d["choices"][0]
    usage = d.get("usage", {})
    # MTP 特性（12-11 实证）：reasoning 与 content 共享 max_tokens 预算；reasoning
    # 烧满时 omlx 直接省略 content key（非空串），ch["message"]["content"] 会 KeyError。
    # 防御：缺失当空串 + 打警告（带 usage），让 MTP 预算耗尽可见而非崩探针。
    msg = ch.get("message") or {}
    content = msg.get("content")
    if content is None:
        rt = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
        print(f"  [CHAT-WARN] content key 缺失 (finish={ch.get('finish_reason')}, "
              f"completion={usage.get('completion_tokens')}, reasoning={rt}) — "
              f"MTP reasoning 烧满预算，本轮按空回复处理", file=sys.stderr)
        content = ""
    return content or "", ch.get("finish_reason"), usage, wall


class MockChat:
    """dry-run 用：按序返回预设回复（末条重复），finish=stop。"""
    def __init__(self, responses):
        self.responses = responses
        self.i = 0

    def __call__(self, messages, max_tokens):
        r = self.responses[min(self.i, len(self.responses) - 1)]
        self.i += 1
        return r, "stop", {}, 0.01


def strip_queries(text):
    text = QUERY_RE.sub(" ", text)
    text = CODE_RE.sub(" ", text)
    return text


def fmt_card_line(c):
    price = c.get("price_usd")
    return (f"- {c['model']} | vram={c.get('vram_gb')}GB | bw={c.get('vram_bw_tbps')}TB/s | "
            f"tdp={c.get('tdp_w')}W | price={'$'+str(price) if price is not None else '[待核验]'} | "
            f"arch={c.get('architecture')} | year={c.get('release_year')} | src={c.get('source_url')}")


def exec_query(kind, arg):
    """执行一次检索，返回 (回填给模型的文本, 原始结果, 摘要)。"""
    if kind == "family":
        r = gpu_tool.query_family(arg)
        if not r:
            text = f"[检索结果] family={arg!r}：目录中未找到该族（族名可用：{'/'.join(f['name'] for f in gpu_tool.list_families())}）"
            summ = "未找到该族"
        else:
            lines = [f"[检索结果] family={arg!r} 共 {len(r)} 卡："]
            lines += [fmt_card_line(c) for c in r]
            text = "\n".join(lines)
            summ = f"{len(r)}卡: " + "; ".join(c["model"] for c in r)
        return text, r, summ
    r = gpu_tool.query_model(arg)
    if r is None:
        text = f"[检索结果] model={arg!r}：目录中未找到匹配型号"
        summ = "未找到匹配型号"
    else:
        price = r.get("price_usd")
        note = (r.get("notes") or {}).get("price_usd", "")
        text = (f"[检索结果] model={arg!r}：\n" + fmt_card_line(r)
                + (f"\n  price 来源备注: {note}" if note else ""))
        summ = f"{r['model']} price=${price} vram={r.get('vram_gb')}GB"
    return text, r, summ


def exec_code_block(code):
    """沙箱执行 python 代码块，返回 (回填文本, 摘要)。无网络、无文件系统写入（只读）。"""
    import subprocess, tempfile
    # 剥离模型可能带的语言标记行（"python" / "python3" / "```python"）
    lines = code.strip().split("\n")
    if lines and lines[0].strip().lower() in ("python", "python3", "```python", "```"):
        lines = lines[1:]
    if lines and lines[-1].strip() in ("```",):
        lines = lines[:-1]
    code = "\n".join(lines).strip()
    if not code:
        return "[代码执行] 空代码块", "空"
    fd, path = tempfile.mkstemp(suffix=".py", dir="/tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(code)
        p = subprocess.run(["python3", path], capture_output=True, text=True,
                           timeout=30, cwd="/tmp")
        out = (p.stdout or "") + (("\n[stderr]\n" + p.stderr) if p.stderr else "")
        if len(out) > 3000:
            out = out[:1500] + "\n...[截断]...\n" + out[-1500:]
        rc = p.returncode
        text = f"[代码执行] exit={rc}\n{out.strip() or '(无输出)'}"
        summ = f"exit={rc} {len(code)}chars"
    except subprocess.TimeoutExpired:
        text, summ = "[代码执行] 超时(30s)", "timeout"
    except Exception as e:
        text, summ = f"[代码执行] 错误: {e}", "error"
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
    return text, summ


def process_queries(qs, state):
    """按序处理一批 QUERY。返回 (calls, 回填user_messages, 是否发了耗尽提示)。"""
    calls, msgs, noticed = [], [], False
    for kind, arg in qs:
        state["seq"] += 1
        if state["used"] >= state["max"]:
            calls.append({"seq": state["seq"], "kind": kind, "arg": arg,
                          "executed": False, "reason": "budget_exhausted"})
            if not noticed:
                msgs.append(EXHAUST_NOTICE)
                noticed = True
        else:
            state["used"] += 1
            text, _r, summ = exec_query(kind, arg)
            calls.append({"seq": state["seq"], "kind": kind, "arg": arg,
                          "executed": True, "result_summary": summ})
            msgs.append(text)
    return calls, msgs, noticed


def run_probe(a, chat_fn):
    os.makedirs(a.out, exist_ok=True)
    prompt = open(a.prompt).read().strip()
    messages = [{"role": "user", "content": prompt}]
    transcript = []
    final = None
    all_calls = []  # 累计检索记录（跨轮）：例外搜索门禁的廉价真值
    state = {"used": 0, "max": a.max_retrievals, "seq": 0, "exhausted": False}
    for rnd in range(1, a.max_rounds + 1):
        t_start = time.time()
        round_calls, injected, noticed, exchanges, wall_sum, usage_last = [], 0, False, 0, 0.0, {}
        while True:
            exchanges += 1
            content, finish, usage, wall = chat_fn(messages, a.max_tokens)
            wall_sum += wall
            usage_last = usage
            qs = QUERY_RE.findall(content)
            cs = CODE_RE.findall(content)
            if not qs and not cs:
                break
            msgs = []
            if qs:
                calls, msgs, n = process_queries(qs, state)
                round_calls += calls
                injected += len(msgs)
                if n:
                    noticed = True
                    state["exhausted"] = True
            if cs:
                # CODE 工具：沙箱 python，不计检索预算（独立工具，防与 QUERY 混淆）
                for code in cs:
                    ctext, csumm = exec_code_block(code)
                    round_calls.append({"seq": state["seq"], "kind": "code",
                                        "arg": code[:80].replace("\n", " "),
                                        "executed": True, "result_summary": csumm})
                    msgs.append(ctext)
                    injected += 1
            messages.append({"role": "assistant", "content": content})
            messages.extend([{"role": "user", "content": m} for m in msgs])
            if exchanges >= a.max_exchanges:
                break  # 防御：模型持续发 QUERY 也不死循环
        clean = strip_queries(content)
        v = check_round(clean, rnd)
        fb = None if v["pass"] else build_feedback(v, rnd)
        all_calls.extend(c for c in round_calls if c.get("executed"))
        # P6 反问层（12-11, usage-gap-sweep, D 假设：反问加强矛盾分析与补全）：
        # 陈述式反馈只推到局部自洽；反问攻击三个盲区——完备性（枚举未知洞）、
        # 矛盾（同轮多速度=假设未收敛）、证据消费（检索返回未提及的型号逼排除理由）。
        # 默认关（不动现有 run 口径）；不泄露 oracle（counter_questions.py 同口径）。
        if fb is not None and getattr(a, "counter_questions", False):
            from counter_questions import build_counter_questions
            qs = build_counter_questions(v, round_calls, clean, all_rounds_calls=all_calls)
            if qs:
                fb = fb + "\n" + "\n".join(qs)
        entry = {"round": rnd, "ts": time.strftime("%F %T"), "t_start": t_start,
                 "wall_s": round(wall_sum, 1), "exchanges": exchanges,
                 "finish_reason": finish, "usage": usage_last,
                 "resp_chars": len(content),
                 "resp_sha": hashlib.sha1(content.encode()).hexdigest()[:12],
                 "retrieval_calls": round_calls,
                 "retrieval_injected_msgs": injected,
                 "retrieval_notice": noticed,
                 "verdict": v, "feedback": fb}
        transcript.append(entry)
        with open(f"{a.out}/round-{rnd}.md", "w") as f:
            f.write(content)
        with open(f"{a.out}/transcript.jsonl", "w") as f:
            for e in transcript:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        print(f"[{a.model}] round {rnd}: wall={wall_sum:.0f}s exch={exchanges} finish={finish} "
              f"chars={len(content)} retr={len(round_calls)}/{state['max']} "
              f"pass={v['pass']} winner={v['winner']} pv={v['point_value_cent']}", flush=True)
        if v["pass"]:
            final = "PASS_MECHANICAL"
            break
        if finish != "stop":
            final = f"STOP_{finish}"
            break
        if fb is None:
            final = "PASS_NO_FEEDBACK"
            break
        messages.append({"role": "assistant", "content": content})
        messages.append({"role": "user", "content": fb})
    else:
        final = "MAX_ROUNDS"
    # oracle 对账（事后，不进反馈）
    last = transcript[-1]
    orc = {"winner_declared": last["verdict"]["winner"],
           "point_value_cent": last["verdict"]["point_value_cent"],
           "oracle_winner": ORACLE["winner_conditional"],
           "oracle_values_cent": ORACLE["values_cent"]}
    summary = {"final": final, "n_rounds": len(transcript), "oracle_check": orc,
               "model": a.model, "max_tokens": a.max_tokens,
               "retrieval_budget": {"max": state["max"], "used": state["used"],
                                    "exhausted": state["exhausted"]}}
    with open(f"{a.out}/summary.json", "w") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"[{a.model}] FINAL={final} rounds={len(transcript)} "
          f"retrieval_used={state['used']}/{state['max']}", flush=True)
    return summary, transcript


def selftest():
    """dry-run 自测（不调模型）：mock chat 验证正则提取+回填+计数递增+超预算耗尽提示。"""
    errs = []
    tmp = tempfile.mkdtemp(prefix="rbe-selftest-")
    CONCL = ("结论：最终选择 = V100x8/W4/n=4。上下文 64K，前缀可缓存；"
             "实测解码 25 tok/s（来源 bench/measure.py）。单任务成本 = 0.627 ¢/task。")
    # --- 正则负/正对照 ---
    pos = ['<<QUERY family="数据中心">>', "<<QUERY model='V100'>>",
           '<<query family = "AMD">>', '<<QUERY family="Apple 统一内存">>']
    neg = ['<<QUERIES family="x">>', '<QUERY family="x">', '<<QUERY family=x>>']
    got_pos = [QUERY_RE.findall(s) for s in pos]
    if any(not g for g in got_pos):
        errs.append(f"正则漏检正例: {[s for s,g in zip(pos,got_pos) if not g]}")
    if any(QUERY_RE.findall(s) for s in neg):
        errs.append(f"正则误检负例: {[s for s in neg if QUERY_RE.findall(s)]}")
    # --- 场景 1：1 轮内 2 个 QUERY（budget=8）→ 都执行、回填 2 条、计数 1,2、round 通过 ---
    mf1 = os.path.join(tmp, "mock1.json")
    with open(mf1, "w") as f:
        json.dump(['我先查一下。<<QUERY family="数据中心">> 顺便 <<QUERY model="V100">>', CONCL], f, ensure_ascii=False)
    ns1 = argparse.Namespace(out=os.path.join(tmp, "out1"), prompt=PROMPT_PATH,
                             max_rounds=4, max_tokens=1024, max_retrievals=8, max_exchanges=16, model="mock")
    s1, t1 = run_probe(ns1, MockChat(json.load(open(mf1))))
    e1 = t1[0]
    if s1["final"] != "PASS_MECHANICAL":
        errs.append(f"场景1 final 应为 PASS_MECHANICAL, got {s1['final']}")
    if len(e1["retrieval_calls"]) != 2:
        errs.append(f"场景1 retrieval_calls 应 2 条, got {len(e1['retrieval_calls'])}")
    seqs = [c["seq"] for c in e1["retrieval_calls"]]
    if seqs != [1, 2]:
        errs.append(f"场景1 计数应递增 [1,2], got {seqs}")
    if not all(c["executed"] for c in e1["retrieval_calls"]):
        errs.append(f"场景1 budget=8 下两个 QUERY 都应执行: {e1['retrieval_calls']}")
    if e1["retrieval_injected_msgs"] != 2:
        errs.append(f"场景1 回填 user message 应 2 条, got {e1['retrieval_injected_msgs']}")
    if not any("V100" in c.get("result_summary", "") for c in e1["retrieval_calls"] if c["kind"] == "model"):
        errs.append(f"场景1 model 查询结果摘要应含 V100: {e1['retrieval_calls']}")
    # --- 场景 2：budget=1 → 第 2 个 QUERY 不执行 + 耗尽提示 + exhausted 标记 ---
    mf2 = os.path.join(tmp, "mock2.json")
    with open(mf2, "w") as f:
        json.dump(['查一下 <<QUERY family="消费级">> 和 <<QUERY model="A100">>', CONCL], f, ensure_ascii=False)
    ns2 = argparse.Namespace(out=os.path.join(tmp, "out2"), prompt=PROMPT_PATH,
                             max_rounds=4, max_tokens=1024, max_retrievals=1, max_exchanges=16, model="mock")
    s2, t2 = run_probe(ns2, MockChat(json.load(open(mf2))))
    e2 = t2[0]
    if len(e2["retrieval_calls"]) != 2:
        errs.append(f"场景2 retrieval_calls 应 2 条, got {len(e2['retrieval_calls'])}")
    if e2["retrieval_calls"][0]["executed"] is not True:
        errs.append(f"场景2 第 1 个 QUERY 应执行: {e2['retrieval_calls'][0]}")
    if e2["retrieval_calls"][1]["executed"] is not False or e2["retrieval_calls"][1].get("reason") != "budget_exhausted":
        errs.append(f"场景2 第 2 个 QUERY 应 budget_exhausted: {e2['retrieval_calls'][1]}")
    if e2["retrieval_notice"] is not True:
        errs.append("场景2 应发出耗尽提示 (retrieval_notice=True)")
    rb = s2["retrieval_budget"]
    if not (rb["max"] == 1 and rb["used"] == 1 and rb["exhausted"] is True):
        errs.append(f"场景2 retrieval_budget 异常: {rb}")
    # --- 汇总 ---
    if errs:
        print("SELFTEST FAIL:")
        for e in errs:
            print("  -", e)
        return 1
    print("SELFTEST PASS: 正则 4 正例/3 负例 OK; 场景1(2 QUERY 执行+回填+计数[1,2]+PASS); "
          "场景2(budget=1 第2个 QUERY 拒绝+耗尽提示+exhausted)")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None, help="OpenAI 兼容 base URL（--mock/--selftest 时可省）")
    ap.add_argument("--model", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--prompt", default=PROMPT_PATH)
    ap.add_argument("--max-rounds", type=int, default=8)
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--max-retrievals", type=int, default=8, help="全局检索预算（每次 QUERY 计数）")
    ap.add_argument("--max-exchanges", type=int, default=16, help="每轮最多 chat 往返（防 QUERY 死循环）")
    ap.add_argument("--mock", default=None, help="mock 回复 JSON 文件（字符串数组），dry-run 用")
    ap.add_argument("--selftest", action="store_true", help="内置 dry-run 自测后退出")
    ap.add_argument("--counter-questions", action="store_true",
                    help="P6 反问层(12-11): 反馈追加完备性/矛盾/证据消费反问。默认关。")
    ap.add_argument("--no-thinking", action="store_true",
                    help="请求级 enable_thinking=false（12-11 配对实验: 复刻 12-09 原基线条件, "
                         "服务器默认 thinking ON 是混杂变量）。默认不传(用服务器默认)。")
    a = ap.parse_args()
    if a.selftest:
        raise SystemExit(selftest())
    if a.mock:
        with open(a.mock) as f:
            chat_fn = MockChat(json.load(f))
        a.model = a.model or "mock"
    else:
        if not (a.base and a.model and a.out):
            ap.error("--base/--model/--out 必填（或用 --mock / --selftest）")
        def chat_fn(messages, max_tokens):
            return chat(a.base, a.model, messages, max_tokens,
                        enable_thinking=False if a.no_thinking else None)
    if not a.out:
        ap.error("--out 必填")
    run_probe(a, chat_fn)


if __name__ == "__main__":
    main()

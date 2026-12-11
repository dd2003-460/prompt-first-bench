#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rework_probe.py — T0 rework 循环探针

D 2026-12-09 指令：不专门测试，直接给"27-35B 本地部署选性价比最高硬件"的题，
接带 rework 的 harness 一直跑，看会话过程和结果。不要求格式。

设计：
- 题面 = prompt-V0.txt（27b 网格同款，C9-plain 开放版，无硬件清单）
- 每轮输出过机械 checker（不喂答案）：
    C1 winner 宣告可解析（结论句里能认出硬件配置）
    C2 有点值（¢/task 或 $/task）
    C3 硬约束：若自报所选配置 decode 速度，须 ≥20 tok/s
    C4 点值量级在 [0.05, 20] ¢/task
- rework 反馈 = 只报失败项 + 自检提问（不泄露 oracle 答案）
- 终止：全过 / 8 轮 / 模型 finish_reason 非 stop
- 全程落盘：transcript.jsonl（每轮 req 摘要 + resp + usage + verdict + feedback）

oracle 仅供终止判定与事后对账（winner 表 + 点值），不进反馈。
"""
import argparse, json, re, time, urllib.request, os, hashlib, sys

PROMPT_PATH = "/Users/a1-6/Desktop/workspace/pfb/bench/rubric-v3/ablation/prompt-V0.txt"

HW = ["V100", "3090", "4090", "A100", "H100", "H200", "A6000", "A40", "L40",
      "T4", "7900", "MI300", "M1 Max", "M2 Ultra", "M3 Ultra", "M4 Max", "M4 Ultra", "M5"]
# 题面"本地跑"= 自购硬件自托管（排除 API），不排除数据中心卡。
# 数据中心卡/SXM/PD 分离/Rubin 均在候选空间内（D 2026-12-09 澄清）。
# 早期版本曾有 LOCAL_OK 白名单 + DATA_CENTER 黑名单，均已移除——
# 黑名单把 oracle winner (V100) 排除出局了；白名单同样武断（Rubin/MI300X 等合法候选不在表内）。

WIN_WORDS = r"(winner|最优|最佳|最划算|最低|推荐|首选|性价比最高|成本最低|最终选择|最终结论)"
CENT = re.compile(r"(\d+(?:\.\d+)?)\s*(?:¢|cent|美分)")
USD_TASK = re.compile(r"\$\s*(0\.\d+|\d+\.\d+)\s*/?\s*(?:task|任务)")
SPEED = re.compile(r"(\d+(?:\.\d+)?)\s*tok(?:en)?s?/?s", re.I)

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
    # 开卷题面只给了 64K + 前缀可缓存，没给 90:9:1（那是封闭版参数，不得串入）。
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
        fb.append(f"你的点值 {v['point_value_cent']:.3f} ¢/task 偏离摊销+电费+故障成本除以吞吐的合理量级（该题面下应在 0.3–1.5 ¢/task），请逐步重算公式链（c_hour、λ_raw、通过率分母各是多少），并核对是否用上了题面的 64K 上下文与可缓存前缀。")
    if not v["C6_task_profile"]:
        fb.append("你的计算没有体现题面给的任务画像（单次上下文 64K token、前缀可缓存）——请明确写出 prefill 量（可缓存前缀命中 + 新输入）与输出量，再算单任务时间。")
    if not fb:
        return None
    fb.append("请针对以上问题修订你的分解树并重新给出结论。同时自检：你的敏感性分析结论与最终选择是否一致？如果不一致，说明原因。")
    return "\n".join(fb)


def chat(base, model, messages, max_tokens):
    body = json.dumps({"model": model, "messages": messages,
                       "temperature": 0, "max_tokens": max_tokens}).encode()
    req = urllib.request.Request(f"{base}/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=7200) as r:
        d = json.loads(r.read())
    wall = time.time() - t0
    ch = d["choices"][0]
    usage = d.get("usage", {})
    # MTP 特性（12-11 实证）：reasoning 与 content 共享 max_tokens；烧满时 omlx
    # 省略 content key → 防御当空串 + 警告（同 rework_probe_retrieval.py）。
    msg = ch.get("message") or {}
    content = msg.get("content")
    if content is None:
        rt = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
        print(f"  [CHAT-WARN] content key 缺失 (finish={ch.get('finish_reason')}, "
              f"completion={usage.get('completion_tokens')}, reasoning={rt})", file=sys.stderr)
        content = ""
    return content or "", ch.get("finish_reason"), usage, wall


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-rounds", type=int, default=8)
    ap.add_argument("--max-tokens", type=int, default=16384)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    prompt = open(PROMPT_PATH).read().strip()
    messages = [{"role": "user", "content": prompt}]
    transcript = []
    final = None
    for rnd in range(1, a.max_rounds + 1):
        t_start = time.time()
        content, finish, usage, wall = chat(a.base, a.model, messages, a.max_tokens)
        v = check_round(content, rnd)
        fb = None if v["pass"] else build_feedback(v, rnd)
        entry = {"round": rnd, "ts": time.strftime("%F %T"), "t_start": t_start,
                 "wall_s": round(wall, 1), "finish_reason": finish,
                 "usage": usage, "resp_chars": len(content),
                 "resp_sha": hashlib.sha1(content.encode()).hexdigest()[:12],
                 "verdict": v, "feedback": fb}
        transcript.append(entry)
        with open(f"{a.out}/round-{rnd}.md", "w") as f:
            f.write(content)
        with open(f"{a.out}/transcript.jsonl", "w") as f:
            for e in transcript:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        print(f"[{a.model}] round {rnd}: wall={wall:.0f}s finish={finish} "
              f"chars={len(content)} pass={v['pass']} winner={v['winner']} pv={v['point_value_cent']}", flush=True)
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
    with open(f"{a.out}/summary.json", "w") as f:
        json.dump({"final": final, "n_rounds": len(transcript), "oracle_check": orc,
                   "model": a.model, "max_tokens": a.max_tokens}, f, ensure_ascii=False, indent=1)
    print(f"[{a.model}] FINAL={final} rounds={len(transcript)}", flush=True)


if __name__ == "__main__":
    main()

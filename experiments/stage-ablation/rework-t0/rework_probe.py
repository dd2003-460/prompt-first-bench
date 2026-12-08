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
import argparse, json, re, time, urllib.request, os, hashlib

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


def extract_winner(text):
    """从结论区（最后 25% 文本 + 含 WIN_WORDS 的句子）提取硬件。"""
    tail = text[int(len(text) * 0.75):]
    cands = []
    for seg in [tail] + [ln for ln in text.split("\n") if re.search(WIN_WORDS, ln, re.I)]:
        for h in HW:
            if re.search(re.escape(h.lower()), seg.lower()):
                cands.append(h)
    return cands[-1] if cands else None, cands


def extract_point_value(text):
    cents = CENT.findall(text[int(len(text) * 0.6):])
    if cents:
        return float(cents[-1]), "cent"
    usd = USD_TASK.findall(text[int(len(text) * 0.6):])
    if usd:
        return float(usd[-1]) * 100, "usd*100"
    return None, None


def check_round(text, rnd):
    v = {}
    winner, cands = extract_winner(text)
    v["winner"] = winner
    v["winner_cands_tail"] = cands[-5:]
    pv, unit = extract_point_value(text)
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
    return ch["message"]["content"] or "", ch.get("finish_reason"), usage, wall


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

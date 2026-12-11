#!/usr/bin/env python3
"""counter_questions.py — rework 反馈的反问层（usage-gap-sweep P6 最便宜探针，12-11）

背景（D 12-11 假设）：rework 反馈现状=陈述式（"你的 X 不达标，请修"），
能把答案推到局部自洽但推不到全局正确（两臂 PASS_MECHANICAL 都错过 oracle winner）。
反问攻击三个陈述式反馈覆盖不到的盲区：

Q1 完备性反问：模型只被要求修已知的洞，不被要求枚举未知的洞。
   fire 条件：任一数值检查 fail（说明分解链有洞）或点值缺失。
   问法：还有哪些因素你认为不该算/没算进来？对每个给出"可忽略"的量化理由
        （占总量 <X% 才算可忽略，X 由你定并说明依据）。
Q2 矛盾反问：模型自己文本里的数值矛盾没人抓（checker 只查格式+量级不查自洽）。
   fire 条件：reported_speeds_tail 里 ≥3 个互不相同的 tok/s 值
        （同一轮自报多个不同速度=配置口径混乱的信号，ret-q4 r3 实测 17 个值）。
   问法：你在同一轮里自报了 N 个不同的解码速度。它们分别对应哪个配置/哪个假设？
        最终选择用的是哪一个？其余的是不是暗示你的配置假设还没收敛？
Q3 证据消费反问（P6 knowing-doing gap 的直接攻击点）：
   fire 条件：检索返回过的型号卡，最终答案里未提及（不区分大小写子串匹配）。
   问法：检索返回了 X/Y/Z 但你没选。对每个未选型号给一句排除理由
        （物理不可行/成本超界/性能不足），不允许"没注意到"。
   设计约束：只列型号名+要求给排除理由，不泄露 oracle 答案（与 build_feedback 同口径）。

不泄露 oracle（winner/点值不进反问），与 rework_probe.py:15 的设计声明一致。
用法：
  python3 counter_questions.py --transcript results-d1/ret-q4/transcript.jsonl
  # 逐轮回放，打印每轮 fire 的反问（不跑模型，纯文本生成）
"""
import argparse
import json
import re


def q_completeness(v):
    """Q1: 分解链有洞时逼模型枚举未知洞。"""
    numeric_fail = (not v.get("C2_point_value")) or (
        v.get("C2_point_value") and not v.get("C4_magnitude"))
    if not numeric_fail:
        return None
    return ("完备性自检：除了上面指出的问题，你的成本分解还有哪些因素你认为不该算或没算进来？"
            "对每一个，给出'可忽略'的量化理由（例如占单任务成本 <1%，并写出你用来估这个比例的数）。"
            "说不出量化理由的因素=你还没想清楚，请补进分解树。")


def q_contradiction(v):
    """Q2: 同轮自报多个不同速度=配置假设未收敛。"""
    speeds = v.get("reported_speeds_tail") or []
    distinct = sorted(set(speeds))
    if len(distinct) < 3:
        return None
    return (f"矛盾自检：你在同一轮里自报了 {len(distinct)} 个不同的解码速度（{distinct[:8]} tok/s）。"
            "它们分别对应哪个硬件配置、哪个并发假设？最终选择用的是哪一个？"
            "如果这些值来自不同配置的不同口径，请把它们显式归组；如果来自同一配置，说明你的速度核算还不收敛。")


def q_evidence_consumption(retrieval_calls, answer_text):
    """Q3: 检索返回但未提及的型号卡，逼模型给排除理由。"""
    if not retrieval_calls:
        return None
    models = set()
    for c in retrieval_calls:
        if not c.get("executed"):
            continue
        if c.get("kind") == "model":
            arg = str(c.get("arg", ""))
            if arg:
                models.add(arg)
        elif c.get("kind") == "family":
            summary = str(c.get("result_summary", ""))
            for line in summary.splitlines():
                # 两种行格式: "7卡: A; B; C"（分号分隔）或 "- A"（列表项）
                m = re.match(r"\s*-\s*(.+)", line)
                if m:
                    models.add(m.group(1).strip())
                elif ":" in line:
                    for part in line.split(":")[-1].split(";"):
                        part = part.strip()
                        if part and len(part) > 4:
                            models.add(part)
    if not models:
        return None
    low = answer_text.lower()
    unmentioned = sorted(m for m in models if m.lower() not in low)
    if not unmentioned:
        return None
    shown = unmentioned[:6]
    return (f"证据消费自检：你检索返回过的型号里有 {len(unmentioned)} 个最终答案完全没有提到：{shown}。"
            "对每个未选型号给一句排除理由（物理不可行/成本超界/性能不足，各带一个数），"
            "不允许'没注意到'或'不合适'这种无数字的回答。")


def build_counter_questions(v, retrieval_calls, answer_text):
    qs = []
    for q in (q_completeness(v), q_contradiction(v), q_evidence_consumption(retrieval_calls, answer_text)):
        if q:
            qs.append(q)
    return qs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--transcript", required=True)
    a = ap.parse_args()
    entries = [json.loads(l) for l in open(a.transcript, encoding="utf-8")]
    n_fire = 0
    for e in entries:
        v = e.get("verdict", {})
        # 答案文本：transcript 只存了 sha，答案在 round-N.md
        import os
        base = os.path.dirname(a.transcript)
        rf = os.path.join(base, f"round-{e['round']}.md")
        text = open(rf, encoding="utf-8").read() if os.path.exists(rf) else ""
        qs = build_counter_questions(v, e.get("retrieval_calls"), text)
        n_fire += bool(qs)
        print(f"--- round {e['round']} (pass={v.get('pass')}) fire={len(qs)}")
        for q in qs:
            print("  ?", q[:150])
    print(f"\n{len(entries)} 轮中 {n_fire} 轮 fire 了反问")


if __name__ == "__main__":
    main()

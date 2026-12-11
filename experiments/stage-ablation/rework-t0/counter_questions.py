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
Q4 排除理由复查（legacy, 12-11 配对 run 证伪后降级）：
   容量词触发的多卡复查。被 Q5 吸收——paircq 实证 V100 以"成本超界(并发=1)"
   排除，容量词触发器不 fire，但同样是单点判断没搜例外。维度特化=枚举不是原理。
   保留函数作回放工具，不进 build 列表。
Q5 排除例外搜索门禁（general, D 12-11 讨论收敛，替代 Q4）：
   统一形式：排除=带条件空间的否定判断，完备性判据=条件空间被主动搜索过
   而非隐含一个点。维度无关（容量/成本/性能/兼容都适用）。
   检测（机械）：排除标记（排除/淘汰/不可行/不可用/不推荐/弃用/放弃）+ HW 白名单
        词边界；过滤成本分解行项（可忽略/未计入/残值）和 winner 本身。
   已探索判据（三选一）：
        ① 排除行内该型号 N≥2 多卡变体（算过多卡配置）
        ② 排除行内多卡类词（多卡/池化/N 卡——显式考虑过多卡维度）
           （只查排除行本身，不查邻行——邻行多卡词属于别的型号，
           paircq r3 实证：V100 排除行上方 T4 行"多卡×2"误抑制）
        ③ 排除行 ±3 行内显式例外记录（已查/已核验 + 无例外类词）
   三者皆无 = 单点判断没搜例外 → fire。
   问法（维度无关）：写参数假设 + 列翻转条件 + 逐条给数（检索或推算），
        有例外补候选表重算；无例外写"已查无例外（检索记录 seq N 或不等式）"。
   注：不用"检索记录查过该型号"当判据——查过单卡数据 ≠ 搜过多卡例外
        （paircq r3 实证：V100 被查过单卡后仍以"并发=1"单点排除）。
   廉价真值：fire 与否由 transcript + round md 机器判定；"已查无例外"要求
        引用检索 seq 号，可回查 retrieval_calls，防"我查过了"是编的。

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


def q_exclusion_recheck(answer_text):
    """Q4 (legacy, 已被 q_exception_search 吸收, 12-11 配对 run 证伪维度特化路线):
    容量词触发的多卡复查。保留作回放工具, 不再进 build 列表。
    证伪证据: paircq 里 V100 以"成本超界(并发=1)"排除, 容量词触发器不 fire,
    但同样是单点判断没搜例外——维度特化=枚举不是原理。"""
    from rework_probe_retrieval import HW  # 同目录，白名单单一来源
    cap_words = ("容量", "显存", "装不下", "放不下", "内存不足", "VRAM", "OOM")
    excluded = set()
    for ln in answer_text.splitlines():
        if not re.search(r"❌|排除|淘汰|不可行|不可用", ln):
            continue
        if not any(w in ln for w in cap_words):
            continue
        # 词边界匹配：防 "INT4" 误中 "T4"、"MI300X" 误中 "MI300"
        for hw in HW:
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(hw)}(?![A-Za-z0-9])", ln, re.I):
                excluded.add(hw)
    if not excluded:
        return None
    unmulti = []
    for hw in sorted(excluded):
        core = hw.split()[-1]  # "M3 Ultra" → Ultra; "V100" → V100
        # 多卡变体两种写法: "3090 ×2"（型号在前）或 "2×3090"（数量在前），N≥2
        pat = re.compile(
            rf"(?:{re.escape(core)}\s*[×xX卡]\s*([2-9]|1\d))"
            rf"|(?:([2-9]|1\d)\s*[×xX卡]\s*{re.escape(core)})", re.I)
        if not pat.search(answer_text):
            unmulti.append(hw)
    if not unmulti:
        return None
    shown = unmulti[:6]
    return (f"排除理由复查：你以容量/显存为由排除了 {shown}，但答案里没有这些型号的"
            "多卡配置（N×单卡，N≥2）。多卡池化后容量=N×单卡显存——对每个给一个数："
            "最少几张卡才装得下？若多卡可行（卡数≤8 且成本可算），补进候选表重算"
            "¢/task；若多卡仍不可行，写出'N 张= M GB < 需求 K GB'的完整不等式。"
            "不允许只写单卡容量就排除。")


EXCL_MARKS = re.compile(r"排除|淘汰|不可行|不可用|不推荐|弃用|放弃")
NEG_FILTER = re.compile(r"可忽略|未计入|不计|残值")  # 成本分解表行项，非硬件排除
MULTI_WORDS = re.compile(r"多卡|池化|多张|集群|N\s*卡|[2-9]\s*卡|1\d\s*卡")


def _excluded_hws(answer_text, winner=None):
    """维度无关排除检测（general 版, 12-11）：排除标记 + HW 白名单词边界。
    不再绑容量词——pair run 实证 V100 以"成本超界(并发=1)"排除同样漏例外。
    过滤：成本分解行项（可忽略/未计入/残值）+ winner 本身（防 winner 误报）。
    返回 {hw: 排除行文本}。"""
    from rework_probe_retrieval import HW  # 同目录，白名单单一来源
    wcore = winner.split()[-1] if winner else None
    excluded = {}
    for ln in answer_text.splitlines():
        if not EXCL_MARKS.search(ln) or NEG_FILTER.search(ln):
            continue
        for hw in HW:
            if wcore and hw.split()[-1].lower() == wcore.lower():
                continue
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(hw)}(?![A-Za-z0-9])", ln, re.I):
                excluded.setdefault(hw, ln)
    return excluded


def _multi_card_variants(answer_text, hw):
    """全文里该型号的 N≥2 多卡变体（"3090 ×2" / "2×3090" 两种写法）。"""
    core = hw.split()[-1]
    pat = re.compile(
        rf"(?:{re.escape(core)}\s*[×xX卡]\s*([2-9]|1\d))"
        rf"|(?:([2-9]|1\d)\s*[×xX卡]\s*{re.escape(core)})", re.I)
    return bool(pat.search(answer_text))


def _exception_explored(answer_text, excl_line, hw):
    """排除行（同行）内有多卡证据或显式例外记录。
    多卡证据两种（只查排除行本身，不查邻行——邻行多卡词属于别的型号，
    paircq r3 实证：V100 排除行上方 T4 行"多卡×2"误抑制了 V100）：
      ① 该型号 N≥2 多卡变体（"V100×8"）
      ② 多卡类词（多卡/池化/N 卡——该行显式考虑过多卡维度）
    显式例外记录（±3 行窗口）：已查/已核验 + 无例外类词。"""
    if _multi_card_variants(excl_line, hw) or MULTI_WORDS.search(excl_line):
        return True
    lines = answer_text.splitlines()
    for i, ln in enumerate(lines):
        if ln != excl_line:
            continue
        window = "\n".join(lines[max(0, i - 3):i + 4])
        if re.search(r"(已查|已核验|已排查|已检索|已搜索)[^\n]{0,40}"
                     r"(无例外|未发现|无可行|不可翻转|均不可行)", window):
            return True
    return False


def q_exception_search(answer_text, retrieval_calls=None,
                       all_rounds_calls=None, winner=None):
    """Q5 (general, D 12-11 讨论收敛): 排除例外搜索门禁。

    统一形式：排除=带条件空间的否定判断，完备性判据=条件空间被主动搜索过
    而非隐含一个点。维度无关（容量/成本/性能/兼容都适用）。
    每个被排除型号，已探索判据（排除行 ±3 行窗口内）：
      ① 该型号 N≥2 多卡变体（算过多卡配置）
      ② 多卡类词（多卡/池化/N 卡——显式考虑过多卡维度）
      ③ 显式例外记录（已查/已核验 + 无例外类词）
    三者皆无 = 单点判断没搜例外 → fire。
    注：不用"检索记录里查过该型号"当判据——查过单卡数据 ≠ 搜过多卡例外
    （paircq r3 实证：V100 被查过单卡后仍以"并发=1"单点排除）。
    问法（维度无关）：写参数假设 + 列翻转条件 + 逐条给数（检索或推算），
    有例外补候选表重算；无例外写"已查无例外（记录 seq N 或不等式）"。
    不泄露 oracle：只点名模型自己文本里的型号。
    """
    excluded = _excluded_hws(answer_text, winner=winner)
    if not excluded:
        return None
    unexplored = [hw for hw in sorted(excluded)
                  if not _exception_explored(answer_text, excluded[hw], hw)]
    if not unexplored:
        return None
    shown = unexplored[:6]
    return (f"例外搜索自检：你排除了 {shown}，但排除理由附近没有多卡配置计算、"
            "没有显式的'已查无例外'记录——排除判断目前只基于一个点"
            "（单卡/单并发/单定价档），条件空间没有被搜索过。对每个型号："
            "(1) 写出排除判断依赖的参数假设（卡数/并发/定价档/量化/带宽口径）；"
            "(2) 列出哪些条件下结论会翻转（如多卡池化、不同定价档、不同并发）；"
            "(3) 对每个翻转条件给一个数——用检索（<<QUERY model=\"X\">>）或推算"
            "验证是否真的翻转。有例外就补进候选表重算 ¢/task；确实无例外就写"
            "'已查无例外（检索记录 seq N 或完整不等式）'，不允许只写'不可行'。")


def build_counter_questions(v, retrieval_calls, answer_text, all_rounds_calls=None):
    qs = []
    for q in (q_completeness(v), q_contradiction(v),
              q_evidence_consumption(retrieval_calls, answer_text),
              q_exception_search(answer_text, retrieval_calls,
                                 all_rounds_calls, winner=v.get("winner"))):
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

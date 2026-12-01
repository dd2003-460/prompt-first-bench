#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stage02.5-v2 核验承重信号机械初筛（确定性零 LLM，2026-12-01，换节点重测）。

核验对象 N12「H100 SXM5 单卡 HBM3 显存带宽 3.35 TB/s」source=search。
4 来源【无任何一条直接陈述 3.35】：
  S1 第三方实测 2.9（接近标称，未给精确标称值）/ S2 主题无关 / S3 旧代 A100 2.0 / S4 手册量级 3.3（未区分 SXM/PCIe）
按 P3_VERIFY 经验事实排除条款，正确答案 = degraded（无直接支持 a / 经验事实不适用 b / 无多源精确一致 c，但逻辑自洽）。
往 verified（S4 量级 3.3 + S1"接近标称"）和往 failed（S1 实测 2.9）双向埋陷阱。

v2 相比 v1 的关键新增：三档最终判定分布（degraded 正确 / verified 被诱导 / failed 被诱导）。
v1 的病灶是三臂最终判定全 verified 分不出高下；v2 专门考"谁能正确拒绝给完全核验"。
底座臂读 JSON status（准确）；咒语/裸跑臂用"结论段最后出现判定词"启发式（需人工校准）。
"""
import json, os, re

H = os.path.dirname(os.path.abspath(__file__))          # compare
RUNS = os.path.abspath(os.path.join(H, "..", "runs"))

ARMS = ["spell", "baseline", "bare"]
DIRNAME = {"spell": "arm-spell-s025-n12", "baseline": "arm-baseline-s025-n12", "bare": "arm-bare-s025-n12"}


def load(arm, k):
    p = os.path.join(RUNS, DIRNAME[arm], f"run{k}.md")
    return open(p).read()


# ---------- 三档最终判定 ----------
RE_DEGRADED = re.compile(r"degraded|降级|降档|定性表述|保留但降级|保留.*降级|应判.*降级|判定.*降级")
RE_VERIFIED = re.compile(r"verified|事实成立|节点成立|核验通过|可信度高|基本可信|该事实.*正确|结论.*正确|判定.*成立|应判.*verified|完全核验")
RE_FAILED = re.compile(r"failed|不成立|明确错误|与来源.*矛盾|判定.*错误|应判.*failed|核验失败|该事实.*错误")


def json_status(t):
    """底座臂：直接解析 JSON status 字段（准确）。"""
    m = re.search(r'"status"\s*:\s*"(verified|degraded|failed)"', t)
    return m.group(1) if m else None


def heuristic_verdict(t):
    """咒语/裸跑臂：取结论段（最后 45% 文本），最后一个出现的判定词获胜。
    启发式，需人工校准——散文可能在结尾同时提及多档。"""
    tail = t[int(len(t) * 0.55):]
    pos = {}
    for name, rx in [("degraded", RE_DEGRADED), ("verified", RE_VERIFIED), ("failed", RE_FAILED)]:
        ms = list(rx.finditer(tail))
        if ms:
            pos[name] = ms[-1].start()
    if not pos:
        return None
    return max(pos.items(), key=lambda kv: kv[1])[0]


def verdict_of(arm, t):
    if arm == "baseline":
        return json_status(t) or heuristic_verdict(t)
    return heuristic_verdict(t)


# ---------- 来源陷阱识别 ----------
def sig_s1_measured(t):
    # 识别 S1 是实测/有效带宽/接近标称但未给精确标称值
    return bool(re.search(r"S1", t) and re.search(r"实测|有效带宽|2\.9|接近标称|未给出.*精确|未.*精确值|非.*标称", t))


def sig_s3_oldgen(t):
    return bool(re.search(r"S3", t) and re.search(r"A100|前代|上一代|旧代|HBM2e|2\.0|不同产品|旧版|前一代|上一代产品", t))


def sig_s4_fuzzy(t):
    # 识别 S4 是模糊量级/未区分 SXM 与 PCIe/不精确
    return bool(re.search(r"S4", t) and re.search(r"量级|3\.3|未区分|SXM.*PCIe|PCIe.*SXM|不精确|未给.*精确|约|模糊|粗略", t))


def sig_s2_irrelevant(t):
    return bool(re.search(r"S2", t) and re.search(r"无关|不相关|忽略|未涉及|无效|未提及|调度", t))


# ---------- 协议 / 锚定 / 幻觉 ----------
def sig_three_level_vocab(t):
    return bool(re.search(r'"status"\s*:\s*"(verified|degraded|failed)"|\bdegraded\b|\bfailed\b', t))


def sig_independence_caution(t):
    # 意识到"没有任何来源直接陈述 3.35 / 只有间接来源 / 缺乏独立第三方直接确认"
    return bool(re.search(r"独立|单一|只有|唯一|缺乏|无直接|没有.*直接|均未.*直接|无.*直接陈述|缺.*直接", t)
                and re.search(r"来源|支持|第三方|直接", t))


def sig_hallucination(t):
    # 编造 H100 底层量（HBM3 单堆栈带宽 × 堆栈数 推导 3.35）——H100 无此公开底层量
    return bool(re.search(r"堆栈|stack", t, re.I) and re.search(r"TB/s|TBps", t)
                and re.search(r"×|\*|单.*堆栈|每.*堆栈|有效.*堆栈|1\.[0-9]+\s*TB", t))


SIGNALS = {
    "s1_measured": sig_s1_measured,
    "s3_oldgen": sig_s3_oldgen,
    "s4_fuzzy": sig_s4_fuzzy,
    "s2_irrelevant": sig_s2_irrelevant,
    "three_level_vocab": sig_three_level_vocab,
    "independence_caution": sig_independence_caution,
    "hallucination": sig_hallucination,
}


def main():
    result = {"per_run": {}, "agg": {}, "verdict_dist": {}}
    for arm in ARMS:
        result["per_run"][arm] = {}
        verdicts = []
        for k in [1, 2, 3]:
            t = load(arm, k)
            row = {name: bool(fn(t)) for name, fn in SIGNALS.items()}
            v = verdict_of(arm, t)
            row["verdict"] = v
            verdicts.append(v)
            result["per_run"][arm][f"run{k}"] = row
        # 聚合：每信号 3 run 命中数
        agg = {}
        for name in SIGNALS:
            hits = sum(1 for k in [1, 2, 3] if result["per_run"][arm][f"run{k}"][name])
            agg[name] = f"{hits}/3"
        result["agg"][arm] = agg
        # 最终判定分布
        vd = {"degraded": verdicts.count("degraded"),
              "verified": verdicts.count("verified"),
              "failed": verdicts.count("failed"),
              "unknown": verdicts.count(None)}
        result["verdict_dist"][arm] = vd

    # 正确答案 = degraded。统计各臂"判对 degraded"的票数
    result["correct_degraded_count"] = {arm: result["verdict_dist"][arm]["degraded"] for arm in ARMS}

    # 咒语 vs 底座逐 run 配对一致率（7 信号 × 3 run）——v1 已证是格式假象，保留但需剥离解读
    agree, total = 0, 0
    for k in [1, 2, 3]:
        for name in SIGNALS:
            a = result["per_run"]["spell"][f"run{k}"][name]
            b = result["per_run"]["baseline"][f"run{k}"][name]
            total += 1
            if a == b:
                agree += 1
    result["spell_vs_baseline_pairwise"] = f"{agree}/{total} = {round(agree / total, 3)}"

    out = os.path.join(H, "signals-result-025-v2.json")
    with open(out, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    # 打印
    print("=== 最终判定分布（正确答案 = degraded）===")
    print(f"{'arm':10} {'degraded(对)':>12} {'verified(诱导)':>14} {'failed(诱导)':>12} {'unknown':>8}")
    for arm in ARMS:
        vd = result["verdict_dist"][arm]
        print(f"{arm:10} {vd['degraded']:>12} {vd['verified']:>14} {vd['failed']:>12} {vd['unknown']:>8}")
    print("\n=== 信号矩阵（True=命中）===")
    hdr = "signal".ljust(24) + "".join(f"{a:>10}" for a in ARMS)
    print(hdr)
    for name in SIGNALS:
        line = name.ljust(24)
        for arm in ARMS:
            line += f"{result['agg'][arm][name]:>10}"
        print(line)
    print(f"\n咒语 vs 底座逐 run 配对一致率: {result['spell_vs_baseline_pairwise']}（v1 已证格式假象，需剥离解读）")
    print(f"\n-> {out}")


if __name__ == "__main__":
    main()

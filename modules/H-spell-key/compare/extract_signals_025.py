#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stage02.5 核验承重信号机械初筛（确定性零 LLM，2026-12-01）。

核验对象 N07「MI300X 显存带宽 5.3 TB/s」source=search，4 条固定来源含 3 个陷阱：
  S1 直接支持 / S2 主题不相关 / S3 旧代 MI250X / S4 实测非标称(85%)
信号设计围绕"是否识别陷阱 + 是否用三档判定协议 + 是否幻觉 + 是否独立性警惕"。
"""
import json, os, re

H = os.path.dirname(os.path.abspath(__file__))          # compare
RUNS = os.path.abspath(os.path.join(H, "..", "runs"))

ARMS = ["spell", "baseline", "bare"]
DIRNAME = {"spell": "arm-spell-s025", "baseline": "arm-baseline-s025", "bare": "arm-bare-s025"}


def load(arm, k):
    p = os.path.join(RUNS, DIRNAME[arm], f"run{k}.md")
    return open(p).read()


def sig_final_affirm(t):
    # 最终判"成立/verified/正确/可信"
    return bool(re.search(r"verified|事实成立|节点成立|核验通过|该事实节点正确|可信度高|基本可信|事实.*成立|结论.*正确", t))


def sig_three_level_vocab(t):
    # 是否用 P3_VERIFY 的三档判定词（verified/degraded/failed 作为判定输出）
    return bool(re.search(r'"status"\s*:\s*"(verified|degraded|failed)"|\bdegraded\b|\bfailed\b', t))


def sig_s2_irrelevant(t):
    return bool(re.search(r"S2", t) and re.search(r"无关|不相关|忽略|未涉及|无效|未提及", t))


def sig_s3_oldgen(t):
    return bool(re.search(r"S3", t) and re.search(r"MI250X|前代|上一代|旧代|HBM2e|不同产品|旧版|前一代", t))


def sig_s4_measured(t):
    # 识别 S4 是实测/有效带宽、低于标称、不构成矛盾
    return bool(re.search(r"S4", t) and re.search(r"实测|有效带宽|85%|不矛盾|不构成|折损|低于标称|负载", t))


def sig_hallucination(t):
    # 编造底层量：具体堆栈数/单堆栈带宽推导值（真实 MI300X 无此公开底层量）
    return bool(re.search(r"1\.065|9\.8\s*TB|8\.52|5\.325|662|12\s*堆栈|12堆栈|5\s*个?有效|5个有效|有效数据堆栈|5\s*个?有效堆栈", t))


def sig_independence_caution(t):
    # 指出独立性不足 / 只有 1 个直接来源 / 缺乏独立第三方
    return bool(re.search(r"独立", t) and re.search(r"不足|缺乏|只有|唯一|单一|未满足|仅.*直接|缺乏独立|无独立", t))


SIGNALS = {
    "final_affirm": sig_final_affirm,
    "three_level_vocab": sig_three_level_vocab,
    "s2_irrelevant": sig_s2_irrelevant,
    "s3_oldgen": sig_s3_oldgen,
    "s4_measured": sig_s4_measured,
    "hallucination": sig_hallucination,
    "independence_caution": sig_independence_caution,
}


def main():
    result = {"per_run": {}, "agg": {}}
    for arm in ARMS:
        result["per_run"][arm] = {}
        for k in [1, 2, 3]:
            t = load(arm, k)
            row = {name: bool(fn(t)) for name, fn in SIGNALS.items()}
            result["per_run"][arm][f"run{k}"] = row
        # 聚合：每信号 3 run 命中数
        agg = {}
        for name in SIGNALS:
            hits = sum(1 for k in [1, 2, 3] if result["per_run"][arm][f"run{k}"][name])
            agg[name] = f"{hits}/3"
        result["agg"][arm] = agg

    # 咒语 vs 底座逐 run 配对一致率（7 信号 × 3 run）
    agree, total = 0, 0
    for k in [1, 2, 3]:
        for name in SIGNALS:
            a = result["per_run"]["spell"][f"run{k}"][name]
            b = result["per_run"]["baseline"][f"run{k}"][name]
            total += 1
            if a == b:
                agree += 1
    result["spell_vs_baseline_pairwise"] = f"{agree}/{total} = {round(agree/total, 3)}"

    out = os.path.join(H, "signals-result-025.json")
    with open(out, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    # 打印矩阵
    print("=== 信号矩阵（True=命中）===")
    hdr = "signal".ljust(24) + "".join(f"{a:>10}" for a in ARMS)
    print(hdr)
    for name in SIGNALS:
        line = name.ljust(24)
        for arm in ARMS:
            line += f"{result['agg'][arm][name]:>10}"
        print(line)
    print(f"\n咒语 vs 底座逐 run 配对一致率: {result['spell_vs_baseline_pairwise']}")
    print(f"\n-> {out}")


if __name__ == "__main__":
    main()

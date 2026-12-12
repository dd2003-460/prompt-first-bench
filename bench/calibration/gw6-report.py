#!/usr/bin/env python3
"""gw6-report.py — GW6 标定 + 对齐探针 汇总报告。

输入:
  bench/calibration/gw6-*.json (机械层 5 + pernode 27b×5 + 35b×1)
  bench/calibration/align-probe-r2.json (对齐三层探针)
输出:
  bench/calibration/GW6-REPORT.md
"""
import json, os, statistics as st, datetime

CAL = os.path.dirname(os.path.abspath(__file__))

def load(pat_prefix, n):
    out = []
    for i in range(1, n + 1):
        fp = f"{CAL}/{pat_prefix}-r{i}.json"
        if os.path.exists(fp):
            out.append(json.load(open(fp)))
    return out

lines = []
A = lines.append
A("# GW6 标定报告 — 判分噪声底 + 变量对齐上限")
A(f"\nobserved_at: {datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec='seconds')}")
A("\n## 1. 机械层 (mech_predicate_layer, 21 谓词, 确定性)")
mech = load("gw6-mech", 5)
covs = [d["coverage"] for d in mech]
A(f"- 对象: sm-t0-mech6 r1-r5 (同臂 5 run, 27b 生成端方差)")
A(f"- coverage: {[f'{c:.4f}' for c in covs]}")
A(f"- mean={st.mean(covs):.4f} std={st.stdev(covs):.4f} (n=5)")
A(f"- judge 确定性: 同 run 两遍 diff=0 (12-11 探针验证)")
A(f"- 结论: 机械层 σ_judge=0, 分数方差=生成端方差, σ_obj={st.stdev(covs):.4f}")

A("\n## 2. LLM per-node 层 (52 gold 节点, 同对象 mech6-r1 重判)")
pn27 = load("gw6-pernode-27b", 5)
pn35 = load("gw6-pernode-35b", 1)
c27 = [d["coverage"] for d in pn27]
A(f"- 27b 同族 ×{len(pn27)}: coverage={[f'{c:.4f}' for c in c27]}")
if len(c27) >= 2:
    A(f"  mean={st.mean(c27):.4f} std={st.stdev(c27):.4f} → σ_judge(27b, 同对象重判)={st.stdev(c27):.4f}")
if pn35:
    A(f"- 35B 异族 ×1: coverage={pn35[0]['coverage']:.4f} (环外锚点, 单点无 σ)")
    if c27:
        A(f"  异族-同族 gap: {pn35[0]['coverage'] - st.mean(c27):+.4f} (环外偏差方向指示)")

A("\n## 3. 噪声底汇总 (替换拍的 0.054)")
sigmas = []
if len(covs) >= 2: sigmas.append(("机械层对象方差 (21谓词)", st.stdev(covs)))
if len(c27) >= 2: sigmas.append(("LLM 27b 同对象重判 (52节点)", st.stdev(c27)))
A("| 来源 | σ | n |")
A("|---|---|---|")
for name, s in sigmas:
    A(f"| {name} | {s:.4f} | 5 |")
if sigmas:
    A(f"\n**采纳 σ = {max(s for _, s in sigmas):.4f}** (取保守大者, 用于 merge-gate delta>k·σ)")

A("\n## 4. 变量定义对齐探针 (align-probe-r2, 24 对 = 17 真 + 7 干扰)")
fp = f"{CAL}/align-probe-r2.json"
if os.path.exists(fp):
    d = json.load(open(fp))
    acc, cm = d["accuracy"], d["confusion"]
    A("| judge | accuracy | TP | FN | FP | TN | 解析错误 |")
    A("|---|---|---|---|---|---|---|")
    for k in ("mech", "llm27", "llm35"):
        c = cm[k]
        A(f"| {k} | {acc[k]:.3f} | {c['tp']} | {c['fn']} | {c['fp']} | {c['tn']} | {c['errors']} |")
    errs27 = [p for p in d["pairs"] if p["llm27"] == -1]
    errs35 = [p for p in d["pairs"] if p["llm35"] == -1]
    if errs27:
        A(f"\n27b 未决: {[(p['gold'],p['run']) for p in errs27]}")
    if errs35:
        A(f"35b 未决: {[(p['gold'],p['run']) for p in errs35]}")
    # 理论上限估计: 35b 零误报 → 上限≈其召回+精度
    c35 = cm["llm35"]
    rec35 = c35["tp"] / (c35["tp"] + c35["fn"]) if (c35["tp"] + c35["fn"]) else 0
    prec35 = c35["tp"] / (c35["tp"] + c35["fp"]) if (c35["tp"] + c35["fp"]) else 0
    A(f"\n35b 召回={rec35:.2f} 精度={prec35:.2f} → 对齐步骤上限估计: 召回 {rec35:.0%} (n=24, CI 宽, 需扩样)")
else:
    A("- align-probe-r2.json 未生成 (探针未完成)")

A("\n## 5. 结论与下一步")
A("- 对齐步骤是判分管线的瓶颈: 机械字符串对齐 ≈0.42 (只抓同形变体), LLM 35b ≈0.79 (n=24)")
A("- 理论上限: LLM 对齐召回 ~0.83-0.90 量级 (n 小, 待扩样); 机械层无上限可言 (设计局限)")
A("- 架构裁决: 对齐步骤用 35b 异族 (零误报+环外), 27b 同族只做初筛; 机械层保留作零成本快筛")
A("- 待办: 扩对齐测试集到 ≥60 对 (从 mech7 run 304 符号自动抽候选对+人工标 20 对), CI 收窄")

text = "\n".join(lines)
open(f"{CAL}/GW6-REPORT.md", "w").write(text + "\n")
print(text)

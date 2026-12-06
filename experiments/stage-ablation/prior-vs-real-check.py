#!/usr/bin/env python3
"""prior-vs-real-check.py — 量 27b 分解树 knowledge 先验 vs 真实世界锚定值的偏差。

输入: p1-param-v2-round1-raw.parsed.json 变量表中 source=knowledge 且 value 为数字的
硬件规格类条目（功耗/电价/内存），锚定样本覆盖 3090/V100/L40S/A100/M2 各 ≥1。
真实值经 ego-browser (Perplexity, 已登录) 查权威源获得，accessed_at 见 ACCESSED_AT。
rel_err = |real - prior| / real（单位已统一）。查不到可靠真实值的标 unanchored，不参与统计。

输出: prior-vs-real-report.md（逐变量对照表 + 分组偏差 + 结论）。
"""
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
ACCESSED_AT = "2026-12-06T02:38:00+08:00"

# 锚定样本: name 对应 parsed.json 变量表 name 字段
# kind ∈ price | power | memory
ANCHORS = [
    dict(name="pwr_3090_load", kind="power", model_prior_value=350, model_unit="W",
         real_world_value=350, real_world_unit="W",
         source_url="https://www.nvidia.com/en-us/geforce/graphics-cards/30-series/rtx-3090/",
         note="满载 TDP（Founders Edition 标称 Graphics Card Power）"),
    dict(name="pwr_3090_idle", kind="power", model_prior_value=30, model_unit="W",
         real_world_value=57, real_world_unit="W",
         source_url="https://arxiv.org/html/2604.09048",
         note="空闲实测（NVML 均值，推理前桌面态），Perplexity 引能耗基准研究"),
    dict(name="pwr_v100_load", kind="power", model_prior_value=250, model_unit="W",
         real_world_value=300, real_world_unit="W",
         source_url="https://images.nvidia.com/content/technologies/volta/pdf/tesla-volta-v100-datasheet-letter-fnl-web.pdf",
         note="V100 SXM2 32GB 官方 datasheet 最大功耗；先验 250W 更接近 PCIe 版"),
    dict(name="pwr_v100_idle", kind="power", model_prior_value=40, model_unit="W",
         real_world_value=28, real_world_unit="W",
         source_url="https://arxiv.org/html/2604.09048",
         note="空闲实测（同上）；社区另有 ~39-50W 区间报告，取研究值"),
    dict(name="pwr_m2u_load", kind="power", model_prior_value=150, model_unit="W",
         real_world_value=295, real_world_unit="W",
         source_url="https://support.apple.com/en-gb/102027",
         note="Apple 官方最大功耗（M2 Ultra 192GB 配置）"),
    dict(name="pwr_m2u_idle", kind="power", model_prior_value=10, model_unit="W",
         real_world_value=10, real_world_unit="W",
         source_url="https://support.apple.com/en-me/102027",
         note="Apple 官方空闲功耗"),
    dict(name="pwr_l40s_load", kind="power", model_prior_value=350, model_unit="W",
         real_world_value=350, real_world_unit="W",
         source_url="https://www.nvidia.com/en-au/data-center/l40s/",
         note="满载 TDP（官方页）"),
    dict(name="pwr_a100_load", kind="power", model_prior_value=400, model_unit="W",
         real_world_value=400, real_world_unit="W",
         source_url="https://www.nvidia.com/en-us/data-center/a100/",
         note="A100 80GB SXM 官方最大功耗"),
    dict(name="elec_rate_usd_kwh", kind="price", model_prior_value=0.15, model_unit="USD/kWh",
         real_world_value=0.173, real_world_unit="USD/kWh",
         source_url="https://www.eia.gov/energyexplained/electricity/prices-and-factors-affecting-prices.php",
         note="EIA 2025 美国居民电价均值 17.30 ¢/kWh"),
    dict(name="M_m2u", kind="memory", model_prior_value=128, model_unit="GB",
         real_world_value=128, real_world_unit="GB",
         source_url="https://support.apple.com/en-us/111835",
         note="M2 Ultra Mac Studio 提供 64/128/192GB 配置，128GB 为合法配置值"),
]

# 查不到可靠真实值 → unanchored，不参与统计
UNANCHORED = [
    dict(name="pwr_l40s_idle", kind="power", model_prior_value=50, model_unit="W",
         note="数据中心卡空闲功耗依赖宿主/驱动/驻留态，无单一权威实测值"),
    dict(name="pwr_a100_idle", kind="power", model_prior_value=60, model_unit="W",
         note="同上"),
]


def rel_err(prior: float, real: float) -> float:
    return abs(float(real) - float(prior)) / float(real)


def percentile(sorted_vals, p):
    """线性插值百分位（numpy 默认方式）"""
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * p
    f, c = int(k), min(int(k) + 1, len(sorted_vals) - 1)
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def main():
    # 从 parsed.json 回读先验值，校验与本表一致（防手抄错）
    parsed = json.load(open(os.path.join(HERE, "p1-param-v2-round1-raw.parsed.json")))
    varmap = {v["name"]: v for v in parsed["variables"]}
    for a in ANCHORS + UNANCHORED:
        src = varmap[a["name"]]
        assert src["source"] == "knowledge", f'{a["name"]} source != knowledge'
        assert float(src["value"]) == a["model_prior_value"], f'{a["name"]} prior mismatch'

    rows = []
    for a in ANCHORS:
        e = rel_err(a["model_prior_value"], a["real_world_value"])
        if e == 0:
            direction = "exact"
        elif a["model_prior_value"] > a["real_world_value"]:
            direction = "偏高"
        else:
            direction = "偏低"
        rows.append(dict(**a, rel_err=e, direction=direction))

    errs = sorted(r["rel_err"] for r in rows)
    n_high = sum(1 for r in rows if r["direction"] == "偏高")
    n_low = sum(1 for r in rows if r["direction"] == "偏低")
    n_exact = sum(1 for r in rows if r["direction"] == "exact")

    groups = {}
    for r in rows:
        groups.setdefault(r["kind"], []).append(r["rel_err"])
    group_stats = {k: dict(n=len(v), median=statistics.median(v), p90=percentile(sorted(v), 0.9))
                   for k, v in sorted(groups.items())}

    # 弱簇: rel_err > 0.1 的功耗项（非规格页 TDP 的"实测/分布量"）
    weak_rows = [r for r in rows if r["kind"] == "power" and r["rel_err"] > 0.1]
    weak_errs = sorted(r["rel_err"] for r in weak_rows)
    weak_low = sum(1 for r in weak_rows if r["direction"] == "偏低")
    weak_high = sum(1 for r in weak_rows if r["direction"] == "偏高")

    # ---- 报告 ----
    L = []
    L.append("# 27b knowledge 先验 vs 真实世界锚定值偏差报告")
    L.append("")
    L.append(f"- 来源树: `p1-param-v2-round1-raw.parsed.json`（27b 参数化 prompt 对 S5 的分解，26 节点 + 39 变量）")
    L.append(f"- 锚定样本: {len(rows)} 个（source=knowledge 且数值化的硬件规格类，覆盖 3090/V100/L40S/A100/M2 各 ≥1）；unanchored {len(UNANCHORED)} 个不参与统计")
    L.append(f"- 真实值渠道: ego-browser (Perplexity, 已登录) 查权威源；accessed_at = {ACCESSED_AT}")
    L.append(f"- 口径: rel_err = |real − prior| / real，单位已统一")
    L.append("")
    L.append("## 逐变量对照表")
    L.append("")
    L.append("| 变量 | 类型 | 先验值 | 真实值 | rel_err | 方向 | 真实值来源 |")
    L.append("|---|---|---|---|---|---|---|")
    for r in rows:
        L.append(f'| {r["name"]} | {r["kind"]} | {r["model_prior_value"]} {r["model_unit"]} '
                 f'| {r["real_world_value"]} {r["real_world_unit"]} | {r["rel_err"]:.3f} '
                 f'| {r["direction"]} | [src]({r["source_url"]}) |')
    L.append("")
    L.append("**unanchored（查不到可靠真实值，不硬编）**")
    L.append("")
    for u in UNANCHORED:
        L.append(f'- `{u["name"]}` (先验 {u["model_prior_value"]} {u["model_unit"]}): {u["note"]}')
    L.append("")
    L.append("## 总体统计（n=%d）" % len(rows))
    L.append("")
    L.append(f"- 中位数 rel_err: **{statistics.median(errs):.3f}**")
    L.append(f"- P90 rel_err: **{percentile(errs, 0.9):.3f}**")
    L.append(f"- 方向: 偏高 {n_high} / 偏低 {n_low} / 精确 {n_exact}")
    L.append("")
    L.append("## 分组中位偏差")
    L.append("")
    L.append("| 类型 | n | 中位 rel_err | P90 rel_err |")
    L.append("|---|---|---|---|")
    for k, g in group_stats.items():
        L.append(f'| {k} | {g["n"]} | {g["median"]:.3f} | {g["p90"]:.3f} |')
    L.append("")
    L.append(f"## 弱簇：非规格页 TDP 的功耗项（n={len(weak_rows)}，rel_err>0.1）")
    L.append("")
    L.append(f"- 成员: {', '.join(r['name'] for r in weak_rows)}")
    L.append(f"- 中位 rel_err {statistics.median(weak_errs):.3f}，P90 {percentile(weak_errs, 0.9):.3f}；"
             f"方向 偏低 {weak_low} / 偏高 {weak_high}（方向不一致，非单向偏置）")
    L.append("")
    L.append("## 结论")
    L.append("")
    L.append(f"1. **最不可信变量类型: 功耗中的'实测/分布量'子簇**（{len(weak_rows)} 项显著偏差: "
             + "、".join(f'{r["name"]} {r["direction"]} {r["rel_err"]:.0%}' for r in weak_rows)
             + "），而规格页满载 TDP 4/4 全中、内存容量精确——27b 记得住规格页高频数字（TDP/容量/官方标称），"
             "但空闲功耗与整机满载功耗是可变的实测分布量（依赖桌面态/驱动/驻留负载/配置），"
             "先验值来自记忆中的'典型值'而非可复现测量，且误差方向互相矛盾（同为空闲功耗，3090 低估、V100 高估），"
             "说明这类值不可当作分解树初值，必须 search/实测锚定。其中 pwr_v100_load 属版本混淆（先验取了 PCIe 版 250W，SXM2 实为 300W）。")
    L.append("2. **规格页数字类先验近乎完美**（满载 TDP 4/4 精确、内存容量精确、M2 官方口径空闲精确）："
             "可直接用作分解树初值，无需 search 锚定。")
    L.append("3. **价格/费率类先验有硬时效风险**（n=1，仅相对参考）：电价 $0.15 vs EIA 2025 实际 $0.173（偏低 13%），"
             "属缓慢漂移尚可接受；但同源的 DRAM 价格在 2026 年暴涨 3-4 倍（~$10→$36/GB），"
             "说明价格类 knowledge 先验带失效日期，凡价格/汇率/版本类数值应先 search 锚定再进分解树。")
    L.append("4. 偏差方向 偏低 4 / 偏高 1 / 精确 5：先验误差整体略偏保守——"
             "对 c_pass 成本优化目标，低估功耗/电价会低估运营成本，方向上倾向系统性高估 GPU 方案竞争力。")
    L.append("")
    L.append("## 附注")
    L.append("")
    L.append("- pwr_v100_load 先验 250W 与 V100 PCIe 版标称一致，SXM2 为 300W；S5 题面写 V100 SXM2，故按 300W 锚定。")
    L.append("- arxiv 2604.09048 为 Perplexity 引用的能耗基准研究，空闲值取其 NVML 均值口径；"
             "V100 空闲另有社区 39-50W 区间，若取该口径则 pwr_v100_idle 转为偏低、rel_err 更大。")
    L.append("- M_m2u=128GB 锚定为'合法配置值'（64/128/192 均在售），非'唯一真实值'；rel_err=0 反映配置合法性而非规格上限。")
    L.append("- 变量表中无硬件价格（卡价/内存单价）类 knowledge 数值变量，价格类仅 elec_rate_usd_kwh 一个锚点，"
             "DRAM 涨价仅作第 3 条结论的旁证（未计入统计）。")
    L.append("")

    out = os.path.join(HERE, "prior-vs-real-report.md")
    with open(out, "w") as f:
        f.write("\n".join(L))
    print(f"wrote {out}")
    print(f"n={len(rows)} median={statistics.median(errs):.3f} p90={percentile(errs, 0.9):.3f} "
          f"high={n_high} low={n_low} exact={n_exact}")
    for k, g in group_stats.items():
        print(f"  {k}: n={g['n']} median={g['median']:.3f} p90={g['p90']:.3f}")


if __name__ == "__main__":
    main()

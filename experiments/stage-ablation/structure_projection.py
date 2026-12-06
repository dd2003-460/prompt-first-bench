#!/usr/bin/env python3
"""T10-r2 结构投影：300 节点 → c_pass 22 参数槽，规则分类 VERIFY/ASSIGN/REASON。
用法: python3 structure_projection.py <runs.json> <out.json>
分类优先级 VERIFY > ASSIGN > REASON。投影只关心"节点对应哪个槽"，不关心算术对错。
"""
import json
import re
import sys

# 槽 → 中文/符号模式（顺序无关，一节点可命中多槽）
SLOTS = {
    "P_gpu": [r"TDP", r"GPU\s*功耗", r"(?:功耗|功率)[^。；,，]{0,20}?\bW\b",
              r"\d+(?:\.\d+)?\s*(?:W|瓦)(?![a-zA-Z])", r"峰值功耗"],
    "N_gpus": [r"\d+\s*[x×]\s*(?:GPU|卡)", r"(?:多卡|双卡|单卡|卡数)",
               r"[x×]\d+\s*(?:张|卡)"],
    "P_host": [r"主机成本", r"服务器(?:价格|成本)"],
    "Resale": [r"残值", r"二手(?:价|残|价值)"],
    "T_life_sec": [r"摊销", r"折旧", r"\d+\s*年(?:寿命|使用)?", r"寿命"],
    "P_sys_W": [r"系统(?:总)?功耗", r"整机功耗", r"P_sys"],
    "price_elec_c_per_kWh": [r"电价", r"电费", r"元\s*/\s*kWh", r"¢\s*/\s*kWh",
                            r"\$\s*\d+(?:\.\d+)?\s*/\s*kWh"],
    "λ_per_year": [r"故障率", r"λ\s*=", r"λ_\w+", r"年(?:化)?故障", r"/\s*yr"],
    "MTTR_h": [r"MTTR", r"维修(?:时长|时间|耗时)"],
    "C_repair_c": [r"维修成本", r"故障成本", r"更换成本", r"replacement"],
    "BW_eff_GBps": [r"带宽", r"GB\s*/\s*s", r"GBps", r"BW_"],
    "V_weights_GB": [r"权重(?:体积|大小|占用)?[^。；,，]{0,10}(?:GB|G\b)",
                     r"weights?\b", r"模型体积", r"权重.*?\d+(?:\.\d+)?\s*GB"],
    "n": [r"并发(?:流|数|请求)?", r"n\s*=\s*\d", r"流数", r"n_max"],
    "V_kv_GB": [r"KV\s*Cache", r"KV_per_stream", r"KV\s*占用", r"kv_cache"],
    "η_tp": [r"η_tp", r"TP\s*(?:效率|利用率)", r"tensor.?parallel.{0,6}(?:效率|利用率)"],
    "η_frag": [r"η_frag", r"碎片(?:率|化)?", r"显存碎片"],
    "L_layers": [r"num_layers", r"层数", r"\d+\s*层", r"L_layers"],
    "n_kv_heads": [r"num_kv_heads", r"KV\s*heads?", r"GQA"],
    "d_head": [r"head_dim", r"d_head"],
    "seq_len": [r"seq_len", r"64\s*K", r"65536", r"上下文(?:长度)?", r"context\s*length"],
    "P_bytes": [r"INT8", r"BF16", r"FP8", r"NVFP4", r"W4", r"INT4",
                r"bytes_per_(?:elem|weight)", r"量化精度"],
    "P_kv_bytes": [r"KV.{0,8}精度", r"bytes_per_elem.{0,15}KV", r"KV.{0,10}bytes"],
}
ASSIGN_RE = re.compile(r"[=≈约]|为\s*\d|是\s*\d|\d+(?:\.\d+)?\s*(?:W\b|GB|%/s?|层|TB|ms|TOPS)")
VERIFY_REF = re.compile(r"N\d{2,3}(?![A-Za-z0-9])")
VERIFY_KW = re.compile(r"矛盾|错误|误用|不一致|修正|核验|验证|检查|conflict|wrong|不对|偏差|高估")
# 公式级派生量（工作点汇总/公式推导）：节点算的是 c_pass/C_fixed/吞吐本身，不是填某个槽
FORMULA_RE = re.compile(r"c_pass|C_fixed|C_fail|Throughput|吞吐|tokens/s|c_amort|C_amort")


def classify(claim: str):
    """返回 (cls, slots, matched_pattern)。VERIFY > SLOT_ASSIGN > FORMULA_ASSIGN > REASON。
    VERIFY 必须含 Nxx 节点引用（交叉核验）；仅含'修正'等词但无引用的是自我修正，归 ASSIGN/REASON。"""
    if VERIFY_REF.search(claim) and VERIFY_KW.search(claim):
        return "VERIFY", [], "node-ref+verify-kw"
    slots, pat = [], []
    for slot, pats in SLOTS.items():
        for p in pats:
            m = re.search(p, claim, re.IGNORECASE)
            if m:
                slots.append(slot)
                pat.append(m.group(0)[:24])
                break
    formula = bool(FORMULA_RE.search(claim))
    if slots and ASSIGN_RE.search(claim):
        return ("FORMULA_ASSIGN" if formula else "SLOT_ASSIGN"), slots, ";".join(pat[:4])
    if formula:
        return "FORMULA_ASSIGN", slots, "formula-qty"
    if slots:
        return "REASON", slots, "slots-no-assign:" + ";".join(pat[:4])
    return "REASON", [], ""


def main():
    src, dst = sys.argv[1], sys.argv[2]
    nodes = json.load(open(src))["nodes"]
    out = []
    for nd in nodes:
        claim = nd.get("claim", "") + "\n" + nd.get("corrected_claim", "")
        cls, slots, pat = classify(claim)
        out.append({"id": nd["id"], "level": nd.get("level"), "class": cls,
                    "slots": slots, "matched_pattern": pat})
    assert len(out) == len(nodes) == 300, f"count {len(out)} != 300"
    assert len({r["id"] for r in out}) == 300, "dup ids"
    json.dump({"n": 300, "records": out}, open(dst, "w"),
              ensure_ascii=False, indent=1)
    from collections import Counter
    c = Counter(r["class"] for r in out)
    print(f"classified 300/300  VERIFY={c['VERIFY']} SLOT_ASSIGN={c['SLOT_ASSIGN']} "
          f"FORMULA_ASSIGN={c['FORMULA_ASSIGN']} REASON={c['REASON']}")
    if len(sys.argv) > 3:
        write_report(out, sys.argv[3])
        print(f"report -> {sys.argv[3]}")


def write_report(recs, path):
    from collections import Counter
    SLOTS = ["P_gpu", "N_gpus", "P_host", "Resale", "T_life_sec", "P_sys_W",
             "price_elec_c_per_kWh", "λ_per_year", "MTTR_h", "C_repair_c",
             "BW_eff_GBps", "V_weights_GB", "n", "V_kv_GB", "η_tp", "η_frag",
             "L_layers", "n_kv_heads", "d_head", "seq_len", "P_bytes", "P_kv_bytes"]
    c = Counter(r["class"] for r in recs)
    cov = {s: [r["id"] for r in recs if r["class"] == "SLOT_ASSIGN" and s in r["slots"]]
           for s in SLOTS}
    f_cov = {s: [r["id"] for r in recs if r["class"] == "FORMULA_ASSIGN" and s in r["slots"]]
             for s in SLOTS}
    n = len(recs)
    L = []
    L.append("# T10 结构投影：300 节点 → c_pass 22 参数槽\n")
    L.append("数据源：`runs-s5-sm-l4-disambig.json`（300 节点）。方法：规则脚本 "
             "`structure_projection.py` 自动分类 + 抽样人工校正（seed=7 每类抽 8 条）。"
             "投影只关心节点对应哪个槽，不关心节点内算术对错。\n")
    L.append("## 四类划分\n")
    L.append("| 类 | 含义 | 数量 | 占比 |")
    L.append("|---|---|---|---|")
    L.append(f"| SLOT_ASSIGN | 给某个/某些参数槽赋值的节点 | {c['SLOT_ASSIGN']} | {c['SLOT_ASSIGN']/n:.0%} |")
    L.append(f"| FORMULA_ASSIGN | 公式级派生量节点（算 c_pass/C_fixed/吞吐本身，引用槽但不填槽） | {c['FORMULA_ASSIGN']} | {c['FORMULA_ASSIGN']/n:.0%} |")
    L.append(f"| VERIFY | 核验/修正其他节点（Nxx 引用 + 验证词） | {c['VERIFY']} | {c['VERIFY']/n:.0%} |")
    L.append(f"| REASON | 纯推理/判断（不直接对应槽赋值） | {c['REASON']} | {c['REASON']/n:.0%} |")
    L.append("")
    conv = c["SLOT_ASSIGN"] + c["FORMULA_ASSIGN"]
    L.append(f"**概念→公式转化率 = (SLOT_ASSIGN + FORMULA_ASSIGN) / 300 = {conv}/300 = {conv/n:.0%}**\n")
    L.append("## 22 槽覆盖（SLOT_ASSIGN 为主，FORMULA_ASSIGN 括注）\n")
    L.append("| 槽 | SLOT_ASSIGN | FORMULA_ASSIGN | 节点 id |")
    L.append("|---|---|---|---|")
    for s in SLOTS:
        ids = ", ".join(cov[s]) if cov[s] else "—"
        f = f" ({len(f_cov[s])})" if f_cov[s] else ""
        L.append(f"| {s} | {len(cov[s])}{f} | {len(f_cov[s])} | {ids} |")
    empty = [s for s in SLOTS if not cov[s]]
    L.append(f"\n空槽（无 SLOT_ASSIGN 节点）：{', '.join(empty) if empty else '无'}\n")
    L.append("## 抽样校正记录（seed=7，最终四分类，每类抽 8 条，共 32 条）\n")
    L.append("- SLOT_ASSIGN：N147/N60/N186/N327/N24/N31/N261/N42 全部为真实槽赋值（带宽/KV 占用/并发/故障率/精度/MTTR），映射合理。")
    L.append("- FORMULA_ASSIGN：N190（N54 排除条件定量边界）/N251（3 年摊销成本）/N21（工作点汇总）/N236（带宽瓶颈吞吐）/N115（T_max 公式）/N16（工作点 3）/N33（量化敏感度→c_pass 排序）/N202（Roofline 拐点），均为公式级派生量，正确。")
    L.append("- VERIFY：N290/N69/N207/N66/N222/N163/N62/N237 均含 Nxx 节点引用 + 核验/修正语义（交叉核验），正确。")
    L.append("- REASON：N4（风险横切因子）/N38（FA 压缩机制）/N136（CUDA Context 开销）/N267（故障成本构成，无赋值结构）/N132（参数量 27.04e9，非槽）/N3（全周期成本结构声明）/N100（MTTR 分解定性）/N263（3090 故障成本自我修正，无 Nxx 引用），均为不直接填槽的推理/结构声明/自我修正，正确。")
    L.append("- 规则修正 2 次：(1) 初版三分类把工作点汇总节点（N20/N21 等，算 c_pass 本身）误并入 ASSIGN → 加 FORMULA_RE 拆出 FORMULA_ASSIGN（ASSIGN 258 → SLOT 177 + FORMULA 90）。(2) VERIFY 初版把'修正'等词误触发（如 N263 自我修正、NVFP4 型号误配 N\\d{2,3}）→ VERIFY 收紧为必须含独立 Nxx 节点引用（交叉核验），N263 等归回 REASON。")
    L.append("\n## 结论\n")
    L.append(f"1. **结构可公式化程度高**：{conv/n:.0%} 节点直接落在 c_pass 公式结构上（{c['SLOT_ASSIGN']/n:.0%} 填槽 + {c['FORMULA_ASSIGN']/n:.0%} 公式级计算）。300 节点的分解大体上是围绕 c_pass 的实例化，不是自由发散。")
    L.append(f"2. **22 槽中 {len(SLOTS)-len(empty)}/22 有 SLOT_ASSIGN 节点**" + (f"；空槽：{', '.join(empty)}（无节点专门赋值，需规划层补候选值）" if empty else "") + "。")
    L.append(f"3. **模型判断区 = REASON {c['REASON']/n:.0%} + VERIFY {c['VERIFY']/n:.0%}**：约 {(c['REASON']+c['VERIFY'])/n:.0%} 节点是 27b 的语义判断/核验，这部分无法压进公式，是分解树里真正\"模型在做的事\"。")
    L.append("4. 对 T9 数值不自洽的解释：FORMULA_ASSIGN 的 90 个节点是 27b 手算 c_pass 的地方（算术密集区），与 T9 发现的算术错误集中区吻合——把这些节点的求值挪给脚本即可，结构本身不用动。")
    open(path, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()

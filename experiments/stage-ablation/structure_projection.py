#!/usr/bin/env python3
# origin: ai
"""T10-r2 结构投影：规则脚本把 300 节点分类为 VERIFY/ASSIGN/REASON，
映射到 c_pass 公式 22 参数槽，生成 classified.json + 报告 md。
用法: python3 structure_projection.py [校正记录.json]
"""
import json, re, sys
from collections import Counter, OrderedDict
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "runs-s5-sm-l4-disambig.json"
JSON_OUT = BASE / "structure-projection-classified.json"
MD_OUT = BASE / "structure-projection-l4-disambig.md"

# 22 参数槽 → 文本模式（任务卡槽→中文/符号模式表）
SLOTS = OrderedDict([
    ("P_gpu", r"功耗|TDP|\bW\b|瓦"),
    ("N_gpus", r"卡数|多卡|张卡|单卡|双卡|x1|x2"),
    ("P_host", r"主机成本|服务器价格"),
    ("Resale", r"残值|二手"),
    ("T_life_sec", r"寿命|3年|摊销|折旧"),
    ("P_sys_W", r"功耗|TDP|\bW\b|瓦"),
    ("price_elec_c_per_kWh", r"电价|电费|元/kWh|¢/kWh"),
    ("λ_per_year", r"故障率|λ|年故障"),
    ("MTTR_h", r"MTTR|维修|故障成本"),
    ("C_repair_c", r"MTTR|维修|故障成本"),
    ("BW_eff_GBps", r"带宽|GB/s|GBps"),
    ("V_weights_GB", r"权重|weights|模型体积"),
    ("n", r"并发|流数|n=|并发流"),
    ("V_kv_GB", r"KV ?Cache|KV_per_stream|显存占用|KV ?占用"),
    ("η_tp", r"η|效率|利用率"),
    ("η_frag", r"η|效率|利用率"),
    ("L_layers", r"层数|num_layers|64层|48层"),
    ("n_kv_heads", r"KV ?heads|GQA|num_kv_heads"),
    ("d_head", r"head_dim"),
    ("seq_len", r"上下文|64K|seq_len|65536"),
    ("P_bytes", r"精度|bytes_per|INT8|BF16|FP8|NVFP4"),
    ("P_kv_bytes", r"精度|bytes_per|INT8|BF16|FP8|NVFP4"),
])
REF = re.compile(r"(?<![A-Za-z0-9])N\d{2,3}(?!\d)")          # 节点引用 Nxx
VERB = re.compile(r"矛盾|错误|误用|不一致|修正|核验|验证|检查|conflict|wrong|不对")
ASSIGN = re.compile(r"(?:[=≈]|约|为|是)\s*\d"                # 赋值结构
                    r"|\d+(?:\.\d+)?\s*(?:W\b|GB/s|GBps|GB|%/|层)"
                    r"|[$¥€]\s*\d")                          # 数字+货币


def classify(t: str):
    """返回 (class, slots, matched_pattern)。优先级 VERIFY > ASSIGN > REASON。"""
    mref, mverb = REF.search(t), VERB.search(t)
    if mref and mverb:
        return "VERIFY", [], f"ref={mref.group()} verb={mverb.group()}"
    slots = [s for s, p in SLOTS.items() if re.search(p, t)]
    if slots:
        m = ASSIGN.search(t)
        if m:
            return "ASSIGN", slots, f"slots={','.join(slots)} assign={m.group()}"
    return "REASON", [], ""


def main():
    nodes = json.loads(SRC.read_text())["nodes"]
    assert len(nodes) == 300, f"expected 300 nodes, got {len(nodes)}"
    seen = set()
    rows = []
    for nd in nodes:
        nid = nd["id"]
        assert nid not in seen, f"duplicate id {nid}"
        seen.add(nid)
        t = (nd.get("claim") or "") + " " + (nd.get("corrected_claim") or "")
        cls, slots, pat = classify(t)
        rows.append({"id": nid, "level": nd.get("level"), "status": nd.get("status"),
                     "class": cls, "slots": slots, "matched_pattern": pat})
    assert len(rows) == 300 and len({r["id"] for r in rows}) == 300

    dist = Counter(r["class"] for r in rows)
    slot_cov = OrderedDict((s, [r["id"] for r in rows if s in r["slots"]]) for s in SLOTS)
    JSON_OUT.write_text(json.dumps({
        "source": SRC.name, "n_nodes": 300,
        "distribution": dict(dist),
        "assign_coverage": round(dist["ASSIGN"] / 300, 4),
        "slot_coverage": {s: len(v) for s, v in slot_cov.items()},
        "nodes": rows}, ensure_ascii=False, indent=1))

    calib = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else None
    lines = ["# T10-r2 结构投影报告（脚本生成）", "",
             f"输入: `{SRC.name}`（300 节点）→ c_pass 公式 22 参数槽", "",
             "## 1. 三类统计与覆盖率", "",
             "| 类别 | 数量 | 占比 | 含义 |", "|---|---|---|---|"]
    meaning = {"VERIFY": "核验/纠错节点（引用其他节点+验证词）",
               "ASSIGN": "参数赋值节点（槽模式+赋值结构）",
               "REASON": "推理/结构节点（无直接赋值）"}
    for c in ("VERIFY", "ASSIGN", "REASON"):
        lines.append(f"| {c} | {dist[c]} | {dist[c]/3:.1f}% | {meaning[c]} |")
    lines += ["", f"**参数赋值覆盖率 = ASSIGN/300 = {dist['ASSIGN']}/300 = {dist['ASSIGN']/3:.1f}%**", "",
              "## 2. 22 槽完整性表", "",
              "| 槽 | ASSIGN 节点数 | 节点 id |", "|---|---|---|"]
    for s, ids in slot_cov.items():
        lines.append(f"| {s} | {len(ids)} | {', '.join(ids) if ids else '—（无）'} |")
    lines += ["", "## 3. 抽样校正记录", ""]
    if calib:
        for e in calib["samples"]:
            ok = "✓ 合理" if e["ok"] else "✗ 误分类"
            lines.append(f"- {e['id']} [{e['class']}] {ok}: {e['note']}")
        lines += ["", "### 规则修正（改前→改后）", ""]
        for f_ in calib["fixes"]:
            lines.append(f"- {f_['rule']}: {f_['before']} → {f_['after']}（{f_['affected']}）")
    else:
        lines.append("（未提供校正记录）")
    n_assign_slots = sum(1 for v in slot_cov.values() if v)
    lines += ["", "## 4. 结论", "",
              f"- 22 槽中 {n_assign_slots} 槽有 ASSIGN 节点覆盖，{22-n_assign_slots} 槽无直接赋值节点。",
              f"- ASSIGN 占 {dist['ASSIGN']/3:.1f}%：概念→公式转化率（参数可赋值比例）。",
              f"- REASON 占 {dist['REASON']/3:.1f}%：模型判断/推理区大小。",
              f"- VERIFY 占 {dist['VERIFY']/3:.1f}%：纠错/核验区（结构自检成本）。",
              "- 投得干净（ASSIGN 高、槽覆盖全）= 结构可公式化程度高；REASON 多 = 模型判断区大。"]
    MD_OUT.write_text("\n".join(lines) + "\n")
    print(f"OK 300/300 dist={dict(dist)} slots_covered={n_assign_slots}/22")


if __name__ == "__main__":
    main()

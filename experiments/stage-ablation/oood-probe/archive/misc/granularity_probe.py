#!/usr/bin/env python3
"""OOD 附带信号量化探针: 三臂输出粒度 vs gold 规格深度
信号来源: oood-column-status.md #6 (三臂输出粒度系统性停在设计框架/roadmap层,
gold 在公式+权重+置信+来源层)。本脚本把定性信号变成密度数字。
纯机械正则统计, 无 LLM 调用。
"""
import json, re, os

BASE = "/Users/a1-6/Desktop/workspace/pfb"
OOOD = os.path.join(BASE, "experiments/stage-ablation/oood-probe")
GOLD = os.path.join(BASE, "modules/B-pipeline-ablation/data/gold-q9-units.json")

# ---- 粒度特征词表 (机械, 可复现) ----
# 规格层: 具体公式/数值+单位/置信/来源 —— gold 要求的深度
UNIT_PAT = re.compile(
    r"\d+(?:\.\d+)?\s*(?:kt|km/h|%|W/m²|W/m2|W|MW|GW|hPa|°C|C\b|\$|tok/s|GB|MB|TB|ms|s\b|h\b|倍|x\b|亿|万|节点|层|token|tokens|GPU|VRAM|FPS|QPS|FLOPS|TFLOPS|Hz|GHz|MHz|GB/s|MB/s|TFLOP)", re.I)
FORMULA_PAT = re.compile(r"[=≈≥≤]\s*[A-Za-z0-9_().\s+\-*/^Σ∑]|Σ\s*\(|\d+\s*[*×/]\s*\d+|[A-Za-z_]+\s*=\s*[A-Za-z0-9_]+")
CONF_PAT = re.compile(r"置信|不确定|不确定度|估计值|假设|约\s*\d|大概|可能|±|\d+%")
SRC_PAT = re.compile(r"来源|引用|参见|据\s*[A-Z]|\[R\d|R\d\]|参考文献|arXiv|DOI")
# 框架层: roadmap/设计框架语言 —— 三臂实际停留的粒度
FRAME_PAT = re.compile(r"框架|roadmap|路线图|阶段|分阶段|贡献因子|能力边界|能力上限|分解|建议|策略|架构|流程|模块|子系统|优先级|权衡|tradeoff|trade-off|路线图|规划|蓝图|骨架|顶层设计")

def density(text, pat):
    n = len(pat.findall(text))
    return n, round(n / max(len(text),1) * 1000, 3)  # per 1000 chars

def arm_text(path):
    if path.endswith(".json"):
        d = json.load(open(path))
        # SM 臂: 拼所有 node claim
        if "nodes" in d:
            parts = []
            for nd in d["nodes"]:
                if isinstance(nd, dict):
                    parts.append(str(nd.get("claim","")) + " " + str(nd.get("text","")))
            return "\n".join(parts)
        return json.dumps(d, ensure_ascii=False)
    return open(path, encoding="utf-8").read()

arms = {
    "S0_hw": os.path.join(OOOD, "k3-s0-hw.json"),
    "S1_hw": os.path.join(OOOD, "k3-s1-hw.json"),
    "B_hw":  os.path.join(OOOD, "k3-baseline-hw.txt"),
}

out = {"_doc": "OOD 附带信号量化探针: 三臂粒度 vs gold 规格深度 (机械密度统计)", "arms": {}, "gold": {}}
for name, path in arms.items():
    t = arm_text(path)
    out["arms"][name] = {
        "n_chars": len(t),
        "numunit": density(t, UNIT_PAT),
        "formula": density(t, FORMULA_PAT),
        "conf": density(t, CONF_PAT),
        "source": density(t, SRC_PAT),
        "framework": density(t, FRAME_PAT),
    }

# gold 37 units 构成: 按 kind 分组 + 规格层特征占比
gd = json.load(open(GOLD))
units = gd if isinstance(gd, list) else gd.get("units", gd.get("gold", []))
kinds = {}
spec_units = 0
for u in units:
    k = u.get("kind", "?")
    kinds[k] = kinds.get(k, 0) + 1
    txt = u.get("text", "")
    if UNIT_PAT.search(txt) or FORMULA_PAT.search(txt) or CONF_PAT.search(txt) or SRC_PAT.search(txt):
        spec_units += 1
out["gold"] = {
    "n_units": len(units),
    "kinds": kinds,
    "spec_layer_units": spec_units,
    "spec_layer_frac": round(spec_units / max(len(units),1), 3),
}

fp = os.path.join(OOOD, "granularity-probe-20261129.json")
json.dump(out, open(fp, "w"), ensure_ascii=False, indent=1)
print("saved:", fp)
print(json.dumps(out, ensure_ascii=False, indent=1))

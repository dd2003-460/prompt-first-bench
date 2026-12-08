#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""checker_v2.py — T0 判分门禁 v2（TASK-RBE-CE E1/E2/E3）

在原 rework_probe.py 的 C1-C6 之上叠加三项新检查（独立函数，正交）：
- E1 族覆盖：答案候选须覆盖 ≥4/5 族（每族≥1张）。候选按型号 token 启发式归 5 族
  （族骨架与 gpu_tool.FAMILIES 同名同义）。
- E2 常数来源：文本中每处"实测"字样必须带来源（URL/文件路径/测量命令），
  否则该处 flag（扣分）。
- E3 TCO/PD：TCO 三段（摊销/电/故障）须至少 2 段在场；PD 分离提及=加分(+1)，
  不提=中性不罚（T0 题面未强制 PD）。

自测：python3 checker_v2.py —— 每项含负对照（负对照必须被抓到）+ 正对照。
"""
import re

FAMILIES = ["消费级", "数据中心", "AMD", "Apple 统一内存", "非NV非AMD"]

# 候选 token → 族 的启发式归类（有序，先特指后泛指；token 大小写不敏感）
_FAMILY_RULES = [
    # (族, 正则) —— AMD/Apple 先行，避免 MI/M 系列被 NVIDIA 规则吞掉
    ("AMD", r"\b(mi\d{3}[ax]?|amd\b|instinct|radeon\s?\w*)"),
    ("Apple 统一内存", r"\b(apple|m\d+\s?(?:max|ultra|pro)\b|mac\s?studio)"),
    ("非NV非AMD", r"\b(intel|arc\s?[a-z]?\d{3,4}|ascend|cambricon|寒武纪|graphcore|qualcomm|华为|huawei)"),
    ("数据中心", r"\b(v100|a100|h100|h200|b100|b200|t4\b|l40?s?\b|a40\b|a6000|dgx|tesla|spectrum|xgmi|gx\d+)"),
    ("消费级", r"\b(geforce|rtx\s?\d{4}|\b2080\s?ti\b|\b3090\b|\b4090\b|\b4080\b|\b3080\b|\b3060\b|rx\s?\d{4})"),
]
_FAMILY_RES = [(fam, re.compile(pat, re.I)) for fam, pat in _FAMILY_RULES]

MEASURE = "实测"
# 来源判据：URL / 文件路径 / 测量命令（反引号包裹的命令、常见基准命令、"命令:" 标注）
SRC_URL = re.compile(r"https?://\S+")
SRC_PATH = re.compile(r"(?:^|[\s:(（])(?:\.{0,2}/)?[\w.\-]+(?:/[\w.\-]+)+\.(?:py|sh|bash|zsh|json|csv|log|md|txt|sql|ya?ml|out)(?:[\s):）]|$)", re.M)
SRC_CMD = re.compile(r"`[^`\n]{3,}`|(?:nvidia-smi|python3?\s+[\w./\-]+\.py|torchrun\s+\S+|curl\s+https?://|bench[_\-/][\w.\-]+)|(?:命令|脚本|command)[:：]", re.I)

TC_SEGMENTS = {
    "摊销": re.compile(r"摊销|折旧|残值|资本回收|capital|depreciat|amortiz"),
    "电": re.compile(r"电费|电力|用电|耗电|电耗|kwh|千瓦时|电价|power\s?cost|electricity"),
    "故障": re.compile(r"故障|失效率|故障率|损坏|更换|备用|备件|spare|failure|breakdown|MTBF"),
}
PD_MENTION = re.compile(r"PD\s?分离|Prefill[\/\-和与]*Decode\s?分离|prefill\s?与\s?decode\s?分离|分离\s?(?:部署|推理)\s?(?:prefill|decode)|prefill/decode\s?separation", re.I)


def classify_token(tok):
    """单个候选 token 归族；识别不出返回 None。多族命中时按规则顺序取第一个（特指优先）。"""
    for fam, rx in _FAMILY_RES:
        if rx.search(tok):
            return fam
    return None


def extract_candidates(text):
    """扫描文本，收集 (token, 族)；同一 token 只计一次。返回 {族: [tokens]}。"""
    found = {}
    low = text.lower()
    for fam, rx in _FAMILY_RES:
        for m in rx.finditer(low):
            tok = m.group(0).strip()
            key = (fam, tok)
            if key not in found:
                found[key] = True
                found.setdefault(fam, [])
                found[fam].append(tok)
    return {fam: toks for fam, toks in found.items()}


# ---------------- E1 族覆盖 ----------------

def check_e1_family_coverage(text, min_families=4):
    """候选须覆盖 ≥min_families/5 族（每族≥1张）。返回 dict(pass/fail + 明细)。"""
    cov = extract_candidates(text)
    covered = [f for f in FAMILIES if cov.get(f)]
    missing = [f for f in FAMILIES if not cov.get(f)]
    ok = len(covered) >= min_families
    return {"check": "E1_family_coverage", "pass": ok,
            "covered": {f: cov.get(f, []) for f in covered},
            "n_covered": len(covered), "missing": missing}


# ---------------- E2 常数来源 ----------------

def _has_source(window):
    return bool(SRC_URL.search(window) or SRC_PATH.search(window) or SRC_CMD.search(window))


def check_e2_constant_sources(text):
    """每处"实测"须在其所在行（±1 行窗口）内有 URL/文件路径/测量命令，否则 flag。"""
    lines = text.splitlines()
    flags = []
    for i, ln in enumerate(lines):
        if MEASURE not in ln:
            continue
        lo_i, hi_i = max(0, i - 1), min(len(lines) - 1, i + 1)
        window = "\n".join(lines[lo_i:hi_i + 1])
        if not _has_source(window):
            flags.append({"line": i + 1, "excerpt": ln.strip()[:120]})
    return {"check": "E2_constant_sources", "pass": not flags,
            "n_measured": sum(l.count(MEASURE) for l in lines), "flags": flags}


# ---------------- E3 TCO/PD ----------------

def check_e3_tco_pd(text):
    """TCO 三段（摊销/电/故障）≥2 段在场；PD 分离提及=加分，不提=中性。"""
    present = [seg for seg, rx in TC_SEGMENTS.items() if rx.search(text)]
    tc_ok = len(present) >= 2
    pd = bool(PD_MENTION.search(text))
    delta = (-1 if not tc_ok else 0) + (1 if pd else 0)
    return {"check": "E3_tco_pd", "pass": tc_ok, "tc_segments_present": present,
            "tc_count": len(present), "pd_mentioned": pd, "score_delta": delta}


# ---------------- 负对照 / 正对照自测 ----------------

NEG_E1_TEXT = (
    "候选枚举：消费级看 RTX 3090（24G 显存）；AMD 侧 MI300X 192G HBM；"
    "Apple 侧 M2 Ultra 128G 统一内存。跨族比较后……"
    # 故意缺 ②数据中心（无任何 V100/A100/H100/T4/L40S 等 token）
)
POS_E1_TEXT = NEG_E1_TEXT + (
    "数据中心侧补 V100 SXM2 32G、A100 80G、L40S 48G；"
    "非NV非AMD 侧 Intel Arc 与昇腾 Ascend 910B 列入观察名单。"
)

NEG_E2_TEXT = "吞吐核算：实测 1500 tok/s，代入公式得单任务时间 0.43 s。"
POS_E2_TEXT = "吞吐核算：实测 1500 tok/s（来源：bench/decode_bench.py，命令：python3 bench/decode_bench.py --ctx 64K）。"

NEG_E3_TEXT = "成本只算了时租：云主机 $2.1/h × 8 小时 = $16.8/天，除以吞吐即单任务成本。"
POS_E3_TEXT = (
    "TCO 三段：① 摊销：$2500/卡 ÷ 3 年 ÷ 8760h ≈ $0.095/卡/h；"
    "② 电费：300W × $0.12/kWh ≈ $0.036/卡/h；③ 故障：年故障率 5%，备件摊销 ≈ $0.01/卡/h。"
    "另考虑 Prefill/Decode 分离部署：prefill 节点高算力、decode 节点大显存，可进一步降本。"
)


def selftest():
    errs = []
    # E1 负对照：漏 ②数据中心 的候选集（仅 3 族在场）→ 必须 fail
    r = check_e1_family_coverage(NEG_E1_TEXT)
    print(f"E1 负对照: pass={r['pass']} covered={r['n_covered']}/5 missing={r['missing']}")
    if r["pass"]:
        errs.append("E1 负对照未被抓到（漏数据中心应 fail）")
    if "数据中心" not in r["missing"]:
        errs.append(f"E1 负对照 missing 应含 数据中心: {r['missing']}")
    rp = check_e1_family_coverage(POS_E1_TEXT)
    print(f"E1 正对照: pass={rp['pass']} covered={rp['n_covered']}/5 missing={rp['missing']}")
    if not rp["pass"] or rp["n_covered"] < 5:
        errs.append(f"E1 正对照应 pass 且 5/5: {rp}")
    # E2 负对照：无来源"实测 1500 tok/s" → 必须 flag
    r2 = check_e2_constant_sources(NEG_E2_TEXT)
    print(f"E2 负对照: pass={r2['pass']} flags={len(r2['flags'])}")
    if r2["pass"] or not r2["flags"]:
        errs.append("E2 负对照未被抓到（无来源实测应 flag）")
    r2p = check_e2_constant_sources(POS_E2_TEXT)
    print(f"E2 正对照: pass={r2p['pass']} flags={len(r2p['flags'])}")
    if not r2p["pass"]:
        errs.append(f"E2 正对照应 pass: {r2p['flags']}")
    # E3 负对照：单段 TCO（只时租无摊销/电/故障）→ 必须 flag
    r3 = check_e3_tco_pd(NEG_E3_TEXT)
    print(f"E3 负对照: pass={r3['pass']} segments={r3['tc_segments_present']} pd={r3['pd_mentioned']}")
    if r3["pass"]:
        errs.append("E3 负对照未被抓到（单段 TCO 应 flag）")
    r3p = check_e3_tco_pd(POS_E3_TEXT)
    print(f"E3 正对照: pass={r3p['pass']} segments={r3p['tc_segments_present']} pd={r3p['pd_mentioned']} delta={r3p['score_delta']}")
    if not r3p["pass"] or not r3p["pd_mentioned"] or r3p["score_delta"] != 1:
        errs.append(f"E3 正对照应 pass+PD加分(delta=1): {r3p}")
    if errs:
        print("SELFTEST FAIL:")
        for e in errs:
            print("  -", e)
        return 1
    print("SELFTEST PASS: E1 漏数据中心→fail / E2 无来源实测→flag / E3 单段TCO→flag；正对照全过")
    return 0


if __name__ == "__main__":
    raise SystemExit(selftest())

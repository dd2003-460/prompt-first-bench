#!/usr/bin/env python3
"""T35④ 因果探针: 新 P4(含 T35 公式形式强制) vs 旧 P4(剥离 T35 段) 对模型输出公式形式的影响。
同一 fact table(sm-t0-r5e-r1.json 的 55 节点) + 同一问题, 各调一次本地 27b(temp=0),
度量: 定量行里 `量=表达式` 形式占比 + 符号变量使用数。
用法: python3 t35-p4-probe.py
产物: t35-p4-probe-{new,old}.md + t35-p4-probe-receipt.json
"""
import json, re, sys
from pathlib import Path

BASE = Path("/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation")
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "oood-probe" / "s1"))
from prompts import P4_SYNTHESIZE  # noqa
from ablation_harness import call_llm  # noqa

SRC = BASE / "oood-probe" / "sm-t0-r5e-r1.json"

def build_fact_table(nodes):
    from collections import defaultdict
    by_lv = defaultdict(list)
    for n in nodes:
        by_lv[n["level"]].append(n)
    parts = []
    for lv in sorted(by_lv, key=lambda x: str(x).lstrip("L")):
        seg = "\n".join(
            f"{n['id']} ({lv}): {n.get('corrected_claim') or n['claim']}  [status={n.get('status')}]"
            for n in by_lv[lv])
        if len(seg) > 12000:
            seg = seg[:8000] + "\n[...中间省略...]\n" + seg[-4000:]
        parts.append(f"【第 {lv} 层事实】\n{seg}")
    return "\n\n".join(parts)

def strip_t35(text):
    """从新 P4 剥掉 T35 段, 还原旧 P4(字节级=修改前版本)。"""
    i = text.find("【公式形式强制（T35")
    assert i >= 0, "T35 段未找到"
    j = text.find("\n", i)
    assert j > i
    return text[:i] + text[j + 1:]

def measure(out):
    """定量行 = 含数字的行; 公式形式 = 含 '=' 且等号两侧都有内容(量=表达式)。"""
    lines = [l for l in out.splitlines() if re.search(r"\d", l) and l.strip()]
    formula = [l for l in lines if re.search(r"=\s*\S|\S\s*=\s*\S", l)
               and not re.search(r"^\s*(#|>|[-*•]\s*$)", l)]
    sym = len(set(re.findall(r"[a-z_][a-z_0-9]{1,}(?![\w=:/])", out.lower())))
    return {
        "n_quant_lines": len(lines),
        "n_formula_lines": len(formula),
        "formula_frac": round(len(formula) / len(lines), 3) if lines else None,
        "n_symbol_tokens": sym,
        "out_chars": len(out),
    }

def main():
    d = json.loads(SRC.read_text())
    q, fact_table = d["question"], build_fact_table(d["nodes"])
    new_prompt = P4_SYNTHESIZE.format(question=q, fact_table=fact_table)
    old_prompt = strip_t35(P4_SYNTHESIZE).format(question=q, fact_table=fact_table)
    assert "T35" not in old_prompt and "T35" in new_prompt
    out = {}
    for tag, p in (("new", new_prompt), ("old", old_prompt)):
        ans, _ = call_llm(p, max_tokens=4000, temperature=0.0, retries=2)
        (BASE / "oood-probe" / f"t35-p4-probe-{tag}.md").write_text(ans or "(空)")
        out[tag] = measure(ans or "")
        print(f"[{tag}] {out[tag]}", flush=True)
    receipt = {
        "probe": "T35④ 新P4 vs 旧P4 公式形式因果探针",
        "fact_table_src": str(SRC.name),
        "n_nodes": len(d["nodes"]),
        "results": out,
        "delta_formula_frac": round((out["new"]["formula_frac"] or 0) - (out["old"]["formula_frac"] or 0), 3),
    }
    (BASE / "oood-probe" / "t35-p4-probe-receipt.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=1))
    print(json.dumps(receipt, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()

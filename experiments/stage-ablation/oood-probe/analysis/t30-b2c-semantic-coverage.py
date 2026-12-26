#!/usr/bin/env python3
"""T30 B2c 数量级语义覆盖判据（证伪探针 v2, 12-27）。

B2b v1 (公式级代数特例) 被证明是坏仪器:
  - 候选池 fallback 取"前10个公式节点"=内存/带宽公式, 与成本等式无关 → LLM 正确返回空 mapping
  - gold 中文项 (一次性/电费/占空比) 被 normalize 映射成 X 占位符, 结构丢失
  - v1 判据=映射后代数恒等, 表达不了"模型比 gold 更细" (D 预判: 更细变量没法相消)
0/30 因此是假阴性风险, 不能当证伪结论。

B2c 判据 (quantity-level semantic coverage):
  对 gold 的 10 个物理量, LLM 直接看原始公式 (不经 normalize, 无中文→X 丢失),
  判模型树里哪个节点定义了同一物理量 (允许更细粒度/不同记号/gold 是其特例)。
  覆盖 = 该量有 high/medium 置信的匹配节点。
fixture 自检: recall (gold 自身在候选中必命中) + precision (无关公式必不命中)。
证伪门: 全 run 覆盖 <50% → goal 前提被驳 (27b 建模能力不足), 走失败降级。
输出 t30-b2c-semantic-coverage.json。
"""
import json, re, sys, hashlib, urllib.request
from pathlib import Path
import importlib.util
_spec = importlib.util.spec_from_file_location("b2a", Path(__file__).parent / "t30-b2a-mvp-diff.py")
_b2a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_b2a)
is_true_equation, HERE, GOLD = _b2a.is_true_equation, _b2a.HERE, _b2a.GOLD

API = "http://127.0.0.1:8787/v1/chat/completions"
CACHE = Path(__file__).parent / ".b2c-semantic-cache.json"


def call_llm(prompt: str, max_tokens=2000, temperature=0.2):
    body = json.dumps({"model": "qwen3.8-27b-mtp", "temperature": temperature,
                       "max_tokens": max_tokens,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.load(r)
    return d["choices"][0]["message"]["content"] or ""


def extract_json(s: str):
    m = re.search(r"\{.*\}", s, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def judge_quantity(qid: str, qlabel: str, qformula: str, cands: list, tag: str):
    """cands: [(node_id, formula_raw)]。返回 {node_id|None, confidence, reason}。"""
    key = hashlib.sha1(("|".join([tag, qid, qformula] + [c[0] for c in cands])).encode()).hexdigest()[:16]
    cache = json.load(open(CACHE)) if CACHE.exists() else {}
    if key in cache:
        return cache[key]
    ctxt = "\n".join(f"- {nid}: {f[:90]}" for nid, f in cands)
    p = (f"你在审查一个 LLM 生成的建模树是否覆盖了参考模型的一个物理量。\n"
         f"参考物理量: {qlabel}\n参考公式: {qformula}\n\n"
         f"候选节点 (id: 公式):\n{ctxt}\n\n"
         f"判断: 哪个候选节点定义了【同一个物理量】(该量本身, 不是它的输入/组件)?\n"
         f"允许: 候选更细粒度(更多参数/项)、记号不同、参考公式是候选的特例(候选更一般)。\n"
         f"不允许: 计算该量所需的输入量/分量/上游量(即使它是该量的必要成分, 例: 功率是电费的输入但功率≠电费);\n"
         f"         只是相关/上下游/同一主题但不同量。\n"
         f'只输出 JSON: {{"node_id": "<id>" 或 null, "confidence": "high"|"medium"|"low", '
         f'"reason": "<一句话>"}}')
    out = call_llm(p)
    d = extract_json(out) or {}
    nid = d.get("node_id")
    res = {"node_id": nid if nid and nid != "null" else None,
           "confidence": (d.get("confidence") or "").lower(),
           "reason": (d.get("reason") or "")[:120]}
    cache[key] = res
    json.dump(cache, open(CACHE, "w"), ensure_ascii=False, indent=1)
    return res


def main():
    g = json.load(open(GOLD))["nodes"]
    gold_eq = [n for n in g if is_true_equation((n.get("formula") or "").strip())]
    print(f"gold 物理量: {len(gold_eq)}")

    # ── fixture recall: gold 自身在候选中必命中 (5 个量) ──
    fx_recall = []
    for gn in gold_eq[:5]:
        cands = [(gn["id"], gn["formula"])] + \
                [("distractor1", "d = v * t"), ("distractor2", "F = m * a"),
                 ("distractor3", "P = I^2 * R"), ("distractor4", "S = pi * r^2")]
        r = judge_quantity(gn["id"], gn.get("label", ""), gn["formula"], cands, "fx_recall")
        hit = r["node_id"] == gn["id"]
        fx_recall.append({"qid": gn["id"], "hit": hit, **r})
        print(f"[fixture recall] {gn['id']:10s} hit={hit} conf={r['confidence']}")
    n_rec = sum(1 for x in fx_recall if x["hit"])

    # ── fixture precision: 无关公式必不命中 (同 5 个量) ──
    fx_prec = []
    for gn in gold_eq[:5]:
        cands = [("u1", "d = v * t"), ("u2", "F = m * a"), ("u3", "P = I^2 * R"),
                 ("u4", "S = pi * r^2"), ("u5", "E = h * nu")]
        r = judge_quantity(gn["id"], gn.get("label", ""), gn["formula"], cands, "fx_prec")
        miss = r["node_id"] is None
        fx_prec.append({"qid": gn["id"], "correct_miss": miss, **r})
        print(f"[fixture prec  ] {gn['id']:10s} correct_miss={miss} (picked={r['node_id']})")
    n_prec = sum(1 for x in fx_prec if x["correct_miss"])

    print(f"\nfixture: recall {n_rec}/{len(fx_recall)}, precision {n_prec}/{len(fx_prec)}")
    if n_rec < len(fx_recall) or n_prec < len(fx_prec):
        print("[FAIL] fixture 未过 → 判据不可用, 停止 (不硬凑)")
        json.dump({"fixture_recall": fx_recall, "fixture_precision": fx_prec,
                   "verdict": "fixture_fail"},
                  open(HERE / "t30-b2c-semantic-coverage.json", "w"), ensure_ascii=False, indent=2)
        sys.exit(1)

    # ── 主判定: 10 量 × 3 run, 候选=全部公式节点 ──
    rows = []
    for rep in (1, 2, 3):
        d = json.load(open(HERE / f"sm-realtask-defclosure-27b-r{rep}.json"))
        fnodes = [(n["id"], (n.get("formula") or "").strip())
                  for n in d["nodes"] if n.get("formula") and n["id"] != "ROOT"]
        print(f"\n=== r{rep} 语义覆盖 ({len(fnodes)} 候选) ===")
        n_cov = 0
        for gn in gold_eq:
            r = judge_quantity(gn["id"], gn.get("label", ""), gn["formula"], fnodes, f"r{rep}")
            covered = r["node_id"] is not None and r["confidence"] in ("high", "medium")
            if covered:
                n_cov += 1
            rows.append({"rep": rep, "qid": gn["id"], "qlabel": gn.get("label", ""),
                         "qformula": gn["formula"][:80], "covered": covered, **r})
            print(f"  [{'COVERED' if covered else 'miss   '}] {gn['id']:10s} "
                  f"→ {r['node_id']} ({r['confidence']}) {r['reason'][:50]}")
        print(f"  r{rep} 覆盖: {n_cov}/{len(gold_eq)}")

    total = sum(1 for r in rows if r["covered"])
    out = {"fixture_recall": fx_recall, "fixture_precision": fx_prec,
           "n_gold": len(gold_eq), "total_covered": total,
           "per_run": {str(rep): sum(1 for r in rows if r["rep"] == rep and r["covered"])
                       for rep in (1, 2, 3)}, "rows": rows,
           "note": "B2c 数量级语义覆盖; 证伪门: 全 run <50% → goal 前提被驳, 走失败降级"}
    json.dump(out, open(HERE / "t30-b2c-semantic-coverage.json", "w"), ensure_ascii=False, indent=2)
    print(f"\n[written] t30-b2c-semantic-coverage.json  total={total}/{len(gold_eq) * 3}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""T28 v3 n=3 机械分析 (A1/A2/A3/A6 零 LLM).
用法: python3 t28-v3-mech-analysis.py
输入: sm-realtask-defclosure-27b-r{1,2,3}.json (v3 干净 n=3 落盘)
输出: t28-v3-mech-report.json
A4 (gold 覆盖) 需 LLM judge, 由 score-arm-goldcov.py 单独跑, 本脚本不碰.
"""
import json, collections, os, sys

AB = os.path.dirname(os.path.abspath(__file__))
PLACEHOLDER_RE = __import__("re").compile(
    r"待核验|待定|占位|TODO|TBD|暂估|先验估算|未知|unknown|placeholder|\?\?\?",
    __import__("re").IGNORECASE)

def load(rep):
    fp = f"{AB}/sm-realtask-defclosure-27b-r{rep}.json"
    if not os.path.exists(fp):
        return None
    return json.load(open(fp))

def analyze(rep):
    d = load(rep)
    if d is None:
        return None
    nodes = d["nodes"]
    recv = d.get("def_closure_receipt") or {}
    st = collections.Counter(n.get("status") for n in nodes)
    sr = collections.Counter(n.get("stop_reason") or "(none)" for n in nodes)
    # 叶子 = 无子节点
    def is_leaf(nid):
        return not any(nid in (m.get("parent_ids") or []) for m in nodes if m["id"] != nid)
    leaves = [n for n in nodes if is_leaf(n["id"])]
    # A1: verified+缺定义+叶子 (v3 receipt 已同口径, 这里独立复算交叉验)
    # 口径 (S88 声明): 排除 root (source=given 且无父) / wpoint / T26 维度动词豁免
    def has_def(n):
        return bool((n.get("formula") or "").strip() or (n.get("description") or "").strip())
    def is_exempt(n):
        if not (n.get("parent_ids") or []) and n.get("source") == "given":
            return True  # root
        claim = (n.get("claim") or "") + (n.get("description") or "")
        if "wpoint" in claim or "workpoint" in claim.lower():
            return True
        return False
    a1_leak = [n for n in nodes if n.get("status") == "verified" and not has_def(n)
               and is_leaf(n["id"]) and not is_exempt(n)]
    a1_exempt_missing = [n for n in nodes if n.get("status") == "verified" and not has_def(n)
                         and is_leaf(n["id"]) and is_exempt(n)]
    # 占位定义 (软口径, S89 二级统计)
    placeholder = [n for n in leaves if has_def(n) and
                   (PLACEHOLDER_RE.search(n.get("formula") or "") or
                    PLACEHOLDER_RE.search(n.get("description") or ""))]
    # A3: 定义回填锚点率 (reworked_ok 中 anchored 比例)
    tgt = recv.get("targets", [])
    reworked = [t for t in tgt if t.get("ok")]
    anchored = [t for t in reworked if t.get("anchored")]
    # A6: 成本
    wall_main = d.get("wall_sec")
    wall_closure = recv.get("wall_sec")
    n_llm = recv.get("n_llm_calls", 0)
    n_search = recv.get("n_search_calls", 0)
    n_search_hits = recv.get("n_search_hits", 0)
    # 假叶子比例 (A2 核心: budget+unresolved 是结构时机假叶子)
    # 口径修正 (S89): 分子分母都用叶子 (原实现分子=全节点计数, 分母=叶子数, 口径错)
    leaf_sr = collections.Counter(n.get("stop_reason") or "(none)" for n in leaves)
    fake = leaf_sr.get("budget", 0) + leaf_sr.get("unresolved", 0)
    return {
        "rep": rep,
        "n_nodes": len(nodes),
        "status_dist": dict(st),
        "stop_reason_dist": dict(sr),
        "n_leaves": len(leaves),
        "leaf_stop_reason_dist": dict(leaf_sr),
        "fake_leaf_ratio": round(fake / max(len(leaves), 1), 3),
        "a1": {
            "verified_leaves_missing_def_independent": len(a1_leak),
            "a1_leak_ids": [n["id"] for n in a1_leak],
            "receipt_n_verified_leaves_missing_def": recv.get("n_verified_leaves_missing_def"),
            "receipt_n_exempt_leaves_missing_def": recv.get("n_exempt_leaves_missing_def"),
            "independent_exempt_missing": len(a1_exempt_missing),
            "independent_exempt_ids": [n["id"] for n in a1_exempt_missing],
            "undefined_accepted": st.get("undefined-accepted", 0),
            "placeholder_def_leaves": len(placeholder),
            "placeholder_ids": [n["id"] for n in placeholder],
        },
        "a3": {
            "n_targets": len(tgt),
            "reworked_ok": len(reworked),
            "anchored_after": len(anchored),
            "anchor_rate": round(len(anchored) / max(len(reworked), 1), 3),
            "n_search_calls": n_search,
            "n_search_hits": n_search_hits,
        },
        "a6": {
            "wall_main_sec": wall_main,
            "wall_closure_sec": wall_closure,
            "n_llm_calls_closure": n_llm,
            "n_search_calls_closure": n_search,
        },
        "targets_detail": tgt,
    }

def main():
    reps = sys.argv[1:] or ["1", "2", "3"]
    out = {}
    for r in reps:
        a = analyze(r)
        if a:
            out[f"r{r}"] = a
        else:
            print(f"[warn] r{r} 未落盘, 跳过", file=sys.stderr)
    if not out:
        print("[error] 无落盘产物, 等 v3 n=3 完成", file=sys.stderr)
        sys.exit(1)
    fp = f"{AB}/t28-v3-mech-report.json"
    json.dump(out, open(fp, "w"), ensure_ascii=False, indent=1)
    print(f"[ok] 写入 {fp}")
    for r, a in out.items():
        print(f"\n=== {r} === nodes={a['n_nodes']} leaves={a['n_leaves']} 假叶子率={a['fake_leaf_ratio']}")
        print(f"  leaf_stop_reason={a['leaf_stop_reason_dist']}")
        print(f"  stop_reason={a['stop_reason_dist']}")
        print(f"  A1: 独立复算泄漏={a['a1']['verified_leaves_missing_def_independent']} "
              f"receipt={a['a1']['receipt_n_verified_leaves_missing_def']} "
              f"豁免={a['a1']['receipt_n_exempt_leaves_missing_def']}(独立:{a['a1'].get('independent_exempt_ids')}) "
              f"undefined-accepted={a['a1']['undefined_accepted']} 占位={a['a1']['placeholder_def_leaves']}")
        print(f"  A3: targets={a['a3']['n_targets']} reworked_ok={a['a3']['reworked_ok']} "
              f"anchored={a['a3']['anchored_after']} anchor_rate={a['a3']['anchor_rate']} "
              f"search={a['a3']['n_search_calls']} hits={a['a3']['n_search_hits']}")
        print(f"  A6: wall_main={a['a6']['wall_main_sec']}s closure={a['a6']['wall_closure_sec']}s "
              f"llm={a['a6']['n_llm_calls_closure']} search={a['a6']['n_search_calls_closure']}")

if __name__ == "__main__":
    main()

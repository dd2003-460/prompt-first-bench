#!/usr/bin/env python3
"""rubric-v6 全量重判 vs v5 原判定对比分析。

输入:
  v5: oood-probe/sm-t0-*-r*-pernode-v5.json（原 judge 判定, 10 run × 44 节点）
  v6: modules/A-eval-infra/mechanical-judgment/rubric-v6/sm-t0-*-r*-pernode-v6.json（追加定量锚条款后重判）
  72 条 FP 信号: modules/G-think-mechanism/autonomous-reliability/judge-calibration-candidates.md（需先转 json, 见 build_fp72.py）
  反向 22 条: modules/A-eval-infra/mechanical-judgment/reverse-22-detail.json

产出: modules/A-eval-infra/mechanical-judgment/rubric-v6-analysis.json + .md
维度:
  1. 翻转矩阵 2x2（v5 hit/miss × v6 hit/miss）
  2. hit→miss 翻转里: 72 条 FP 信号命中几条（拦截率）/ 非 FP 信号几条（误伤候选）
  3. 反向 22 条（v5=miss）在 v6 是否保持 miss（保持率）
  4. 按 gold 节点聚合的翻转分布
"""
import json, os, re

BASE = "/Users/a1-6/Desktop/workspace/pfb"
V5_DIR = f"{BASE}/experiments/stage-ablation/oood-probe"
V6_DIR = f"{BASE}/modules/A-eval-infra/mechanical-judgment/rubric-v6"
OUT = f"{BASE}/modules/A-eval-infra/mechanical-judgment/rubric-v6-analysis"
RUNS = [f"sm-t0-{a}-r{r}" for a, r in [("bare",1),("bare",2),("closure",1),("closure",2),
                                        ("r5a",1),("r5a",2),("r5c",1),("r5c",2),("r5e",1),("r5e",2)]]


def load_verdicts(fp):
    d = json.load(open(fp, encoding="utf-8"))
    out = {}
    for v in d["verdicts"]:
        assert isinstance(v["hit"], bool), f"hit 非 bool: {fp} {v['gold_id']} {type(v['hit'])}"
        out[v["gold_id"]] = v
    return out


def main():
    # 收集 v5/v6
    pairs = {}
    for run in RUNS:
        v5f, v6f = f"{V5_DIR}/{run}-pernode-v5.json", f"{V6_DIR}/{run}-pernode-v6.json"
        if not os.path.exists(v6f):
            print(f"WARN: v6 missing {run}", flush=True)
            continue
        pairs[run] = (load_verdicts(v5f), load_verdicts(v6f))

    # FP 信号集: 节点级类别（l2-attribution.md 三分类表）。
    # 个体级 72 条拆分需原始逐 run 答案（未全落盘），改用节点级类别评估:
    # "该类别节点的 v5-hit 判定里, v6 翻 miss 的比例" —— 对 rubric 修复目的更直接。
    # 类别: 规则太窄(judge 对, 不应翻) / judge真错(应翻) / 部分在场(应翻) / 未归因(89条外的 hit)
    node_cat = {
        "N-1.1.2": "rule_narrow", "N-1.3": "judge_error", "N-3.1.1": "judge_error",
        "N-3.2.9.2": "mixed", "N-3.2.5": "partial", "N-0": "partial",
        "N-3.1.3": "mixed", "N-5": "rule_narrow", "N-1.1.1": "partial",
        "N-1.3.2": "mixed", "N-2.2": "judge_error", "N-3.2.6.2": "judge_error",
        "N-3.2.8.3": "judge_error", "N-2.1": "partial", "N-3.2.9.3": "judge_error",
        "N-1.3.1": "partial", "N-3.2.4": "judge_error", "N-3.2.8": "judge_error",
        "N-3.2.9.1": "judge_error",
    }
    print(f"loaded node-level categories: {len(node_cat)} nodes (l2-attribution.md)", flush=True)

    # 反向 22 条
    rev22 = set()
    rev_fp = f"{BASE}/modules/A-eval-infra/mechanical-judgment/reverse-22-detail.json"
    if os.path.exists(rev_fp):
        for it in json.load(open(rev_fp))["items"]:
            rev22.add((it["run"], it["gold_id"]))
        print(f"loaded 22 reverse: {len(rev22)}", flush=True)

    # 翻转矩阵
    matrix = {"hh": 0, "hm": 0, "mh": 0, "mm": 0}
    flips_hm = []  # v5 hit → v6 miss
    flips_mh = []  # v5 miss → v6 hit
    for run, (v5, v6) in pairs.items():
        for gid, a in v5.items():
            b = v6.get(gid)
            if b is None:
                continue
            key = ("h" if a["hit"] else "m") + ("h" if b["hit"] else "m")
            matrix[key] += 1
            if key == "hm":
                flips_hm.append({"run": run, "gold_id": gid,
                                 "category": node_cat.get(gid, "unattributed"),
                                 "in_rev22": (run, gid) in rev22,
                                 "v5_reason": a["reason"], "v6_reason": b["reason"]})
            elif key == "mh":
                flips_mh.append({"run": run, "gold_id": gid,
                                 "category": node_cat.get(gid, "unattributed"),
                                 "in_rev22": (run, gid) in rev22,
                                 "v5_reason": a["reason"], "v6_reason": b["reason"]})

    # 按 L2 类别的翻转率: 该类别节点的 v5-hit 判定里 v6 翻 miss 的比例
    cat_stats = {}
    for run, (v5, v6) in pairs.items():
        for gid, a in v5.items():
            cat = node_cat.get(gid)
            if cat is None or not a["hit"]:
                continue
            st = cat_stats.setdefault(cat, {"v5_hits": 0, "flipped": 0})
            st["v5_hits"] += 1
            if not v6.get(gid, {}).get("hit", False):
                st["flipped"] += 1
    for st in cat_stats.values():
        st["flip_rate"] = round(st["flipped"] / st["v5_hits"], 4) if st["v5_hits"] else None

    # 反向 22 条保持率
    rev_kept = sum(1 for (run, gid) in rev22 if (run, gid) in pairs and
                   not pairs[run][1].get(gid, {}).get("hit", False))

    n = sum(matrix.values())
    out = {
        "kind": "rubric_v6_analysis", "n_judgments": n,
        "flip_matrix": matrix,
        "flip_rates": {k: round(v / n, 4) for k, v in matrix.items()},
        "hits_v5": matrix["hh"] + matrix["hm"], "hits_v6": matrix["hh"] + matrix["mh"],
        "category_flip_stats": cat_stats,
        "rev22_kept_miss": rev_kept, "rev22_total": len(rev22),
        "flips_hm_detail": flips_hm, "flips_mh_detail": flips_mh,
    }
    json.dump(out, open(f"{OUT}.json", "w"), ensure_ascii=False, indent=1)

    # 人类可读
    L = ["# origin: ai", "# rubric-v6 全量重判 vs v5 对比", "",
         f"- 判定总数: {n}",
         f"- 翻转矩阵: hh={matrix['hh']} hm={matrix['hm']}(v5 hit→v6 miss) mh={matrix['mh']}(v5 miss→v6 hit) mm={matrix['mm']}",
         f"- hit 总数: v5 {out['hits_v5']} → v6 {out['hits_v6']}",
         f"- 反向 22 条保持 miss: {rev_kept}/{len(rev22)}", "",
         "## 按 L2 归因类别的翻转率（该类别节点 v5-hit 里 v6 翻 miss 的比例）",
         "| 类别 | v5 hit 数 | 翻 miss | 翻转率 | 期望方向 |",
         "|------|-----------|---------|--------|----------|",
         "| judge_error（judge 真错） | " + str(cat_stats.get("judge_error", {}).get("v5_hits", 0)) + " | " + str(cat_stats.get("judge_error", {}).get("flipped", 0)) + " | " + str(cat_stats.get("judge_error", {}).get("flip_rate")) + " | 应高（修复目标） |",
         "| partial（部分在场） | " + str(cat_stats.get("partial", {}).get("v5_hits", 0)) + " | " + str(cat_stats.get("partial", {}).get("flipped", 0)) + " | " + str(cat_stats.get("partial", {}).get("flip_rate")) + " | 应高（修复目标） |",
         "| mixed（混合节点） | " + str(cat_stats.get("mixed", {}).get("v5_hits", 0)) + " | " + str(cat_stats.get("mixed", {}).get("flipped", 0)) + " | " + str(cat_stats.get("mixed", {}).get("flip_rate")) + " | 中性 |",
         "| rule_narrow（规则太窄） | " + str(cat_stats.get("rule_narrow", {}).get("v5_hits", 0)) + " | " + str(cat_stats.get("rule_narrow", {}).get("flipped", 0)) + " | " + str(cat_stats.get("rule_narrow", {}).get("flip_rate")) + " | 应低（误伤警戒） |", ""]
    if flips_hm:
        L.append(f"## hit→miss 翻转明细 ({len(flips_hm)} 条)")
        for f in flips_hm:
            tag = f" [{f['category']}]"
            L.append(f"- {f['run']} {f['gold_id']}{tag}: v6={f['v6_reason'][:60]}")
    if flips_mh:
        L.append(f"\n## miss→hit 翻转明细 ({len(flips_mh)} 条) — 误伤候选, 逐条人核")
        for f in flips_mh:
            tag = f" [{f['category']}]"
            L.append(f"- {f['run']} {f['gold_id']}{tag}: v5={f['v5_reason'][:40]} → v6={f['v6_reason'][:60]}")
    open(f"{OUT}.md", "w").write("\n".join(L))
    print(f"\nDONE: matrix={matrix} rev22_kept={rev_kept}/{len(rev22)}", flush=True)
    print(f"hits: v5={out['hits_v5']} v6={out['hits_v6']}", flush=True)
    print(f"cat_flip: {json.dumps(cat_stats, ensure_ascii=False)}", flush=True)


if __name__ == "__main__":
    main()

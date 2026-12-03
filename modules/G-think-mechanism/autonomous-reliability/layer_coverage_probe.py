#!/usr/bin/env python3
# T16 机械层：阶梯计数筛查（layer coverage probe）
# 纯机械、零 LLM 调用、不联网。stdlib only。
#
# 输入：
#   --run <run.json>          节点树（nodes[]: id/claim/evidence/level/...）
#   --gold-tree <gold-tree.md>  37 节点 gold 树（仅用于层级核对/审计，层级以 keyword-table 为准）
#   --keywords <keyword-table.json>  [{gold_id, layer, claim_excerpt, keywords[]}]
#   --goldcov <goldcov.json>  per-node 判分（两种 schema：covered_nodes 列表 / verdicts[].hit）
#
# 输出（stdout）：
#   每层（L1-L4）机械在场覆盖率 = 该层 gold 节点中「至少 1 个关键词在 run 全文出现」的占比
#   每节点机械在场判定 {gold_id: bool}
#   机械在场 vs goldcov per-node 的混淆矩阵（TP/FP/FN/TN）+ 一致率（总体 + 分层）
#   FP 清单（机械 hit / per-node miss）与 FN 清单（机械 miss / per-node hit）
#
# 用法：
#   python3 layer_coverage_probe.py \
#     --run <run.json> --goldcov <goldcov.json> --keywords keyword-table.json \
#     [--gold-tree gold-tree.md] [--label ARM_NAME]

import argparse
import json
import re
import sys
from collections import defaultdict

LAYER_ORDER = ["L1", "L2", "L3", "L4"]


def norm_keyword(kw: str) -> str:
    """关键词归一化：strip + 折叠空白 + 小写（中文不受影响）。"""
    return re.sub(r"\s+", " ", kw.strip()).lower()


def is_ascii(kw: str) -> bool:
    return all(ord(c) < 128 for c in kw)


def make_matcher(kw: str):
    """ASCII 关键词用词边界（避免 'sm' 命中 'smb'/'msm'）；CJK 用子串。"""
    nk = norm_keyword(kw)
    if is_ascii(nk):
        pat = re.compile(r"(?<![a-z0-9])" + re.escape(nk) + r"(?![a-z0-9])")
    else:
        pat = None  # 子串匹配
    def match(text_lower: str) -> bool:
        if pat is not None:
            return pat.search(text_lower) is not None
        return nk in text_lower
    return match


def full_text_of_run(run_path: str) -> str:
    """拼接所有节点的 claim + evidence（大小写不敏感由调用方 lower）。"""
    with open(run_path, encoding="utf-8") as f:
        d = json.load(f)
    parts = []
    for n in d.get("nodes", []):
        c = n.get("claim")
        if c:
            parts.append(str(c))
        e = n.get("evidence")
        if e:
            parts.append(str(e))
    return "\n".join(parts)


def normalize_goldcov(goldcov_path: str, gold_ids: set) -> dict:
    """归一化 goldcov 两种 schema → {gold_id: bool}。
    schema A: covered_nodes: [{gold_id, ...}]（命中集合）
    schema B: verdicts: [{gold_id, hit, ...}]（per-node 布尔）
    """
    with open(goldcov_path, encoding="utf-8") as f:
        d = json.load(f)
    out = {}
    if isinstance(d.get("verdicts"), list) and d["verdicts"]:
        for v in d["verdicts"]:
            gid = v.get("gold_id")
            if gid in gold_ids:
                out[gid] = bool(v.get("hit"))
    elif isinstance(d.get("covered_nodes"), list):
        covered = {v.get("gold_id") for v in d["covered_nodes"]}
        for gid in gold_ids:
            out[gid] = gid in covered
    else:
        raise ValueError(f"unrecognized goldcov schema in {goldcov_path}")
    missing = gold_ids - set(out)
    if missing:
        print(f"[warn] goldcov 缺少 {sorted(missing)}，按 miss 处理", file=sys.stderr)
        for gid in missing:
            out[gid] = False
    return out


def mechanical_presence(full_text_lower: str, keyword_table: list) -> dict:
    """每 gold 节点：至少 1 个关键词在场 → True。"""
    presence = {}
    for entry in keyword_table:
        gid = entry["gold_id"]
        matchers = [make_matcher(kw) for kw in entry.get("keywords", [])]
        presence[gid] = any(m(full_text_lower) for m in matchers)
    return presence


def layer_of(entry: dict) -> str:
    return entry.get("layer", "L?")


def confusion(presence: dict, goldcov: dict, gold_ids: set):
    """以 goldcov per-node 为基准（positive=hit），机械在场为预测（positive=present）。"""
    tp = fp = fn = tn = 0
    fp_list, fn_list = [], []
    for gid in sorted(gold_ids):
        pred = presence.get(gid, False)
        truth = goldcov.get(gid, False)
        if pred and truth:
            tp += 1
        elif pred and not truth:
            fp += 1
            fp_list.append(gid)
        elif (not pred) and truth:
            fn += 1
            fn_list.append(gid)
        else:
            tn += 1
    n = len(gold_ids)
    agree = (tp + tn) / n if n else float("nan")
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "agreement": agree, "fp_list": fp_list, "fn_list": fn_list}


def main():
    ap = argparse.ArgumentParser(description="T16 layer coverage probe (mechanical, zero-LLM)")
    ap.add_argument("--run", required=True)
    ap.add_argument("--goldcov", required=True)
    ap.add_argument("--keywords", required=True)
    ap.add_argument("--gold-tree", default=None, help="audit only: 层级核对")
    ap.add_argument("--label", default=None, help="arm label for output")
    ap.add_argument("--json", dest="json_out", default=None,
                    help="write machine-readable result to this path")
    args = ap.parse_args()

    with open(args.keywords, encoding="utf-8") as f:
        keyword_table = json.load(f)
    gold_ids = {e["gold_id"] for e in keyword_table}
    assert len(keyword_table) == len(gold_ids) == 37, \
        f"keyword table must cover exactly 37 unique gold nodes, got {len(gold_ids)}"

    # 层级核对（可选）：gold-tree.md 里节点 id 点数 → 层级
    if args.gold_tree:
        with open(args.gold_tree, encoding="utf-8") as f:
            gt = f.read()
        gt_ids = set(re.findall(r"\b(N-\d+(?:\.\d+)*)\b", gt))
        mismatch = []
        for e in keyword_table:
            dots = e["gold_id"].count(".")
            expect = f"L{dots+1}"
            if e["layer"] != expect:
                mismatch.append((e["gold_id"], e["layer"], expect))
            if e["gold_id"] not in gt_ids:
                mismatch.append((e["gold_id"], "NOT_IN_GOLD_TREE", ""))
        if mismatch:
            print(f"[warn] 层级核对不一致: {mismatch}", file=sys.stderr)

    full_text_lower = full_text_of_run(args.run).lower()
    presence = mechanical_presence(full_text_lower, keyword_table)
    goldcov = normalize_goldcov(args.goldcov, gold_ids)

    label = args.label or args.run
    layer_members = defaultdict(list)
    for e in keyword_table:
        layer_members[layer_of(e)].append(e["gold_id"])

    with open(args.run, encoding="utf-8") as f:
        n_run_nodes = len(json.load(f).get("nodes", []))
    print(f"=== {label} ===")
    print(f"run: {args.run}")
    print(f"nodes_in_run: {n_run_nodes}")

    # ① 每层覆盖率
    print("\n[layer coverage] (mechanical presence rate per layer)")
    print(f"{'layer':<6}{'n':<4}{'present':<10}{'coverage':<10}")
    cov_by_layer = {}
    for L in LAYER_ORDER:
        members = layer_members.get(L, [])
        pres = sum(1 for g in members if presence.get(g))
        cov = pres / len(members) if members else float("nan")
        cov_by_layer[L] = cov
        print(f"{L:<6}{len(members):<4}{pres}/{len(members):<8}{cov:.4f}")
    total_pres = sum(1 for g in gold_ids if presence.get(g))
    print(f"{'ALL':<6}{len(gold_ids):<4}{total_pres}/{len(gold_ids):<8}{total_pres/len(gold_ids):.4f}")

    # ② 混淆矩阵 + 一致率（总体 + 分层）
    cm = confusion(presence, goldcov, gold_ids)
    print("\n[confusion] mechanical presence vs goldcov per-node (truth=goldcov hit)")
    print(f"TP={cm['tp']} FP={cm['fp']} FN={cm['fn']} TN={cm['tn']}  "
          f"agreement={cm['agreement']:.4f} ({cm['tp']+cm['tn']}/{len(gold_ids)})")
    print(f"{'layer':<6}{'n':<4}{'agree':<10}{'rate':<10}{'TP':<4}{'FP':<4}{'FN':<4}{'TN':<4}")
    for L in LAYER_ORDER:
        members = set(layer_members.get(L, []))
        cmL = confusion(presence, goldcov, members)
        n = len(members)
        rate = cmL["agreement"] if n else float("nan")
        print(f"{L:<6}{n:<4}{cmL['tp']+cmL['tn']}/{n:<7}{rate:.4f}"
              f"{cmL['tp']:<4}{cmL['fp']:<4}{cmL['fn']:<4}{cmL['tn']:<4}")

    # ③④ FP / FN 清单（带层）
    gid2layer = {e["gold_id"]: layer_of(e) for e in keyword_table}
    gid2kw = {e["gold_id"]: e.get("keywords", []) for e in keyword_table}
    print("\n[FP] mechanical present but goldcov miss (泛词污染证据):")
    for gid in cm["fp_list"]:
        print(f"  {gid} ({gid2layer.get(gid,'?')}) kw={gid2kw.get(gid)}")
    print("[FN] mechanical absent but goldcov hit (关键词选窄证据):")
    for gid in cm["fn_list"]:
        print(f"  {gid} ({gid2layer.get(gid,'?')}) kw={gid2kw.get(gid)}")

    # 机器可读汇总行（供 Lead 核验）
    l34 = set(layer_members.get("L3", [])) | set(layer_members.get("L4", []))
    cm34 = confusion(presence, goldcov, l34)
    fp_rate = cm["fp"] / len(gold_ids)
    print(f"\nSUMMARY|{label}|overall_agree={cm['agreement']:.4f}"
          f"|L3L4_agree={cm34['agreement']:.4f}|fp_rate={fp_rate:.4f}"
          f"|tp={cm['tp']}|fp={cm['fp']}|fn={cm['fn']}|tn={cm['tn']}")

    # 机器可读 JSON（供 receipt 生成，数字全部来自脚本）
    if args.json_out:
        layer_cm = {}
        for L in LAYER_ORDER:
            members = set(layer_members.get(L, []))
            c = confusion(presence, goldcov, members)
            layer_cm[L] = {
                "n": len(members),
                "present": sum(1 for g in members if presence.get(g)),
                "coverage": (sum(1 for g in members if presence.get(g)) / len(members)) if members else None,
                "tp": c["tp"], "fp": c["fp"], "fn": c["fn"], "tn": c["tn"],
                "agreement": c["agreement"],
            }
        result = {
            "label": label,
            "run": args.run,
            "goldcov": args.goldcov,
            "n_run_nodes": n_run_nodes,
            "n_gold": len(gold_ids),
            "presence": {g: presence.get(g) for g in sorted(gold_ids)},
            "goldcov_truth": {g: goldcov.get(g) for g in sorted(gold_ids)},
            "layer": layer_cm,
            "overall": {
                "present": total_pres,
                "coverage": total_pres / len(gold_ids),
                "tp": cm["tp"], "fp": cm["fp"], "fn": cm["fn"], "tn": cm["tn"],
                "agreement": cm["agreement"],
                "fp_rate": fp_rate,
            },
            "l3l4": {
                "n": len(l34),
                "tp": cm34["tp"], "fp": cm34["fp"], "fn": cm34["fn"], "tn": cm34["tn"],
                "agreement": cm34["agreement"],
            },
            "fp_list": [{"gold_id": g, "layer": gid2layer.get(g, "?")} for g in cm["fp_list"]],
            "fn_list": [{"gold_id": g, "layer": gid2layer.get(g, "?")} for g in cm["fn_list"]],
            "gate": {
                "l3l4_agree_ge_0.75": cm34["agreement"] >= 0.75,
                "fp_rate_lt_0.20": fp_rate < 0.20,
                "probe_usable": (cm34["agreement"] >= 0.75) and (fp_rate < 0.20),
            },
        }
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"[json] wrote {args.json_out}")


if __name__ == "__main__":
    main()

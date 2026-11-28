#!/usr/bin/env python3
"""独立验收脚本 (Lead 写, 2026-11-29) — 对照 CC 产出复算关键数字, 不信任自报。

用法: python3 verify_independent.py
输入: data/q9-budget-scan/inst-v2-judge-*.json + inst-v2-gates-*.json (CC 产出)
输出: 逐项 PASS/FAIL/WARN + 判决路径判定 (G4 过/不过 × 功效)

验收项 (对照 TASK.md 04-verify + ACCEPTANCE-NOTES):
  V1  12 run 全在, 每 run 21 叶, 无缺失
  V2  parse_error 批 ≤ 2
  V3  三指标复算: coverage/depth/cond_depth 与 CC 落盘值一致 (容差 1e-6)
  V4  门禁 G1-G4 数值复算 (drop/agree/qwk) 与 gates json 一致
  V5  G1/G2 n2_base=0 → UNINTERPRETABLE 标记 (非 FAIL)
  V6  功效: 预算间档差 vs run 间 std (比值), 判决路径判定
  V7  单调性检验: 按预算档均值, cov/cond_depth 是否单调 (Spearman 方向)
  V8  外部 G5 一致性 (已独立做过 0.62, 此处只核文件存在)
"""
import json, glob, os, re, sys

SCAN = "/Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/data/q9-budget-scan"
WEB = "/Users/a1-6/Desktop/workspace/pfb/tasks/T53-bus/budget-inst-v2/web-llm"
JIDS = [f"J{i}" for i in range(1, 22)]


def load_latest(pat):
    hits = sorted(glob.glob(os.path.join(SCAN, pat)))
    return json.load(open(hits[-1])) if hits else None


def three_metrics(leaves):
    s = {j: leaves.get(j, {}).get("score", 0) for j in JIDS}
    n1 = sum(1 for v in s.values() if v == 1)
    n2 = sum(1 for v in s.values() if v == 2)
    tot = sum(s.values())
    return {"coverage": (n1 + n2) / 21, "depth": tot / 42,
            "cond_depth": tot / (n1 + n2) if (n1 + n2) > 0 else None}


def spearman(xs, ys):
    """Spearman rho (n 小, 秩相关够用)。"""
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0] * len(v)
        for pos, i in enumerate(order):
            r[i] = pos
        return r
    rx, ry = rank(xs), rank(ys)
    n = len(xs)
    ssx = sum((a - (n - 1) / 2) ** 2 for a in rx)
    ssy = sum((b - (n - 1) / 2) ** 2 for b in ry)
    sxy = sum((a - (n - 1) / 2) * (b - (n - 1) / 2) for a, b in zip(rx, ry))
    return sxy / (ssx ** 0.5 * ssy ** 0.5) if ssx > 0 and ssy > 0 else None


def main():
    judge = load_latest("inst-v2-judge-*.json")
    gates = load_latest("inst-v2-gates-*.json")
    results = []

    def check(name, ok, detail, warn=False):
        status = "PASS" if ok else ("WARN" if warn else "FAIL")
        results.append((name, status, detail))
        print(f"[{status}] {name}: {detail}")

    if judge is None:
        print("FAIL: inst-v2-judge-*.json 不存在 (CC 未完成?)")
        sys.exit(1)
    if gates is None:
        print("WARN: inst-v2-gates-*.json 不存在 — 门禁未跑, V4-V6 跳过")

    runs = judge.get("runs", {})
    # V1: 12 run 全在
    expected = [f"main-{b}-r{r}" for b in (50, 100, 150, 300) for r in (1, 2, 3)]
    missing = [t for t in expected if t not in runs]
    check("V1 12run完整", not missing, f"missing={missing}" if missing else "12/12 run 在")

    # V2: parse_error
    n_pe = sum(sum(1 for x in runs[t].get("batches", []) if x.get("parse_error")) for t in runs)
    check("V2 parse_error<=2", n_pe <= 2, f"parse_error={n_pe}")

    # V3: 三指标复算
    mism = []
    for t in runs:
        mine = three_metrics(runs[t].get("leaves", {}))
        cc = runs[t].get("metrics", {})
        for k in ("coverage", "depth", "cond_depth"):
            a, b = mine[k], cc.get(k)
            if a is None or b is None:
                if a != b:
                    mism.append(f"{t}.{k}")
                continue
            if abs(a - b) > 1e-6:
                mism.append(f"{t}.{k}:{a:.4f}vs{b:.4f}")
    check("V3 三指标复算", not mism, "; ".join(mism[:5]) if mism else f"{len(runs)} run 全一致")

    # V4-V5: 门禁
    if gates:
        for g in ("G1", "G2", "G3", "G4"):
            gd = gates.get("gates", {}).get(g, {})
            if g in ("G1", "G2"):
                n2b = gd.get("n2_base")
                if n2b == 0:
                    check(f"V5 {g} n2_base=0", True, "UNINTERPRETABLE (无2分信号可测, 非FAIL)", warn=True)
                else:
                    check(f"V4 {g}", gd.get("pass"), f"drop={gd.get('drop')} pass={gd.get('pass')}")
            else:
                extra = ""
                if g == "G4":
                    extra = f" agree={gd.get('overall_agree_rate')} qwk={gd.get('qwk')}"
                check(f"V4 {g}", gd.get("pass"), f"pass={gd.get('pass')}{extra}")

    # V6: 功效 (用完整 21 叶的 run)
    by_b = {}
    for t in runs:
        m = re.match(r"main-(\d+)-r(\d+)", t)
        if not m:
            continue
        leaves = runs[t].get("leaves", {})
        if len([j for j in JIDS if j in leaves]) < 21:
            continue
        mm = three_metrics(leaves)
        by_b.setdefault(int(m.group(1)), []).append(mm)
    covs = {b: [x["coverage"] for x in vs] for b, vs in by_b.items()}
    conds = {b: [x["cond_depth"] for x in vs if x["cond_depth"] is not None] for b, vs in by_b.items()}
    import statistics
    allc = [c for vs in covs.values() for c in vs]
    within = statistics.pstdev(allc) if len(allc) > 1 else 0
    between = (max(statistics.mean(v) for v in covs.values()) -
               min(statistics.mean(v) for v in covs.values())) if covs else 0
    ratio = between / within if within > 0 else None
    check("V6 功效比值", ratio is not None and ratio >= 1,
          f"between={between:.3f} within={within:.3f} ratio={ratio:.2f}" +
          ("" if (ratio or 0) >= 1 else " → 判决只能写'当前功效下未检测到'"))

    # V7: 单调性 (Spearman)
    bs = sorted(covs)
    if len(bs) >= 3:
        rho_cov = spearman([statistics.mean(covs[b]) for b in bs], bs)
        rho_cond = spearman([statistics.mean(conds[b]) for b in bs if conds.get(b)], [b for b in bs if conds.get(b)])
        check("V7 单调性", True, f"Spearman(cov,budget)={rho_cov:.3f} Spearman(cond,budget)={rho_cond if rho_cond is None else round(rho_cond,3)}", warn=True)

    # V8: G5 文件存在
    g5 = glob.glob(os.path.join(WEB, "g5-*-q9-*.json"))
    check("V8 G5落盘", len(g5) >= 4, f"{len(g5)} 个外部判分文件")

    n_fail = sum(1 for _, s, _ in results if s == "FAIL")
    print(f"\n===== 独立验收: {len(results)-n_fail}/{len(results)} 过, FAIL={n_fail} =====")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()

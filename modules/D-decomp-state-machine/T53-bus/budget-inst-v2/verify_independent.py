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
WEB = "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/T53-bus/budget-inst-v2/web-llm"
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
            if abs(a - b) > 1e-3:  # CC 落盘 round(x,4), 舍入误差 ≤5e-5, 容差 1e-3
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
    import statistics, math

    def f_sf(F, d1, d2):
        x = d2 / (d2 + d1 * F)
        def betacf(a, b, x):
            MAXIT, EPS, FPMIN = 200, 3e-12, 1e-30
            qab, qap, qam = a + b, a + 1, a - 1
            c, d = 1.0, 1 - qab * x / qap
            if abs(d) < FPMIN: d = FPMIN
            d = 1 / d; h = d
            for m in range(1, MAXIT + 1):
                m2 = 2 * m
                aa = m * (b - m) * x / ((qam + m2) * (a + m2))
                d = 1 + aa * d
                if abs(d) < FPMIN: d = FPMIN
                c = 1 + aa / c
                if abs(c) < FPMIN: c = FPMIN
                d = 1 / d; h *= d * c
                aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
                d = 1 + aa * d
                if abs(d) < FPMIN: d = FPMIN
                c = 1 + aa / c
                if abs(c) < FPMIN: c = FPMIN
                d = 1 / d; de = d * c; h *= de
                if abs(de - 1) < EPS: break
            return h
        def ibeta(a, b, x):
            if x <= 0: return 0.0
            if x >= 1: return 1.0
            ln_bt = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                     + a * math.log(x) + b * math.log(1 - x))
            bt = math.exp(ln_bt)
            if x < (a + 1) / (a + b + 2): return bt * betacf(a, b, x) / a
            return 1 - bt * betacf(b, a, 1 - x) / b
        return ibeta(d2 / 2, d1 / 2, x)

    def oneway(groups):
        """返回 (F, p, eta2有偏, omega2无偏, 各组n)。"""
        groups = [g for g in groups if g]
        if len(groups) < 2: return None
        allv = [x for g in groups for x in g]
        grand = statistics.mean(allv)
        ss_b = sum(len(g) * (statistics.mean(g) - grand) ** 2 for g in groups)
        ss_w = sum(sum((x - statistics.mean(g)) ** 2 for x in g) for g in groups)
        k, N = len(groups), len(allv)
        df_b, df_w = k - 1, N - k
        ms_b, ms_w = ss_b / df_b, ss_w / df_w
        F = ms_b / ms_w if ms_w > 0 else float('inf')
        eta2 = ss_b / (ss_b + ss_w) if (ss_b + ss_w) > 0 else 0
        om2 = (ss_b - df_b * ms_w) / (ss_b + ss_w + ms_w)
        p = f_sf(F, df_b, df_w)
        return F, p, eta2, om2, [len(g) for g in groups]

    # 2026-11-29 更正: 旧 ratio=max-min/pooled_std 是粗糙指标, 小样本下误导
    # (eta² 有偏高估 2.7x 实证)。改用单因素 ANOVA + 无偏 omega²。
    # 判决措辞以 omega² 为准 (Cohen: .01小/.06中/.14大), p 因 n/组=3 功效低仅作报告。
    res_cov = oneway([covs[b] for b in sorted(covs)])
    res_cond = oneway([conds[b] for b in sorted(conds) if conds.get(b)])
    for name, r in (("coverage", res_cov), ("cond_depth", res_cond)):
        if r is None:
            check(f"V6 {name}功效", False, "组数不足", warn=True)
            continue
        F, p, eta2, om2, ns = r
        mag = "大" if om2 >= 0.14 else "中" if om2 >= 0.06 else "小"
        check(f"V6 {name}功效", True,
              f"F({3},{sum(ns)-4})={F:.2f} p={p:.3f} omega²={om2:.3f}({mag}效应) eta²={eta2:.3f}(有偏) n/组={ns}",
              warn=True)
    if res_cov and res_cov[3] >= 0.14:
        check("V6 判决措辞", True,
              "coverage 方向大效应(omega²≥0.14) → 判决写'方向支持预算买覆盖, 但 n/组=3 功效不足以统计确认', 不写'无效应'")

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

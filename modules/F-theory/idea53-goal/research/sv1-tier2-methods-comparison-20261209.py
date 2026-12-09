#!/usr/bin/env python3
# origin: ai
"""SV-1: tier2 (posynomial = sum of lognormals) three-approximation numerical comparison
+ tier3 (min/max) correction verification.

Setup (fixed by task spec):
    Xi = exp(Zi), Zi ~ N(mu_i, sigma_i) independent, f = X1+X2+X3 (n=3).
    Grid: sigma in {0.1, 0.2, 0.4} (common to all terms);
          mu = (0, 0.5, -0.3) fixed  [+ symmetric case mu = (0, 0, 0)].
    MC: N = 2,000,000 per cell, seeded per cell with random.Random(20261209).

Quantities compared vs MC (bias = method - MC, rel_err = |bias|/|MC|):
  1. E[f]           : exact closed form  sum exp(mu_i + sigma_i^2/2)   [sanity, ~0]
  2. E[log f]       : (a) 0-th order Jensen lower bound  LSE(mu)
                      (b) 2nd-order delta  LSE(mu) + 0.5*sum sigma_i^2 w_i(1-w_i)
                          with softmax weights w_i = exp(mu_i)/sum_j exp(mu_j)
                      (c) Schwartz-Yeh single-lognormal fit (match 1st/2nd moments)
                          E[log] = mu_ln - sigma_ln^2/2
  3. CDF P(f<=c)    : c = MC 50%-quantile of f. Methods:
                      (a) SW single-lognormal CDF  Phi((ln c - mu_ln)/sigma_ln)
                      (b) 2nd-order delta distribution assumption
                          log f ~ N(E[log f]_2nd, Var[log f]_2nd),
                          Var[log f] ~ sum sigma_i^2 w_i^2  (delta method)
  4. tier3          : c = MC 50%-quantile of max(X1,X2).
                      (a) P(max<=c) exact product formula  prod_i Phi((ln c - mu_i)/sigma_i)
                      (b) E[max(X1,X2)] Lien (1986). For INDEPENDENT lognormals the
                          bivariate-normal expression collapses to univariate Phi:
                          E[max] = E[X]*Phi(a) + E[Y]*Phi(b),
                          a = (mu_x - mu_y + sx^2)/sqrt(sx^2+sy^2),
                              b = (mu_y - mu_x + sy^2)/sqrt(sx^2+sy^2)
                          (derivation: E[X*1{X>Y}], D=Zx-Zy ~ N(mx-my, sx^2+sy^2),
                           Cov(Zx,D)=sx^2, standard Gaussian identity
                           E[e^U 1{V>0}] = e^{mU+su2/2} Phi((mV+cov(U,V))/sV).)
                          Numerically validated vs MC in this run (see md).

FORMULA NOTE (task-spec erratum, confirmed by D 2026-12-09):
    The task book's literal "v" formula for the SW fit is WRONG. The correct
    variance of the independent-lognormal sum is
        Var[f] = sum_i exp(2 mu_i + sigma_i^2) * (exp(sigma_i^2) - 1)
    (pairwise covariances = 0). SW parameters:
        m       = sum_i exp(mu_i + sigma_i^2/2)
        sigma_ln^2 = ln(1 + Var[f]/m^2)
        mu_ln   = ln(m) - sigma_ln^2/2
    Probe value: Var[f] = 0.868852 @ sigma=0.4, mu=(0,0.5,-0.3).

Standard library only (math, random, bisect, json, sys, time). No pip installs.

Usage:
    python3 sv1-tier2-methods-comparison-20261209.py smoke     # N=2000 sanity
    python3 sv1-tier2-methods-comparison-20261209.py run 0.4   # validate sigma=0.4 cells at full N
    python3 sv1-tier2-methods-comparison-20261209.py full      # all 6 cells + emit .md
Cells are cached (scratch dir) so staged runs accumulate; `full` reuses cached cells.
"""
import bisect
import json
import math
import os
import random
import sys
import time

SEED = 20261209
N_FULL = 2_000_000
N_SMOKE = 2_000
SIGMAS = [0.1, 0.2, 0.4]
MU_CONFS = [("asym:(0,0.5,-0.3)", (0.0, 0.5, -0.3)),
            ("sym:(0,0,0)", (0.0, 0.0, 0.0))]
HERE = os.path.dirname(os.path.abspath(__file__))
MD_PATH = os.path.join(HERE, "sv1-tier2-methods-comparison-20261209.md")
CACHE_PATH = os.path.expanduser(
    "~/.hermes/cache/scratch/sv1-tier2-cache-20261209.json")


# ---------------- analytic pieces ----------------

def phi(x):
    """Standard normal CDF."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def lse(mu):
    m = max(mu)
    return m + math.log(sum(math.exp(x - m) for x in mu))


def softmax_w(mu):
    m = max(mu)
    ex = [math.exp(x - m) for x in mu]
    s = sum(ex)
    return [e / s for e in ex]


def ef_exact(mu, sg):
    return sum(math.exp(mi + si * si / 2.0) for mi, si in zip(mu, sg))


def elog_0(mu):
    return lse(mu)


def elog_2(mu, sg):
    w = softmax_w(mu)
    return lse(mu) + 0.5 * sum(si * si * wi * (1.0 - wi)
                               for si, wi in zip(sg, w))


def var_logf_2(mu, sg):
    w = softmax_w(mu)
    return sum(si * si * wi * wi for si, wi in zip(sg, w))


def var_f_indep(mu, sg):
    """Correct Var[f] for independent lognormals (task-book v formula erratum)."""
    return sum(math.exp(2.0 * mi + si * si) * (math.exp(si * si) - 1.0)
               for mi, si in zip(mu, sg))


def sw_params(mu, sg):
    m = ef_exact(mu, sg)
    vf = var_f_indep(mu, sg)
    sl2 = math.log(1.0 + vf / (m * m))
    sl = math.sqrt(sl2)
    ml = math.log(m) - sl2 / 2.0
    return ml, sl


def lien_emax(mu1, s1, mu2, s2):
    """E[max(X,Y)], independent lognormals, Lien (1986) collapsed to univariate Phi."""
    den = math.sqrt(s1 * s1 + s2 * s2)
    a = phi((mu1 - mu2 + s1 * s1) / den)
    b = phi((mu2 - mu1 + s2 * s2) / den)
    return (math.exp(mu1 + s1 * s1 / 2.0) * a
            + math.exp(mu2 + s2 * s2 / 2.0) * b)


def pmax_exact(mu1, s1, mu2, s2, c):
    return phi((math.log(c) - mu1) / s1) * phi((math.log(c) - mu2) / s2)


# ---------------- Monte Carlo ----------------

def run_cell(mu, sg, n, seed):
    """One MC cell: returns dict of MC estimators."""
    t0 = time.time()
    rng = random.Random(seed)
    g = rng.gauss
    mu1, mu2, mu3 = mu
    s1, s2, s3 = sg
    exp = math.exp
    log = math.log
    sum_f = 0.0
    sum_lf = 0.0
    sum_mx = 0.0
    fs = [0.0] * n
    mxs = [0.0] * n
    for k in range(n):
        z1 = g(mu1, s1)
        z2 = g(mu2, s2)
        z3 = g(mu3, s3)
        x1 = exp(z1)
        x2 = exp(z2)
        x3 = exp(z3)
        f = x1 + x2 + x3
        sum_f += f
        sum_lf += log(f)
        fs[k] = f
        xm = x1 if x1 >= x2 else x2
        sum_mx += xm
        mxs[k] = xm
    fs.sort()
    med_f = fs[n // 2]
    cnt_f = bisect.bisect_right(fs, med_f)
    del fs
    mxs.sort()
    med_mx = mxs[n // 2]
    cnt_mx = bisect.bisect_right(mxs, med_mx)
    dt = time.time() - t0
    return {
        "mean_f": sum_f / n,
        "mean_logf": sum_lf / n,
        "mean_max12": sum_mx / n,
        "med_f": med_f,
        "pcdf_f_at_med": cnt_f / n,
        "med_max12": med_mx,
        "pcdf_max12_at_med": cnt_mx / n,
        "seconds": dt,
    }


# ---------------- analysis / reporting ----------------

def analyze_cell(tag_sigma, tag_mu, mu, sg, mc):
    """Build the 8 comparison rows for one cell. Returns list of row dicts."""
    rows = []

    def add(quantity, method, mv, cv):
        bias = mv - cv
        rel = abs(bias) / abs(cv) if cv != 0 else float("nan")
        rows.append({"quantity": quantity, "method": method,
                     "mv": mv, "cv": cv, "bias": bias, "rel": rel})

    # 1. E[f] sanity
    add("E[f]", "exact closed form Sum exp(mu+sg^2/2)",
        ef_exact(mu, sg), mc["mean_f"])

    # 2. E[log f]
    ml, sl = sw_params(mu, sg)
    add("E[log f]", "0th-order LSE(mu) (Jensen lb)",
        elog_0(mu), mc["mean_logf"])
    add("E[log f]", "2nd-order delta LSE+0.5*Sum sg^2*w*(1-w)",
        elog_2(mu, sg), mc["mean_logf"])
    add("E[log f]", "Schwartz-Yeh single lognormal (mu_ln - sl^2/2)",
        ml - sl * sl / 2.0, mc["mean_logf"])

    # 3. CDF at c = MC 50%-quantile of f
    c = mc["med_f"]
    add("CDF P(f<=c50)", "SW single-lognormal CDF",
        phi((math.log(c) - ml) / sl), mc["pcdf_f_at_med"])
    e2 = elog_2(mu, sg)
    vl = var_logf_2(mu, sg)
    add("CDF P(f<=c50)", "2nd-order delta dist: log f ~ N(E2, Sum sg^2*w^2)",
        phi((math.log(c) - e2) / math.sqrt(vl)), mc["pcdf_f_at_med"])

    # 4. tier3: max(X1, X2)
    cm = mc["med_max12"]
    add("P(max(X1,X2)<=c50)", "exact product formula Prod Phi",
        pmax_exact(mu[0], sg[0], mu[1], sg[1], cm),
        mc["pcdf_max12_at_med"])
    add("E[max(X1,X2)]", "Lien 1986 (indep => univariate Phi)",
        lien_emax(mu[0], sg[0], mu[1], sg[1]), mc["mean_max12"])
    return rows


def fmt(x):
    return f"{x:.6g}"


def build_md(all_rows_by_cell, cell_meta, total_seconds):
    lines = []
    ap = lines.append
    ap("# SV-1: tier2 (posynomial=lognormal 之和) 三种近似方法数值对比 + tier3 (min/max) 修正验证")
    ap("")
    ap(f"- 日期: 2026-12-09 · 脚本: `sv1-tier2-methods-comparison-20261209.py` · 随机种子: `{SEED}`（每格重新播种）")
    ap(f"- MC: N = {N_FULL:,} / 格 · 共 {len(cell_meta)} 格 · 总耗时 {total_seconds:.0f}s · Python 标准库（math/random/bisect）")
    ap("- 设定: X_i = exp(Z_i), Z_i ~ N(mu_i, sigma_i) 独立, f = X1+X2+X3; sigma ∈ {{0.1, 0.2, 0.4}} 各项同 sigma; "
       "mu = (0, 0.5, -0.3) 及对称情形 mu = (0, 0, 0)")
    ap("- **公式勘误（任务书原 v 公式有误，已用独立 lognormal 方差公式修正，probe 验证值 var_correct=0.8689 @ sigma=0.4, mu=(0,0.5,-0.3)）**: "
       "Var[f] = Sum_i exp(2 mu_i + sigma_i^2) * (exp(sigma_i^2) - 1)，协方差全 0；"
       "sigma_ln^2 = ln(1 + Var[f]/m^2), mu_ln = ln(m) - sigma_ln^2/2, m = Sum exp(mu_i + sigma_i^2/2)")
    ap("- tier3 E[max] 采用 Lien (1986)：独立 lognormal 情形下双变量正态表达式坍缩为单变量 Phi："
       "E[max] = E[X]*Phi(a) + E[Y]*Phi(b), a = (mx - my + sx^2)/sqrt(sx^2+sy^2), b 对称 —— 本表数字即为该公式 vs MC 的验证结果")
    ap("- c50 = MC 估计的分位数（故 MC 列的 CDF 值构造上 ≈ 0.5）；bias = 方法值 - MC 值；rel_err = |bias|/|MC|")
    ap("")
    ap("| sigma | mu 配置 | 量 | 方法 | 方法值 | MC值 | bias | rel_err |")
    ap("|---|---|---|---|---|---|---|---|")
    for (sigma, conf_name, mu), rows in all_rows_by_cell.items():
        for r in rows:
            ap(f"| {sigma:g} | {conf_name} | {r['quantity']} | {r['method']} "
               f"| {fmt(r['mv'])} | {fmt(r['cv'])} | {r['bias']:+.6g} | {r['rel']*100:.4f}% |")
    ap("")

    # ---- conclusions (computed, not hand-filled) ----
    QUANTS = ["E[f]", "E[log f]", "CDF P(f<=c50)", "P(max(X1,X2)<=c50)", "E[max(X1,X2)]"]
    ap("## 结论（数字均从上表实算汇总）")
    ap("")
    for q in QUANTS:
        best = None
        for (sigma, conf_name, mu), rows in all_rows_by_cell.items():
            for r in rows:
                if r["quantity"] == q:
                    if best is None or r["rel"] > best[0]:
                        best = (r["rel"], sigma, conf_name, r["method"], r["bias"])
        if best:
            ap(f"- **{q}** 最大 rel_err = {best[0]*100:.4f}% "
               f"@ sigma={best[1]:g}, mu={best[2]}（方法: {best[3]}，bias={best[4]:+.6g}）")
    # improvement factor of 2nd-order delta over 0th order for E[log f]
    ratios = []
    for (sigma, conf_name, mu), rows in all_rows_by_cell.items():
        r0 = next((r for r in rows if r["method"].startswith("0th-order")), None)
        r2 = next((r for r in rows if r["method"].startswith("2nd-order delta LSE")), None)
        if r0 and r2 and abs(r2["bias"]) > 0:
            ratios.append((sigma, conf_name, abs(r0["bias"]) / abs(r2["bias"]),
                           abs(r0["bias"]), abs(r2["bias"])))
    if ratios:
        lo = min(ratios, key=lambda t: t[2])
        hi = max(ratios, key=lambda t: t[2])
        geo = math.exp(sum(math.log(t[2]) for t in ratios) / len(ratios))
        ap(f"- **二阶 delta 相对 0 阶的改善倍数**（|bias_0|/|bias_2|, E[log f] 量）: "
           f"几何平均 {geo:.1f}x，范围 {lo[2]:.1f}x (sigma={lo[0]:g},{lo[1]}) ~ {hi[2]:.1f}x (sigma={hi[0]:g},{hi[1]})")
        for t in ratios:
            ap(f"  - sigma={t[0]:g} {t[1]}: |bias_0|={t[3]:.6g}, |bias_2|={t[4]:.6g} → {t[2]:.1f}x")
    # worst method per quantity (aggregated view)
    ap("")
    ap("**哪个方法在哪个量上偏差最大**（按 |bias| 汇总）:")
    agg = {}
    for (sigma, conf_name, mu), rows in all_rows_by_cell.items():
        for r in rows:
            key = (r["quantity"], r["method"])
            if key not in agg or abs(r["bias"]) > agg[key][0]:
                agg[key] = (abs(r["bias"]), sigma, conf_name)
    for q in QUANTS:
        cands = [(v[0], m, v[1], v[2]) for (qq, m), v in agg.items() if qq == q]
        cands.sort(reverse=True)
        if cands:
            worst = cands[0]
            ap(f"- {q}: 最大偏差方法 = 「{worst[1]}」(|bias|={worst[0]:.6g} @ sigma={worst[2]:g}, {worst[3]})")
    ap("")
    return "\n".join(lines) + "\n"


# ---------------- driver ----------------

def load_cache():
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH) as fh:
            return json.load(fh)
    return {}


def save_cache(cache):
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    with open(CACHE_PATH, "w") as fh:
        json.dump(cache, fh, indent=1)


def cell_key(sigma, conf_name):
    return f"{sigma:g}|{conf_name}"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    mode = sys.argv[1]

    if mode == "smoke":
        mu, sg = MU_CONFS[0][1], [0.4] * 3
        mc = run_cell(mu, sg, N_SMOKE, SEED)
        ml, sl = sw_params(mu, sg)
        print(f"SMOKE N={N_SMOKE} sigma=0.4 mu={tuple(mu)} ({mc['seconds']:.2f}s)")
        print(f"  E[f]:  exact={ef_exact(mu, sg):.6f}  MC={mc['mean_f']:.6f}")
        print(f"  E[lf]: 0th={elog_0(mu):.6f} 2nd={elog_2(mu, sg):.6f} "
              f"SW={ml - sl*sl/2:.6f} MC={mc['mean_logf']:.6f}")
        print(f"  SW params: mu_ln={ml:.6f} sigma_ln={sl:.6f}")
        print(f"  cdf50: MC={mc['pcdf_f_at_med']:.5f} SW={phi((math.log(mc['med_f'])-ml)/sl):.5f} "
              f"d2={phi((math.log(mc['med_f'])-elog_2(mu, sg))/math.sqrt(var_logf_2(mu, sg))):.5f}")
        print(f"  tier3: Pmax MC={mc['pcdf_max12_at_med']:.5f} "
              f"exact={pmax_exact(mu[0], sg[0], mu[1], sg[1], mc['med_max12']):.5f}")
        print(f"         Emax MC={mc['mean_max12']:.6f} "
              f"Lien={lien_emax(mu[0], sg[0], mu[1], sg[1]):.6f}")
        return

    sel_sigmas = None
    if mode == "run":
        sel_sigmas = [float(x) for x in sys.argv[2:]]
        assert sel_sigmas, "usage: run <sigma> [<sigma> ...]"
    elif mode != "full":
        print(__doc__); sys.exit(1)

    cache = load_cache()
    want = [(s, cn, mu) for s in (sel_sigmas or SIGMAS)
            for cn, mu in MU_CONFS]
    total_t0 = time.time()
    for sigma, conf_name, mu in want:
        key = cell_key(sigma, conf_name)
        if key in cache:
            print(f"[cached] {key} ({cache[key]['mc']['seconds']:.0f}s)")
            continue
        sg = [sigma] * 3
        mc = run_cell(mu, sg, N_FULL, SEED)
        cache[key] = {"sigma": sigma, "conf": conf_name, "mu": list(mu),
                      "mc": mc}
        save_cache(cache)
        print(f"[done] {key}: {mc['seconds']:.1f}s  "
              f"Ef_rel={abs(ef_exact(mu, sg)-mc['mean_f'])/mc['mean_f']*100:.4f}%  "
              f"Emax_rel={abs(lien_emax(mu[0],sg[0],mu[1],sg[1])-mc['mean_max12'])/mc['mean_max12']*100:.4f}%  "
              f"Pmax_bias={pmax_exact(mu[0],sg[0],mu[1],sg[1],mc['med_max12'])-mc['pcdf_max12_at_med']:+.2e}")

    if mode != "full":
        return

    # emit md over ALL six cells
    all_rows = {}
    metas = []
    for s in SIGMAS:
        for cn, mu in MU_CONFS:
            key = cell_key(s, cn)
            assert key in cache, f"missing cell {key}; run it first"
            mc = cache[key]["mc"]
            all_rows[(s, cn, tuple(mu))] = analyze_cell(s, cn, mu, [s] * 3, mc)
            metas.append((s, cn, tuple(mu)))
    total_seconds = sum(cache[cell_key(s, cn)]["mc"]["seconds"]
                        for s, cn, _ in metas)
    md = build_md(all_rows, metas, total_seconds)
    with open(MD_PATH, "w") as fh:
        fh.write(md)
    print(f"\nMD written: {MD_PATH}")
    print(f"wall clock this invocation: {time.time()-total_t0:.0f}s")

    # headline numbers for the final report
    print("\n=== HEADLINE ===")
    QUANTS = ["E[f]", "E[log f]", "CDF P(f<=c50)", "P(max(X1,X2)<=c50)", "E[max(X1,X2)]"]
    for q in QUANTS:
        best = None
        for rows in all_rows.values():
            for r in rows:
                if r["quantity"] == q and (best is None or r["rel"] > best[0]):
                    best = (r["rel"], r["method"])
        print(f"{q}: max rel_err = {best[0]*100:.4f}% ({best[1]})")
    ratios = []
    for rows in all_rows.values():
        r0 = next((r for r in rows if r["method"].startswith("0th-order")), None)
        r2 = next((r for r in rows if r["method"].startswith("2nd-order delta LSE")), None)
        if r0 and r2 and abs(r2["bias"]) > 0:
            ratios.append(abs(r0["bias"]) / abs(r2["bias"]))
    if ratios:
        geo = math.exp(sum(math.log(x) for x in ratios) / len(ratios))
        print(f"2nd-order delta improvement over 0th (E[log f]): "
              f"geomean {geo:.1f}x, min {min(ratios):.1f}x, max {max(ratios):.1f}x")


if __name__ == "__main__":
    main()

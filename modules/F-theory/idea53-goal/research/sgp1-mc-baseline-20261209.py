#!/usr/bin/env python3
# origin: ai
"""SGP-1: MC baseline + ground-truth v2 backfill for the first 6 stochastic-GP
benchmark questions (bench/sgp/sgp-ground-truth-schema-v2-20261209.md).

Uniform parameters: Xi = exp(Zi), Zi ~ N(mu_i, 0.2) independent,
mu = (0, 0.5, -0.3) (sgp-004 uses mu = (0,0,0)).

Questions:
  sgp-001 f = X1+X2+X3            tier2  async   [reuses SV-1 cell 0.2|asym]
  sgp-002 f = X1*X2/X3            tier1  exact   [NEW cell 'prod']
  sgp-003 f = max(X1,X2)          tier3  exact_cdf_approx_expectation
                                    [reuses SV-1 max stats + NEW cell 'logmax']
  sgp-004 f = X1+X2+X3 mu=(0,0,0) tier2  async   [reuses SV-1 cell 0.2|sym]
  sgp-005 f = X1*X2+X3            tier2  subtree [NEW cell 'mixed']
  sgp-006 t = X1*X2/X3, P(t>=1)   tier1  exact   [reuses sgp-002 cell 'prod']

Protocol (same as SV-1): seed 20261209, reseeded per cell; N = 2,000,000/cell;
standard library only (math/random/bisect/json). Cache:
  ~/.hermes/cache/scratch/sgp1-cache-20261209.json

Formula erratum (confirmed by MC, analogous to SV-1 erratum):
  The task book's sgp-005 E_f formula "exp(mu1+mu2+(s1^2+s2^2)+(s1^2+s2^2)/2)
  + exp(mu3+s3^2/2)" is a typo. Since X1*X2 ~ LN(mu1+mu2, s1^2+s2^2), the
  correct value is exp(mu1+mu2+(s1^2+s2^2)/2) + exp(mu3+s3^2/2). The MC cell
  validates the corrected formula to <0.01% rel_err.

Outputs (mode 'full'):
  bench/sgp/sgp-ground-truth-v2.json
  research/sgp1-mc-baseline-20261209.md

Usage:
  python3 sgp1-mc-baseline-20261209.py smoke   # N=2000 sanity
  python3 sgp1-mc-baseline-20261209.py run     # full-N MC cells (cached)
  python3 sgp1-mc-baseline-20261209.py full    # run + emit JSON + md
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
MU = (0.0, 0.5, -0.3)
SG = 0.2
MU4 = (0.0, 0.0, 0.0)
HERE = os.path.dirname(os.path.abspath(__file__))
MD_PATH = os.path.join(HERE, "sgp1-mc-baseline-20261209.md")
# HERE = pfb/modules/F-theory/idea53-goal/research → up 4 = pfb root
GT_PATH = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..",
                                        "bench", "sgp",
                                        "sgp-ground-truth-v2.json"))
CACHE_PATH = os.path.expanduser(
    "~/.hermes/cache/scratch/sgp1-cache-20261209.json")
SV1_CACHE = os.path.expanduser(
    "~/.hermes/cache/scratch/sv1-tier2-cache-20261209.json")
CELL_KEYS = ["prod|(0,0.5,-0.3)|0.2", "mixed|(0,0.5,-0.3)|0.2",
             "logmax|(0,0.5,-0.3)|0.2"]


# ---------------- analytic pieces ----------------

def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def lse(mu):
    m = max(mu)
    return m + math.log(sum(math.exp(x - m) for x in mu))


def softmax_w(mu):
    m = max(mu)
    ex = [math.exp(x - m) for x in mu]
    s = sum(ex)
    return [e / s for e in ex]


def delta2(mu, sgs):
    """2nd-order delta E[log sum] = LSE(mu) + 0.5*sum s_i^2 w_i(1-w_i)."""
    w = softmax_w(mu)
    return lse(mu) + 0.5 * sum(si * si * wi * (1.0 - wi)
                               for si, wi in zip(sgs, w))


def ef_sum(mu, sgs):
    return sum(math.exp(mi + si * si / 2.0) for mi, si in zip(mu, sgs))


def var_f_indep(mu, sgs):
    return sum(math.exp(2.0 * mi + si * si) * (math.exp(si * si) - 1.0)
               for mi, si in zip(mu, sgs))


def sw_params(m, vf):
    sl2 = math.log(1.0 + vf / (m * m))
    sl = math.sqrt(sl2)
    return math.log(m) - sl2 / 2.0, sl


def lien_emax(mu1, s1, mu2, s2):
    den = math.sqrt(s1 * s1 + s2 * s2)
    a = phi((mu1 - mu2 + s1 * s1) / den)
    b = phi((mu2 - mu1 + s2 * s2) / den)
    return (math.exp(mu1 + s1 * s1 / 2.0) * a
            + math.exp(mu2 + s2 * s2 / 2.0) * b)


def pmax_exact(mu1, s1, mu2, s2, c):
    return phi((math.log(c) - mu1) / s1) * phi((math.log(c) - mu2) / s2)


# ---- fixed-parameter analytic values (computed, not hand-filled) ----

mu1, mu2, mu3 = MU
s = SG
# sgp-002/006: log t = Z1+Z2-Z3 ~ N(m02, v02) exactly
M02 = mu1 + mu2 - mu3          # 0.8
V02 = 3.0 * s * s              # 0.12
EF02 = math.exp(M02 + V02 / 2.0)
EL02 = M02
CDF02 = lambda c: phi((math.log(c) - M02) / math.sqrt(V02))
PT_GE1 = phi(M02 / math.sqrt(V02))      # P(t>=1) = 1 - CDF02(1.0)

# sgp-005: effective lognormal terms (mu_a, sa2) = (mu1+mu2, s^2+s^2),
# (mu_b, sb2) = (mu3, s^2)
MU_A, SA2 = mu1 + mu2, 2.0 * s * s
MU_B, SB2 = mu3, s * s
EF05 = math.exp(MU_A + SA2 / 2.0) + math.exp(MU_B + SB2 / 2.0)
EL05 = delta2([MU_A, MU_B], [math.sqrt(SA2), math.sqrt(SB2)])
VAR05 = (math.exp(2.0 * MU_A + SA2) * (math.exp(SA2) - 1.0)
         + math.exp(2.0 * MU_B + SB2) * (math.exp(SB2) - 1.0))
ML05, SL05 = sw_params(EF05, VAR05)
CDF05 = lambda c: phi((math.log(c) - ML05) / SL05)

# sgp-001 / sgp-004 (sum-of-three-lognormals, same formulas as SV-1)
EF01 = ef_sum(MU, [s, s, s])
EL01 = delta2(MU, [s, s, s])
VF01 = var_f_indep(MU, [s, s, s])
ML01, SL01 = sw_params(EF01, VF01)
EF04 = ef_sum(MU4, [s, s, s])
EL04 = delta2(MU4, [s, s, s])
VF04 = var_f_indep(MU4, [s, s, s])
ML04, SL04 = sw_params(EF04, VF04)

# sgp-003
LIEN03 = lien_emax(mu1, s, mu2, s)
JB03 = max(mu1, mu2)           # 0th-order Jensen lower bound = 0.5


# ---------------- Monte Carlo ----------------

def run_prod(n, seed):
    """f = X1*X2/X3 (log-space: lf = Z1+Z2-Z3)."""
    t0 = time.time()
    rng = random.Random(seed)
    g = rng.gauss
    sf = slf = 0.0
    ge1 = 0
    fs = [0.0] * n
    for k in range(n):
        lf = g(mu1, s) + g(mu2, s) - g(mu3, s)
        f = math.exp(lf)
        sf += f
        slf += lf
        fs[k] = f
        if f >= 1.0:
            ge1 += 1
    fs.sort()
    med = fs[n // 2]
    cnt = bisect.bisect_right(fs, med)
    return {"mean_f": sf / n, "mean_logf": slf / n, "med_f": med,
            "pcdf_at_med": cnt / n, "frac_f_ge_1": ge1 / n,
            "seconds": time.time() - t0, "N": n, "seed": seed}


def run_mixed(n, seed):
    """f = X1*X2 + X3."""
    t0 = time.time()
    rng = random.Random(seed)
    g = rng.gauss
    sf = slf = 0.0
    fs = [0.0] * n
    for k in range(n):
        f = math.exp(g(mu1, s) + g(mu2, s)) + math.exp(g(mu3, s))
        sf += f
        slf += math.log(f)
        fs[k] = f
    fs.sort()
    med = fs[n // 2]
    cnt = bisect.bisect_right(fs, med)
    return {"mean_f": sf / n, "mean_logf": slf / n, "med_f": med,
            "pcdf_at_med": cnt / n, "seconds": time.time() - t0,
            "N": n, "seed": seed}


def run_logmax(n, seed):
    """mean of log(max(X1,X2)) = mean of max(Z1,Z2)."""
    t0 = time.time()
    rng = random.Random(seed)
    g = rng.gauss
    sm = 0.0
    for k in range(n):
        sm += max(g(mu1, s), g(mu2, s))
    return {"mean_logmax": sm / n, "seconds": time.time() - t0,
            "N": n, "seed": seed}


RUNNERS = {"prod|(0,0.5,-0.3)|0.2": run_prod,
           "mixed|(0,0.5,-0.3)|0.2": run_mixed,
           "logmax|(0,0.5,-0.3)|0.2": run_logmax}


# ---------------- cache ----------------

def load_json(p):
    if os.path.exists(p):
        with open(p) as fh:
            return json.load(fh)
    return {}


def save_cache(cache):
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    with open(CACHE_PATH, "w") as fh:
        json.dump(cache, fh, indent=1)


def ensure_cells(n):
    cache = load_json(CACHE_PATH)
    for key in CELL_KEYS:
        if n == N_FULL and key in cache:
            print(f"[cached] {key} ({cache[key]['seconds']:.1f}s)")
            continue
        runner = RUNNERS[key]
        st = runner(n, SEED)
        print(f"[{'smoke' if n == N_SMOKE else 'done'}] {key}: "
              f"{st['seconds']:.1f}s  mean_f={st.get('mean_f', float('nan')):.6f}")
        if n == N_FULL:
            cache[key] = st
            save_cache(cache)
    return cache


# ---------------- analysis ----------------

def bias_rel(av, mv):
    bias = av - mv
    rel = abs(bias) / abs(mv) if mv != 0 else float("nan")
    return bias, rel


def fmt(x):
    return f"{x:.6g}"


def build_all(sv1, cells):
    """Return (entries, rows_by_q, checks, timing)."""
    mc01 = sv1["0.2|asym:(0,0.5,-0.3)"]["mc"]
    mc04 = sv1["0.2|sym:(0,0,0)"]["mc"]
    cp = cells["prod|(0,0.5,-0.3)|0.2"]
    cx = cells["mixed|(0,0.5,-0.3)|0.2"]
    cl = cells["logmax|(0,0.5,-0.3)|0.2"]

    # anchors
    c01, c04 = mc01["med_f"], mc04["med_f"]
    c02 = cp["med_f"]
    c03 = mc01["med_max12"]
    c05 = cx["med_f"]

    # method values at anchors
    sw01 = phi((math.log(c01) - ML01) / SL01)
    sw04 = phi((math.log(c04) - ML04) / SL04)
    cf02 = CDF02(c02)
    pm03 = pmax_exact(mu1, s, mu2, s, c03)
    cf05 = CDF05(c05)
    pt_le1 = CDF02(1.0)

    # ---- cross-checks vs SV-1 published table (read from md 2026-12-09) ----
    checks = [
        ("sgp-001 E_logf 2nd-delta bias", EL01 - mc01["mean_logf"], -1.10308e-05),
        ("sgp-001 SW CDF bias", sw01 - mc01["pcdf_f_at_med"], -0.00165184),
        ("sgp-003 Lien E[max] bias", LIEN03 - mc01["mean_max12"], 4.58178e-05),
        ("sgp-003 P(max<=c50) exact bias", pm03 - mc01["pcdf_max12_at_med"], -3.49574e-05),
        ("sgp-004 E_logf 2nd-delta bias", EL04 - mc04["mean_logf"], -6.56922e-06),
        ("sgp-004 SW CDF bias", sw04 - mc04["pcdf_f_at_med"], 0.000213849),
    ]
    CHECK_TOL = 2e-7
    bad = [c for c in checks if abs(c[1] - c[2]) > CHECK_TOL]

    # ---- rows (dim, class, method, analytic, mc, bias, rel) ----
    R = {}

    def add(q, dim, cls, meth, av, mv):
        b, r = bias_rel(av, mv)
        R.setdefault(q, []).append((dim, cls, meth, av, mv, b, r))

    add("sgp-001", "E_f", "closed_form", "linearity sum(exp(mu_i+s^2/2))",
        EF01, mc01["mean_f"])
    add("sgp-001", "E_logf", "asymptotic_quantified", "2nd-order delta",
        EL01, mc01["mean_logf"])
    add("sgp-001", "CDF@SW", "mc_only(best_approx)", "Schwartz-Yeh @ c50",
        sw01, mc01["pcdf_f_at_med"])
    add("sgp-002", "E_f", "closed_form", "log-affine N(0.8,0.12) exp(m+v/2)",
        EF02, cp["mean_f"])
    add("sgp-002", "E_logf", "closed_form", "log t ~ N(0.8,0.12) exact",
        EL02, cp["mean_logf"])
    add("sgp-002", "CDF@c50", "closed_form", "Phi((ln c-0.8)/sqrt(0.12))",
        cf02, cp["pcdf_at_med"])
    add("sgp-003", "E_f", "asymptotic_quantified", "Lien 1986 indep collapse",
        LIEN03, mc01["mean_max12"])
    add("sgp-003", "CDF@c50", "closed_form", "prod rule Phi*Phi",
        pm03, mc01["pcdf_max12_at_med"])
    add("sgp-003", "E_logf(Jensen lb)", "mc_only(anchor)",
        "0th Jensen max(mu1,mu2)=0.5", JB03, cl["mean_logmax"])
    add("sgp-004", "E_f", "closed_form", "linearity sum(exp(mu_i+s^2/2))",
        EF04, mc04["mean_f"])
    add("sgp-004", "E_logf", "asymptotic_quantified", "2nd-order delta",
        EL04, mc04["mean_logf"])
    add("sgp-004", "CDF@SW", "mc_only(best_approx)", "Schwartz-Yeh @ c50",
        sw04, mc04["pcdf_f_at_med"])
    add("sgp-005", "E_f", "closed_form",
        "2 lognormal terms exp(0.54)+exp(-0.28) [erratum-corrected]",
        EF05, cx["mean_f"])
    add("sgp-005", "E_logf", "asymptotic_quantified",
        "2nd-order delta on 2 effective terms", EL05, cx["mean_logf"])
    add("sgp-005", "CDF@SW", "mc_only(best_approx)", "Schwartz-Yeh @ c50",
        cf05, cx["pcdf_at_med"])
    add("sgp-006", "P(t>=1)", "closed_form", "Phi(0.8/sqrt(0.12))",
        PT_GE1, cp["frac_f_ge_1"])
    add("sgp-006", "E_f", "closed_form", "same as sgp-002",
        EF02, cp["mean_f"])
    add("sgp-006", "E_logf", "closed_form", "same as sgp-002",
        EL02, cp["mean_logf"])

    # ---- JSON entries ----
    PD = {"X1": "LN(0, 0.2)", "X2": "LN(0.5, 0.2)", "X3": "LN(-0.3, 0.2)"}
    PD3 = {"X1": "LN(0, 0.2)", "X2": "LN(0.5, 0.2)"}

    def entry(qid, tree, pd, tier, route, dims, ck, src):
        return {"question_id": qid, "expr_tree": tree, "param_dist": pd,
                "tier": tier, "routing_decision": route,
                "dimensions": dims,
                "mc_reference": {"N": N_FULL, "seed": SEED, "cache_key": ck},
                "source_file": src}

    b, r = bias_rel(sw01, mc01["pcdf_f_at_med"])
    e01 = entry("sgp-001", "f = X1 + X2 + X3", PD, 2, "asymptotic", {
        "E_f": {"exactness_class": "closed_form", "value": EF01,
                "method": "linearity: sum(exp(mu_i + sigma^2/2))",
                "prior_ref": None},
        "E_logf": {"exactness_class": "asymptotic_quantified", "value": EL01,
                   "method": ("2nd-order delta: LSE(mu) + 0.5*sum(sigma^2*w_i*(1-w_i)), "
                              "w = softmax(mu)"),
                   "bias_vs_mc": EL01 - mc01["mean_logf"],
                   "prior_ref": "Dupa\u010dov\u00e1 2010 Eq.19 (delta)"},
        "CDF": {"exactness_class": "mc_only", "value": sw01,
                "method": ("mc anchor (c50, 0.5); value = Schwartz-Yeh approx at c50; "
                           "no standard closed form for sum of 3 lognormals"),
                "value_at_c": {"c": c01, "p": 0.5},
                "best_approx": {"method": "Schwartz-Yeh", "value": sw01,
                                "bias_vs_mc": b},
                "prior_ref": "Schwartz-Yeh 1982"},
    }, "sv1:0.2|asym:(0,0.5,-0.3)",
      "research/sv1-tier2-methods-comparison-20261209.md")

    b2, _ = bias_rel(cf02, cp["pcdf_at_med"])
    e02 = entry("sgp-002", "f = X1 * X2 / X3", PD, 1, "exact", {
        "E_f": {"exactness_class": "closed_form", "value": EF02,
                "method": ("log-affine: log f = Z1+Z2-Z3 ~ N(0.8, 0.12) exact; "
                           "E[f] = exp(0.8 + 0.12/2)"),
                "prior_ref": None},
        "E_logf": {"exactness_class": "closed_form", "value": EL02,
                   "method": "log f ~ N(0.8, 0.12) exact; E[log f] = 0.8",
                   "prior_ref": None},
        "CDF": {"exactness_class": "closed_form", "value": cf02,
                "value_at_c": {"c": c02, "p": cf02},
                "method": "P(f<=c) = Phi((ln c - (mu1+mu2-mu3))/sqrt(3*sigma^2))",
                "bias_vs_mc": b2,
                "prior_ref": ("Duffin-Peterson-Zener 1967 (\u0394=0 \u5bf9\u501a\u516c\u5f0f) / "
                              "Dupa\u010dov\u00e1 2010 \u00a73")},
    }, "sgp1:prod|(0,0.5,-0.3)|0.2",
      "research/sgp1-mc-baseline-20261209.md")

    b3, _ = bias_rel(pm03, mc01["pcdf_max12_at_med"])
    e03 = entry("sgp-003", "f = max(X1, X2)", PD3, 3,
                "exact_cdf_approx_expectation", {
        "E_f": {"exactness_class": "asymptotic_quantified", "value": LIEN03,
                "method": ("Lien 1986 independent collapse: E[X]*Phi(a)+E[Y]*Phi(b), "
                           "a = (mu1-mu2+sigma^2)/sqrt(2*sigma^2), b symmetric"),
                "bias_vs_mc": LIEN03 - mc01["mean_max12"],
                "prior_ref": "Lien 1986"},
        "E_logf": {"exactness_class": "mc_only", "value": cl["mean_logmax"],
                   "method": ("MC mean of log(max(X1,X2)) = max(Z1,Z2); "
                              "no standard closed form"),
                   "jensen_lower_bound": {"value": JB03,
                                          "method": "0th-order Jensen: max(mu1,mu2)",
                                          "bias_vs_mc": JB03 - cl["mean_logmax"]},
                   "prior_ref": None},
        "CDF": {"exactness_class": "closed_form", "value": pm03,
                "value_at_c": {"c": c03, "p": pm03},
                "method": ("independent max product rule: "
                           "P(f<=c) = Phi((ln c-mu1)/sigma) * Phi((ln c-mu2)/sigma)"),
                "bias_vs_mc": b3, "prior_ref": None},
    }, "sv1:0.2|asym:(0,0.5,-0.3) [max stats] + sgp1:logmax|(0,0.5,-0.3)|0.2",
      "research/sv1-tier2-methods-comparison-20261209.md + "
      "research/sgp1-mc-baseline-20261209.md")

    b4, _ = bias_rel(sw04, mc04["pcdf_f_at_med"])
    e04 = entry("sgp-004", "f = X1 + X2 + X3 (symmetric mu=(0,0,0))",
                {"X1": "LN(0, 0.2)", "X2": "LN(0, 0.2)", "X3": "LN(0, 0.2)"},
                2, "asymptotic", {
        "E_f": {"exactness_class": "closed_form", "value": EF04,
                "method": "linearity: sum(exp(mu_i + sigma^2/2))",
                "prior_ref": None},
        "E_logf": {"exactness_class": "asymptotic_quantified", "value": EL04,
                   "method": ("2nd-order delta: LSE(mu) + 0.5*sum(sigma^2*w_i*(1-w_i)), "
                              "w = softmax(mu)"),
                   "bias_vs_mc": EL04 - mc04["mean_logf"],
                   "prior_ref": "Dupa\u010dov\u00e1 2010 Eq.19 (delta)"},
        "CDF": {"exactness_class": "mc_only", "value": sw04,
                "method": ("mc anchor (c50, 0.5); value = Schwartz-Yeh approx at c50; "
                           "no standard closed form for sum of 3 lognormals"),
                "value_at_c": {"c": c04, "p": 0.5},
                "best_approx": {"method": "Schwartz-Yeh", "value": sw04,
                                "bias_vs_mc": b4},
                "prior_ref": "Schwartz-Yeh 1982"},
    }, "sv1:0.2|sym:(0,0,0)",
      "research/sv1-tier2-methods-comparison-20261209.md")

    b5, _ = bias_rel(cf05, cx["pcdf_at_med"])
    e05 = entry("sgp-005", "f = X1 * X2 + X3", PD, 2, "subtree_routing", {
        "E_f": {"exactness_class": "closed_form", "value": EF05,
                "method": ("two independent lognormal terms: "
                           "exp(mu1+mu2+(s1^2+s2^2)/2) + exp(mu3+s3^2/2) "
                           "[task-book formula had a typo: extra (s1^2+s2^2); "
                           "corrected, MC-validated <0.01%]"),
                "prior_ref": None},
        "E_logf": {"exactness_class": "asymptotic_quantified", "value": EL05,
                   "method": ("2nd-order delta on 2 effective terms: "
                              "(mu_a,s_a^2)=(mu1+mu2, s1^2+s2^2), "
                              "(mu_b,s_b^2)=(mu3, s3^2), w = softmax(exp(mu))"),
                   "bias_vs_mc": EL05 - cx["mean_logf"],
                   "prior_ref": "Dupa\u010dov\u00e1 2010 Eq.19 (delta)"},
        "CDF": {"exactness_class": "mc_only", "value": cf05,
                "method": ("mc anchor (c50, 0.5); value = Schwartz-Yeh moment-match "
                           "(2 effective terms) approx at c50; "
                           "no standard closed form for product+addition tree"),
                "value_at_c": {"c": c05, "p": 0.5},
                "best_approx": {"method": "Schwartz-Yeh (moment match on 2 effective terms)",
                                "value": cf05, "bias_vs_mc": b5},
                "prior_ref": "Schwartz-Yeh 1982"},
    }, "sgp1:mixed|(0,0.5,-0.3)|0.2",
      "research/sgp1-mc-baseline-20261209.md")

    b6, _ = bias_rel(PT_GE1, cp["frac_f_ge_1"])
    e06 = entry("sgp-006", "t = (X1 * X2) / X3 (flip model)", PD, 1, "exact", {
        "E_f": {"exactness_class": "closed_form", "value": EF02,
                "method": "same as sgp-002: log t = Z1+Z2-Z3 ~ N(0.8, 0.12)",
                "prior_ref": "idea53 flip model (surviving asset)"},
        "E_logf": {"exactness_class": "closed_form", "value": EL02,
                   "method": "same as sgp-002: E[log t] = 0.8",
                   "prior_ref": "idea53 flip model (surviving asset)"},
        "CDF": {"exactness_class": "closed_form", "value": PT_GE1,
                "value_at_c": {"c": 1.0, "p": pt_le1},
                "method": ("question asks P(t>=1) = 1 - Phi((ln 1-(mu1+mu2-mu3))/sqrt(3*sigma^2)) "
                           "= Phi((mu1+mu2-mu3)/sqrt(3*sigma^2)); "
                           "value_at_c.p = P(t<=1)"),
                "bias_vs_mc": b6,
                "prior_ref": "idea53 flip model (surviving asset)"},
    }, "sgp1:prod|(0,0.5,-0.3)|0.2 (shared with sgp-002)",
      "research/sgp1-mc-baseline-20261209.md")

    timing = {"prod": cp["seconds"], "mixed": cx["seconds"],
              "logmax": cl["seconds"],
              "sv1_reused_asym": mc01["seconds"],
              "sv1_reused_sym": mc04["seconds"]}
    return [e01, e02, e03, e04, e05, e06], R, checks, timing


# ---------------- markdown ----------------

def build_md(entries, R, checks, timing):
    L = []
    ap = L.append
    ap("# SGP-1: stochastic GP benchmark 首批 6 题 MC 基准 + ground truth v2 回填")
    ap("")
    ap(f"- 日期: 2026-12-09 · 脚本: `sgp1-mc-baseline-20261209.py` · 随机种子: `{SEED}`（每格重新播种）")
    ap(f"- MC: N = {N_FULL:,} / 格 · 新跑 3 格（prod / mixed / logmax）+ 复用 SV-1 缓存 2 格 · Python 标准库（math/random/bisect）")
    ap("- 统一参数: X_i = exp(Z_i), Z_i ~ N(mu_i, 0.2) 独立, mu = (0, 0.5, -0.3)（sgp-004: mu=(0,0,0)）")
    ap("- 缓存: `~/.hermes/cache/scratch/sgp1-cache-20261209.json`（新格）+ `~/.hermes/cache/scratch/sv1-tier2-cache-20261209.json`（复用格）")
    ap("- 约定: bias = 解析/方法值 − MC 值; rel_err = |bias|/|MC|; c50 = MC 中位数（故 MC 列 CDF 构造上 ≈ 0.5）")
    ap("- **公式勘误（MC 验证）**: 任务书 sgp-005 E_f 公式 `exp(μ1+μ2+(σ1²+σ2²)+(σ1²+σ2²)/2)+exp(μ3+σ3²/2)` 多了一个 `(σ1²+σ2²)` 项；"
       "正确值 = `exp(μ1+μ2+(σ1²+σ2²)/2)+exp(μ3+σ3²/2)`（X1·X2 ~ LN(μ1+μ2, σ1²+σ2²) 的一阶矩），MC 格验证偏差 <0.01%，本文用修正值")
    ap("")
    ap("## SV-1 搬运数字复核（从 sv1 缓存重算 vs SV-1 md 表，容差 2e-7）")
    ap("")
    ap("| 量 | 本次重算 | SV-1 表 | 差 | 状态 |")
    ap("|---|---|---|---|---|")
    for name, mine, pub in checks:
        ok = "PASS" if abs(mine - pub) <= 2e-7 else "**FAIL**"
        ap(f"| {name} | {mine:+.6e} | {pub:+.6e} | {mine-pub:+.2e} | {ok} |")
    ap("")
    for qid in ["sgp-001", "sgp-002", "sgp-003", "sgp-004", "sgp-005", "sgp-006"]:
        e = next(x for x in entries if x["question_id"] == qid)
        ap(f"## {qid}: `{e['expr_tree']}` (tier{e['tier']}, routing={e['routing_decision']})")
        ap("")
        ap("| 维度 | class | 方法 | 解析值 | MC值 | bias | rel_err |")
        ap("|---|---|---|---|---|---|---|")
        for (dim, cls, meth, av, mv, b, r) in R[qid]:
            ap(f"| {dim} | {cls} | {meth} | {fmt(av)} | {fmt(mv)} | {b:+.6g} | {r*100:.4f}% |")
        ap("")
        ap(f"- 缓存键: `{e['mc_reference']['cache_key']}`")
        ap(f"- 来源: `{e['source_file']}`")
        ap("")
    # conclusions (computed)
    flat = [(q, d) for q in R for d in R[q]]
    analytic = [(q, d) for q, d in flat
                if d[1] in ("closed_form", "asymptotic_quantified")]
    worst = max(analytic, key=lambda t: t[1][6])
    asym = [(q, d) for q, d in flat if d[1] == "asymptotic_quantified"]
    worst_asym = max(asym, key=lambda t: abs(t[1][5]))
    mc_only = [("sgp-001", "CDF"), ("sgp-003", "E_logf"), ("sgp-004", "CDF"),
               ("sgp-005", "CDF")]
    ap("## 结论（3 行，数字从上表实算）")
    ap("")
    ap(f"1. **mc_only 量纲**: " + "; ".join(f"{q} {d}" for q, d in mc_only)
       + "（最佳逼近分别为 Schwartz-Yeh ×3、0 阶 Jensen 下界 max(μ1,μ2)=0.5 ×1，均无标准闭式）。")
    ap(f"2. **解析/渐近方法 vs MC 最大偏差**: {worst[0]} {worst[1][0]}（class={worst[1][1]}, {worst[1][2]}）rel_err = {worst[1][6]*100:.4f}%"
       f"（bias = {worst[1][5]:+.6g}，方法值 {fmt(worst[1][3])} vs MC {fmt(worst[1][4])}）——closed_form 类均落在 MC 噪声量级内。")
    ap(f"3. **渐近量化方法最大偏差**: {worst_asym[0]} {worst_asym[1][0]}（{worst_asym[1][2]}）"
       f"|bias| = {abs(worst_asym[1][5]):.6g}（rel {worst_asym[1][6]*100:.4f}%）——二阶 delta / Lien 在本参数下都远优于 0 阶 Jensen。")
    ap("")
    ap("## 耗时（秒，本次 run 记录）")
    ap("")
    ap("| 格 | 秒 |")
    ap("|---|---|")
    for k, v in timing.items():
        ap(f"| {k} | {v:.2f} |")
    ap("")
    return "\n".join(L) + "\n"


# ---------------- driver ----------------

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    mode = sys.argv[1]
    t_start = time.time()

    if mode == "smoke":
        ensure_cells(N_SMOKE)
        print(f"\nSMOKE analytic vs MC (N={N_SMOKE}):")
        print(f"  sgp-002 E_f:  {EF02:.6f}   E_logf: {EL02:.6f}   P(t>=1): {PT_GE1:.6f}")
        print(f"  sgp-005 E_f:  {EF05:.6f}   E_logf(delta2): {EL05:.6f}")
        print(f"  sgp-001 E_f:  {EF01:.6f}   E_logf(delta2): {EL01:.6f}")
        print(f"  sgp-004 E_f:  {EF04:.6f}   E_logf(delta2): {EL04:.6f}")
        print(f"  sgp-003 Lien: {LIEN03:.6f}   Jensen lb: {JB03}")
        return

    cells = ensure_cells(N_FULL)

    if mode != "full":
        return

    if not os.path.exists(SV1_CACHE):
        print(f"FATAL: SV-1 cache missing: {SV1_CACHE}")
        sys.exit(1)
    sv1 = load_json(SV1_CACHE)
    for k in ("0.2|asym:(0,0.5,-0.3)", "0.2|sym:(0,0,0)"):
        if k not in sv1:
            print(f"FATAL: SV-1 cache missing cell {k}")
            sys.exit(1)

    entries, R, checks, timing = build_all(sv1, cells)
    bad = [c for c in checks if abs(c[1] - c[2]) > 2e-7]
    if bad:
        print("FATAL: SV-1 cross-check failed:")
        for c in bad:
            print(f"  {c[0]}: recomputed {c[1]:+.8e} vs published {c[2]:+.8e}")
        sys.exit(1)
    print("SV-1 cross-checks: all PASS")

    with open(GT_PATH, "w") as fh:
        json.dump(entries, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(f"JSON written: {GT_PATH}")

    with open(MD_PATH, "w") as fh:
        fh.write(build_md(entries, R, checks, timing))
    print(f"MD written: {MD_PATH}")

    print(f"\nwall clock: {time.time()-t_start:.1f}s")
    print("\n=== HEADLINE (main-dimension rel_err per question) ===")
    MAIN = {"sgp-001": "E_logf", "sgp-002": "CDF@c50", "sgp-003": "E_f",
            "sgp-004": "E_logf", "sgp-005": "E_logf", "sgp-006": "P(t>=1)"}
    for q, dim in MAIN.items():
        row = next(d for d in R[q] if d[0] == dim)
        print(f"{q} {dim}: rel_err = {row[6]*100:.4f}%  (bias = {row[5]:+.6g})")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Smoke test for gate (a-prime) scalar-coefficient expansion law.
Runs 1 T0 SM run with the modified overlay prompt, then checks whether
the output contains a multiplicative decomposition of effective utilization
(the N-2 miss pattern) WITHOUT referencing gold terms.
Usage: python3 smoke_aprime.py
Output: sm-t0-mech8-gs-raprime1.json + smoke-aprime-check.txt
"""
import os, sys, subprocess, json, re, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
env = dict(os.environ)
# replicate run_t0_mech8_gs.py env setup
S1 = f"{HERE}/s1"
env.setdefault("PFB_PROMPT_P1H_OVERLAY", f"{S1}/prompts/p1h_index_t0_overlay.md")

REP = "aprime1"
OUT = f"{HERE}/sm-t0-mech8-gs-r{REP}.json"
if os.path.exists(OUT):
    print(f"[smoke] {OUT} exists, skipping run (analyze only)")
    wall = 0
else:
    t0 = time.time()
    cmd = [sys.executable, f"{HERE}/run_t0_mech8_gs.py", REP]
    print("[smoke] launching:", " ".join(cmd))
    r = subprocess.run(cmd, env=env, cwd=HERE)
    wall = time.time() - t0
    print(f"[smoke] exit={r.returncode} wall={wall:.0f}s")
    if r.returncode != 0:
        print("[smoke] RUNNER FAILED"); sys.exit(1)

d = json.load(open(OUT))
nodes = d["nodes"]
print(f"[smoke] {len(nodes)} nodes")

# --- check 1: does any node express a multiplicative decomposition of a utilization/efficiency quantity?
# Pattern: claim/formula contains a product of >=2 named factors for an efficiency-like quantity
pat_product = re.compile(r'(利用率|有效率|有效吞吐|达成率|效率)\s*[=∈]\s*[^=\n]{2,40}[×x\*]\s*[^=\n]{2,40}', re.I)
pat_coef_decomp = re.compile(r'(系数|修正因子|composite|factor)\s*(分解|decomp)', re.I)
hits = []
for nd in nodes:
    text = (nd.get("claim","") or "") + " " + (nd.get("formula","") or "") + " " + (nd.get("description","") or "")
    if pat_product.search(text) or pat_coef_decomp.search(text):
        hits.append((nd.get("id"), (nd.get("claim","") or "")[:160]))
print(f"[smoke] multiplicative-decomposition candidates: {len(hits)}")
for hid, c in hits[:10]:
    print(f"  {hid}: {c}")

# --- check 2: duty-cycle / scheduling-efficiency factor nodes (the scattered factors)
kw = ["占空比","忙闲","调度效率","调度开销","排队"]
fact_hits = [(nd.get("id"), (nd.get("claim","") or "")[:120]) for nd in nodes
             if any(k in (nd.get("claim","")+nd.get("description","")) for k in kw)]
print(f"[smoke] duty/scheduling factor nodes: {len(fact_hits)}")

# --- check 3: regression sanity — node count in sane range (not exploded)
print(f"[smoke] node_count={len(nodes)} (baseline ~320-400; >600 = gate over-triggering risk)")

with open(f"{HERE}/smoke-aprime-check.txt","w") as f:
    f.write(f"wall={wall:.0f}s nodes={len(nodes)}\n")
    f.write(f"product_decomp_candidates={len(hits)}\n")
    for hid,c in hits[:10]: f.write(f"  {hid}: {c}\n")
    f.write(f"duty_sched_factors={len(fact_hits)}\n")
    for hid,c in fact_hits[:10]: f.write(f"  {hid}: {c}\n")
print("[smoke] wrote smoke-aprime-check.txt")

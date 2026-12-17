#!/usr/bin/env python3
"""Chain-result collector: one-shot gather of all overnight-chain outputs + decision verdicts.
Run after wait_final.sh prints CHAIN COMPLETE. Pure read + arithmetic (no GPU).
Decision thresholds are PRE-REGISTERED in chain-decision-framework.md — this script only computes, never decides.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))

def load(fn):
    p = os.path.join(HERE, fn)
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p))
    except Exception:
        return None

def score(d):
    """Return (hits, total, ratio, JE, miss_ids) from a pernode judge file."""
    if d is None:
        return None
    vs = d.get('verdicts') if isinstance(d, dict) else d
    if vs is None:
        return None
    items = vs.items() if isinstance(vs, dict) else [(v.get('gold_id'), v) for v in vs]
    items = list(items)
    hits = sum(1 for k, v in items if v.get('hit'))
    je = sum(1 for k, v in items if v.get('error') or v.get('judge_error'))
    miss = [k for k, v in items if not v.get('hit')]
    tot = len(items)
    return (hits, tot, (hits / tot if tot else 0.0), je, miss)

def line(label, fn, expect_total=None):
    s = score(load(fn))
    if s is None:
        print(f"  {label:<28} MISSING ({fn})")
        return None
    hits, tot, ratio, je, miss = s
    flag = ""
    if expect_total and tot != expect_total:
        flag = f"  ⚠ total={tot} (expect {expect_total})"
    print(f"  {label:<28} {hits:>2}/{tot:<3} = {ratio:.4f}  JE={je}{flag}")
    if miss:
        print(f"    miss: {miss}")
    return s

print("=" * 72)
print("OVERNIGHT CHAIN RESULT COLLECTOR (decision thresholds: chain-decision-framework.md)")
print("=" * 72)

# --- Q8 cross-domain 8-run union (THE headline blind-test) ---
print("\n[1] Q8 cross-domain 8-run union (headline blind test):")
q8 = line("Q8 8-run union", "pernode-q8-8union.json", expect_total=42)
if q8:
    r = q8[2]
    if r >= 0.9:
        print("  → VERDICT: ≥0.9 — ensemble method domain-independent, 'general' claim STRENGTHENED")
    elif r >= 0.7:
        print("  → VERDICT: 0.7-0.9 — partial generalization (T0 may be favorable domain)")
    else:
        print("  → VERDICT: <0.7 — DOWNGRADE: T0 0.9643 not generalizable, honest downgrade")

# --- (a-prime) r1 arm structural gate ---
print("\n[2] (a-prime) r1 arm (structural gate, stop-loss check):")
r1 = line("(a-prime) 8-run union", "pernode-aprime-8union.json", expect_total=56)
base = line("baseline fresh8 union", "pernode-fresh8-union.json", expect_total=56)
if r1 and base:
    r1hits = {k for k, v in (load('pernode-aprime-8union.json')['verdicts'].items()
                              if isinstance(load('pernode-aprime-8union.json').get('verdicts'), dict)
                              else [(x['gold_id'], x) for x in load('pernode-aprime-8union.json')]) if v.get('hit')}
    basehits = {k for k, v in (load('pernode-fresh8-union.json')['verdicts'].items()
                               if isinstance(load('pernode-fresh8-union.json').get('verdicts'), dict)
                               else [(x['gold_id'], x) for x in load('pernode-fresh8-union.json')]) if v.get('hit')}
    gained = sorted(r1hits - basehits)
    lost = sorted(basehits - r1hits)
    n2 = 'N-2' in r1hits
    stoploss = ('N-2' not in r1hits) and (len(lost) >= 2)
    print(f"  gained: {gained}")
    print(f"  lost:   {lost}")
    print(f"  N-2 hit: {n2}")
    print(f"  STOP-LOSS (rollback a-prime): {stoploss}")

# --- (a-prime + h) r2 arm combination ---
print("\n[3] (a-prime + h) r2 arm (combination, own stop-loss):")
line("(a-prime+h) 8-run union", "pernode-ar2-8union.json", expect_total=56)

# --- per-run Pass@1 distribution ---
print("\n[4] per-run Pass@1 distribution (single-run ceiling):")
pf = os.path.join(HERE, "pass1-distribution.txt")
if os.path.exists(pf):
    print("  " + open(pf).read().strip().replace("\n", "\n  "))
else:
    print("  MISSING (pass1-distribution.txt)")

print("\n" + "=" * 72)
print("NOTE: this script COMPUTES only. Apply pre-registered thresholds from")
print("chain-decision-framework.md; stop-loss rollbacks are manual (see framework).")
print("=" * 72)

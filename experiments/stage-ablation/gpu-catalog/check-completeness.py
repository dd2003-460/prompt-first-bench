#!/usr/bin/env python3
# origin: ai
"""GPU catalog completeness checker.

Reads every catalog-*.json in its own directory and runs mechanical checks:
  [A] structural: every null core field must carry a note (key=field) explaining why.
  [1] non-empty rate: per-card + overall, over the 13 core fields (14 minus price_usd).
  [2] pending/null fraction: over the 11 spec fields; a cell is "pending" if its value
      is null OR its note contains the marker [待核验]. Hard gate <= 20%.
  [3] generation tidiness: group by vendor x generation; each group must have >=2 cards
      OR be listed in single_gen_notes with a reason.

Prints PASS/FAIL lines + stats. Exit 0 iff all checks pass.
--selftest builds an in-memory negative case (a field nulled with no note) and asserts
the checker flags it FAIL, proving the checker is not vacuous.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# 14 core fields (price_usd is best-effort/nullable -> excluded from the 13-field rate).
CORE_FIELDS = [
    "model", "vendor", "generation", "architecture", "vram_gb", "vram_bw_tbps",
    "tdp_w", "price_usd", "int8_tops", "fp8_tops", "nvfp4_tops", "release_year",
    "source_url", "source_ts",
]
NONEMPTY_FIELDS = [f for f in CORE_FIELDS if f != "price_usd"]   # 13
SPEC_FIELDS = [                                                 # 11
    "model", "vendor", "generation", "architecture", "vram_gb",
    "vram_bw_tbps", "tdp_w", "int8_tops", "fp8_tops", "nvfp4_tops", "release_year",
]
PENDING_MARK = "[待核验]"

NONEMPTY_MIN = 0.85   # overall non-empty rate gate (check 1)
PENDING_MAX = 0.20    # pending/null fraction gate (check 2) — hard completion gate
MIN_GROUP = 2         # min cards per vendor x generation group (check 3)


def _cell_value(card, field):
    return card.get(field, None)


def _is_pending(card, field):
    """A spec cell is pending if null OR its note carries the [待核验] marker."""
    if _cell_value(card, field) is None:
        return True
    notes = card.get("notes") or {}
    if field in notes and PENDING_MARK in str(notes[field]):
        return True
    return False


def check_doc(doc):
    """Run all checks on one catalog doc. Returns (lines, all_pass)."""
    lines = []
    cards = doc.get("cards", [])
    n = len(cards)
    all_pass = True

    # ---- [A] structural: every null core field must have a note ----
    violations = []
    for ci, card in enumerate(cards):
        notes = card.get("notes") or {}
        for f in CORE_FIELDS:
            if _cell_value(card, f) is None and f not in notes:
                violations.append((ci, card.get("model", "?"), f))
    if violations:
        all_pass = False
        lines.append("FAIL [A] structural: %d null core field(s) missing a note:" % len(violations))
        for ci, model, f in violations[:10]:
            lines.append("     card[%d] %s -> %s (null, no note)" % (ci, model, f))
        if len(violations) > 10:
            lines.append("     ... +%d more" % (len(violations) - 10))
    else:
        lines.append("PASS [A] structural: every null core field has a note")

    # ---- [1] non-empty rate over 13 fields ----
    total_cells = len(NONEMPTY_FIELDS) * n
    nonempty = 0
    per_card = []
    for card in cards:
        filled = sum(1 for f in NONEMPTY_FIELDS if _cell_value(card, f) is not None)
        nonempty += filled
        per_card.append((card.get("model", "?"), filled, len(NONEMPTY_FIELDS)))
    rate = nonempty / total_cells if total_cells else 0.0
    ok1 = rate >= NONEMPTY_MIN
    all_pass = all_pass and ok1
    lines.append("%s [1] non-empty rate (13 fields): overall %.1f%% (%d/%d) [gate >= %.0f%%]"
                 % ("PASS" if ok1 else "FAIL", rate * 100, nonempty, total_cells, NONEMPTY_MIN * 100))
    for model, filled, tot in per_card:
        lines.append("     %-28s %2d/%d = %5.1f%%" % (model[:28], filled, tot, filled / tot * 100))

    # ---- [2] pending/null fraction over 11 spec fields ----
    spec_cells = len(SPEC_FIELDS) * n
    pending = 0
    pend_detail = []
    for card in cards:
        for f in SPEC_FIELDS:
            if _is_pending(card, f):
                pending += 1
                pend_detail.append((card.get("model", "?"), f))
    frac = pending / spec_cells if spec_cells else 0.0
    ok2 = frac <= PENDING_MAX
    all_pass = all_pass and ok2
    lines.append("%s [2] pending/null fraction (11 spec fields): %.1f%% (%d/%d) [gate <= %.0f%%]"
                 % ("PASS" if ok2 else "FAIL", frac * 100, pending, spec_cells, PENDING_MAX * 100))
    if pend_detail:
        lines.append("     pending cells: %s" % ", ".join("%s.%s" % (m, f) for m, f in pend_detail))

    # ---- [3] generation tidiness: vendor x generation groups ----
    groups = {}
    for card in cards:
        key = "%s|%s" % (card.get("vendor", "?"), card.get("generation", "?"))
        groups.setdefault(key, []).append(card.get("model", "?"))
    single_notes = doc.get("single_gen_notes") or {}
    bad_groups = []
    for key, models in sorted(groups.items()):
        if len(models) >= MIN_GROUP:
            continue
        if key in single_notes and str(single_notes[key]).strip():
            continue
        bad_groups.append((key, models))
    ok3 = not bad_groups
    all_pass = all_pass and ok3
    lines.append("%s [3] generation tidiness: %d vendor x generation group(s), min size %d"
                 % ("PASS" if ok3 else "FAIL", len(groups), MIN_GROUP))
    for key, models in sorted(groups.items()):
        tag = "ok(>=2)" if len(models) >= MIN_GROUP else ("single_gen" if key in single_notes else "FAIL")
        lines.append("     %-26s n=%d [%s]" % (key, len(models), tag))
    if bad_groups:
        for key, models in bad_groups:
            lines.append("     FAIL group %s: %d card(s), not single_gen-noted" % (key, len(models)))

    lines.append("RESULT: %s (checks A,1,2,3)" % ("PASS" if all_pass else "FAIL"))
    return lines, all_pass


def main(argv):
    selftest = "--selftest" in argv
    args = [a for a in argv if not a.startswith("--")]
    target_dir = args[0] if args else HERE

    if selftest:
        # Negative case: clone the first real card, null a spec field WITHOUT a note.
        cats = sorted(glob.glob(os.path.join(target_dir, "catalog-*.json")))
        base = None
        if cats:
            base = json.load(open(cats[0]))
        if base is None or not base.get("cards"):
            print("SELFTEST FAIL: no catalog-*.json with cards to clone from")
            return 2
        bad = json.loads(json.dumps(base))
        victim = bad["cards"][0]
        victim["vram_gb"] = None
        victim.pop("notes", None)  # drop all notes -> vram_gb null has no note
        lines, passed = check_doc(bad)
        print("--- selftest: negative case (vram_gb nulled, notes stripped) ---")
        print("\n".join(lines))
        if passed:
            print("SELFTEST FAIL: checker returned PASS on a deliberately broken catalog")
            return 1
        print("SELFTEST PASS: checker correctly FAILs the negative case")
        return 0

    cats = sorted(glob.glob(os.path.join(target_dir, "catalog-*.json")))
    if not cats:
        print("FAIL: no catalog-*.json found in %s" % target_dir)
        return 1
    overall = True
    grand_cells = 0
    grand_nonempty = 0
    grand_spec = 0
    grand_pending = 0
    for path in cats:
        doc = json.load(open(path))
        print("=== %s ===" % os.path.basename(path))
        lines, passed = check_doc(doc)
        print("\n".join(lines))
        overall = overall and passed
        n = len(doc.get("cards", []))
        grand_cells += len(NONEMPTY_FIELDS) * n
        grand_nonempty += sum(1 for c in doc.get("cards", []) for f in NONEMPTY_FIELDS
                              if _cell_value(c, f) is not None)
        grand_spec += len(SPEC_FIELDS) * n
        grand_pending += sum(1 for c in doc.get("cards", []) for f in SPEC_FIELDS
                             if _is_pending(c, f))
    print("=== SUMMARY across %d catalog file(s) ===" % len(cats))
    print("non-empty rate: %.1f%% (%d/%d)" % (grand_nonempty / grand_cells * 100,
                                              grand_nonempty, grand_cells))
    print("pending/null fraction: %.1f%% (%d/%d)" % (grand_pending / grand_spec * 100,
                                                     grand_pending, grand_spec))
    print("OVERALL: %s" % ("PASS" if overall else "FAIL"))
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

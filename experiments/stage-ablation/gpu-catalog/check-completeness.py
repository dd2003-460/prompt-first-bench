#!/usr/bin/env python3
# origin: ai
"""GPU catalog completeness checker.

Reads every catalog-*.json in its own directory and runs mechanical checks.
Three cell states are kept apart:
  (1) filled: value present.
  (2) true gap (pending): value null with a [待核验] marker in its note, OR value
      null with no explanatory note at all (we simply have not looked yet).
  (3) explained absence: value null whose note explains the value can never be
      obtained (vendor does not publish / no native support / no official figure).
      These are permanent and are NOT counted as gaps.

Checks:
  [A] structural: every null core field must carry a note (key=field) explaining why.
      Unchanged: an explained absence still needs its note; null without note FAILs.
  [1] non-empty rate: per-card + overall, over the 13 core fields (14 minus
      price_usd). Denominator = fillable cells (explained absences excluded and
      reported on their own line). Gate >= 85% over the fillable denominator.
  [2] pending fraction: over the 11 spec fields; a cell is "pending" only if its
      note carries the [待核验] marker OR it is null without an explanatory note.
      Explained absences are excluded. Hard gate <= 20%.
  [3] generation tidiness: group by vendor x generation; each group must have >=2
      cards OR be listed in single_gen_notes with a reason.

Prints PASS/FAIL lines + stats. Exit 0 iff all checks pass.
--selftest builds an in-memory negative case (a field nulled with no note -> must
FAIL) and a positive case (null + explanatory note 'Apple 不公布 int8 算力' -> must
NOT be pending, and the doc must PASS), proving the three-state split works.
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

# Markers that make a null cell an *explained absence* (state 3): the value can
# never be obtained, so it is not a gap. Matched case-insensitively against the
# per-field note text.
EXPLAINED_ABSENCE_MARKERS = ("不公布", "无原生", "无官方", "厂商不", "不披露")

NONEMPTY_MIN = 0.85   # overall non-empty rate gate (check 1)
PENDING_MAX = 0.20    # pending/null fraction gate (check 2) — hard completion gate
MIN_GROUP = 2         # min cards per vendor x generation group (check 3)


def _cell_value(card, field):
    return card.get(field, None)


def _note_text(card, field):
    """Return the per-field note text for (card, field), or '' if absent."""
    notes = card.get("notes") or {}
    if field in notes:
        return str(notes[field])
    return ""


def _is_explained_absence(card, field):
    """True iff the cell is null AND its note explains a permanent absence
    (vendor does not publish / no native support / no official figure)."""
    if _cell_value(card, field) is not None:
        return False
    return any(m in _note_text(card, field) for m in EXPLAINED_ABSENCE_MARKERS)


def _is_pending(card, field):
    """A spec cell is a *true gap* (pending) iff:
      - its note carries the [待核验] marker (we flagged it as not-yet-verified), OR
      - its value is null and it is NOT an explained absence (we simply haven't looked).
    Explained absences (state 3) are permanent and never pending."""
    if _is_explained_absence(card, field):
        return False
    if _cell_value(card, field) is None:
        return True
    if PENDING_MARK in _note_text(card, field):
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

    # ---- [1] non-empty rate over 13 fields, denominator = fillable cells ----
    # Explained absences (state 3) are excluded from the denominator and reported
    # on their own line; the 85% gate applies to the fillable denominator.
    total_cells = len(NONEMPTY_FIELDS) * n
    expl_absence = 0
    expl_detail = []
    nonempty = 0
    per_card = []
    for card in cards:
        filled = 0
        ea = 0
        for f in NONEMPTY_FIELDS:
            if _cell_value(card, f) is not None:
                filled += 1
            elif _is_explained_absence(card, f):
                ea += 1
                expl_detail.append((card.get("model", "?"), f))
        nonempty += filled
        expl_absence += ea
        fillable = len(NONEMPTY_FIELDS) - ea
        per_card.append((card.get("model", "?"), filled, fillable))
    fillable_total = total_cells - expl_absence
    rate = nonempty / fillable_total if fillable_total else 0.0
    ok1 = rate >= NONEMPTY_MIN
    all_pass = all_pass and ok1
    lines.append("%s [1] non-empty rate (13 fields, fillable denominator): overall %.1f%% (%d/%d) [gate >= %.0f%%]"
                 % ("PASS" if ok1 else "FAIL", rate * 100, nonempty, fillable_total, NONEMPTY_MIN * 100))
    for model, filled, tot in per_card:
        pct = filled / tot * 100 if tot else 0.0
        lines.append("     %-28s %2d/%d = %5.1f%%" % (model[:28], filled, tot, pct))
    lines.append("     explained-absence: %d cells (vendor does not publish / no native support / no official value)" % expl_absence)
    if expl_detail:
        lines.append("        %s" % ", ".join("%s.%s" % (m, f) for m, f in expl_detail))

    # ---- [2] pending fraction over 11 spec fields (true gaps only) ----
    # Explained absences are excluded: they are permanent, not gaps.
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
    lines.append("%s [2] pending fraction (11 spec fields, true gaps only; explained absences excluded): %.1f%% (%d/%d) [gate <= %.0f%%]"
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
        # Positive case: null + explanatory note ('Apple 不公布 int8 算力') must NOT
        # be pending and must not drag the doc into FAIL (three-state split works).
        good = json.loads(json.dumps(base))
        gcard = good["cards"][0]
        gcard["int8_tops"] = None
        notes = gcard.get("notes") or {}
        notes["int8_tops"] = "Apple 不公布 int8 算力"
        gcard["notes"] = notes
        if not _is_explained_absence(gcard, "int8_tops"):
            print("SELFTEST FAIL: _is_explained_absence missed 'Apple 不公布 int8 算力'")
            return 1
        if _is_pending(gcard, "int8_tops"):
            print("SELFTEST FAIL: null + 'Apple 不公布 int8 算力' wrongly counted as pending")
            return 1
        lines, passed = check_doc(good)
        print("--- selftest: positive case (int8_tops null + note 'Apple 不公布 int8 算力') ---")
        print("\n".join(lines))
        if not passed:
            print("SELFTEST FAIL: checker returned PASS-blocked on an explained absence")
            return 1
        print("SELFTEST PASS: explained absence is neither pending nor a non-empty gap")
        return 0

    cats = sorted(glob.glob(os.path.join(target_dir, "catalog-*.json")))
    if not cats:
        print("FAIL: no catalog-*.json found in %s" % target_dir)
        return 1
    overall = True
    grand_cells = 0
    grand_nonempty = 0
    grand_fillable = 0
    grand_spec = 0
    grand_pending = 0
    grand_ea = 0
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
        grand_ea += sum(1 for c in doc.get("cards", []) for f in NONEMPTY_FIELDS
                        if _is_explained_absence(c, f))
        grand_fillable = grand_cells - grand_ea
        grand_spec += len(SPEC_FIELDS) * n
        grand_pending += sum(1 for c in doc.get("cards", []) for f in SPEC_FIELDS
                             if _is_pending(c, f))
    print("=== SUMMARY across %d catalog file(s) ===" % len(cats))
    print("non-empty rate (fillable denominator): %.1f%% (%d/%d)" % (
        grand_nonempty / grand_fillable * 100 if grand_fillable else 0.0,
        grand_nonempty, grand_fillable))
    print("explained-absence cells: %d (excluded from denominators; vendor does not publish / no native support / no official value)" % grand_ea)
    print("pending fraction (true gaps): %.1f%% (%d/%d)" % (
        grand_pending / grand_spec * 100 if grand_spec else 0.0,
        grand_pending, grand_spec))
    print("OVERALL: %s" % ("PASS" if overall else "FAIL"))
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

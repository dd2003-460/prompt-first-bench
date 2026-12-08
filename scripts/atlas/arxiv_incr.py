# -*- coding: utf-8 -*-
"""
arxiv_incr.py — TASK-ATLAS-CE · W5 (item 4)
Incremental arXiv harvesting driven by idea theme_tags.

Pipeline:
  ideas.theme_tags (atlas.sqlite)
    -> TAG_QUERY map (below; 1-2 English arXiv search expressions per tag)
    -> export.arxiv.org/api/query (OFFICIAL API ONLY)
    -> dedup via state/last_seen.json (seen arxiv_id never re-inserted)
    -> INSERT OR REPLACE into papers, source='arxiv_incr', abstract<=2000ch

Constraints (task card item 4):
  * rate limit: >=3s between API requests (real time.sleep-based throttle)
  * at most --max-new (default 20) new papers inserted per run
  * EVERY arxiv_id written to the DB comes from the API's <id>/<arxiv:id>
    field — never from memory or inference.
  * tags absent from TAG_QUERY are skipped and recorded in the report.

Usage:  python3 arxiv_incr.py [--max-new 20] [--dry-run]
"""
import argparse
import json
import os
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "atlas.sqlite")
STATE_DIR = os.path.join(HERE, "state")
LAST_SEEN = os.path.join(STATE_DIR, "last_seen.json")
API_URL = "https://export.arxiv.org/api/query"
USER_AGENT = "pfb-atlas-incr/1.0 (research literature harvester; contact: local)"
MIN_INTERVAL_S = 3.0          # hard rate limit: 1 req / 3 s
ABSTRACT_CAP = 2000           # abstract truncation, chars
PAGE_SIZE = 10                # results fetched per tag query

# tag -> query specs. Each spec = {categories: [...], phrases: [...]};
# rendered as (cat:A OR cat:B) AND all:"phrase1" AND all:"phrase2".
# Phrases are quoted (multi-word phrases otherwise degrade to OR-of-terms).
# Tags NOT listed here are intentionally skipped and reported (no honest
# English query exists for them in the arXiv corpus).
TAG_QUERY = {
    "ml-systems": [
        {"categories": ["cs.LG"],
         "phrases": ["large language model", "inference efficiency"]},
        {"categories": ["cs.CL"],
         "phrases": ["benchmark", "evaluation", "language model"]},
    ],
    "methodology": [
        {"categories": ["stat.ML"],
         "phrases": ["experimental design", "statistical validation"]},
        {"categories": ["cs.CY"],
         "phrases": ["reproducibility", "measurement"]},
    ],
    "theory-physics": [
        {"categories": ["quant-ph"],
         "phrases": ["tensor networks", "variational"]},
        {"categories": ["math-ph"],
         "phrases": ["perturbation theory", "Hamiltonian"]},
    ],
    "agents": [
        {"categories": ["cs.MA"],
         "phrases": ["autonomous agents", "planning", "memory"]},
        {"categories": ["cs.AI"],
         "phrases": ["multi-agent", "tool use"]},
    ],
    "writing-publish": [
        {"categories": ["cs.HC"],
         "phrases": ["academic writing", "language model"]},
    ],
    # deliberately unmapped -> skipped + recorded:
    #   general         : too broad, no meaningful arXiv query
    #   career-platform : non-literature theme
    #   capital-finance : non-literature theme
}


def render_expr(spec):
    """Render a query spec as an arXiv search_query expression."""
    cats = " OR ".join("cat:%s" % c for c in spec["categories"])
    return " AND ".join(["(%s)" % cats] +
                        ['all:"%s"' % p for p in spec["phrases"]])


class RateLimitedHTTP(object):
    """urllib wrapper enforcing >= MIN_INTERVAL_S between requests."""

    def __init__(self):
        self._last = 0.0

    def get(self, url):
        wait = MIN_INTERVAL_S - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as resp:
            self._last = time.time()
            return resp.read().decode("utf-8", "replace")


def load_last_seen():
    if os.path.exists(LAST_SEEN):
        try:
            return json.load(open(LAST_SEEN, encoding="utf-8"))
        except (ValueError, OSError):
            return {}
    return {}


def save_last_seen(state):
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = LAST_SEEN + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, LAST_SEEN)


def _clean_ws(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _norm_id(api_id):
    """Normalize an API <id> URL to base arxiv_id (no version suffix)."""
    m = re.search(r"abs/(.+)$", api_id)
    raw = m.group(1) if m else api_id
    return re.sub(r"v\d+$", "", raw)


def parse_entries(xml_text):
    """Parse Atom feed; yield dicts. arxiv_id taken ONLY from <id>/<arxiv:id>."""
    ns = {"a": "http://www.w3.org/2005/Atom",
          "arxiv": "http://arxiv.org/schemas/atom"}
    root = ET.fromstring(xml_text)
    for e in root.findall("a:entry", ns):
        id_el = e.find("a:id", ns)
        if id_el is None or not id_el.text:
            continue  # no API-supplied id -> refuse to fabricate one
        aid = _norm_id(id_el.text.strip())
        title = _clean_ws(e.findtext("a:title", "", namespaces=ns))
        abstract = _clean_ws(e.findtext("a:summary", "", namespaces=ns))
        pub = e.findtext("a:published", "", namespaces=ns) or ""
        year = int(pub[:4]) if re.match(r"\d{4}", pub) else None
        yield {"arxiv_id": aid, "title": title,
               "abstract": abstract[:ABSTRACT_CAP], "year": year}


def query_arxiv(http, expr):
    params = urllib.parse.urlencode({
        "search_query": expr,
        "start": 0,
        "max_results": PAGE_SIZE,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    })
    xml_text = http.get(API_URL + "?" + params)
    entries = list(parse_entries(xml_text))
    return entries


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--max-new", type=int, default=20,
                    help="max new papers to insert this run (default 20)")
    ap.add_argument("--dry-run", action="store_true",
                    help="query API but write nothing")
    args = ap.parse_args()

    conn = sqlite3.connect(DB_PATH)
    known = set(r[0] for r in conn.execute("SELECT arxiv_id FROM papers"))
    seen = load_last_seen()
    http = RateLimitedHTTP()

    # collect distinct tags across all ideas
    tags = sorted({t for row in conn.execute("SELECT theme_tags FROM ideas")
                   for t in (row[0] or "").split(",") if t})

    planned, skipped_tags = [], []
    for tag in tags:
        if tag in TAG_QUERY:
            for spec in TAG_QUERY[tag]:
                planned.append((tag, render_expr(spec)))
        else:
            skipped_tags.append(tag)

    report = {
        "tags_queried": sorted({t for t, _ in planned}),
        "skipped_tags_no_query": skipped_tags,
        "queries": 0, "api_returned": 0, "inserted_new": 0,
        "skipped_already_seen": 0, "errors": [],
    }

    inserted_this_run = 0
    for tag, expr in planned:
        if inserted_this_run >= args.max_new:
            break
        report["queries"] += 1
        try:
            entries = query_arxiv(http, expr)
        except Exception as exc:  # noqa: BLE001 - report & continue per query
            report["errors"].append({"tag": tag, "expr": expr,
                                     "error": "%s: %s" % (type(exc).__name__, exc)})
            print("[ERROR] tag=%s expr=%r failed: %s: %s"
                  % (tag, expr, type(exc).__name__, exc), file=sys.stderr)
            continue
        report["api_returned"] += len(entries)
        for ent in entries:
            aid = ent["arxiv_id"]
            if aid in seen or aid in known:
                report["skipped_already_seen"] += 1
                continue
            if inserted_this_run >= args.max_new:
                break
            if not args.dry_run:
                conn.execute(
                    "INSERT OR REPLACE INTO papers"
                    "(arxiv_id,title,abstract,year,source) VALUES(?,?,?,?,?)",
                    (aid, ent["title"], ent["abstract"], ent["year"],
                     "arxiv_incr"),
                )
            seen[aid] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            inserted_this_run += 1
            print("[NEW] %s (%s) %s" % (aid, ent["year"], ent["title"][:80]))
        if not args.dry_run:
            conn.commit()

    if not args.dry_run:
        save_last_seen(seen)

    counts = {
        "papers_total": conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0],
        "arxiv_incr_rows": conn.execute(
            "SELECT COUNT(*) FROM papers WHERE source='arxiv_incr'"
        ).fetchone()[0],
    }
    conn.close()
    report["counts_after"] = counts
    report["dry_run"] = args.dry_run

    print("\n===== arxiv_incr report =====")
    print("tags queried        : %s" % ", ".join(report["tags_queried"]))
    print("skipped tags (no q) : %s" % (", ".join(report["skipped_tags_no_query"]) or "-"))
    print("api queries         : %d" % report["queries"])
    print("entries returned    : %d" % report["api_returned"])
    report["inserted_new"] = inserted_this_run
    print("new inserted        : %d (cap %d%s)"
          % (inserted_this_run, args.max_new,
             " [DRY RUN]" if args.dry_run else ""))
    print("skipped (already se): %d" % report["skipped_already_seen"])
    print("errors              : %d" % len(report["errors"]))
    for err in report["errors"]:
        print("  ! %s %r -> %s" % (err["tag"], err["expr"], err["error"]))
    print("papers total / incr : %d / %d"
          % (counts["papers_total"], counts["arxiv_incr_rows"]))
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

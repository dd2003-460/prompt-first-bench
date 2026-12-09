#!/usr/bin/env python3
"""Query CLI for the local literature DB.

Usage:
  python3 scripts/litdb/litq.py "query words" [--semantic] [--limit N]

Default mode : FTS5 BM25 over papers_fts (title+abstract).
               Default match = OR of tokens (recall-first); --phrase = strict
               phrase (legacy). Auto-falls-back to the other mode on 0 hits.
--semantic   : TF-IDF cosine similarity over title+abstract (sklearn);
               the query string is used as-is as a document.
Output table columns: id / year / modules(top3 distinct) / title(trunc 60).
Prints hit count at the end.
"""
import argparse
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "litdb.sqlite")


def fetch(con, ids):
    """Return list of dicts for given arxiv ids, preserving order."""
    if not ids:
        return []
    ph = ",".join("?" * len(ids))
    rows = con.execute(
        f"""SELECT p.arxiv_id, p.year, p.title,
                   GROUP_CONCAT(DISTINCT r.module) AS mods
              FROM papers p LEFT JOIN refs r ON r.arxiv_id=p.arxiv_id
             WHERE p.arxiv_id IN ({ph}) GROUP BY p.arxiv_id""",
        list(ids)).fetchall()
    by_id = {r[0]: r for r in rows}
    return [by_id[i] for i in ids if i in by_id]


def fmt_title(t, n=60):
    t = (t or "").replace("\n", " ")
    return t if len(t) <= n else t[: n - 1] + "…"


def fmt_mods(mods, k=3):
    if not mods:
        return "-"
    parts = mods.split(",")
    return ",".join(parts[:k]) + ("…" if len(parts) > k else "")


def print_table(rows):
    header = f"{'ID':<12} {'YEAR':<6} {'MODULES':<28} TITLE"
    print(header)
    print("-" * 100)
    for aid, year, title, mods in rows:
        print(f"{aid:<12} {year:<6} {fmt_mods(mods):<28} {fmt_title(title)}")


def _fts_match_expr(q, mode):
    """Build an FTS5 MATCH expression.

    mode='phrase': whole query as one quoted phrase (strict, legacy default).
    mode='or':     each token quoted, joined by OR (recall-first).
    """
    q = q.strip()
    if mode == "phrase":
        return '"' + q.replace('"', '""') + '"'
    toks = [t for t in q.replace('"', "").split() if t]
    if not toks:
        return None
    return " OR ".join('"' + t.replace('"', '""') + '"' for t in toks)


def query_fts(con, q, limit, phrase=False):
    """BM25 search. phrase=True = strict phrase; default = OR of tokens.

    If OR mode yields nothing and the query has >1 token, fall back to
    phrase mode (and vice versa) so neither mode silently returns 0.
    """
    primary, fallback = ("phrase", "or") if phrase else ("or", "phrase")
    for mode in (primary, fallback):
        expr = _fts_match_expr(q, mode)
        if not expr:
            return []
        rows = con.execute(
            """SELECT p.arxiv_id FROM papers_fts f
               JOIN papers p ON p.rowid=f.rowid
              WHERE papers_fts MATCH ? ORDER BY bm25(papers_fts) LIMIT ?""",
            (expr, limit)).fetchall()
        if rows:
            return fetch(con, [r[0] for r in rows])
    return []


def query_semantic(q, limit):
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    con = sqlite3.connect(DB_PATH)
    rows = con.execute("SELECT arxiv_id, title || ' ' || abstract FROM papers").fetchall()
    con.close()
    ids = [r[0] for r in rows]
    vec = TfidfVectorizer(stop_words="english")
    mat = vec.fit_transform([r[1] for r in rows] + [q])
    sims = cosine_similarity(mat[-1], mat[:-1]).ravel()
    top = np.argsort(-sims)[:limit]
    picked = [ids[i] for i in top if sims[i] > 0]
    con = sqlite3.connect(DB_PATH)
    out = fetch(con, picked)
    con.close()
    return out, float(sims[top[0]]) if len(top) else 0.0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("query")
    ap.add_argument("--semantic", action="store_true", help="TF-IDF cosine mode")
    ap.add_argument("--phrase", action="store_true",
                    help="strict phrase match (legacy behavior); default is OR of tokens")
    ap.add_argument("--limit", type=int, default=10)
    args = ap.parse_args()

    if not os.path.exists(DB_PATH):
        sys.exit(f"DB not found: {DB_PATH} (run build_db.py first)")

    if args.semantic:
        rows, best = query_semantic(args.query, args.limit)
        print(f"(semantic mode, best cos={best:.4f})")
    else:
        con = sqlite3.connect(DB_PATH)
        rows = query_fts(con, args.query, args.limit, phrase=args.phrase)
        con.close()

    print_table(rows)
    print(f"\nhits: {len(rows)} (limit {args.limit})")


if __name__ == "__main__":
    main()

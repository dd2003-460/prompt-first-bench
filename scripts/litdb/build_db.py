#!/usr/bin/env python3
"""Build local literature SQLite DB from arXiv metadata + md-ref scan.

Usage: python3 scripts/litdb/build_db.py
Inputs : ../../../../.hermes/cache/scratch/litdb-arxiv.json  (fallback: env LITDB_JSON)
         all *.md under pfb root (excluding .venv*/node_modules/.git)
Outputs: scripts/litdb/litdb.sqlite
Tables : papers(arxiv_id PK, title, abstract, year, authors, n_refs)
         refs(arxiv_id, module, file)
         papers_fts(title, abstract)  [FTS5]
Idempotent: drops and rebuilds everything on each run.
"""
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PF_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DB_PATH = os.path.join(HERE, "litdb.sqlite")
JSON_PATH = os.environ.get("LITDB_JSON", "/Users/a1-6/.hermes/cache/scratch/litdb-arxiv.json")

ARXIV_RE = re.compile(r"\b(?:1[4-9]|2[0-6])[0-9]{2}\.[0-9]{4,5}\b")
EXCLUDE_DIRS = {".git"}


def iter_md_files(root):
    """Yield absolute paths of *.md files, skipping excluded dirs."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if d not in EXCLUDE_DIRS
                       and not d.startswith(".venv")
                       and d != "node_modules"]
        for fn in filenames:
            if fn.endswith(".md"):
                yield os.path.join(dirpath, fn)


def module_of(relpath):
    """Second-level dir name under pfb root; 'root' for shallow files."""
    parts = relpath.replace(os.sep, "/").split("/")
    return parts[1] if len(parts) >= 3 else "root"


def load_metadata():
    with open(JSON_PATH, encoding="utf-8") as f:
        meta = json.load(f)
    papers = {}
    for aid, rec in meta.items():
        pub = str(rec.get("published", ""))
        papers[aid] = {
            "title": (rec.get("title") or "").strip(),
            "abstract": (rec.get("abstract") or "").strip(),
            "year": int(pub[:4]) if pub[:4].isdigit() else 0,
            "authors": "; ".join(a.strip() for a in rec.get("authors", []) if a.strip()),
        }
    return papers


def scan_refs(valid_ids):
    """Single-pass scan of all md files; one ref row per arXiv ID occurrence."""
    refs = []
    n_files = 0
    for path in iter_md_files(PF_ROOT):
        n_files += 1
        rel = os.path.relpath(path, PF_ROOT)
        mod = module_of(rel)
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        for aid in ARXIV_RE.findall(text):
            if aid in valid_ids:
                refs.append((aid, mod, rel))
    return refs, n_files


def build():
    papers = load_metadata()
    print(f"[load] {len(papers)} papers from {JSON_PATH}")
    refs, n_files = scan_refs(set(papers))
    print(f"[scan] {n_files} md files -> {len(refs)} refs")

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript("""
        DROP TABLE IF EXISTS papers;
        DROP TABLE IF EXISTS refs;
        DROP TABLE IF EXISTS papers_fts;
        CREATE TABLE papers(
            arxiv_id TEXT PRIMARY KEY,
            title TEXT,
            abstract TEXT,
            year INTEGER,
            authors TEXT,
            n_refs INTEGER DEFAULT 0
        );
        CREATE TABLE refs(
            arxiv_id TEXT,
            module TEXT,
            file TEXT
        );
        CREATE INDEX idx_refs_arxiv ON refs(arxiv_id);
        CREATE INDEX idx_refs_module ON refs(module);
    """)
    cur.executemany(
        "INSERT INTO papers(arxiv_id,title,abstract,year,authors) VALUES(?,?,?,?,?)",
        [(a, p["title"], p["abstract"], p["year"], p["authors"]) for a, p in sorted(papers.items())],
    )
    cur.executemany("INSERT INTO refs VALUES(?,?,?)", refs)
    cur.execute("CREATE VIRTUAL TABLE papers_fts USING fts5(title, abstract)")
    cur.execute("INSERT INTO papers_fts(rowid, title, abstract) "
                "SELECT rowid, title, abstract FROM papers")
    cur.execute("""UPDATE papers SET n_refs=(
                  SELECT COUNT(*) FROM refs WHERE refs.arxiv_id=papers.arxiv_id)""")
    con.commit()

    npapers = cur.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    nrefs = cur.execute("SELECT COUNT(*) FROM refs").fetchone()[0]
    nft = cur.execute("SELECT COUNT(*) FROM papers_fts").fetchone()[0]
    top_mods = cur.execute(
        "SELECT module, COUNT(DISTINCT arxiv_id) c FROM refs GROUP BY module ORDER BY c DESC LIMIT 8"
    ).fetchall()
    con.close()
    print(f"[ok] papers={npapers} refs={nrefs} fts_rows={nft} db={DB_PATH}")
    print("[top modules]", ", ".join(f"{m}:{c}" for m, c in top_mods))
    return 0


if __name__ == "__main__":
    sys.exit(build())

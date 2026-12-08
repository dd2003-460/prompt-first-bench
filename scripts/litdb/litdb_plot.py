#!/usr/bin/env python3
"""Cluster visualization builder for the local literature DB.

Usage: python3 scripts/litdb/litdb_plot.py
Input : scripts/litdb/litdb.sqlite (built by build_db.py)
Output: scripts/litdb/litdb-view.html (single file, inline JS, no CDN)

Pipeline: TF-IDF (title+abstract, english stopwords) -> TruncatedSVD(2)
for 2D coords; per-paper top-10 cosine neighbours via sparse matmul.
Embeds {points, neighbours, modules, colors, stats} JSON into the HTML.
"""
import json
import os
import sqlite3
import sys

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "litdb.sqlite")
OUT_HTML = os.path.join(HERE, "litdb-view.html")
TOP_MODULES = 8
NN_K = 10


def load_papers():
    con = sqlite3.connect(DB_PATH)
    rows = con.execute(
        """SELECT p.arxiv_id, p.title, p.abstract, p.year, p.n_refs,
                  COALESCE(GROUP_CONCAT(DISTINCT r.module), '')
             FROM papers p LEFT JOIN refs r ON r.arxiv_id=p.arxiv_id
            GROUP BY p.arxiv_id""").fetchall()
    con.close()
    return rows


def compute_coords(docs):
    vec = TfidfVectorizer(stop_words="english", min_df=2)
    X = vec.fit_transform(docs)
    svd = TruncatedSVD(n_components=2, random_state=42)
    P = svd.fit_transform(X)
    return P, X


def top_neighbours(X, k=NN_K):
    """Top-k cosine neighbours per paper via chunked sparse matmul."""
    Xn = normalize(X)
    n = Xn.shape[0]
    nn = [[] for _ in range(n)]
    chunk = 128
    for s in range(0, n, chunk):
        block = Xn[s:s + chunk] @ Xn.T  # (chunk, n) dense-ish sparse
        for i in range(block.shape[0]):
            gi = s + i
            vals = block[i].toarray().ravel()
            vals[gi] = -1.0
            idx = np.argsort(-vals)[:k]
            nn[gi] = [(int(j), float(vals[j])) for j in idx]
    return nn


def main():
    if not os.path.exists(DB_PATH):
        sys.exit(f"DB not found: {DB_PATH} (run build_db.py first)")
    rows = load_papers()
    n = len(rows)
    print(f"[load] {n} papers")
    docs = [f"{t} {a}" for _, t, a, _, _, _ in rows]
    P, X = compute_coords(docs)
    print(f"[tfidf] vocab={X.shape[1]} -> 2D")
    nn = top_neighbours(X)
    print(f"[nn] top-{NN_K} computed")

    from collections import Counter
    mod_counts = Counter(m for _, _, _, _, _, ms in rows for m in ms.split(",") if m)
    top_mods = [m for m, _ in mod_counts.most_common(TOP_MODULES)]
    palette = ["#e4572e", "#2e86ab", "#a3b18a", "#f6ae2d",
               "#8e44ad", "#16a085", "#d81b60", "#f39c12"]
    colors = {m: palette[i] for i, m in enumerate(top_mods)}
    grey = "#9aa0a6"

    pts = []
    for i, (aid, title, _abs, year, nrefs, ms) in enumerate(rows):
        mods = [m for m in ms.split(",") if m]
        primary = mods[0] if mods else "?"
        pts.append({
            "id": aid,
            "x": round(float(P[i][0]), 4),
            "y": round(float(P[i][1]), 4),
            "module": primary,
            "modules": mods[:4],
            "year": int(year),
            "title": title.replace("<", "&lt;").replace(">", "&gt;"),
            "n_refs": int(nrefs),
            "color": colors.get(primary, grey),
        })
    years = [p["year"] for p in pts if p["year"]]
    payload = {
        "points": pts,
        "neighbours": [[(j, round(s, 4)) for j, s in lst] for lst in nn],
        "stats": {
            "n_papers": n,
            "n_modules": len(mod_counts),
            "year_min": min(years) if years else 0,
            "year_max": max(years) if years else 0,
        },
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, separators=(",", ":")))
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    kb = os.path.getsize(OUT_HTML) / 1024
    print(f"[ok] {OUT_HTML} ({kb:.0f} KB), points={len(pts)}")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8">
<title>pfb literature cluster view</title>
<style>
body{font-family:-apple-system,Helvetica,Arial,sans-serif;margin:16px;background:#fafafa;color:#222}
h1{font-size:18px;margin:0 0 8px}
#wrap{position:relative;display:inline-block;border:1px solid #ddd;background:#fff}
#tip{position:absolute;pointer-events:none;background:rgba(20,20,20,.92);color:#fff;padding:6px 8px;
border-radius:4px;font-size:12px;max-width:340px;display:none;z-index:10;line-height:1.4}
select,input{font-size:13px;padding:3px}
table{border-collapse:collapse;margin-top:6px;font-size:13px;width:100%;max-width:900px}
th,td{border:1px solid #ccc;padding:4px 8px;text-align:left}
th{background:#eee}
#stats{margin-top:10px;font-size:13px;color:#555}
.legend{display:flex;flex-wrap:wrap;gap:10px;margin:8px 0;font-size:12px}
.legend span{display:inline-flex;align-items:center;gap:4px}
.dot{width:10px;height:10px;border-radius:50%;display:inline-block}
</style></head><body>
<h1>pfb 文献聚类视图 (TF-IDF + SVD-2D)</h1>
<div class="legend" id="legend"></div>
<div id="wrap"><canvas id="cv" width="1100" height="720"></canvas><div id="tip"></div></div>
<p>选择论文查看 top-10 近邻：</p>
<select id="pick"></select>
<table id="nntab"><thead><tr><th>#</th><th>sim</th><th>id</th><th>year</th><th>module</th><th>title</th></tr></thead><tbody></tbody></table>
<div id="stats"></div>
<script>
const DATA = __PAYLOAD__;
const cv=document.getElementById('cv'),cx=cv.getContext('2d'),tip=document.getElementById('tip');
let W=cv.width,H=cv.height,pad=30;
const xs=DATA.points.map(p=>p.x),ys=DATA.points.map(p=>p.y);
const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);
const sx=x=>pad+(x-xmin)/(xmax-xmin||1)*(W-2*pad);
const sy=y=>H-pad-(y-ymin)/(ymax-ymin||1)*(H-2*pad);
const byId={};DATA.points.forEach(p=>byId[p.id]=p);
const maxRefs=Math.max(1,...DATA.points.map(p=>p.n_refs));
const rad=p=>2+Math.sqrt(p.n_refs/maxRefs)*7;
function draw(){cx.clearRect(0,0,W,H);
 for(const p of DATA.points){cx.beginPath();cx.arc(sx(p.x),sy(p.y),rad(p),0,7);
 cx.fillStyle=p.color;cx.fill();}}
draw();
// legend: top modules by presence
const mc={};DATA.points.forEach(p=>mc[p.module]=(mc[p.module]||0)+1);
const leg=[...Object.entries(mc)].sort((a,b)=>b[1]-a[1]).slice(0,12);
leg.forEach(([m,c])=>{const s=document.createElement('span');
 const col=DATA.points.find(p=>p.module===m&&p.color!=='#9aa0a6');
 s.innerHTML=`<i class="dot" style="background:${col?col.color:'#9aa0a6'}"></i>${m} (${c})`;
 document.getElementById('legend').appendChild(s);});
// hover
cv.addEventListener('mousemove',e=>{
 const r=cv.getBoundingClientRect(),mx=e.clientX-r.left,my=e.clientY-r.top;
 let best=null,bd=90;
 for(const p of DATA.points){const dx=sx(p.x)-mx,dy=sy(p.y)-my,d=dx*dx+dy*dy;
  if(d<bd){bd=d;best=p;}}
 if(best){tip.style.display='block';tip.style.left=(mx+14)+'px';tip.style.top=(my+14)+'px';
  tip.textContent=best.id+' ['+best.year+', '+best.module+', refs:'+best.n_refs+'] '+best.title;}
 else tip.style.display='none';});
// neighbour picker
const sel=document.getElementById('pick');
DATA.points.slice().sort((a,b)=>b.n_refs-a.n_refs).forEach(p=>{
 const o=document.createElement('option');o.value=p.id;
 o.textContent=p.id+' ('+p.year+') '+p.title.slice(0,60);sel.appendChild(o);});
function showNN(id){const tb=document.querySelector('#nntab tbody');tb.innerHTML='';
 const pi=DATA.neighbours[DATA.points.findIndex(p=>p.id===id)];
 pi.forEach(([j,s],i)=>{const p=DATA.points[j];const tr=document.createElement('tr');
 tr.innerHTML=`<td>${i+1}</td><td>${s.toFixed(4)}</td><td>${p.id}</td><td>${p.year}</td>
 <td>${p.modules.join(', ')}</td><td>${p.title}</td>`;tb.appendChild(tr);});}
sel.addEventListener('change',()=>showNN(sel.value));
if(DATA.points.length){sel.selectedIndex=0;showNN(sel.value);}
document.getElementById('stats').textContent=
 `共 ${DATA.stats.n_papers} 篇论文 · ${DATA.stats.n_modules} 个模块 · 年份 ${DATA.stats.year_min}–${DATA.stats.year_max}`;
</script></body></html>
"""

if __name__ == "__main__":
    main()

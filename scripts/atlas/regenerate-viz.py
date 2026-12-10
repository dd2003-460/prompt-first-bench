#!/usr/bin/env python3
"""regenerate-viz.py — idea-lit-atlas W3 可视化生成器 (重跑入口)

从 atlas.sqlite 读取 ideas/papers/links 三表, 生成:
  1. viz.html     自包含单文件交互图谱 (内嵌数据+JS, 无 CDN, 离线可开)
  2. overview.png 总览网络图 (matplotlib, 中文用系统 PingFang, 缺失则英文标签)

用法:  python3 regenerate-viz.py [atlas.sqlite路径]
确定性: 布局随机种子固定 (SEED=42), 重跑产出几何一致。
"""
import json
import math
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 42
TOP_PAPERS = 20          # 详情面板 top-N
CLUSTER_TOP = 12         # 每 idea 取 top-N 篇做簇
CO_OCC_MIN = 8           # 共现边阈值: 共享论文数 >= 此值才画 idea-idea 边
CO_OCC_MAX_EDGES = 400   # 共现边总数上限 (取最强)

# ---- 配色 -------------------------------------------------------------
THEME_COLORS = {
    "general": "#94a3b8",
    "methodology": "#a78bfa",
    "ml-systems": "#38bdf8",
    "theory-physics": "#fbbf24",
    "writing-publish": "#f472b6",
    "agents": "#34d399",
}
THEME_FALLBACK_COLOR = "#cbd5e1"
REL_COLORS = {
    "撞车": "#ef4444",
    "支撑": "#22c55e",
    "近邻": "#3b82f6",
    "seed_annotation": "#f59e0b",
}
REL_EN = {"撞车": "collision", "支撑": "support", "近邻": "neighbor", "seed_annotation": "seed"}


def primary_theme(theme_tags):
    """theme_tags 形如 'ml-systems,methodology'; 取第一个作为主色键。"""
    return (theme_tags or "").strip().split(",")[0].strip()


# ---- 数据装载 ---------------------------------------------------------
def load_db(db_path):
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    ideas = {r["id"]: dict(r) for r in con.execute("SELECT * FROM ideas")}
    papers = {r["arxiv_id"]: dict(r) for r in con.execute(
        "SELECT arxiv_id, title, year FROM papers")}
    links = [dict(r) for r in con.execute("SELECT * FROM links")]
    con.close()
    return ideas, papers, links


def truncate(s, n=80):
    s = (s or "").replace("\n", " ").strip()
    return s[:n] + ("…" if len(s) > n else "")


def build_payload(ideas, papers, links):
    """每 idea: meta + top-20 论文 + 论文簇 (供总览图边) + 关系统计。"""
    per_idea = {}
    for iid in ideas:
        per_idea[iid] = []
    for lk in links:
        per_idea.setdefault(lk["idea_id"], []).append(lk)

    rel_counter = {}
    for iid, lst in per_idea.items():
        c = {}
        for l in lst:
            c[l["relation"]] = c.get(l["relation"], 0) + 1
        rel_counter[iid] = c

    node_meta = {}
    clusters_by_idea = {}   # iid -> [(cid, weight, dom_rel, label)]
    for iid, meta in ideas.items():
        lst = sorted(per_idea.get(iid, []),
                     key=lambda l: (-l["score"], l["paper_id"]))
        top = []
        for l in lst[:TOP_PAPERS]:
            p = papers.get(l["paper_id"], {})
            top.append({
                "aid": l["paper_id"],
                "title": truncate(p.get("title") or l["paper_id"], 120),
                "year": p.get("year"),
                "score": round(l["score"], 4),
                "rel": l["relation"],
                "ev": truncate(l.get("evidence"), 80),
            })
        # 簇: top-CLUSTER_TOP 按年分桶 (recent>=2025 / mid 2023-24 / older)
        buckets = {}
        for l in lst[:CLUSTER_TOP]:
            y = (papers.get(l["paper_id"]) or {}).get("year") or 0
            b = "recent" if y >= 2025 else ("mid" if y >= 2023 else "older")
            buckets.setdefault(b, []).append(l)
        cl = []
        for b in ("recent", "mid", "older"):
            bl = buckets.get(b)
            if not bl:
                continue
            cnt = {}
            for l in bl:
                cnt[l["relation"]] = cnt.get(l["relation"], 0) + 1
            dom = max(cnt, key=lambda k: (cnt[k], -list(REL_COLORS).index(k)))
            cid = f"{iid}|{b}"
            label = f'{meta["short_name"]} · {b} ({len(bl)}篇)'
            cl.append({"cid": cid, "w": len(bl), "dom": dom, "label": label})
        clusters_by_idea[iid] = cl
        node_meta[iid] = {
            "id": iid,
            "short_name": meta["short_name"],
            "status": meta["status"],
            "themes": meta["theme_tags"],
            "primary": primary_theme(meta["theme_tags"]),
            "source": meta["source"],
            "n_links": len(lst),
            "rels": rel_counter[iid],
            "top": top,
        }
    return node_meta, clusters_by_idea


def co_occurrence_edges(node_meta, links):
    """idea-idea 投影边: 共享论文计数, 阈值+上限截断。"""
    paper_to_ideas = {}
    for l in links:
        paper_to_ideas.setdefault(l["paper_id"], set()).add(l["idea_id"])
    from collections import Counter
    shared = Counter()
    for ps in paper_to_ideas.values():
        ps = sorted(ps)
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                shared[(ps[i], ps[j])] += 1
    cand = [(a, b, c) for (a, b), c in shared.items() if c >= CO_OCC_MIN]
    cand.sort(key=lambda t: (-t[2], t[0], t[1]))
    return [(a, b, c) for a, b, c in cand[:CO_OCC_MAX_EDGES]]


# ---- 布局 (Fruchterman-Reingold, 固定种子) ------------------------------
def layout(nodes, edges_w):
    import networkx as nx
    G = nx.Graph()
    G.add_nodes_from(nodes)
    for a, b, w in edges_w:
        G.add_edge(a, b, weight=w)
    pos = nx.spring_layout(G, k=1.6, iterations=300, seed=SEED, weight="weight")
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    mx, my = max(xs), max(ys)
    mn_x, mn_y = min(xs), min(ys)
    sp = max(mx - mn_x, my - mn_y) or 1.0
    out = {}
    for n, (x, y) in pos.items():
        out[n] = ((x - mn_x) / sp, (y - mn_y) / sp)
    return out


# ---- HTML 渲染 ----------------------------------------------------------
HTML_TMPL = """<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<title>Idea × Literature Atlas — 相关性图谱</title>
<style>
  :root { --bg:#0f172a; --panel:#1e293b; --ink:#e2e8f0; --dim:#94a3b8; }
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:var(--bg); color:var(--ink);
         font:14px/1.5 -apple-system,"PingFang SC","Helvetica Neue",sans-serif;
         overflow:hidden; }
  #wrap { position:relative; width:100vw; height:100vh; }
  svg { width:100%; height:100%; display:block; cursor:grab; }
  svg.panning { cursor:grabbing; }
  #hud { position:absolute; top:12px; left:12px; z-index:5;
         background:rgba(30,41,59,.92); border:1px solid #334155;
         border-radius:10px; padding:10px 14px; max-width:340px; }
  #hud h1 { font-size:15px; margin-bottom:4px; }
  #hud .stat { font-size:12px; color:var(--dim); }
  #search { margin-top:8px; width:100%; padding:5px 8px; border-radius:6px;
            border:1px solid #475569; background:#0f172a; color:var(--ink); }
  #legend { position:absolute; bottom:12px; left:12px; z-index:5;
            background:rgba(30,41,59,.92); border:1px solid #334155;
            border-radius:10px; padding:10px 14px; font-size:12px; }
  #legend .row { display:flex; align-items:center; gap:6px; margin:3px 0; }
  .dot { width:11px; height:11px; border-radius:50%; display:inline-block; }
  .sq  { width:10px; height:10px; display:inline-block; }
  #panel { position:absolute; top:0; right:-460px; width:440px; height:100vh;
           background:var(--panel); border-left:1px solid #334155; z-index:10;
           transition:right .25s ease; overflow-y:auto; padding:18px 20px; }
  #panel.open { right:0; }
  #panel h2 { font-size:17px; margin-bottom:6px; word-break:break-all; }
  #closebtn { float:right; cursor:pointer; color:var(--dim); font-size:18px;
              border:none; background:none; }
  .badge { display:inline-block; padding:1px 8px; border-radius:9px;
           font-size:12px; margin-right:6px; background:#334155; }
  .chip { display:inline-block; padding:1px 8px; border-radius:9px;
          font-size:12px; margin:2px 4px 2px 0; border:1px solid #475569; }
  .relchip { display:inline-block; padding:0 7px; border-radius:8px;
             font-size:11px; color:#fff; }
  table { width:100%; border-collapse:collapse; margin-top:10px; font-size:12px; }
  th { text-align:left; color:var(--dim); font-weight:normal;
       border-bottom:1px solid #334155; padding:4px 6px; }
  td { padding:5px 6px; border-bottom:1px solid #293548; vertical-align:top; }
  tr:hover td { background:#263449; }
  .ev { color:var(--dim); font-size:11px; }
  .aid { color:#38bdf8; font-family:ui-monospace,Menlo,monospace; font-size:11px; }
  .hint { color:var(--dim); font-size:12px; margin-top:6px; }
  circle.idea, rect.cluster { cursor:pointer; }
  text.lbl { pointer-events:none; fill:var(--ink); font-size:10px; }
  .dimmed { opacity:.12; }
</style>
</head>
<body>
<div id="wrap">
  <svg id="svg"></svg>
  <div id="hud">
    <h1>Idea × 文献 相关性图谱</h1>
    <div class="stat" id="stats"></div>
    <input id="search" placeholder="筛选 idea (名字/主题/id)…">
    <div class="hint">滚轮缩放 · 拖拽平移 · 点击 idea 看详情 · 圆=idea(按主题着色) 方块=论文簇(按主导关系着色)</div>
  </div>
  <div id="legend"><span style="color:var(--dim)">图例</span><div id="legrows"></div></div>
  <div id="panel">
    <button id="closebtn">✕</button>
    <div id="panelbody"></div>
  </div>
</div>
<script id="data" type="application/json">__DATA_JSON__</script>
<script>
const DATA = JSON.parse(document.getElementById('data').textContent);
const THEME_C = __THEME_COLORS__;
const REL_C   = __REL_COLORS__;
const svg = document.getElementById('svg');
const NS = 'http://www.w3.org/2000/svg';
const W = 1600, H = 900;
svg.setAttribute('viewport', `0 0 ${W} ${H}`);
let gRoot;                       // pan/zoom 容器
let view = {x:0, y:0, k:1};

// ---------- 构建元素 ----------
(function build(){
  const defs = document.createElementNS(NS,'defs');
  svg.appendChild(defs);
  gRoot = document.createElementNS(NS,'g');
  svg.appendChild(gRoot);
  const gEdges = el('g','edges'), gNodes = el('g','nodes'), gLabels = el('g','labels');
  gRoot.append(gEdges, gNodes, gLabels);

  const ideaIds = Object.keys(DATA.ideas);
  const deg = {};
  DATA.edges.forEach(e=>{deg[e.a]=(deg[e.a]||0)+1; deg[e.b]=(deg[e.b]||0)+1;});
  const maxDeg = Math.max(...Object.values(deg));

  // 边
  DATA.edges.forEach((e,i)=>{
    const p1 = DATA.pos[e.a], p2 = DATA.pos[e.b];
    const ln = el('line','', gEdges);
    ln.setAttribute('x1',p1[0]); ln.setAttribute('y1',p1[1]);
    ln.setAttribute('x2',p2[0]); ln.setAttribute('y2',p2[1]);
    const isRel = !!(e.rel);
    ln.setAttribute('stroke', isRel ? REL_C[e.rel] : '#475569');
    ln.setAttribute('stroke-opacity', isRel ? .55 : .18);
    const w = isRel ? (0.8 + 3.2*Math.sqrt(e.w/4)) : (0.4 + 1.2*Math.sqrt(e.w/60));
    ln.setAttribute('stroke-width', w.toFixed(2));
    ln.dataset.a = e.a; ln.dataset.b = e.b; ln.dataset.i = i;
  });

  // 簇节点 (小方块)
  Object.values(DATA.clusters).forEach(c=>{
    const p = DATA.pos[c.id];
    const r = 3 + 2.2*Math.sqrt(c.w);
    const rc = el('rect','cluster', gNodes);
    rc.setAttribute('x',p[0]-r); rc.setAttribute('y',p[1]-r);
    rc.setAttribute('width',2*r); rc.setAttribute('height',2*r);
    rc.setAttribute('rx',2);
    rc.setAttribute('fill', REL_C[c.dom] || '#64748b');
    rc.setAttribute('opacity','.85');
    rc.dataset.node = c.id;
    const tt = el('title','',rc);
    tt.textContent = c.label + ' · 主导:' + c.dom;
  });

  // idea 节点 (圆, 半径随关联文献数)
  const maxLinks = Math.max(...ideaIds.map(i=>DATA.ideas[i].n_links));
  ideaIds.forEach(iid=>{
    const m = DATA.ideas[iid];
    const p = DATA.pos[iid];
    const r = 5 + 9*Math.sqrt(m.n_links/maxLinks);
    const ci = el('circle','idea', gNodes);
    ci.setAttribute('cx',p[0]); ci.setAttribute('cy',p[1]); ci.setAttribute('r',r);
    ci.setAttribute('fill', THEME_C[m.primary] || '#cbd5e1');
    ci.setAttribute('stroke','#0f172a'); ci.setAttribute('stroke-width',1.2);
    ci.dataset.node = iid;
    const tt = el('title','',ci);
    tt.textContent = `${iid} · ${m.short_name} (${m.n_links} links)`;
    const tx = el('text','lbl', gLabels);
    tx.setAttribute('x',p[0]+r+3); tx.setAttribute('y',p[1]+3);
    tx.textContent = m.short_name.length>16 ? m.short_name.slice(0,16)+'…' : m.short_name;
    tx.dataset.node = iid;
  });
})();

function el(tag, cls, parent){
  const e = document.createElementNS(NS,tag);
  if(cls) e.setAttribute('class',cls);
  if(parent) parent.appendChild(e);
  return e;
}

// ---------- 交互: hover 高亮 ----------
let hoverNode = null;
function setHover(nid){
  if(hoverNode===nid) return;
  hoverNode = nid;
  const on = !!nid;
  const incident = new Set();
  if(on) DATA.edges.forEach(e=>{ if(e.a===nid||e.b===nid){incident.add(e.a);incident.add(e.b);} });
  svg.querySelectorAll('[data-node]').forEach(nd=>{
    nd.classList.toggle('dimmed', on && nd.dataset.node!==nid && !incident.has(nd.dataset.node));
  });
  svg.querySelectorAll('#edges line').forEach(ln=>{
    const hit = on && (ln.dataset.a===nid || ln.dataset.b===nid);
    ln.classList.toggle('dimmed', on && !hit);
    if(hit) ln.setAttribute('stroke-opacity','.95');
    else if(!on) ln.removeAttribute('stroke-opacity');
  });
  svg.querySelectorAll('text.lbl').forEach(t=>{
    t.classList.toggle('dimmed', on && t.dataset.node!==nid);
  });
}
svg.addEventListener('mouseover', ev=>{
  const t = ev.target.closest('[data-node]');
  if(t) setHover(t.dataset.node);
});
svg.addEventListener('mouseout', ev=>{
  if(ev.target.closest && ev.target.closest('[data-node]')) setHover(null);
});

// ---------- 交互: 点击 idea → 详情面板 ----------
const panel = document.getElementById('panel');
const panelbody = document.getElementById('panelbody');
document.getElementById('closebtn').onclick = ()=>panel.classList.remove('open');
svg.addEventListener('click', ev=>{
  const t = ev.target.closest('[data-node]');
  if(!t) return;
  const iid = t.dataset.node;
  if(!DATA.ideas[iid]) return;      // 簇节点不弹面板
  showPanel(iid);
});
function esc(s){ return String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
function showPanel(iid){
  const m = DATA.ideas[iid];
  const relBadges = Object.entries(m.rels)
    .map(([k,v])=>`<span class="relchip" style="background:${REL_C[k]||'#64748b'}">${esc(k)} ${v}</span>`)
    .join(' ');
  const rows = m.top.map((p,i)=>`<tr>
      <td>${i+1}</td>
      <td><div>${esc(p.title)}</div><div class="aid">${esc(p.aid)} · ${p.year??''}</div></td>
      <td>${p.score}</td>
      <td><span class="relchip" style="background:${REL_C[p.rel]||'#64748b'}">${esc(p.rel)}</span></td>
      <td class="ev">${esc(p.ev)}</td>
    </tr>`).join('');
  panelbody.innerHTML = `
    <h2>${esc(m.short_name)}</h2>
    <div>
      <span class="badge">${esc(iid)}</span>
      <span class="badge">status: ${esc(m.status)}</span>
      <span class="badge">source: ${esc(m.source)}</span>
    </div>
    <div style="margin:8px 0">
      ${(m.themes||'').split(',').map(t=>`<span class="chip">${esc(t.trim())}</span>`).join('')}
    </div>
    <div style="margin:6px 0">${relBadges}</div>
    <div class="hint">共 ${m.n_links} 条关联文献, 显示 top-${m.top.length}:</div>
    <table>
      <thead><tr><th>#</th><th>论文</th><th>score</th><th>relation</th><th>evidence</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
  panel.classList.add('open');
}

// ---------- 交互: 搜索筛选 ----------
document.getElementById('search').addEventListener('input', ev=>{
  const q = ev.target.value.trim().toLowerCase();
  svg.querySelectorAll('[data-node]').forEach(nd=>{
    const iid = nd.dataset.node;
    const m = DATA.ideas[iid];
    if(!q || !m){ nd.classList.remove('dimmed'); return; }
    const hit = (m.short_name+' '+m.themes+' '+iid).toLowerCase().includes(q);
    nd.classList.toggle('dimmed', !hit);
  });
  svg.querySelectorAll('text.lbl').forEach(t=>{
    const m = DATA.ideas[t.dataset.node];
    if(!q || !m){ t.classList.remove('dimmed'); return; }
    t.classList.toggle('dimmed', !(m.short_name+' '+m.themes+' '+t.dataset.node).toLowerCase().includes(q));
  });
});

// ---------- 交互: pan / zoom ----------
function applyView(){
  gRoot.setAttribute('transform', `translate(${view.x},${view.y}) scale(${view.k})`);
}
function fit(){
  const vw = innerWidth, vh = innerHeight;
  const s = Math.min(vw/W, vh/H)*0.96;
  view = {k:s, x:(vw-W*s)/2, y:(vh-H*s)/2};
  applyView();
}
fit(); addEventListener('resize', fit);
svg.addEventListener('wheel', ev=>{
  ev.preventDefault();
  const f = ev.deltaY<0 ? 1.12 : 1/1.12;
  const nk = Math.min(8, Math.max(.2, view.k*f));
  const rect = svg.getBoundingClientRect();
  const px = ev.clientX-rect.left, py = ev.clientY-rect.top;
  view.x = px-(px-view.x)*(nk/view.k);
  view.y = py-(py-view.y)*(nk/view.k);
  view.k = nk; applyView();
},{passive:false});
let drag=null;
svg.addEventListener('mousedown', ev=>{
  if(ev.target.closest('[data-node]')) return;
  drag={sx:ev.clientX, sy:ev.clientY, vx:view.x, vy:view.y};
  svg.classList.add('panning');
});
addEventListener('mousemove', ev=>{
  if(!drag) return;
  view.x = drag.vx+(ev.clientX-drag.sx);
  view.y = drag.vy+(ev.clientY-drag.sy);
  applyView();
});
addEventListener('mouseup', ()=>{ drag=null; svg.classList.remove('panning'); });

// ---------- HUD / 图例 ----------
(function hud(){
  const ni = Object.keys(DATA.ideas).length;
  const np = DATA.meta.n_papers;
  const nl = DATA.meta.n_links;
  document.getElementById('stats').textContent =
    `${ni} ideas · ${np} papers · ${nl} links · 生成于 ${DATA.meta.generated_at}`;
  const themes = [...new Set(Object.values(DATA.ideas).map(m=>m.primary))];
  let rows = '';
  themes.forEach(t=>{
    rows += `<div class="row"><span class="dot" style="background:${THEME_C[t]||'#cbd5e1'}"></span>${esc(t)} (主题)</div>`;
  });
  Object.entries(REL_C).forEach(([k,c])=>{
    rows += `<div class="row"><span class="sq" style="background:${c}"></span>${esc(k)} (关系/簇)</div>`;
  });
  document.getElementById('legrows').innerHTML = rows;
})();
</script>
</body>
</html>
"""


def render_html(payload, html_path):
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("</", "<\\/")          # 防 </script> 逃逸
    html = (HTML_TMPL
            .replace("__DATA_JSON__", blob)
            .replace("__THEME_COLORS__", json.dumps(THEME_COLORS, ensure_ascii=False))
            .replace("__REL_COLORS__", json.dumps(REL_COLORS, ensure_ascii=False)))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    return len(html.encode("utf-8"))


# ---- PNG 渲染 -----------------------------------------------------------
PINGFANG_CANDIDATES = [
    "/System/Library/AssetsV2/com_apple_MobileAsset_Font8/"
    "86ba2c91f017a3749571a82f2c6d890ac7ffb2fb.asset/AssetData/PingFang.ttc",
    "/System/Library/Fonts/PingFang.ttc",
]


def setup_cn_font():
    """注册系统 PingFang; 成功返回 True (中文标签), 否则 False (英文标签)。"""
    import matplotlib
    import matplotlib.font_manager as fm
    for p in PINGFANG_CANDIDATES:
        if not os.path.exists(p):
            continue
        try:
            fm.fontManager.addfont(p)
            name = fm.FontProperties(fname=p).get_name()
            if any(f.name == name for f in fm.fontManager.ttflist):
                matplotlib.rcParams["font.family"] = "sans-serif"
                matplotlib.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
                matplotlib.rcParams["axes.unicode_minus"] = False
                print(f"[font] 使用中文字体: {name}")
                return True
        except Exception as e:                       # noqa: BLE001
            print(f"[font] {p} 加载失败: {e}")
    print("[font] 未找到 PingFang, 改用英文标签")
    return False


def render_png(payload, png_path, cn_ok):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(16, 9), dpi=150)
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")
    pos = payload["pos"]

    # 边: 共现(灰细) + idea-簇(关系色)
    # NOTE: payload["pos"] 已是 1600x900 像素坐标(main 里换算过), 这里不再乘尺度
    for e in payload["edges"]:
        p1, p2 = pos[e["a"]], pos[e["b"]]
        if e.get("rel"):
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]],
                    color=REL_COLORS.get(e["rel"], "#64748b"),
                    lw=0.5 + 1.6*math.sqrt(e["w"]/4), alpha=.35, zorder=1)
        else:
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]],
                    color="#475569", lw=.4, alpha=.15, zorder=1)

    # 簇节点 (小方块)
    for c in payload["clusters"]:
        x, y = pos[c["id"]]
        s = 14 + 16*c["w"]
        ax.scatter([x], [y], s=s, marker="s",
                   c=[REL_COLORS.get(c["dom"], "#64748b")], alpha=.8, zorder=2)

    # idea 节点 (圆) + 标签
    max_links = max(m["n_links"] for m in payload["ideas"].values())
    for iid, m in payload["ideas"].items():
        x, y = pos[iid]
        r = 4 + 9*math.sqrt(m["n_links"]/max_links)
        ax.scatter([x], [y], s=math.pi*r*r*2.2,
                   c=[THEME_COLORS.get(m["primary"], "#cbd5e1")],
                   edgecolors="#0f172a", linewidths=.6, zorder=3)
        lbl = m["short_name"] if cn_ok else iid
        if len(lbl) > 14:
            lbl = lbl[:14] + "…"
        ax.text(x+r*2.2, y+r*2.2, lbl, fontsize=6.2,
                color="#e2e8f0", zorder=4)

    ax.set_xlim(-40, 1640)
    ax.set_ylim(-40, 940)
    ax.axis("off")
    title = "Idea × 文献 相关性图谱总览" if cn_ok else "Idea x Literature Atlas Overview"
    sub = (f'{payload["meta"]["n_ideas"]} ideas · {payload["meta"]["n_papers"]} papers · '
           f'{payload["meta"]["n_links"]} links'
           if cn_ok else
           f'{payload["meta"]["n_ideas"]} ideas / {payload["meta"]["n_papers"]} papers / '
           f'{payload["meta"]["n_links"]} links')
    ax.set_title(title, fontsize=20, color="#e2e8f0", pad=14)
    ax.text(0.5, 1.015, sub, transform=ax.transAxes, ha="center",
            fontsize=10, color="#94a3b8")

    # 图例
    lx, ly = 0.985, 0.985
    seen = []
    for m in payload["ideas"].values():
        if m["primary"] not in seen:
            seen.append(m["primary"])
    yy = ly
    for t in seen:
        ax.add_patch(plt.Circle((lx*1600, yy*900), 5,
                                color=THEME_COLORS.get(t, "#cbd5e1")))
        ax.text(lx*1600+10, yy*900, t, fontsize=8, color="#e2e8f0", va="center")
        yy -= 0.021
    yy -= 0.01
    for k, c in REL_COLORS.items():
        lab = k if cn_ok else REL_EN[k]
        ax.add_patch(plt.Rectangle(((lx*1600)-5, yy*900-5), 10, 10, color=c))
        ax.text(lx*1600+10, yy*900, lab, fontsize=8, color="#e2e8f0", va="center")
        yy -= 0.021

    fig.savefig(png_path, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)
    return os.path.getsize(png_path)


# ---- 主流程 -------------------------------------------------------------
def main():
    db_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "atlas.sqlite")
    print(f"[load] {db_path}")
    ideas, papers, links = load_db(db_path)
    print(f"[load] ideas={len(ideas)} papers={len(papers)} links={len(links)}")

    node_meta, clusters_by_idea = build_payload(ideas, papers, links)
    co_edges = co_occurrence_edges(node_meta, links)

    # 组装图节点/边
    nodes = list(node_meta.keys())
    edges_w = [(a, b, float(min(c, 40))) for a, b, c in co_edges]
    for iid, cl in clusters_by_idea.items():
        for c in cl:
            nodes.append(c["cid"])
            edges_w.append((iid, c["cid"], float(c["w"])))
    pos = layout(nodes, edges_w)

    import datetime
    cluster_dicts = [dict(c) for cl in clusters_by_idea.values() for c in cl]
    payload = {
        "meta": {
            "n_ideas": len(node_meta),
            "n_papers": len(papers),
            "n_links": len(links),
            "generated_at": datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M"),
        },
        "ideas": node_meta,
        "clusters": [dict(c, id=c.pop("cid")) for c in cluster_dicts],
        "edges": ([{"a": a, "b": b, "w": c} for a, b, c in co_edges]
                  + [{"a": iid, "b": c["cid"], "w": c["w"], "rel": c["dom"]}
                     for iid, cl in clusters_by_idea.items() for c in cl]),
        "pos": {n: [round(pos[n][0]*1600, 1), round(pos[n][1]*900, 1)] for n in nodes},
    }

    html_bytes = render_html(payload, os.path.join(HERE, "viz.html"))
    print(f"[out ] viz.html {html_bytes/1024:.0f} KB")
    cn_ok = setup_cn_font()
    png_bytes = render_png(payload, os.path.join(HERE, "overview.png"), cn_ok)
    print(f"[out ] overview.png {png_bytes/1024:.0f} KB (cn_labels={cn_ok})")

    # 自检: 87 个 idea id 都在 HTML 里
    with open(os.path.join(HERE, "viz.html"), encoding="utf-8") as f:
        html_txt = f.read()
    missing = [i for i in node_meta if f'"id":"{i}"' not in html_txt]
    assert not missing, f"HTML 缺少 idea id: {missing[:5]}"
    print(f"[ok  ] {len(node_meta)} idea ids 全部内嵌于 viz.html")


if __name__ == "__main__":
    main()

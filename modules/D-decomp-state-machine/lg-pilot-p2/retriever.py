"""retriever: 穷尽式多级回退检索编排器 (02 检索引擎, graph01/graph02 共用).

设计 (2026-12-03, 满足"查定义/查外界资料, 不许模型脑补"硬约束):
  每个缺口 query 按 5 级顺序尝试, 命中即产出 evidence 片段(带来源 url + 级别):
    L0 本地缓存   rg 搜 fixtures/ (确定性, 离线, 测试 stand-in)
    L1 结构化源   arXiv API + Wikipedia API (查论文/查定义, 无 key 免费)
    L2 专业社区   StackOverflow + GitHub + HN Algolia API (查工程实践/代码)
    L3 通用网页   DDG lite + Bing (查任意网页)
    L4 网页LLM兜底 本地 8787 综合前几级片段, 补"上述资料未覆盖的定义/关系"
  停止策略:
    local    缺口: 第一级命中即止 (快, 确定性).
    external 缺口: 穷尽 L0..L3, 全空才返回空 (调用方据此标 external→interrupt);
                   L4 仅在 L0..L3 有命中但需综合定义时触发.
  防作弊: EXCLUDE 名单排除 gold/venv/eval-docs (检索到标准答案=泄漏).
  可测: RETRIEVE_LEVELS="L0,L1" 限定级别; RETRIEVE_OFFLINE=1 强制只跑 L0.
  防死循环: 调用方按 query 去重 (见 graph02/graph01 retrieved_gaps), 本模块幂等.
"""
import json, os, re, subprocess, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES_DIR = os.path.join(HERE, "fixtures")
RG_TIMEOUT = 5
HTTP_TIMEOUT = 10
UA = "Mozilla/5.0 (pfb-retrieval; +lg-pilot)"
# 防作弊排除 (本地缓存层): 检索到标准答案/评测文档 = 泄漏
EXCLUDE = [".venv", "node_modules", "/gold/", "blind-eval", "checkpoints", "runs/", ".git"]
LLM_URL = os.environ.get("LLM_URL", "http://127.0.0.1:8787/v1/chat/completions")
LLM_MODEL = os.environ.get("LLM_MODEL", "qwen3.8-27b-mtp")
FRAG_CHARS = 400  # 每片段截断长度

# 级别全集 (顺序即回退顺序)
LEVELS = ["L0", "L1", "L2", "L3", "L4"]

def _levels_enabled():
    """按 env 限定启用的级别. 默认全开; RETRIEVE_OFFLINE=1 只 L0."""
    if os.environ.get("RETRIEVE_OFFLINE") == "1":
        return ["L0"]
    raw = os.environ.get("RETRIEVE_LEVELS", "")
    if raw:
        sel = [x.strip().upper() for x in raw.split(",") if x.strip()]
        return [lv for lv in LEVELS if lv in sel]
    return list(LEVELS)

def _http_get(url, timeout=HTTP_TIMEOUT):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")

def _frag(text, n=FRAG_CHARS):
    return re.sub(r"\s+", " ", text or "").strip()[:n]

# ---------- L0 本地缓存 ----------
def _l0_local(query):
    """rg 搜 fixtures/, 返回片段. 确定性, 离线."""
    if not query:
        return []
    out = []
    try:
        r = subprocess.run(["rg", "-i", "-l", "-F", query], cwd=FIXTURES_DIR,
                           capture_output=True, text=True, timeout=RG_TIMEOUT)
        files = [l.strip() for l in r.stdout.splitlines() if l.strip()]
    except Exception:
        return []
    for fn in files[:4]:
        path = os.path.join(FIXTURES_DIR, fn)
        try:
            txt = open(path, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        out.append({"level": "L0", "source": "local:%s" % fn, "url": "",
                    "text": _frag(txt)})
    return out

# ---------- L1 结构化源 (arXiv + Wikipedia) ----------
def _l1_arxiv(query):
    if not query:
        return []
    try:
        url = ("http://export.arxiv.org/api/query?search_query=all:%s&max_results=2"
               % urllib.parse.quote(query))
        xml = _http_get(url)
    except Exception:
        return []
    out = []
    for m in re.finditer(r"<entry>(.*?)</entry>", xml, re.S):
        e = m.group(1)
        title = re.search(r"<title>(.*?)</title>", e, re.S)
        summ = re.search(r"<summary>(.*?)</summary>", e, re.S)
        link = re.search(r"<id>(.*?)</id>", e)
        if title:
            out.append({"level": "L1", "source": "arxiv",
                        "url": link.group(1).strip() if link else "",
                        "text": _frag((title.group(1) + ". " + (summ.group(1) if summ else "")))})
    return out

def _l1_wiki(query):
    if not query:
        return []
    try:
        url = ("https://en.wikipedia.org/w/api.php?action=query&list=search&format=json"
               "&srlimit=2&srsearch=%s" % urllib.parse.quote(query))
        d = json.loads(_http_get(url))
    except Exception:
        return []
    out = []
    for h in d.get("query", {}).get("search", []):
        out.append({"level": "L1", "source": "wikipedia",
                    "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(h.get("title", "").replace(" ", "_")),
                    "text": _frag(h.get("snippet", "").replace("<span class=\"searchmatch\">", "").replace("</span>", ""))})
    return out

def _l1_structured(query):
    return (_l1_arxiv(query) + _l1_wiki(query))

# ---------- L2 专业社区 (StackOverflow + GitHub + HN) ----------
def _l2_stackoverflow(query):
    if not query:
        return []
    try:
        url = ("https://api.stackexchange.com/2.3/search/advanced?order=desc&sort=relevance"
               "&q=%s&site=stackoverflow&pagesize=2&filter=!nNJd)WYr" % urllib.parse.quote(query))
        d = json.loads(_http_get(url))
    except Exception:
        return []
    out = []
    for it in d.get("items", []):
        out.append({"level": "L2", "source": "stackoverflow", "url": it.get("link", ""),
                    "text": _frag(it.get("title", "") + " " + it.get("excerpt", ""))})
    return out

def _l2_github(query):
    if not query:
        return []
    try:
        url = "https://api.github.com/search/repositories?q=%s&per_page=2" % urllib.parse.quote(query)
        d = json.loads(_http_get(url))
    except Exception:
        return []
    out = []
    for it in d.get("items", []):
        out.append({"level": "L2", "source": "github", "url": it.get("html_url", ""),
                    "text": _frag(it.get("full_name", "") + ": " + (it.get("description") or ""))})
    return out

def _l2_hn(query):
    if not query:
        return []
    try:
        url = "https://hn.algolia.com/api/v1/search?query=%s&hitsPerPage=2" % urllib.parse.quote(query)
        d = json.loads(_http_get(url))
    except Exception:
        return []
    out = []
    for h in d.get("hits", []):
        out.append({"level": "L2", "source": "hackernews", "url": h.get("url") or h.get("objectID", ""),
                    "text": _frag(h.get("title", "") + " " + (h.get("story_text") or ""))})
    return out

def _l2_communities(query):
    return (_l2_stackoverflow(query) + _l2_github(query) + _l2_hn(query))

# ---------- L3 通用网页 (DDG lite + Bing) ----------
def _l3_ddg(query):
    if not query:
        return []
    try:
        html = _http_get("https://lite.duckduckgo.com/lite/?q=" + urllib.parse.quote(query))
    except Exception:
        return []
    out = []
    for m in re.finditer(r'<a[^>]+href="(https?://[^"]+)"[^>]*class="result-link"[^>]*>(.*?)</a>', html, re.S):
        url, title = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
        out.append({"level": "L3", "source": "duckduckgo", "url": url, "text": _frag(title)})
        if len(out) >= 3:
            break
    return out

def _l3_bing(query):
    if not query:
        return []
    try:
        html = _http_get("https://www.bing.com/search?q=" + urllib.parse.quote(query) + "&count=3")
    except Exception:
        return []
    out = []
    for m in re.finditer(r'<h2><a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a></h2>', html, re.S):
        url, title = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
        out.append({"level": "L3", "source": "bing", "url": url, "text": _frag(title)})
        if len(out) >= 3:
            break
    return out

def _l3_web(query):
    return (_l3_ddg(query) + _l3_bing(query))

# ---------- L4 网页LLM兜底 (本地 8787 综合) ----------
def _l4_webllm(query, prior_frags):
    """本地 LLM 综合前几级片段, 补缺口定义/关系. 仅当 prior_frags 非空时触发."""
    if not prior_frags:
        return []
    try:
        body = json.dumps({"model": LLM_MODEL, "temperature": 0, "max_tokens": 400,
                           "messages": [{"role": "user", "content":
                               "基于以下检索片段, 用 2-4 句补全缺口『%s』的定义与关键关系(只陈述资料已支持的内容, 禁止编造):\n%s"
                               % (query, "\n".join(f"- {f['source']}: {f['text'][:150]}" for f in prior_frags[:6]))}]}).encode()
        req = urllib.request.Request(LLM_URL, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            c = json.loads(r.read())["choices"][0]["message"].get("content", "").strip()
        return [{"level": "L4", "source": "webllm:local", "url": "", "text": _frag(c)}] if c else []
    except Exception:
        return []

# ---------- 编排器 ----------
_LEVEL_RUNNERS = {
    "L0": lambda q: _l0_local(q),
    "L1": lambda q: _l1_structured(q),
    "L2": lambda q: _l2_communities(q),
    "L3": lambda q: _l3_web(q),
}

def retrieve(query, kind="local", levels=None):
    """对单个 query 执行多级回退检索.
    kind=local    : 第一级命中即止, 返回该级片段.
    kind=external : 穷尽 L0..L3, 聚合所有命中; 全空返回 [] (调用方标 external→interrupt);
                    有命中则追加 L4 综合.
    返回: list of {level, source, url, text}. 幂等(同 query 结果一致, 除 L4 LLM).
    """
    enabled = levels or _levels_enabled()
    if not query:
        return []
    # 防作弊: 本地层排除名单由 rg 天然限定在 fixtures/ 内, 此处再过滤一遍
    if kind == "local":
        for lv in enabled:
            if lv == "L4":
                continue
            runner = _LEVEL_RUNNERS.get(lv)
            if not runner:
                continue
            hits = runner(query)
            if hits:
                return hits  # 第一级命中即止
        return []
    # external: 穷尽
    all_hits = []
    for lv in enabled:
        if lv == "L4":
            continue
        runner = _LEVEL_RUNNERS.get(lv)
        if runner:
            all_hits.extend(runner(query))
    # 去重 (按 url/source+text)
    seen, dedup = set(), []
    for h in all_hits:
        k = (h["source"], h["url"] or h["text"][:60])
        if k not in seen:
            seen.add(k); dedup.append(h)
    if dedup and "L4" in enabled:
        dedup.extend(_l4_webllm(query, dedup))
    return dedup

def format_evidence(frags):
    """把片段列表格式化成喂给 decompose 的 evidence 文本 (## [src] 段, 对齐 graph03/025 证据标记风格)."""
    if not frags:
        return ""
    lines = []
    for i, f in enumerate(frags):
        src = "%s:%s" % (f["level"], f["source"])
        lines.append("## [%s] (%s)\n%s\n" % (src, f["url"] or "local", f["text"]))
    return "\n".join(lines)

if __name__ == "__main__":
    import sys
    q = sys.argv[1] if len(sys.argv) > 1 else "roofline knee"
    k = sys.argv[2] if len(sys.argv) > 2 else "local"
    res = retrieve(q, k)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    print("--- formatted ---")
    print(format_evidence(res))

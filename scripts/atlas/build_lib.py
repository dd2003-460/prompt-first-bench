# -*- coding: utf-8 -*-
"""
build_lib.py — TASK-ATLAS-CE · C1
Build atlas.sqlite with 3 tables from READ-ONLY sources:
  ideas   <- pfb/modules/IDEA-INDEX.md (primary) + raw themed.json (cleaned)
  papers  <- pfb/scripts/litdb/litdb.sqlite  (papers table, read-only import)
  links   <- SEEDS only: arXiv annotations already present in IDEA-INDEX
No network. Idempotent: INSERT OR REPLACE on deterministic keys, so a rerun
produces identical row counts (delta = 0). Does NOT drop downstream rows added
by later batches (match.py).
"""
import hashlib
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DB_PATH = os.path.join(HERE, "atlas.sqlite")
LITDB = os.path.join(ROOT, "scripts", "litdb", "litdb.sqlite")
IDEA_INDEX = os.path.join(ROOT, "modules", "IDEA-INDEX.md")
THEMED = os.path.join(
    ROOT, "..", "projects", "AI-计算科学", "D1-academic-AI",
    "raw", "ideas-2026-03-themed.json",
)

ARXIV_RE = re.compile(r"\b(\d{4}\.\d{4,5})\b")

# --- idea proposition/hypothesis/mechanism vocabulary ----------------------
SIG = re.compile(
    u"(认为|假说|猜想|推测|应该|机制|本质|根源|规律|现象|预测|实验|测量|定义|"
    u"框架|模型|定律|核心|关键|洞察|发现|结论|主张|提议|方案|方法|策略|原则|"
    u"悖论|矛盾|因果|不同于|相比|对比|优于|风险|瓶颈|杠杆|护城河|飞轮|复利|"
    u"边际|均衡|博弈|激励|套利|定价|估值|仓位|止损|趋势|周期|波动|回撤|夏普|"
    u"贝叶斯|马尔可夫|熵|压缩|泛化|涌现|对齐|幻觉|推理|注意力|蒸馏|量化|稀疏|"
    u"强化|监督|无监督|自监督|评测|基准|消融|探针|校准|置信|不确定性|可证伪|"
    u"先验|后验|似然|信息增益|互信息|同伦|同调|流形|黎曼|李群|纤维丛|谱|"
    u"特征值|哈密顿|拉格朗日|变分|微扰|重整化|相变|序参量|对称性|破缺|晶格|"
    u"蒙特卡洛|神经网络|Transformer|LoRA|MoE|KV ?cache|推理加速|投机解码|"
    u"INT8|BF16|FP8|CUDA|Triton|GPU|显存|带宽|算力|Roofline|NVLink|PCIe|"
    u"集群|调度|容错|checkpoint|分布式|RDMA|存储|SSD|NVMe|索引|检索|RAG|向量|"
    u"嵌入|embedding|tokenizer|分词|prompt|few-shot|chain-of-thought|"
    u"self-consistency|inference-time|reward|RLHF|DPO|PPO|GRPO|rollout|"
    u"trajectory|credit assignment|multi-agent|planner|memory|记忆|反思|"
    u"reflection|curriculum|学习路径|课程|导师|审稿|期刊|会议|论文|写作|投稿|"
    u"返修|rebuttal|cover letter|基金|申请|简历|面试|教职|博后|招生|培养|"
    u"实验室|课题组|合作|网络|人脉|品牌|影响力|传播|科普|博客|视频|播客|"
    u"公众号|知乎|Twitter|YouTube|newsletter|订阅|付费|会员|社群|运营|增长|"
    u"转化|漏斗|留存|LTV|ROI|营收|利润|现金流|融资|IPO|并购|对冲|期权|期货|"
    u"ETF|指数|红利|股息|可转债|债券|股票|保险|信托|房产|黄金|比特币|crypto|"
    u"DeFi|NFT|stablecoin|监管|合规|税务|离岸|CRS|移民|绿卡|签证|医疗|健康|"
    u"体检|睡眠|运动|饮食|补剂|寿命|衰老|端粒|冷冻|意识上传|脑机|BCI|器官|"
    u"干细胞|基因|CRISPR|蛋白质|mRNA|疫苗|肿瘤|免疫|肠道|微生物|代谢|激素|"
    u"神经|心理|焦虑|抑郁|冥想|正念|禅|佛|道|儒|哲学|伦理|道德|正义|自由|"
    u"民主|制度|产权|契约|市场|政府|税收|货币|通胀|利率|央行|国债|赤字|财政|"
    u"贸易|关税|汇率|地缘|战争|冲突|能源|石油|天然气|光伏|风电|核电|氢能|电池|"
    u"锂|钴|稀土|芯片|半导体|晶圆|光刻|EDA|封装|先进制程|台积电|英伟达|AMD|"
    u"Intel|苹果|谷歌|微软|Meta|亚马逊|OpenAI|Anthropic|DeepMind|百度|阿里|"
    u"腾讯|字节|华为|小米|比亚迪|特斯拉|马斯克|黄仁勋|奥特曼|辛顿|哈萨比斯|"
    u"李飞飞|苏姿丰|我觉得|我感觉|我认为|我的判断|我的理解|根本原因是|关键在于|本质上是)",
    re.I,
)

# hard boilerplate signatures (cron hearts / push / system / gateway junk)
BOILER = re.compile(
    u"」开头|运行思维流|Current time|给成璐|System: \\[|Continue where|"
    u"Subagent Context|Sender \\(untrusted|untrusted metadata|gateway-client|"
    u"heartbeat|\\[cron:",
    re.I,
)


def init_schema(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS ideas(
            id TEXT PRIMARY KEY,
            short_name TEXT,
            status TEXT,
            theme_tags TEXT,
            source TEXT
        );
        CREATE TABLE IF NOT EXISTS papers(
            arxiv_id TEXT PRIMARY KEY,
            title TEXT,
            abstract TEXT,
            year INTEGER,
            source TEXT
        );
        CREATE TABLE IF NOT EXISTS links(
            idea_id TEXT,
            paper_id TEXT,
            relation TEXT,
            score REAL,
            evidence TEXT,
            PRIMARY KEY (idea_id, paper_id)
        );
        CREATE INDEX IF NOT EXISTS idx_links_idea ON links(idea_id);
        CREATE INDEX IF NOT EXISTS idx_links_paper ON links(paper_id);
        CREATE INDEX IF NOT EXISTS idx_ideas_source ON ideas(source);
        """
    )
    conn.commit()


def import_papers(conn):
    src = sqlite3.connect("file:%s?mode=ro" % LITDB, uri=True)
    rows = src.execute(
        "SELECT arxiv_id,title,abstract,year FROM papers"
    ).fetchall()
    src.close()
    conn.executemany(
        "INSERT OR REPLACE INTO papers(arxiv_id,title,abstract,year,source)"
        " VALUES(?,?,?,?,?)",
        [(a, t, ab, y, "litdb") for (a, t, ab, y) in rows],
    )
    conn.commit()
    return len(rows)


def _map_status(cell):
    for mark, val in (("✅", "landed"), ("⚠️", "partial"), ("🔸", "gap"),
                      ("❓", "open"), ("📦", "absorbed"), ("❌", "retired")):
        if mark in cell:
            return val
    return "na"


_TAG_KW = [
    ("theory-physics", u"物理|几何|张量|流形|黎曼|同伦|同调|哈密顿|拉格朗日|微扰|重整化|相变|晶格|协变|sheaf|标量|度规"),
    ("ml-systems", u"模型|GPU|显存|推理|训练|量化|Transformer|KV|kernel|CUDA|带宽|算力|prompt|judge|bench|harness|checkpoint"),
    ("writing-publish", u"写作|论文|投稿|latex|期刊|审稿|rebuttal|文风|读者|封面|出版|publish"),
    ("methodology", u"分解|正交|完备|校验|矛盾|测量|判据|rubric|消融|探针|定义|目标函数|信息增益|熵|压缩"),
    ("agents", u"agent|思维流|subagent|orchestrat|planner|multi-agent|reflection|记忆|记忆系统"),
    ("career-platform", u"教职|简历|基金|招生|品牌|影响力|传播|科普|运营|订阅|会员"),
    ("capital-finance", u"股价|仓位|估值|融资|ETF|期权|对冲|现金流|ROI|营收|套利"),
]


def _infer_tags(text):
    tags = [name for name, pat in _TAG_KW if re.search(pat, text, re.I)]
    return ",".join(tags[:3]) if tags else "general"


def parse_idea_index(path):
    """One idea record per physical table row in the main 总表."""
    out = []
    text = open(path, encoding="utf-8").read()
    for ln in text.split("\n"):
        if not ln.startswith("|"):
            continue
        # NOTE: 详细落点 cell may itself contain literal '|' (e.g. row #36),
        # so anchor on col0=id, col1=short_name and scan trailing cells for
        # the status mark instead of assuming fixed column positions.
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        num = cells[0].lstrip("#").strip()
        # header / separator rows ('---' etc.)
        if not re.fullmatch(r"[\d\-]+", num) or set(num) <= set("-"):
            continue
        short_name = cells[1]
        if not short_name or short_name == "Idea（短名）":
            continue
        status_cell = ""
        for c in cells[4:]:
            if any(m in c for m in ("✅", "⚠️", "🔸", "❓", "📦", "❌")):
                status_cell = c
                break
        iid = "idx-%s" % num.replace("-", "_")
        out.append({
            "id": iid,
            "short_name": short_name[:120],
            "status": _map_status(status_cell),
            "theme_tags": _infer_tags(short_name),
            "source": "IDEA-INDEX",
            "arxiv_ids": sorted(set(ARXIV_RE.findall(ln))),
            "evidence": short_name[:240],
        })
    return out


def _clean_themed_text(raw):
    t = raw.strip()
    t = re.sub(u"^\\[cron:[^\\]]*\\]\\s*", "", t)
    m = re.search(u"[🧬]*\\s*Zero (?:思维流|持续思维流)[::]", t)
    if m:
        t = t[m.end():]
    t = re.sub(u"^\\s*(你是[^。]{0,120}(读取|追加|提炼)[^。]{0,120}[。.]?)\\s*", "", t)
    return t.strip()


_THEME_SLUG = {
    "Theoretical Physics & Mathematics": "theory-physics",
    "Academic Writing & Publishing": "writing-publish",
    "AI & Machine Learning Systems": "ml-systems",
    "Research Methodology & epistemology": "methodology",
    "Autonomous Agents & Systems": "agents",
    "Academic Career & Platform Building": "career-platform",
    "Capital & Financial Strategy": "capital-finance",
    "unthemed": "general",
}


def clean_themed(path, min_len=30, cap=150):
    d = json.load(open(path, encoding="utf-8"))
    items = []
    for th, lst in d["theme_ideas"].items():
        for it in lst:
            items.append((th, it))
    for it in d.get("unthemed", []):
        items.append(("unthemed", it))

    seen = set()
    kept = []
    stats = {"boiler": 0, "short": 0, "nosig": 0, "dup": 0}
    for th, it in items:
        raw = (it.get("summary") or it.get("original_quote") or "").strip()
        t = _clean_themed_text(raw)
        if BOILER.search(t):
            stats["boiler"] += 1
            continue
        if len(t) < min_len:
            stats["short"] += 1
            continue
        if not SIG.search(t):
            stats["nosig"] += 1
            continue
        key = re.sub(r"\s+", "", t)[:60]
        if key in seen:
            stats["dup"] += 1
            continue
        seen.add(key)
        digest = hashlib.sha1(t.encode("utf-8")).hexdigest()[:12]
        kept.append({
            "id": "themed-%s" % digest,
            "short_name": t[:160],
            "status": "open",
            "theme_tags": _THEME_SLUG.get(th, "general"),
            "source": "themed.json",
        })
    kept = kept[:cap]
    return kept, stats


def insert_ideas(conn, records):
    conn.executemany(
        "INSERT OR REPLACE INTO ideas(id,short_name,status,theme_tags,source)"
        " VALUES(:id,:short_name,:status,:theme_tags,:source)",
        records,
    )
    conn.commit()


def seed_links(conn, idea_records):
    """Insert one link per (idea, cited-arxiv-id) where the paper exists."""
    paper_ids = set(
        r[0] for r in conn.execute("SELECT arxiv_id FROM papers")
    )
    n = 0
    for rec in idea_records:
        if rec.get("source") != "IDEA-INDEX":
            continue
        for aid in rec.get("arxiv_ids", []):
            if aid not in paper_ids:
                continue
            conn.execute(
                "INSERT OR REPLACE INTO links(idea_id,paper_id,relation,score,evidence)"
                " VALUES(?,?,?, ?, ?)",
                (rec["id"], aid, "seed_annotation", 1.0,
                 rec.get("evidence", "")[:240]),
            )
            n += 1
    conn.commit()
    return n


def main():
    conn = sqlite3.connect(DB_PATH)
    init_schema(conn)
    npapers = import_papers(conn)
    idx_recs = parse_idea_index(IDEA_INDEX)
    themed_recs, themed_stats = clean_themed(THEMED)
    insert_ideas(conn, idx_recs + themed_recs)
    nlinks = seed_links(conn, idx_recs)
    counts = {
        "ideas": conn.execute("SELECT COUNT(*) FROM ideas").fetchone()[0],
        "papers": conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0],
        "links": conn.execute("SELECT COUNT(*) FROM links").fetchone()[0],
    }
    conn.close()
    print(json.dumps({
        "papers_imported": npapers,
        "idea_index_rows": len(idx_recs),
        "themed_kept": len(themed_recs),
        "themed_stats": themed_stats,
        "seed_links_inserted": nlinks,
        "counts": counts,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

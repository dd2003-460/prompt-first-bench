# -*- coding: utf-8 -*-
"""
match.py — TASK-ATLAS-CE · W2（任务卡第 2 项）

BM25（FTS5）+ 关键词共现打分：全量 idea × paper 打分，写 links。

用法:
    python3 match.py              # 全量匹配 + 写 links
    python3 match.py --selftest   # 另跑负对照（无关 idea top-k < 正例 top-k 的 50%）

阈值: SCORE_THRESHOLD = 0.3 —— 只有归一化 score > 0.3 的行才写 links。
     如需调整改这一个常量（勿为凑平均关联数降阈值）。

设计要点:
- FTS5 虚表 papers_fts(title, abstract) 建在 atlas.sqlite 内（不是 litdb），
  external-content 指向 papers 表；tokenizer=unicode61。中文按字符 bigram
  预处理后入 FTS（unicode61 会把连续汉字当一个 token），英文原样小写。
- 查询 = short_name + theme_tags 拼接后同法分词；FTS5 MATCH 用 OR 连接，
  bm25() 排序（越小越好），raw=-bm25 越大越相关。
- 归一化: b = raw/(raw+1) ∈ [0,1)；关键词共现 overlap = |Q∩P|/|Q|；
  final = 0.6*b + 0.4*overlap。
- relation 初判启发式（score 分档 + 关键词重合类型）:
    final >= 0.60                          → 撞车
    0.45 <= final < 0.60 且 overlap >= 0.5 → 撞车（大量特异性词重合）
    final >= 0.45（或被上面降档）          → 近邻
    其余（> 0.3）                           → 支撑
  特例: final >= 0.60 但 overlap < 0.15 → 降为 近邻（仅少数泛词命中）。
- 种子保护: relation='seed_annotation' 的行不动；(idea_id,paper_id) 已有
  seed 行的，新匹配跳过不插。
- 幂等: INSERT OR REPLACE。links 现有主键为 (idea_id, paper_id)（C1 建的，
  红线不允许改建表逻辑）；"跳 seed" 规则保证每对至多一行，故该主键等价于
  规格要求的逻辑唯一键 (idea_id, paper_id, relation)。分数由确定性算法
  （同一数据的 bm25 确定）产生，重跑 delta=0。
- 负对照: NEG_IDEA_TEXT 已 grep 确认语料 0 命中（格点/量子色动/QCD 均无）。
- 红线: 只写 links + papers_fts；绝不改 ideas/papers 表内容与 litdb 原库。
"""
import argparse
import json
import os
import re
import sqlite3
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "atlas.sqlite")

SCORE_THRESHOLD = 0.3   # 唯一阈值常量（可调，写文件头注释处说明）
TOPK = 5                # selftest 用的 top-k
CAND_LIMIT = 500        # 每 idea 的 FTS 候选上限
REL_COLLIDE = "撞车"
REL_NEAR = "近邻"
REL_SUPPORT = "支撑"
SEED_RELATION = "seed_annotation"

# 负对照文本：2026-12-09 grep 确认 atlas 语料 0 命中（格点/量子色动/qcd/
# quantum chromodynamic 全无）。
NEG_IDEA_TEXT = "量子色动力学格点计算"

_CJK = re.compile(u"[\u3400-\u4dbf\u4e00-\u9fff]")
_ASCII_WORD = re.compile(r"[a-z0-9][a-z0-9\-\.]*")


def tokenize(text):
    """中文 → 重叠字符 bigram（单字保留）；英文 → 小写单词（长度>=2）。"""
    text = (text or "").lower()
    toks = []
    han = []

    def flush_han():
        if len(han) == 1:
            toks.append(han[0])
        else:
            for i in range(len(han) - 1):
                toks.append("".join(han[i:i + 2]))
        del han[:]

    for ch in text:
        if _CJK.match(ch):
            han.append(ch)
        else:
            flush_han()  # 只在 CJK 段结束（转非汉字）时才冲出 bigram
    flush_han()
    # 英文词单独扫（上面的循环只为切 CJK 段，ASCII 段这里统一提取）
    ascii_toks = _ASCII_WORD.findall(text)
    merged = toks + [w for w in ascii_toks if len(w) >= 2]
    # 保持近似原文顺序不必要（集合运算），直接去重
    return sorted(set(merged))


def fts_query(toks):
    return " OR ".join('"%s"' % t.replace('"', '""') for t in toks)


def build_fts(conn):
    """papers_fts 是派生索引：每次重建保证与 papers 表一致（幂等）。"""
    conn.execute("DROP TABLE IF EXISTS papers_fts")
    conn.execute(
        "CREATE VIRTUAL TABLE papers_fts USING fts5("
        "title, abstract, content='papers', content_rowid='rowid',"
        " tokenize='unicode61')"
    )
    rows = conn.execute("SELECT rowid, title, abstract FROM papers").fetchall()
    conn.executemany(
        "INSERT INTO papers_fts(rowid, title, abstract) VALUES(?,?,?)",
        [(rid, " ".join(tokenize(t)), " ".join(tokenize(ab)))
         for rid, t, ab in rows],
    )
    conn.commit()
    return len(rows)


def paper_token_sets(conn):
    """rowid -> token set（与 FTS 同一分词器），外加全局词频。"""
    sets, freq = {}, Counter()
    for rid, t, ab in conn.execute("SELECT rowid, title, abstract FROM papers"):
        st = set(tokenize("%s %s" % (t, ab)))
        sets[rid] = st
        freq.update(st)
    return sets, freq


def score_text(conn, text, psets, freq):
    """对一个文本（idea 或合成负例）打全量分。
    返回按 final score 降序的 [(score, arxiv_id, shared_tokens), ...]。"""
    qtoks = tokenize(text)
    if not qtoks:
        return []
    qset = set(qtoks)
    cur = conn.execute(
        "SELECT p.arxiv_id, f.rowid, bm25(papers_fts) AS s "
        "FROM papers_fts f JOIN papers p ON p.rowid = f.rowid "
        "WHERE papers_fts MATCH ? ORDER BY s LIMIT ?",
        (fts_query(sorted(qset)), CAND_LIMIT),
    )
    out = []
    for pid, rid, raw in cur.fetchall():
        raw = max(-raw, 0.0)
        b = raw / (raw + 1.0)
        shared = qset & psets.get(rid, ())
        overlap = len(shared) / float(len(qset))
        final = 0.6 * b + 0.4 * overlap
        out.append((final, pid, shared))
    out.sort(key=lambda x: -x[0])
    return out


def classify(final, overlap):
    if final >= 0.60 and overlap < 0.15:
        return REL_NEAR
    if final >= 0.60 or (final >= 0.45 and overlap >= 0.5):
        return REL_COLLIDE
    if final >= 0.45:
        return REL_NEAR
    return REL_SUPPORT


def make_evidence(shared, freq, limit=80):
    """命中的关键词片段：稀有词优先，<=80 字符。"""
    ranked = sorted(shared, key=lambda t: (freq.get(t, 0), -len(t)))
    ev = ",".join(ranked[:10])
    return ev[:limit]


def main(argv=None):
    ap = argparse.ArgumentParser(description="atlas BM25 idea×paper matcher")
    ap.add_argument("--selftest", action="store_true",
                    help="额外跑负对照并打印 PASS/FAIL")
    args = ap.parse_args(argv)

    conn = sqlite3.connect(DB_PATH)
    build_fts(conn)
    psets, freq = paper_token_sets(conn)
    seed_pairs = set(
        r[:2] for r in conn.execute(
            "SELECT idea_id, paper_id FROM links WHERE relation=?",
            (SEED_RELATION,)))
    ideas = conn.execute(
        "SELECT id, short_name, theme_tags FROM ideas ORDER BY id").fetchall()

    rows = []           # (idea_id, paper_id, relation, score, evidence)
    per_idea_scores = {}  # idea_id -> [(score, pid, shared)...] 供 selftest
    skipped_seed = 0
    for iid, name, tags in ideas:
        scored = score_text(conn, "%s %s" % (name, tags or ""), psets, freq)
        per_idea_scores[iid] = scored
        for final, pid, shared in scored:
            if final <= SCORE_THRESHOLD:
                continue
            if (iid, pid) in seed_pairs:
                skipped_seed += 1
                continue
            rows.append((iid, pid, classify(final, overlap :=
                        len(shared) / max(1, len(tokenize("%s %s" % (name, tags or ""))))),
                        round(final, 4), make_evidence(shared, freq)))

    conn.executemany(
        "INSERT OR REPLACE INTO links(idea_id,paper_id,relation,score,evidence)"
        " VALUES(?,?,?,?,?)", rows)
    conn.commit()

    total_links = conn.execute("SELECT COUNT(*) FROM links").fetchone()[0]
    matched_links = conn.execute(
        "SELECT COUNT(*) FROM links WHERE relation!=?", (SEED_RELATION,)
    ).fetchone()[0]
    rel_dist = dict(conn.execute(
        "SELECT relation, COUNT(*) FROM links GROUP BY relation"))
    n_ideas = len(ideas)
    stats = {
        "threshold": SCORE_THRESHOLD,
        "ideas_scored": n_ideas,
        "matched_rows_written": len(rows),
        "skipped_seed_pairs": skipped_seed,
        "links_total": total_links,
        "links_matched": matched_links,
        "avg_links_per_idea_total": round(total_links / float(n_ideas), 2),
        "avg_links_per_idea_matched": round(matched_links / float(n_ideas), 2),
        "relation_distribution": rel_dist,
    }
    print(json.dumps(stats, ensure_ascii=False, indent=1))

    rc = 0
    if args.selftest:
        # 正例 = 本次匹配行数最多的 idea（最可信的正样本）
        best_iid = max(per_idea_scores,
                       key=lambda i: sum(1 for s, _, _ in per_idea_scores[i]
                                         if s > SCORE_THRESHOLD))
        pos = [s for s, _, _ in per_idea_scores[best_iid][:TOPK]]
        neg = [s for s, _, _ in score_text(conn, NEG_IDEA_TEXT, psets, freq)
               [:TOPK]]
        while len(pos) < TOPK:
            pos.append(0.0)
        while len(neg) < TOPK:
            neg.append(0.0)
        pm, nm = sum(pos) / TOPK, sum(neg) / TOPK
        ok = nm < 0.5 * pm
        stats["selftest"] = {
            "positive_idea": best_iid,
            "positive_top%d" % TOPK: [round(x, 4) for x in pos],
            "positive_topk_mean": round(pm, 4),
            "negative_text": NEG_IDEA_TEXT,
            "negative_top%d" % TOPK: [round(x, 4) for x in neg],
            "negative_topk_mean": round(nm, 4),
            "criterion": "neg_mean < 0.5 * pos_mean",
            "result": "PASS" if ok else "FAIL",
        }
        print(json.dumps(stats["selftest"], ensure_ascii=False, indent=1))
        print("SELFTEST:", "PASS" if ok else "FAIL")
        rc = 0 if ok else 1
    conn.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())

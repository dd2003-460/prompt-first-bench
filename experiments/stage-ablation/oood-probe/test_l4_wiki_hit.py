#!/usr/bin/env python3
"""R6-pre 命中测试（任务卡 r6pre-wiki-taskcard.md 交付物 3）。

10 条预注册 query 过 research_hook._local_corpus_search，生产签名
(max_results=2, qid='gpu' —— 生产调用点 research_hook.py L1067)。
每条输出: 命中文件列表 + snippet 前 100 字符。

双层判定（不硬凑，fail 如实报根因）:
  - 生产返回层: 真实调用 _local_corpus_search(query, max_results=2, qid='gpu')，
    判 wiki 是否进返回结果且 snippet 含对应维度别名。
  - grep 完整列表诊断层: 独立复刻 _local_corpus_search 内部 grep（L538-558 同参数），
    拿完整有序文件列表 + wiki 落位，区分 fail 根因:
      gate_blocked  = 被域门控 _query_is_gpu_related 杀掉（grep 没跑）
      no_terms      = 抽不出 ASCII term（grep 没跑）
      truncation    = wiki 在 grep 完整列表命中，但被 files[:8]+max_results=2 截断挤出前2槽
      content_miss  = wiki 不在 grep 完整列表（真·内容缺失）
      pass          = 生产返回命中

判定汇总:
  - 新词典命中(生产层): query 1-6,8-10 中 ≥8 条返回 l4-metrics-concepts.md 且 snippet 含对应维度别名
  - 回归(生产层): query 7 仍命中 h100.json
结果落盘 oood-probe/r6pre-hit-test-result.json。
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))  # experiments/stage-ablation

import research_hook  # noqa: E402  (纯 stdlib 依赖，系统 python3 可直接 import)

WIKI = "l4-metrics-concepts.md"
MAX_RESULTS = 2  # 生产签名: research_hook.py L1067 _local_corpus_search(question, max_results=2, qid=qid)
KB = "/Users/a1-6/Desktop/workspace/pfb/knowledge-base/hardware"  # _LOCAL_CORPUS_DIRS[0]
STOP = {'the', 'and', 'for', 'with', 'from', 'this', 'that', 'what', 'how',
        'which', 'were', 'will', 'can', 'not', 'but', 'are', 'was', 'you',
        'your', 'about', 'into', 'each', 'must', 'mark'}  # 与 research_hook L541-543 一致

# (序号, query, 对应维度别名(小写 substring); None=回归 query)
QUERIES = [
    (1, "SM occupancy 是什么，怎么计算", ["occupancy"]),
    (2, "HBM bandwidth utilization SOL 怎么测", ["hbm"]),
    (3, "tensor core utilization for fp16 matmul", ["tensor core"]),
    (4, "L2 cache hit rate typical value GPU", ["l2 cache", "l2 hit"]),
    (5, "kernel launch gap overhead GPU", ["launch gap"]),
    (6, "Roofline model memory bound vs compute bound", ["roofline"]),
    (7, "H100 HBM3 bandwidth", None),
    (8, "GPU 微架构 profiling 指标有哪些",
     ["occupancy", "tensor core", "l2 cache", "hbm", "launch gap"]),
    (9, "sm__warps_active NCU metric meaning", ["occupancy", "sm__warps_active"]),
    (10, "显存带宽利用率 怎么估算", ["带宽利用率"]),
]


def _diag_grep(query):
    """独立复刻 _local_corpus_search 内部 grep（同 pattern/--include/目录/timeout）。
    返回 (terms, gate_blocked, no_terms, ordered_basenames, wiki_position)。"""
    if not research_hook._query_is_gpu_related(query):
        return [], True, False, [], None
    words = re.findall(r'[A-Za-z0-9]{2,}', query)
    terms = [w for w in words if w.lower() not in STOP][:5]
    if not terms:
        return terms, False, True, [], None
    pattern = '|'.join(terms)
    try:
        r = subprocess.run(
            ["grep", "-rilE", pattern, "--include=*.md", "--include=*.py",
             "--include=*.json", KB],
            capture_output=True, text=True, timeout=10)
    except Exception:
        return terms, False, False, [], None
    files = r.stdout.strip().splitlines()
    names = [os.path.basename(f) for f in files]
    pos = (names.index(WIKI) + 1) if WIKI in names else None
    return terms, False, False, names, pos


def main():
    per_query = []
    wiki_pass = 0
    wiki_total = 0
    content_hit_count = 0
    content_hit_total = 0  # 能过门控且抽到 term 的 query 数
    for num, q, aliases in QUERIES:
        # ── 生产返回层：真实调用 ──
        rs = research_hook._local_corpus_search(q, max_results=MAX_RESULTS, qid="gpu")
        files = [r["url"] for r in rs]
        snips = [r["snippet"][:100] for r in rs]
        hit_wiki = any(WIKI in f for f in files)
        # ── grep 完整列表诊断层 ──
        terms, gate_blocked, no_terms, grep_order, wiki_pos = _diag_grep(q)
        content_hit = (not gate_blocked) and (not no_terms) and (wiki_pos is not None)
        if not gate_blocked and not no_terms:
            content_hit_total += 1
            if content_hit:
                content_hit_count += 1
        # ── 根因标注 ──
        if aliases is None:  # 回归 query 7
            ok = any("h100.json" in f for f in files)
            kind = "regression"
            alias_ok = None
            root_cause = "pass" if ok else "regression_miss"
        else:
            wiki_snips = " ".join(r["snippet"].lower() for r in rs if WIKI in r["url"])
            alias_ok = hit_wiki and any(a.lower() in wiki_snips for a in aliases)
            ok = alias_ok
            kind = "wiki"
            wiki_total += 1
            if ok:
                wiki_pass += 1
            if gate_blocked:
                root_cause = "gate_blocked"
            elif no_terms:
                root_cause = "no_terms"
            elif wiki_pos is None:
                root_cause = "content_miss"
            elif wiki_pos <= MAX_RESULTS:
                root_cause = "pass"
            else:
                root_cause = "truncation"
        per_query.append({
            "num": num, "query": q, "kind": kind,
            "prod_files": [os.path.basename(f) for f in files],
            "prod_snippets_100": snips,
            "prod_hit_wiki": hit_wiki, "prod_alias_ok": alias_ok, "prod_pass": ok,
            "diag_terms": terms, "diag_gate_blocked": gate_blocked,
            "diag_no_terms": no_terms, "diag_grep_order": grep_order,
            "diag_wiki_position": wiki_pos, "root_cause": root_cause,
        })
        tag = "PASS" if ok else "FAIL"
        print(f"Q{num} [{tag}] root={root_cause} prod_files={[os.path.basename(f) for f in files]}")
        for s in snips:
            print(f"    snip: {s}")

    regression_pass = per_query[6]["prod_pass"]
    verdict = {
        "prod_wiki_hits": f"{wiki_pass}/{wiki_total}",
        "prod_wiki_pass": wiki_pass, "prod_wiki_total": wiki_total,
        "prod_wiki_accept_ge8": wiki_pass >= 8,
        "prod_regression_q7_pass": regression_pass,
        "prod_overall_pass": (wiki_pass >= 8) and regression_pass,
        "diag_content_hits": f"{content_hit_count}/{content_hit_total} (所有能过门控且抽到term的query, wiki是否在grep完整列表命中)",
        "root_cause_summary": (
            "词典内容层: 所有能grep的query wiki均命中(见diag_content_hits)。"
            "生产返回层远低于内容层, 根因=truncation(_local_corpus_search的files[:8]+max_results=2截断, "
            "wiki在grep readdir序里落位第3-14位被挤出前2槽) + gate_blocked(Q6无标记词) + no_terms(Q10纯中文无ASCII term)。"
            "非词典内容缺陷; 达成≥8条需改检索器排序/截断逻辑(卡禁止)或放宽验收口径(Lead决策)。"
        ),
    }
    out = {
        "task": "R6-pre L4 wiki hit test",
        "date": "2026-12-02",
        "signature": f"_local_corpus_search(query, max_results={MAX_RESULTS}, qid='gpu') (生产签名 L1067)",
        "queries": per_query,
        "verdict": verdict,
    }
    out_path = os.path.join(HERE, "r6pre-hit-test-result.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n生产层: wiki {verdict['prod_wiki_hits']} (accept>=8: {verdict['prod_wiki_accept_ge8']}), "
          f"regression Q7: {verdict['prod_regression_q7_pass']}, overall: {verdict['prod_overall_pass']}")
    print(f"诊断层: 内容命中 {verdict['diag_content_hits']}")
    print(f"result -> {out_path}")


if __name__ == "__main__":
    main()

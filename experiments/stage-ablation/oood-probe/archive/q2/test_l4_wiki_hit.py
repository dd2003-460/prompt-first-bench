#!/usr/bin/env python3
"""R6-pre-fix 命中复测（任务卡 r6pre-fix-taskcard.md 交付物 3）。

10 条预注册 query 过 research_hook._local_corpus_search，生产签名
(max_results=2, qid='gpu' —— 生产调用点 research_hook.py L1067)。
本复测针对 R6-pre-fix 的两处修复: _local_corpus_search 加 term-density 重排
(截断前按文件命中不同 term 数降序, 稳定排序) + GPU_QUERY_MARKERS 加 roofline。
每条输出: 命中文件 basename 列表 + wiki 是否命中(prod_hit_wiki) + snippet 前 100 字符。

判定（不硬凑，fail 如实报根因 + 一手证据）:
  - 新词典命中: query 1-6,8-10 中命中 l4-metrics-concepts.md 的条数, 验收 >=8
    (Q10 纯中文无 ASCII term, 预期 no_terms fail, 如实记录, 不算在 >=8 分母里)
  - 回归: query 7 仍命中 h100.json (不能被重排挤掉)
  - fail 条目必须给一手证据: 该 query 的 term 抽取结果 + wiki 在该 query 下的
    term 命中数 (wiki 内容小写包含几个不同 term)。
结果落盘 oood-probe/r6pre-fix-hit-test-result.json
(signature/queries/verdict/root_cause 四键, 结构对齐 R6-pre 那份)。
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
KB = "/Users/a1-6/Desktop/workspace/pfb/knowledge-base/hardware"  # _LOCAL_CORPUS_DIRS[0]; NOTE 2026-12-08: 旧库已退役归档至 pfb/archive/knowledge-base-hardware-20261128/，数据已迁 knowledgebase/hardware/
MAX_RESULTS = 2  # 生产签名: research_hook.py L1067 _local_corpus_search(question, max_results=2, qid=qid)
STOP = {'the', 'and', 'for', 'with', 'from', 'this', 'that', 'what', 'how',
        'which', 'were', 'will', 'can', 'not', 'but', 'are', 'was', 'you',
        'your', 'about', 'into', 'each', 'must', 'mark'}  # 与 research_hook 生产函数一致

# (序号, query, 对应维度别名(小写 substring, 仅作诊断); None=回归 query)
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

with open(os.path.join(KB, WIKI), encoding="utf-8") as f:
    WIKI_LOW = f.read().lower()


def _wiki_term_hits(terms):
    """wiki 内容(小写)里包含哪些不同的 query term —— 一手证据。"""
    return [t for t in terms if t.lower() in WIKI_LOW]


def _diag_grep(query):
    """独立复刻 _local_corpus_search 内部门控 + term 抽取 + grep（同参数）。
    返回 (terms, gate_blocked, no_terms, grep 完整列表 basenames)。"""
    if not research_hook._query_is_gpu_related(query):
        return [], True, False, []
    words = re.findall(r'[A-Za-z0-9]{2,}', query)
    terms = [w for w in words if w.lower() not in STOP][:5]
    if not terms:
        return terms, False, True, []
    try:
        r = subprocess.run(
            ["grep", "-rilE", "|".join(terms), "--include=*.md",
             "--include=*.py", "--include=*.json", KB],
            capture_output=True, text=True, timeout=10)
        names = [os.path.basename(f) for f in r.stdout.strip().splitlines()]
    except Exception:
        names = []
    return terms, False, False, names


def main():
    per_query = []
    wiki_pass = 0
    wiki_total = 0  # 分母 = 8: Q10(纯中文无ASCII term)已知边界, 不计入
    for num, q, aliases in QUERIES:
        # ── 生产返回层：真实调用生产签名 ──
        rs = research_hook._local_corpus_search(q, max_results=MAX_RESULTS, qid="gpu")
        files = [r["url"] for r in rs]
        snips = [r["snippet"][:100] for r in rs]
        hit_wiki = any(WIKI in f for f in files)
        # ── 一手证据层：门控/term 抽取/grep 完整列表/wiki term 命中数 ──
        terms, gate_blocked, no_terms, grep_names = _diag_grep(q)
        wiki_hits = _wiki_term_hits(terms)
        if aliases is None:  # 回归 query 7
            ok = any("h100.json" in f for f in files)
            kind = "regression"
            alias_ok = None
        else:
            kind = "wiki"
            wiki_snips = " ".join(r["snippet"].lower() for r in rs if WIKI in r["url"])
            alias_ok = hit_wiki and any(a.lower() in wiki_snips for a in aliases)
            ok = hit_wiki  # 卡验收口径: 命中 wiki 文件即 pass (alias 仅作诊断)
            if num != 10:
                wiki_total += 1
                if ok:
                    wiki_pass += 1
        # ── 根因标注（term-density 重排后的口径）──
        if kind == "regression":
            root_cause = "pass" if ok else "regression_miss"
        else:
            if gate_blocked:
                root_cause = "gate_blocked"
            elif no_terms:
                root_cause = "no_terms"
            elif WIKI not in grep_names:
                root_cause = "content_miss"
            elif ok:
                root_cause = "pass"
            else:
                root_cause = "density_ranked_out"  # wiki 在 grep 列表但重排后未进前2槽
        per_query.append({
            "num": num, "query": q, "kind": kind,
            "prod_files": [os.path.basename(f) for f in files],
            "prod_snippets_100": snips,
            "prod_hit_wiki": hit_wiki, "prod_alias_ok": alias_ok, "prod_pass": ok,
            "diag_terms": terms, "diag_gate_blocked": gate_blocked,
            "diag_no_terms": no_terms, "diag_grep_order": grep_names,
            "wiki_term_hits": wiki_hits,
            "wiki_term_hit_count": f"{len(wiki_hits)}/{len(terms)}",
            "root_cause": root_cause,
        })
        tag = "PASS" if ok else "FAIL"
        print(f"Q{num} [{tag}] root={root_cause} wiki={'Y' if hit_wiki else 'n'} "
              f"terms={terms} wiki_hits={len(wiki_hits)}/{len(terms)} "
              f"prod_files={[os.path.basename(f) for f in files]}")
        for s in snips:
            print(f"    snip: {s}")

    regression_pass = per_query[6]["prod_pass"]
    verdict = {
        "wiki_hits": f"{wiki_pass}/{wiki_total}",
        "wiki_pass": wiki_pass, "wiki_total": wiki_total,
        "wiki_accept_ge8": wiki_pass >= 8,
        "regression_q7_pass": regression_pass,
        "overall_pass": (wiki_pass >= 8) and regression_pass,
        "note": "分母=8: Q10(纯中文无ASCII term)为已知边界, 预期 no_terms fail, 如实记录不计入 >=8 分母",
    }
    root_cause = {
        "summary": (
            "R6-pre-fix: _local_corpus_search 加 term-density 重排(截断前按文件命中不同 "
            "term 数降序, 稳定排序) + GPU_QUERY_MARKERS 加 roofline(救 Q6 门控)。"
            "fail 条目一手证据见 failures[](term 抽取结果 + wiki 在该 query 下的 term 命中数)。"
        ),
        "failures": [{
            "num": e["num"], "query": e["query"],
            "diag_terms": e["diag_terms"],
            "gate_blocked": e["diag_gate_blocked"],
            "no_terms": e["diag_no_terms"],
            "wiki_term_hits": e["wiki_term_hits"],
            "wiki_term_hit_count": e["wiki_term_hit_count"],
            "wiki_in_grep_list": WIKI in e["diag_grep_order"],
        } for e in per_query if not e["prod_pass"]],
    }
    out = {
        "task": "R6-pre-fix L4 wiki hit retest (term-density 重排 + roofline 标记词)",
        "date": "2026-12-02",
        "signature": f"_local_corpus_search(query, max_results={MAX_RESULTS}, qid='gpu') (生产签名 L1067)",
        "queries": per_query,
        "verdict": verdict,
        "root_cause": root_cause,
    }
    out_path = os.path.join(HERE, "r6pre-fix-hit-test-result.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\nverdict: wiki {verdict['wiki_hits']} (accept>=8: {verdict['wiki_accept_ge8']}), "
          f"regression Q7: {verdict['regression_q7_pass']}, overall: {verdict['overall_pass']}")
    print(f"result -> {out_path}")


if __name__ == "__main__":
    main()

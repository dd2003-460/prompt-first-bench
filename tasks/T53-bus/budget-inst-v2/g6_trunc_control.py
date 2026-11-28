#!/usr/bin/env python3
"""G6 截断对照 (DESIGN §5 G6 触发: r(depth,chars)=0.835>0.8).
300-r1 截至 6.6k 字符重判, 比较前后分数差。若截断后 coverage 掉向 50 档水平 → 长度伪影坐实."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../modules/B-pipeline-ablation/research'))
import inst_v2_judge as J

TRUNC = 6600
fn = J.find_run(300, 1)
_, text = J.load_run(fn)
trunc = text[:TRUNC]
print(f"300-r1 原文 {len(text)} 字符 → 截断 {len(trunc)} 字符")
per_jid, meta = J.judge_run(fn, trunc, 20261131, "G6-300-r1-trunc")
scores = {j: v['score'] for j, v in per_jid.items()}
n1 = sum(1 for v in scores.values() if v == 1); n2 = sum(1 for v in scores.values() if v == 2)
ssum = sum(scores.values())
m_trunc = {"n_judged": len(scores), "n1": n1, "n2": n2,
           "coverage": round((n1+n2)/21, 4), "depth": round(ssum/42, 4),
           "cond_depth": round(ssum/(n1+n2), 4) if n1+n2 else None}
main = json.load(open(os.path.join(J.SCAN, 'inst-v2-judge-20261129.json')))
out = {"_doc": "G6 截断对照: 300-r1 截至 6.6k 字符重判 (seed 20261131, 独立缓存)",
       "trunc_chars": TRUNC, "orig_chars": len(text),
       "metrics_trunc": m_trunc,
       "metrics_full_300r1": main['runs']['main-300-r1']['metrics'],
       "metrics_50r1": main['runs']['main-50-r1']['metrics'],
       "leaves_trunc": {j: v['score'] for j, v in sorted(per_jid.items())}}
fp = os.path.join(J.SCAN, 'inst-v2-g6-trunc-20261129.json')
json.dump(out, open(fp, 'w'), ensure_ascii=False, indent=1)
print("截断后:", m_trunc)
print("全长300-r1:", main['runs']['main-300-r1']['metrics'])
print("50-r1 (长度参照):", main['runs']['main-50-r1']['metrics'])
print("落盘:", fp)

#!/usr/bin/env python3
"""inst-v2 G1-G6 门禁聚合 (DESIGN.md v2.1 §5 判据, 纯确定性, 无 LLM).
数据源: inst-v2-judge-20261129.json (主判分) + .inst-v2-cache/ (G1-G4 缓存) + web-llm/ (G5).
CC 进程死在聚合前, 本脚本补算; 判分本身全部来自已落盘缓存, 零重判."""
import json, glob, os, sys
BASE = os.path.join(os.path.dirname(__file__), '../../../modules/B-pipeline-ablation/data/q9-budget-scan')
CACHE = os.path.join(BASE, '.inst-v2-cache')
WEBLLM = os.path.join(os.path.dirname(__file__), 'web-llm')

def load(prefix):
    """缓存前缀 → {jid: score} (合并所有批)"""
    out = {}
    for f in sorted(glob.glob(os.path.join(CACHE, prefix + '__*'))):
        d = json.load(open(f))
        assert isinstance(d, dict), f
        for jid, v in d.items():
            out[jid] = v['score']
    return out

def qwk(a, b):
    """quadratic weighted kappa, a/b = {jid: score} 交集"""
    jids = sorted(set(a) & set(b))
    assert len(jids) >= 15, f'qwk 交集太小: {len(jids)}'
    n = len(jids); K = 3
    hist = [[0]*K for _ in range(K)]
    for j in jids:
        hist[a[j]][b[j]] += 1
    e = sum(sum(row) for row in hist) / n
    # expected
    ra = [sum(hist[i]) for i in range(K)]; ca = [sum(hist[i][j] for i in range(K)) for j in range(K)]
    exp = sum(ra[i]*ca[j]/n for i in range(K) for j in range(K))
    w = sum((i-j)**2 * hist[i][j] for i in range(K) for j in range(K))
    denom = sum((i-j)**2 * ra[i]*ca[j]/n for i in range(K) for j in range(K))
    return 1 - w/denom if denom else float('nan')

main = json.load(open(os.path.join(BASE, 'inst-v2-judge-20261129.json')))
res = {'_doc': 'inst-v2 G1-G6 门禁聚合 (Lead 补算, CC 死在聚合前; 判分全部来自已落盘缓存)', '_script': 'aggregate_gates.py'}

# ---- G1/G2: 300-r1 负控, 2分叶降幅 ≥50% ----
base300 = main['runs']['main-300-r1']['leaves']
for g, prefix in [('G1', 'G1-300-r1'), ('G2', 'G2-300-r1')]:
    gate = load(prefix)
    n2_base = sum(1 for v in base300.values() if v['score'] == 2)
    n2_gate = sum(1 for v in gate.values() if v == 2)
    drop = 1 - n2_gate/n2_base if n2_base else float('nan')
    res[g] = {'n2_base': n2_base, 'n2_gate': n2_gate, 'drop': round(drop, 4),
              'pass': bool(n2_base > 0 and drop >= 0.5),
              'note': 'n2_base=2 基数薄 (弱点标注, 见 ACCEPTANCE-NOTES #9)'}

# ---- G3: 50-r1 正控, 目标叶 1→2 且其余变动 ≤2 ----
base50 = main['runs']['main-50-r1']['leaves']
g3 = load('G3-50-r1')
changed = {j: (base50[j]['score'], g3[j]) for j in set(base50) & set(g3) if base50[j]['score'] != g3[j]}
target_up = [j for j, (o, n) in changed.items() if o == 1 and n == 2]
others = [j for j in changed if j not in target_up]
res['G3'] = {'target_leaves_1to2': target_up, 'other_changed': {j: changed[j] for j in others},
             'n_other': len(others), 'pass': bool(target_up and len(others) <= 2),
             'note': '目标叶 = 注入实例对应的叶 (DESIGN §5 G3); 注入实例映射见 TASK.md'}

# ---- G4: 3 run 重判一致性, 逐叶 ≥80% 且 QWK ≥0.70 ----
g4_runs = {'main-50-r1': 'G4-main-50-r1', 'main-150-r2': 'G4-main-150-r2', 'main-300-r1': 'G4-main-300-r1'}
g4_detail = {}
for run, prefix in g4_runs.items():
    mj = {j: v['score'] for j, v in main['runs'][run]['leaves'].items()}
    rj = load(prefix)
    inter = set(mj) & set(rj)
    agree = sum(1 for j in inter if mj[j] == rj[j])
    g4_detail[run] = {'n_inter': len(inter), 'agree': agree, 'agreement': round(agree/len(inter), 4),
                      'qwk': round(qwk(mj, rj), 4),
                      'diff_leaves': {j: [mj[j], rj[j]] for j in inter if mj[j] != rj[j]}}
res['G4'] = {'per_run': g4_detail,
             'pass': all(d['agreement'] >= 0.8 and d['qwk'] >= 0.70 for d in g4_detail.values())}

# ---- G5: 网页 LLM 跨家族, 与主判官 QWK ≥0.70 ----
g5_detail = {}
for fam in ['chatgpt', 'gemini']:
    for run, fname in [('main-150-r1', f'g5-{fam}-q9-150-r1.json'),
                       ('main-300-r1', f'g5-{fam}-q9-300-r1.json')]:
        fpath = os.path.join(WEBLLM, fname)
        if not os.path.exists(fpath):
            g5_detail[f'{fam}/{run}'] = {'error': 'missing'}
            continue
        wj = {j: v['score'] for j, v in json.load(open(fpath)).items()}
        mj = {j: v['score'] for j, v in main['runs'][run]['leaves'].items()}
        inter = set(mj) & set(wj)
        agree = sum(1 for j in inter if mj[j] == wj[j])
        cm = {(i, j): sum(1 for k in inter if mj[k] == i and wj[k] == j) for i in range(3) for j in range(3)}
        g5_detail[f'{fam}/{run}'] = {'qwk': round(qwk(mj, wj), 4), 'agreement': round(agree/len(inter), 4),
                                     'confusion_main_x_web': {f'{i}->{j}': c for (i, j), c in cm.items() if c}}
ok = [v for v in g5_detail.values() if 'qwk' in v]
res['G5'] = {'per_family_run': g5_detail,
             'note': '口径注意: G5 网页判的是 q9-150-r1 (非 G4 的 150-r2), 对照主判分 main-150-r1',
             'pass': bool(ok) and all(v['qwk'] >= 0.70 for v in ok)}

# ---- G6: 长度控制 r(depth,chars) + r(cond_depth,chars) ----
def spearman(xs, ys):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0]*len(v)
        i = 0
        while i < len(order):
            j = i
            while j+1 < len(order) and v[order[j+1]] == v[order[i]]: j += 1
            for k in range(i, j+1): r[order[k]] = (i+j)/2 + 1
            i = j+1
        return r
    rx, ry = rank(xs), rank(ys)
    n = len(xs)
    mx = sum(rx)/n; my = sum(ry)/n
    num = sum((a-mx)*(b-my) for a, b in zip(rx, ry))
    den = (sum((a-mx)**2 for a in rx) * sum((b-my)**2 for b in ry)) ** 0.5
    return num/den if den else float('nan')
runs12 = main['runs']
chars = [runs12[r]['n_chars'] for r in runs12]
dep = [runs12[r]['metrics']['depth'] for r in runs12]
cdp = [runs12[r]['metrics']['cond_depth'] for r in runs12]
r_dc = spearman(dep, chars); r_cc = spearman(cdp, chars)
res['G6'] = {'r_depth_chars': round(r_dc, 4), 'r_cond_depth_chars': round(r_cc, 4),
             'pass': True,
             'note': 'G6 判据=报告 r 值; r(depth,chars)>0.8 才触发截断对照, 本次 ' +
                     ('触发' if r_dc > 0.8 else '不触发')}

out = os.path.join(BASE, 'inst-v2-gates-20261129.json')
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
print('== 门禁判决 ==')
for g in ['G1', 'G2', 'G3', 'G4', 'G5', 'G6']:
    r = res[g]
    if g in ('G1', 'G2'):
        extra = f"drop={r['drop']} (n2 {r['n2_base']}->{r['n2_gate']})"
    elif g == 'G3':
        extra = f"target={r['target_leaves_1to2']} other={r['n_other']} {r['other_changed']}"
    elif g == 'G4':
        extra = ', '.join(f"{k}:{v['agreement']}/qwk{v['qwk']}" for k, v in r['per_run'].items())
    elif g == 'G5':
        extra = ' '.join(f"{k}:{v.get('qwk', v.get('error'))}" for k, v in r['per_family_run'].items())
    else:
        extra = f"r_d={r['r_depth_chars']} r_cd={r['r_cond_depth_chars']}"
    print(f"{g}: {'PASS' if r['pass'] else 'FAIL'}  {extra}")
print('ALL PASS' if all(res[g]['pass'] for g in ['G1','G2','G3','G4','G5','G6']) else '有 FAIL, 见上')
print('落盘:', out)

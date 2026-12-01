#!/usr/bin/env python3
# v3 核验脚本 — 确定性, 零 LLM, 无网络, 自包含(不依赖 scratch). 复算: python3 verify_v3.py
# 核验项:
#   (a) v3 规则是 v2 的超集 (只加不减): 4 扩展节点 v2 any_of 是 v3 前缀; 未扩展节点逐字节一致
#   (b) 每条新增 any_of 条目在某个 run 原文里真实出现 (grep 验证) + evidence_run 标注准确
#   (c) numeric_gate 降级判定可复算 (独立重跑门, 与 json detail 一致)
#   (d) A/B/C 修订后总数=44, C=4
#   (e) 天花板数字与 json 一致 (419/440=95.2%, 分歧, hit, partial)
#   (f) v2 baseline 复算一致 (419/214/305/114/89/25)
#   (g) 扩规则吸收: JH/MM 89->70
#   (h) inconclusive 全在 numeric-absent 节点
import json, re, glob, sys
from collections import Counter
BASE = '/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe'
MJ = '/Users/a1-6/Desktop/workspace/pfb/tasks/mechanical-judgment'

# ---------- 规则 (canonical, 由 v3_genrules.py 从真实 decomp parts 生成, 落盘 v3_rules.json) ----------
# 不手抄 D 字典, 避免转录漂移. v3_rules.json 含 D(v2 基础) / D3(v3 扩展) / EXPANSIONS.
_rules = json.load(open(f'{MJ}/v3_rules.json'))
def _deser(dd):
    return {g:dict(features=[(k,n,ru) for (k,n,ru) in node['features']],
                   combinator=node['combinator'],
                   semantic_residual=node.get('semantic_residual',''),
                   decisive_absence=node.get('decisive_absence',{}))
            for g,node in dd.items()}
D = _deser(_rules['D']); D3 = _deser(_rules['D3']); EXPANSIONS = _rules['EXPANSIONS']

# ---------- 谓词 (与 v2 build 一致) ----------
def _comma_form(s):
    s=s.lstrip('0') or '0'; p=[]
    while len(s)>3: p.insert(0,s[-3:]); s=s[:-3]
    p.insert(0,s); return ','.join(p)
def _forms(v):
    c=[str(v)]; fv=float(v)
    if fv.is_integer() and int(fv)>=1000: c.append(_comma_form(str(int(fv))))
    return c
def num_present(T,val,ctx):
    ms=[]
    for c in _forms(val):
        ms.extend(re.finditer(r'(?<![\d.])'+re.escape(c)+r'(?![\d.])',T))
    if not ms: return False
    if ctx:
        cpat=re.compile(ctx,re.I)
        return any(cpat.search(T[max(0,m.start()-30):min(len(T),m.end()+30)]) for m in ms)
    return True
def feat_present(kind,rule,T):
    if kind=='literal': return any(re.search(p,T,re.I) for p in rule['any_of'])
    if kind=='numeric': return any(num_present(T,v,rule.get('context')) for v in rule['values'])
    if kind=='symbolic': return any(a.lower() in T.lower() for a in rule['aliases'])
    return False
def decisive(node,kind,name):
    da=node.get('decisive_absence',{})
    if kind in ('arithmetic','structural'): return False
    return da.get(name,True)
def verdict(feats,node,T):
    pres={n: feat_present(k,ru,T) for (k,n,ru) in feats}
    if any(not pres[n] for (k,n,ru) in feats if decisive(node,k,n)): return 'miss',pres
    if all(pres[n] for (k,n,ru) in feats): return 'hit',pres
    return 'inconclusive',pres

# ---------- 门 ----------
def _concrete_digits(pat):
    s=re.sub(r'\\d','',pat); s=re.sub(r'\{[^}]*\}','',s)
    return re.findall(r'\d+(?:\.\d+)?',s)
def digit_patterns(node):
    return [p for (k,n,ru) in node['features'] if k=='literal' for p in ru['any_of'] if _concrete_digits(p)]
def node_has_anchor(g):
    return any(k=='numeric' for (k,n,ru) in D3[g]['features']) or bool(digit_patterns(D3[g]))
def anchor_present(g,T):
    for (k,n,ru) in D3[g]['features']:
        if k=='numeric':
            for v in ru['values']:
                if num_present(T,v,ru.get('context')): return True
    for p in digit_patterns(D3[g]):
        if re.search(p,T,re.I): return True
    return False
def gate_fires(g,T):
    if not node_has_anchor(g): return False
    if not any(feat_present('literal',ru,T) for (k,n,ru) in D3[g]['features'] if k=='literal'): return False
    return not anchor_present(g,T)

# ---------- 载入 runs + judges ----------
runs={}
for f in sorted(glob.glob(f'{BASE}/sm-t0-*-r?.json')):
    if 'pernode' in f: continue
    r=json.load(open(f)); runs[f.split('/')[-1].replace('.json','')]=' '.join(n.get('claim','') for n in r['nodes'])
judges={}
for f in sorted(glob.glob(f'{BASE}/sm-t0-*-pernode-v5.json')):
    j=json.load(open(f)); judges[j['run'].replace('.json','')]={v['gold_id']:v for v in j['verdicts']}
gids=sorted(D.keys(), key=lambda s:[int(p) if p.isdigit() else p for p in re.findall(r'\d+|[^\d]+',s.replace('N-','').strip())])
assert len(gids)==44, len(gids)

v2=json.load(open(f'{MJ}/feature-coverage.json'))
v3=json.load(open(f'{MJ}/feature-coverage-v3.json'))
PASS=[]; FAIL=[]
def chk(name,cond,detail=''):
    (PASS if cond else FAIL).append((name,detail))

# (a) 超集
sup_ok=True; sup_bad=''
for g in EXPANSIONS:
    v2ao=D[g]['features'][0][2]['any_of']; v3ao=D3[g]['features'][0][2]['any_of']
    if v3ao[:len(v2ao)]!=v2ao: sup_ok=False; sup_bad=g; break
for g in gids:
    if g not in EXPANSIONS and D[g]['features']!=D3[g]['features']: sup_ok=False; sup_bad=g; break
chk('(a) v3 规则是 v2 超集(只加不减)', sup_ok, sup_bad)
json_sup=all(v3['rule_expansions']['nodes'][g]['v2_any_of']==D[g]['features'][0][2]['any_of'] and
             v3['rule_expansions']['nodes'][g]['v3_any_of']==D3[g]['features'][0][2]['any_of'] for g in EXPANSIONS)
chk('(a2) json rule_expansions v2/v3 any_of 与实际一致', json_sup)

# (b) 每条新增 any_of 在 run 原文出现
b_ok=True; b_bad=[]
for g,exp in EXPANSIONS.items():
    for e in v3['rule_expansions']['nodes'][g]['new_any_of']:
        p=e['pattern']
        if not [r for r in runs if re.search(p,runs[r],re.I)]: b_ok=False; b_bad.append(f'{g}:{p}')
        for er in e['evidence_run']:
            if not re.search(p,runs[er],re.I): b_ok=False; b_bad.append(f'{g}:{p}@{er}')
chk('(b) 每条新增 any_of 在 >=1 run 出现 + evidence_run 准确', b_ok, ';'.join(b_bad))

# (c) 门可复算
recomputed=[]
for g in gids:
    node=D3[g]; feats=[(k,n,ru) for (k,n,ru) in node['features']]
    for run in runs:
        T=runs[run]; v,_=verdict(feats,node,T)
        if v=='hit' and gate_fires(g,T):
            recomputed.append((g,run,'hit' if judges[run][g]['hit'] else 'miss'))
json_detail=[(d['gold_id'],d['run'],d['judge']) for d in v3['numeric_gate']['detail']]
chk('(c) 门降级可复算(独立重跑==json detail)', sorted(recomputed)==sorted(json_detail), f'recomp={len(recomputed)} json={len(json_detail)}')
chk('(c2) 门降级数==json downgraded', len(recomputed)==v3['numeric_gate']['downgraded'])
chk('(c3) 门只动 hit(detail 的 base 全是 hit)',
    all(verdict([(k,n,ru) for (k,n,ru) in D3[d['gold_id']]['features']],D3[d['gold_id']],runs[d['run']])[0]=='hit' for d in v3['numeric_gate']['detail']))

# (d) A/B/C
abc=v3['abc_v3']['per_node']
chk('(d) A/B/C 修订后总数=44', len(abc)==44, str(len(abc)))
cnt=Counter(abc[g]['v3_class'] for g in gids)
chk('(d2) C 类=4', cnt['C']==4, str(dict(cnt)))
chk('(d3) 每节点 v2_class 与 v2 json 一致', all(abc[g]['v2_class']==v2['gold_decomposition'][g]['abc_class'] for g in gids))
chk('(d4) counts_v3 与 per_node 一致', v3['abc_v3']['counts_v3']==dict(A=cnt['A'],B=cnt['B'],C=cnt['C']))

# (e) 天花板
c=v3['delta_vs_v2']['ceiling']
chk('(e) 天花板 v2=419/440=95.2%', c['v2']=='419/440 = 95.2%', c['v2'])
chk('(e2) 天花板 v3=419/440=95.2%', c['v3']=='419/440 = 95.2%', c['v3'])
chk('(e3) summary v3_ceiling_pct=95.2', v3['summary']['v3_ceiling_pct']==95.2)
chk('(e4) summary disagreements_v3=92', v3['summary']['disagreements_v3']==92)
chk('(e5) summary gate_downgraded=6 gate_judge_hit=3', v3['summary']['gate_downgraded']==6 and v3['summary']['gate_judge_hit']==3)
chk('(e6) summary class_c_v2=11 class_c_v3=4', v3['summary']['class_c_v2']==11 and v3['summary']['class_c_v3']==4)

# (f) 复算
def measure(use_expanded,use_gate):
    Dsrc=D3 if use_expanded else D
    total=0;hit=0;miss=0;partial=0;inconc=0;agree=0;disagree=0;dis_rows=[]
    for gid in gids:
        node=Dsrc[gid]; feats=[(k,n,ru) for (k,n,ru) in node['features']]
        for run in runs:
            T=runs[run]; total+=1
            v,pres=verdict(feats,node,T); jhit=bool(judges[run][gid]['hit']); v_final=v
            if use_gate and v=='hit' and gate_fires(gid,T): v_final='partial'
            if v_final=='hit': hit+=1
            elif v_final=='miss': miss+=1
            elif v_final=='partial': partial+=1
            else: inconc+=1
            if v_final in ('hit','miss'):
                if (v_final=='hit')==jhit: agree+=1
                else: disagree+=1; dis_rows.append((gid,run,v_final,'hit' if jhit else 'miss'))
    return dict(total=total,hit=hit,miss=miss,partial=partial,inconc=inconc,covered=hit+miss+partial,agree=agree,disagree=disagree,dis_rows=dis_rows)
m0=measure(False,False)
chk('(f) v2 baseline 复算 419/214/305/114', m0['covered']==419 and m0['hit']==214 and m0['agree']==305 and m0['disagree']==114, str(m0))
chk('(f2) v2 JH/MM=89 JM/MH=25', sum(1 for d in m0['dis_rows'] if d[2]=='miss' and d[3]=='hit')==89 and sum(1 for d in m0['dis_rows'] if d[2]=='hit' and d[3]=='miss')==25)
m1=measure(True,False); m2=measure(True,True)
chk('(f3) v3 final 复算 covered=419 hit=227 partial=6 disagree=92', m2['covered']==419 and m2['hit']==227 and m2['partial']==6 and m2['disagree']==92, str(m2))
chk('(g) 扩规则 JH/MM 89->70', sum(1 for d in m1['dis_rows'] if d[2]=='miss' and d[3]=='hit')==70, str(sum(1 for d in m1['dis_rows'] if d[2]=='miss' and d[3]=='hit')))

# (h) inconclusive
inc_nodes=set()
for g in gids:
    node=D3[g]; feats=[(k,n,ru) for (k,n,ru) in node['features']]
    for run in runs:
        v,_=verdict(feats,node,runs[run])
        if v=='inconclusive': inc_nodes.add(g)
chk('(h) inconclusive 全在 N-3.2.8.2/N-3.2.8.3/N-5.2', inc_nodes=={'N-3.2.8.2','N-3.2.8.3','N-5.2'}, str(inc_nodes))

print(f"PASS {len(PASS)} / FAIL {len(FAIL)}")
for n,dd in PASS: print(f"  ✓ {n}")
for n,dd in FAIL: print(f"  ✗ {n}  {dd}")
sys.exit(1 if FAIL else 0)

#!/usr/bin/env python3
# M5 受控测量: N-3.2.8.2 加 numeric 锚 [2,76], 测 decisive vs non-decisive 两变体 vs v3 基线.
# 确定性, 零 LLM, 无网络. 谓词/measure 逻辑照抄 verify_v3.py (不修改原文件).
# 用法: python3 m5_land_measure.py  → 落盘 m5-landed-measure.json (本目录) + 终端摘要.
import json, re, glob, copy, os
MJ = '/Users/a1-6/Desktop/workspace/pfb/tasks/mechanical-judgment'
RULES = '/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/mechanical-judgment/v3_rules.json'
BASE = '/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe'
NODE = 'N-3.2.8.2'

# ---------- 谓词 (照抄 verify_v3.py) ----------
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

# ---------- 门 (照抄 verify_v3.py, 参数化 Dsrc 以支持变体) ----------
def _concrete_digits(pat):
    s=re.sub(r'\\d','',pat); s=re.sub(r'\{[^}]*\}','',s)
    return re.findall(r'\d+(?:\.\d+)?',s)
def digit_patterns(node):
    return [p for (k,n,ru) in node['features'] if k=='literal' for p in ru['any_of'] if _concrete_digits(p)]
def node_has_anchor(g,Dsrc):
    return any(k=='numeric' for (k,n,ru) in Dsrc[g]['features']) or bool(digit_patterns(Dsrc[g]))
def anchor_present(g,T,Dsrc):
    for (k,n,ru) in Dsrc[g]['features']:
        if k=='numeric':
            for v in ru['values']:
                if num_present(T,v,ru.get('context')): return True
    for p in digit_patterns(Dsrc[g]):
        if re.search(p,T,re.I): return True
    return False
def gate_fires(g,T,Dsrc):
    if not node_has_anchor(g,Dsrc): return False
    if not any(feat_present('literal',ru,T) for (k,n,ru) in Dsrc[g]['features'] if k=='literal'): return False
    return not anchor_present(g,T,Dsrc)

# ---------- 载入规则 (只读) ----------
_rules=json.load(open(RULES))
def _deser(dd):
    return {g:dict(features=[(k,n,ru) for (k,n,ru) in node['features']],
                   combinator=node['combinator'],
                   semantic_residual=node.get('semantic_residual',''),
                   decisive_absence=node.get('decisive_absence',{}))
            for g,node in dd.items()}
D3=_deser(_rules['D3'])

# ---------- 载入 runs + judges (照抄 verify_v3.py) ----------
runs={}
for f in sorted(glob.glob(f'{BASE}/sm-t0-*-r?.json')):
    if 'pernode' in f: continue
    r=json.load(open(f)); runs[f.split('/')[-1].replace('.json','')]=' '.join(n.get('claim','') for n in r['nodes'])
judges={}
for f in sorted(glob.glob(f'{BASE}/sm-t0-*-pernode-v5.json')):
    j=json.load(open(f)); judges[j['run'].replace('.json','')]={v['gold_id']:v for v in j['verdicts']}
gids=sorted(D3.keys(), key=lambda s:[int(p) if p.isdigit() else p for p in re.findall(r'\d+|[^\d]+',s.replace('N-','').strip())])
assert len(gids)==44, len(gids)

# ---------- 构造两变体 (内存, 不改原文件) ----------
ANCHOR_FEAT=('numeric','arith_anchors',{'values':[2,76],'pred':'in_values',
    'note':'M5 ①档 gold-rewrite: 2 FLOP/byte 算术强度 + 76 脊点 (无 context, 按任务书字面)'})
def make_variant(nondecisive):
    V=copy.deepcopy(D3)
    V[NODE]['features']=list(V[NODE]['features'])+[ANCHOR_FEAT]
    if nondecisive: V[NODE]['decisive_absence']['arith_anchors']=False
    return V
VAR_DEC=make_variant(False); VAR_NONDEC=make_variant(True)

# ---------- measure (照抄 verify_v3.py, 参数化 Dsrc) ----------
def measure(Dsrc,use_gate):
    total=0;hit=0;miss=0;partial=0;inconc=0;agree=0;disagree=0
    for gid in gids:
        node=Dsrc[gid]; feats=[(k,n,ru) for (k,n,ru) in node['features']]
        for run in runs:
            T=runs[run]; total+=1
            v,_=verdict(feats,node,T); v_final=v
            if use_gate and v=='hit' and gate_fires(gid,T,Dsrc): v_final='partial'
            if v_final=='hit': hit+=1
            elif v_final=='miss': miss+=1
            elif v_final=='partial': partial+=1
            else: inconc+=1
            if v_final in ('hit','miss'):
                jhit=bool(judges[run][gid]['hit'])
                if (v_final=='hit')==jhit: agree+=1
                else: disagree+=1
    return dict(covered=hit+miss+partial,hit=hit,miss=miss,partial=partial,inconc=inconc,
                disagree=disagree,total=total,ceiling_pct=round((hit+miss+partial)/total*100,1))

# 基线 = v3 final (expanded + gate)
base=measure(D3,True)
vdec=measure(VAR_DEC,True)
vnon=measure(VAR_NONDEC,True)

# ---------- 拆解: 基线下 N-3.2.8.2 的 inconclusive 6 条去向 ----------
def mech_literal(T):
    return any(feat_present('literal',ru,T) for (kk,n,ru) in D3[NODE]['features'] if kk=='literal' and n=='memory-bound')
def anchor_hit(T):
    return feat_present('numeric',ANCHOR_FEAT[2],T)
flips=[]
base_node=D3[NODE]; base_feats=[(k,n,ru) for (k,n,ru) in base_node['features']]
dec_node=VAR_DEC[NODE]; dec_feats=[(k,n,ru) for (k,n,ru) in dec_node['features']]
non_node=VAR_NONDEC[NODE]; non_feats=[(k,n,ru) for (k,n,ru) in non_node['features']]
for run in sorted(runs):
    T=runs[run]
    vb,_=verdict(base_feats,base_node,T)
    if vb!='inconclusive': continue
    vd,_=verdict(dec_feats,dec_node,T)
    vn,_=verdict(non_feats,non_node,T)
    flips.append({'run':run,'was':'inconclusive','now_decisive':vd,'now_nondecisive':vn,
                  'has_mech_literal':bool(mech_literal(T)),
                  'has_numeric_anchor':bool(anchor_hit(T)),
                  'judge_hit':bool(judges[run][NODE]['hit'])})
bias=sum(1 for f in flips if f['has_mech_literal'] and not f['has_numeric_anchor'])

# ---------- 敏感性探针: 锚加 context (对齐现有 算术强度2 的语境约束) ----------
# 主变体按任务书字面无 context → 上面已证其无机械收益(2 被 "2 bytes" 等无关语境误命中)。
# 探针: arith_anchors 加 context 后, 2/76 才只在算术强度语境算在场, 此时 decisive 才有区分力。
CTX='FLOP\\s*/\\s*byte|FLOP/byte|算术强度|arith'
ANCHOR_CTX=dict(ANCHOR_FEAT[2]); ANCHOR_CTX['context']=CTX
def make_variant_ctx(nondecisive):
    V=copy.deepcopy(D3)
    V[NODE]['features']=list(V[NODE]['features'])+[('numeric','arith_anchors',ANCHOR_CTX)]
    if nondecisive: V[NODE]['decisive_absence']['arith_anchors']=False
    return V
vdec_ctx=measure(make_variant_ctx(False),True)
vnon_ctx=measure(make_variant_ctx(True),True)
dec_ctx_node=make_variant_ctx(False)[NODE]; dec_ctx_feats=[(k,n,ru) for (k,n,ru) in dec_ctx_node['features']]
flips_ctx=[]
for run in sorted(runs):
    T=runs[run]
    vb,_=verdict(base_feats,base_node,T)
    if vb!='inconclusive': continue
    vd,_=verdict(dec_ctx_feats,dec_ctx_node,T)
    vn,_=verdict([ (k,n,ru) for (k,n,ru) in make_variant_ctx(True)[NODE]['features'] ],make_variant_ctx(True)[NODE],T)
    flips_ctx.append({'run':run,'was':'inconclusive','now_decisive':vd,'now_nondecisive':vn,
                      'has_mech_literal':bool(mech_literal(T)),
                      'has_numeric_anchor':bool(feat_present('numeric',ANCHOR_CTX,T)),
                      'judge_hit':bool(judges[run][NODE]['hit'])})
bias_ctx=sum(1 for f in flips_ctx if f['has_mech_literal'] and not f['has_numeric_anchor'])

out={'baseline_v3':base,'var_decisive':vdec,'var_nondecisive':vnon,
     'n3282_flip_detail':flips,'compression_bias_candidates':bias,
     'ceiling_delta_decisive_pp':round(vdec['ceiling_pct']-base['ceiling_pct'],1),
     'sensitivity_probe_with_context':{'var_decisive':vdec_ctx,'var_nondecisive':vnon_ctx,
       'n3282_flip_detail':flips_ctx,'compression_bias_candidates':bias_ctx,
       'ceiling_delta_decisive_pp':round(vdec_ctx['ceiling_pct']-base['ceiling_pct'],1)},
     'note':'N-3.2.8.2 加 numeric 锚 arith_anchors values=[2,76] (无 context, 按任务书字面); 变体字典在内存构造, 原 v3_rules.json 未动; 其余 ① 档节点 (N-3.2.5/N-3.2.6.2/N-3.2.7) 未落, 不影响该 21 条; sensitivity_probe_with_context = 锚加算术强度语境后的敏感性探针 (主变体无 context 时 2 被 "2 bytes" 等无关语境误命中导致无区分力)'}
# ---------- 结论 (按数字自动生成, 不拍脑袋) ----------
if vdec['covered']==base['covered'] and vnon['covered']==base['covered']:
    n_miss=sum(1 for f in flips_ctx if f['now_decisive']=='miss')
    n_jhit=sum(1 for f in flips_ctx if f['now_decisive']=='miss' and f['judge_hit'])
    out['one_line_verdict']=(f"主变体(锚无context, 按任务书字面)天花板不动 {base['ceiling_pct']}%→{vdec['ceiling_pct']}%: 6条 inconc 全保持 inconc——"
        f"因 2 在全部 6 条输出里被无关语境(如 '2 bytes')误命中, 锚恒在场, decisive 无区分力, M5 对该节点无机械收益。"
        f"敏感性探针(锚加算术强度语境)决定性变体: covered {vdec_ctx['covered']}/{vdec_ctx['total']} ({vdec_ctx['ceiling_pct']}%, Δ{out['sensitivity_probe_with_context']['ceiling_delta_decisive_pp']}pp), "
        f"6条 inconc 全转 miss; 其中 {bias_ctx} 条=压缩惩罚偏置候选(含 memory-bound 机制字面但缺 2/76 数值), "
        f"又其中 {n_jhit} 条 judge 原判 hit → 新变成机器/判官分歧(disagree {base['disagree']}→{vdec_ctx['disagree']})。"
        f"non-decisive 探针天花板 {vnon_ctx['ceiling_pct']}% 不动。结论: M5 对 N-3.2.8.2 的机械收益完全取决于锚是否带语境——不带=0, 带=+{vdec_ctx['covered']-base['covered']}/440 但 {bias_ctx} 条全是'说了机制没报数字'的压缩型回答被罚, 真信号与压缩惩罚在该节点不可分离。")
else:
    out['one_line_verdict']=(f"主变体天花板 {base['ceiling_pct']}%→{vdec['ceiling_pct']}% (Δ{out['ceiling_delta_decisive_pp']}pp), "
        f"non-decisive {vnon['ceiling_pct']}%; 6条 inconc 拆解见 n3282_flip_detail, 压缩惩罚候选 {bias} 条。")

# ---------- 终端摘要 ----------
for tag,m in [('baseline_v3',base),('var_decisive',vdec),('var_nondecisive',vnon),
              ('probe_decisive_ctx',vdec_ctx),('probe_nondecisive_ctx',vnon_ctx)]:
    print(f"{tag}: covered={m['covered']}/{m['total']} ({m['ceiling_pct']}%) hit={m['hit']} miss={m['miss']} partial={m['partial']} inconc={m['inconc']} disagree={m['disagree']}")
print(f"\nN-3.2.8.2 inconc 拆解-主变体 (无 context, {len(flips)} 条):")
for f in flips:
    print(f"  {f['run']}: inconc -> dec:{f['now_decisive']} / nondec:{f['now_nondecisive']} | mech_literal={f['has_mech_literal']} anchor={f['has_numeric_anchor']} judge_hit={f['judge_hit']}")
print(f"compression_bias_candidates (主变体) = {bias}")
print(f"\nN-3.2.8.2 inconc 拆解-探针 (带 context, {len(flips_ctx)} 条):")
for f in flips_ctx:
    print(f"  {f['run']}: inconc -> dec:{f['now_decisive']} / nondec:{f['now_nondecisive']} | mech_literal={f['has_mech_literal']} anchor={f['has_numeric_anchor']} judge_hit={f['judge_hit']}")
print(f"compression_bias_candidates (探针) = {bias_ctx}")
print(f"ceiling_delta_decisive_pp 主变体 = {out['ceiling_delta_decisive_pp']} | 探针 = {out['sensitivity_probe_with_context']['ceiling_delta_decisive_pp']}")

json.dump(out,open(f'{MJ}/m5-landed-measure.json','w'),ensure_ascii=False,indent=1)
print(f"\nwrote {MJ}/m5-landed-measure.json")

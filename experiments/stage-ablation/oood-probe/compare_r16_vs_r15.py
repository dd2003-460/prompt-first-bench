#!/usr/bin/env python3
"""r16 全量 vs r15 对比脚本。
r16 带四个修复: 定义闸门停止态 + g-mech真query + 数据不建节点 + 孤儿修复。
跑完执行: python3 compare_r16_vs_r15.py
输出: 五维对比 + 结构/数据占比 + 孤儿数 + 热学节点数 + 空手节点数。
"""
import json, glob, re, sys
from collections import Counter

def load_tree(ck):
    ns = {}
    for f in glob.glob(ck + '/**/node.json', recursive=True):
        try:
            d = json.load(open(f))
            ns[d['id']] = d
        except Exception:
            pass
    return ns

# 数据节点判据 (与结构视图一致)
DATA_PAT = re.compile(r'(带宽\s*=|带宽为|租赁价格|市场(?:新购|零售|均价|价格)|购置成本|二手|残值|TDP|功耗约为|功耗\s*=|耗时约为|耗时\s*=|利用率约为|利用率\s*=|利用率通常|价格约为|价格 ∈|价格≈|≈ \$|≈\$|∈ \[\$|理论耗时|实测耗时|单流 Decode 速度约为|Decode 速度 ≈|吞吐量约为)')

def classify(ns):
    data, struct = 0, 0
    for d in ns.values():
        if DATA_PAT.search(d['claim']):
            data += 1
        else:
            struct += 1
    return data, struct

def orphans(ns):
    existing = set(ns.keys())
    return [i for i, d in ns.items()
            if not d.get('parent_ids') and int(d['level'][1:]) >= 2]

def empty_hand(ns):
    """查了但空手: source=search 且无 retrieval_sources 且无 evidence 实质内容"""
    eh = []
    for i, d in ns.items():
        if d.get('source') == 'search':
            rs = d.get('retrieval_sources') or []
            ev = (d.get('evidence') or '').strip()
            if not rs and not ev:
                eh.append(i)
    return eh

def thermal_nodes(ns):
    """热学节点分两档 (12-13 D 质疑后修正):
    TDP 是静态规格(功耗上限), 不是热模型——r15 的 11/12 '热学节点' 实为 TCO 分支顺带提 TDP。
    真热模型 = 温度动力学: 散热/降频/温升/热时间常数/热损耗/热设计。
    返回 (真热模型, TDP规格提及) 两组, 对比时分开报。"""
    pat_model = re.compile(r'(散热|热学|降频|热时间常数|温升|热损耗|热设计|热阻|冷却|液冷|风冷)')
    pat_tdp = re.compile(r'TDP')
    model, tdp = [], []
    for i, d in ns.items():
        c = d['claim']
        if pat_model.search(c):
            model.append(i)
        elif pat_tdp.search(c):
            tdp.append(i)
    return model, tdp

def analyze(tag, ck):
    ns = load_tree(ck)
    if not ns:
        print(f"  {tag}: 无数据 ({ck})")
        return None
    data, struct = classify(ns)
    tot = len(ns)
    orc = orphans(ns)
    eh = empty_hand(ns)
    th_model, th_tdp = thermal_nodes(ns)
    lv = Counter(d['level'] for d in ns.values())
    print(f"\n=== {tag} ({ck}) ===")
    print(f"  总节点: {tot}  层级: {dict(sorted(lv.items()))}")
    print(f"  数据节点: {data} ({data/tot:.0%})  结构节点: {struct} ({struct/tot:.0%})")
    print(f"  孤儿根 (L2+无parent): {len(orc)}  {sorted(orc, key=lambda x:int(x[1:]))[:12]}")
    print(f"  空手节点 (search无源无evidence): {len(eh)}  {sorted(eh, key=lambda x:int(x[1:]))[:12]}")
    print(f"  真热模型节点 (散热/降频/温升): {len(th_model)}  {sorted(th_model, key=lambda x:int(x[1:]))[:12]}")
    print(f"  TDP规格提及 (静态参数,非热模型): {len(th_tdp)}")
    return dict(tot=tot, data=data, struct=struct, data_pct=data/tot,
                orphans=len(orc), empty=len(eh), thermal=len(th_model),
                thermal_tdp=len(th_tdp),
                levels=dict(sorted(lv.items())))

if __name__ == '__main__':
    AB = '/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation'
    r15 = analyze('r15 (gate-split, 修复前)', f'{AB}/checkpoints/sm-oood-s4-t0-mech8-gs-sm-r15-r4')
    # r16 全量 checkpoint 名: 跑完后按实际名填 (通常 sm-oood-s4-t0-mech8-gs-sm-r16-rN)
    r16_ck = sys.argv[1] if len(sys.argv) > 1 else None
    if r16_ck:
        r16 = analyze('r16 (gate-split, 四修复)', r16_ck)
        if r15 and r16:
            print("\n=== 五维对比 (r16 - r15) ===")
            print(f"  数据节点占比: {r15['data_pct']:.0%} → {r16['data_pct']:.0%}  (目标: 下降)")
            print(f"  孤儿根:       {r15['orphans']} → {r16['orphans']}  (目标: 0)")
            print(f"  空手节点:     {r15['empty']} → {r16['empty']}  (目标: 下降)")
            print(f"  真热模型节点: {r15['thermal']} → {r16['thermal']}  (目标: >0; TDP提及 {r15['thermal_tdp']}→{r16['thermal_tdp']})")
            print(f"  总节点:       {r15['tot']} → {r16['tot']}")

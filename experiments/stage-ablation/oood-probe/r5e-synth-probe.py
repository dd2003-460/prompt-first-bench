import sys, json, os
sys.path.insert(0, '/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation')
sys.path.insert(0, '/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts')
BASE = '/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe'

def run_one(tag, f):
    d = json.load(open(os.path.join(BASE, f)))
    q, qid = d['question'], d['qid']
    nodes = d['nodes']
    # 复用生产 synthesize_answer, 但跳过 judge/depth(探针只要 answer)
    from s5_state_machine import call_llm
    from s5_pipeline import _perturb
    from collections import defaultdict
    by_lv = defaultdict(list)
    for n in nodes:
        by_lv[n['level']].append(n)
    parts = []
    for lv in sorted(by_lv, key=lambda x: str(x).lstrip('L')):
        seg = '\n'.join(f"{n['id']} ({lv}): {n.get('corrected_claim') or n['claim']}  [status={n.get('status')}; evidence: {(n.get('evidence') or '')[:80]}]" for n in by_lv[lv])
        if len(seg) > 12000:
            seg = seg[:8000] + '\n[...中间省略...]\n' + seg[-4000:]
        p = (f"你是研究员。基于下面第 {lv} 层的已核验事实，回答原问题中该层涉及的部分。"
             f"完整保留推导链+数值/公式（不要只给结论）：每个公式必须展示代入过程和具体数值，"
             f"每个数值结论必须能追溯到它由哪些子事实算出来。每条标来源条目 id，不要重复其他层的内容。\n\n"
             f"【问题】\n{q}\n\n【第 {lv} 层事实】\n{seg}") + _perturb()
        out_l, _ = call_llm(p, max_tokens=4000, temperature=0.7, top_p=0.95, retries=3)
        parts.append(f"=== 第 {lv} 层 ===\n{out_l or '(空)'}")
        print(f'  [synth] {tag} {lv}: {len(by_lv[lv])} 节点, out={len(out_l or "")}c', flush=True)
    merge_p = (f"你是研究员。下面是同一道问题按目录树分层得到的各层完整推导（含公式代入过程和数值链）。"
               f"请把它们合并成一份完整最终答案：覆盖问题全部子问，保留所有具体数值/公式/排序/推导链，"
               f"消除层间重复，最后给一个明确的推荐结论（哪类瓶颈主导）。"
               f"【问题】\n{q}\n\n" + '\n\n'.join(parts)) + _perturb()
    answer, _ = call_llm(merge_p, max_tokens=8000, temperature=0.7, top_p=0.95, retries=3)
    out_f = os.path.join(BASE, f'r5e-synth-{tag}-r1.md')
    open(out_f, 'w').write(answer or '(空)')
    print(f'  [synth] {tag} answer 落盘 {out_f} ({len(answer or "")}c)', flush=True)

run_one('bare', 'sm-t0-bare-r1.json')
run_one('r5e', 'sm-t0-r5e-r1.json')
print('DONE')

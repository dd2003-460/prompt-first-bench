#!/usr/bin/env python3
"""idea53 机械评分器 — 子步 2: GPU 域已有 run 树深度/极限报告.

任务: 用评分器跑 GPU 域已有 run 树, 产出"GPU 题能到什么程度"的机械答案
(score 在哪层饱和 = 树在哪层停止区分质量).

口径 (机械, 不跑新 LLM 实验, 用已有 run 树数据):
  树 = 瓶颈因子分解树 (L1 资源类型 → L4 具体机制).
  每棵树的"可达深度" = 该树实际展开到的最深层级 (L1..L4).
  深层独有信息 H(D|S_at_depth): 表面判断 (仅 workload) 后, 深层判断
  (真实 rate) 的残余熵. 树越深 → 越能拿到 rate 信息 → 残余越少.
  结构得分 = 1 - H(D|S_at_depth)/H(D|S_full) (1=满分/饱和, 0=纯表面).
  饱和点 = 残余≈0 的最浅层 (score 停止区分质量的层).

  子步 1 的 score_trees() 有 bug: 用 n_nodes 当深度代理, 导致 L3 树
  (partial rate) 残余 1.164 > L1 full 0.6999 → 负分 -0.6631 (无意义).
  本脚本改用真实层级 (L1-L4) + 每层 rate 可访问性, 修正该口径.

  每层 rate 可访问性 (GPU 域, 回溯 idea53 理论):
    L1/L2 = 仅 workload 占比 (表面) → H(D|S) = 全量
    L3    = 部分 rate (scalar/bw 可测, 精度 rate 需 L4) → 中间
    L4    = 全 rate (深层=表面) → 0 (饱和)

  树内容质检 (辅助, 非主指标): L4 节点的数值/rate/质询密度,
  判断树是否真的展开到"具体机制"层 (vs 停在抽象层).

用法:
  python3 idea53-scorer-trees.py            # 跑全部树 + 落盘
  python3 idea53-scorer-trees.py --out X    # 指定输出
"""
import json, math, os, re, sys, argparse
from collections import Counter, defaultdict

sys.path.insert(0, '/Users/a1-6/Desktop/workspace/pfb/modules/F-theory/research')
import importlib.util
_spec = importlib.util.spec_from_file_location('common',
    '/Users/a1-6/Desktop/workspace/pfb/modules/F-theory/research/idea53_common.py')
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

# 回溯 idea53-scorer.py 的口径 (SPECS/COMPS/SEED/N)
SEED = 42
N = 40000
COMPS = ['fp4', 'fp16', 'scalar', 'bw']
SPECS = {
    '5090':  {'fp4': 1677., 'fp16': 419., 'scalar': 21760., 'bw': 1792.},
    'T5000': {'fp4': 1035., 'fp16': 258., 'scalar': 2560.,  'bw': 273.},
    '4090':  {'fp4': 57.,   'fp16': 114., 'scalar': 16384., 'bw': 1008.},
    'A100':  {'fp4': 156.,  'fp16': 312., 'scalar': 6912.,  'bw': 2039.},
}
# T5000 口径 (与子步 1 一致)
SPEC = SPECS['T5000']


def sample_workloads(n, seed=SEED):
    import random
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        gv = [rng.gammavariate(1.0, 1.0) for _ in range(4)]
        s = sum(gv)
        out.append({c: v / s for c, v in zip(COMPS, gv)})
    return out


def surface(f):
    return max(COMPS, key=lambda k: f[k])


def deep(spec, f):
    t = {c: f[c] / spec[c] for c in COMPS}
    return max(t, key=t.get)


def H_cond(pairs):
    d = defaultdict(Counter)
    for a, b in pairs:
        d[a][b] += 1
    n = len(pairs)
    h = 0.0
    for cnt in d.values():
        mm = sum(cnt.values())
        for v in cnt.values():
            p = v / mm
            h -= (mm / n) * p * math.log2(p)
    return h


def partial(f):
    """L3: scalar/bw rate 可访问, 精度 rate 未访问(=1)."""
    t = {c: f[c] / SPEC[c] for c in ('scalar', 'bw')}
    t.update({c: f[c] for c in ('fp4', 'fp16')})
    return max(t, key=t.get)


def depth_residual(ws):
    """各深度残余深层独有信息 H(D|S_at_depth)."""
    out = {}
    # L1/L2: 仅 workload (表面)
    pairs_s = [(surface(f), deep(SPEC, f)) for f in ws]
    out[1] = H_cond(pairs_s)
    out[2] = out[1]
    # L3: 部分 rate
    pairs_p = [(partial(f), deep(SPEC, f)) for f in ws]
    out[3] = H_cond(pairs_p)
    # L4: 全 rate (深层=表面)
    out[4] = 0.0
    return out


def l4_quality(nodes):
    """L4 节点内容质检: 数值/rate/质询密度."""
    l4 = [nd for nd in nodes if nd.get('level') == 'L4']
    if not l4:
        return {'l4_nodes': 0, 'numeric': 0, 'rate': 0, 'challenge': 0}
    texts = [m.text_of(nd) for nd in l4]
    n_num = sum(1 for t in texts if re.search(
        r'\d+\.?\d*\s*(GB|TB|MB|GB/s|GBps|tokens?/s|tok/s|B|PFLOPS|TFLOPS|FLOPS|GHz|MHz|W|%|bits?|bytes?)', t))
    n_rate = sum(1 for t in texts if re.search(
        r'(GB/s|tokens?/s|tok/s|PFLOPS|TFLOPS|FLOPS|GHz|MHz|issue|发射|吞吐|带宽|bandwidth|throughput|rate|速率)', t, re.I))
    n_chal = sum(1 for t in texts if '[质询]' in t)
    return {'l4_nodes': len(l4), 'numeric': n_num, 'rate': n_rate, 'challenge': n_chal}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    args = ap.parse_args()

    ws = sample_workloads(N, SEED)
    resid = depth_residual(ws)
    full = resid[1]
    # 结构得分 = 1 - resid/ full
    score_by_depth = {d: round(1 - resid[d] / full, 4) for d in resid}
    # 饱和点: 残余≈0 的最浅层
    sat = None
    for d in (1, 2, 3, 4):
        if resid[d] < 1e-6:
            sat = d
            break

    print('=' * 70)
    print('idea53 机械评分器 — 子步 2: GPU 域 run 树深度/极限报告')
    print('=' * 70)
    print(f'\n[域口径] T5000, full H(D|S)={full:.4f} bits')
    print(f'[各深度] 残余深层独有信息 + 结构得分:')
    for d in sorted(resid):
        print(f'  L{d}: H(D|S)={resid[d]:.4f}  score={score_by_depth[d]:.4f}')
    print(f'[饱和点] L{sat} (score 停止区分质量的层)')

    trees = m.load_trees()
    result = {'domain': 'T5000', 'full_H_D_given_S': round(full, 4),
              'residual_by_depth': {str(k): round(v, 4) for k, v in resid.items()},
              'score_by_depth': score_by_depth, 'saturation_depth': sat,
              'trees': {}}
    for name, ts in trees.items():
        rows = []
        for tid, root, nodes in ts:
            levels = sorted({nd.get('level') for nd in nodes if nd.get('level')},
                            key=lambda x: int(x[1]))
            maxd = int(levels[-1][1]) if levels else 0
            maxd = min(max(1, maxd), 4)
            q = l4_quality(nodes)
            rows.append({'tree': tid, 'max_depth': maxd, 'n_nodes': len(nodes),
                         'residual': round(resid[maxd], 4),
                         'score': score_by_depth[maxd], **q})
        result['trees'][name] = rows
        # 汇总
        depths = Counter(r['max_depth'] for r in rows)
        scores = [r['score'] for r in rows]
        l4_with = sum(1 for r in rows if r['l4_nodes'] > 0)
        print(f'\n[{name}] {len(rows)} 树')
        print(f'  深度分布: ' + ', '.join(f'L{d}={depths[d]}' for d in sorted(depths)))
        print(f'  得分范围: {min(scores):.4f}-{max(scores):.4f} (均值 {sum(scores)/len(scores):.4f})')
        print(f'  有 L4 内容: {l4_with}/{len(rows)} 树')
        # 每深度均值
        by_d = defaultdict(list)
        for r in rows:
            by_d[r['max_depth']].append(r['score'])
        for d in sorted(by_d):
            ss = by_d[d]
            print(f'    L{d}: n={len(ss)} 均分={sum(ss)/len(ss):.4f}')

    out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   'idea53-scorer-trees-result.json')
    with open(out, 'w') as fp:
        json.dump(result, fp, ensure_ascii=False, indent=1)
    print(f'\n[落盘] {out}')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""idea53 机械评分器 (机械层线 #37116ef2 子步 1, 2026-12-01).

把 idea53 理论 (IDEA-INDEX #50/#57, 2026-11-24 转向+成立) 做成一个可跑评分器:
输入 = 分解树/搜索树 + 域 D 定义; 输出 = 可预计算的结构得分 H(D|S) + 负对照 + 深度梯度.

口径 (纯理论闭式, 非 judge 标注, 非 run 树实测 — GOAL.md §0.5 转向):
  树 = 瓶颈因子分解树: L1 资源类型 → L2 精度混合 → L3 微架构组件 → L4 具体机制
  S = 表面判断: 浅层枚举, 假设 rate 全相等 → 瓶颈类 = argmax workload 占比
  D = 深层判断: 真实 rate ratio → 时间占比 t_i = f_i/rate_i, 瓶颈类 = argmax t
  H(D|S) = 深层独有信息 (bits) = 表面判断后深层判断的残余熵
  I(S;D) = H(D) - H(D|S) = 表面判断对深层的预测力
  flip rate = P(S != D) = 浅层枚举判错瓶颈类型的比例
  负对照 (flat control): rate 全相等 → 深层=表面 → H(D|S) 应 = 0 (解转发平凡性/tautology)
  深度梯度: 树越深 (L1→L4) 才拿到 rate 信息, 故 H(D|S) 随"可访问树深度"单调降;
  饱和点 = 深层独有信息不再随深度变化的层 (score 停止区分质量).

验证锚 (复现 = 评分器可信):
  ① D 三例: T5000 50/50→FP16 80% / T5000 70/30→63% / 5090 标量40%+issue砍半→慢40%
  ② 论文两数: flip 0.43-0.56 (4 硬件) / MI H(D|S) 0.71-0.77 bits (4 硬件)
  ③ flat 对照: flip=0.0000, H(D|S)=0.0000
  源: idea53-theory-flip.json / idea53-theory-mi.json (modules/F-theory/research/,
      与 modules/G-think-mechanism/autoresearch-sm/trial/ 同值), 数字回溯 SPECS.

用法:
  python3 idea53-scorer.py            # 复现验证 (锚①②③) + 深度梯度
  python3 idea53-scorer.py --trees    # + 对现有 GPU run 树打结构得分 (子步 2 入口)
"""
import json, math, os, random, sys, argparse
from collections import Counter, defaultdict

SEED = 42
N = 40000
COMPS = ['fp4', 'fp16', 'scalar', 'bw']
# 硬件 spec (rate, 相对速率) — 回溯 idea53-theory-flip.py SPECS
SPECS = {
    '5090':  {'fp4': 1677., 'fp16': 419., 'scalar': 21760., 'bw': 1792.},
    'T5000': {'fp4': 1035., 'fp16': 258., 'scalar': 2560.,  'bw': 273.},
    '4090':  {'fp4': 57.,   'fp16': 114., 'scalar': 16384., 'bw': 1008.},
    'A100':  {'fp4': 156.,  'fp16': 312., 'scalar': 6912.,  'bw': 2039.},
}
FLAT = {c: 1.0 for c in COMPS}  # 负对照: rate 全相等
# 树深度 → 可访问信息: L1 只有 workload 占比 (表面), L4 才有 rate (深层)
DEPTH_INFO = {1: 'surface', 2: 'surface', 3: 'partial', 4: 'deep'}


def sample_workloads(n, seed=SEED):
    """workload 先验 = Dirichlet(1,1,1,1) (GOAL.md §0.5.1 待补: 未建模真实推理偏置)."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        gv = [rng.gammavariate(1.0, 1.0) for _ in range(4)]
        s = sum(gv)
        out.append({c: v / s for c, v in zip(COMPS, gv)})
    return out


def surface(f):
    """浅层枚举: rate 全=1 → 时间∝workload. 返回 (瓶颈类, 时间占比)."""
    c = max(COMPS, key=lambda k: f[k])
    return c, f[c]


def deep(spec, f):
    """深层微架构判断: 真实 rate → 时间占比. 返回 (瓶颈类, 时间占比)."""
    t = {c: f[c] / spec[c] for c in COMPS}
    T = sum(t.values())
    c = max(t, key=t.get)
    return c, t[c] / T


def H(pairs):
    """pairs: list of (a, b) -> H(b) bits."""
    cnt = Counter(b for _, b in pairs)
    n = len(pairs)
    return -sum((v / n) * math.log2(v / n) for v in cnt.values())


def H_cond(pairs, idx_a, idx_b):
    """H(b | a) bits."""
    d = defaultdict(Counter)
    for t in pairs:
        d[t[idx_a]][t[idx_b]] += 1
    n = len(pairs)
    h = 0.0
    for cnt in d.values():
        m = sum(cnt.values())
        for v in cnt.values():
            p = v / m
            h -= (m / n) * p * math.log2(p)
    return h


def score(spec, ws):
    """单硬件结构得分: H(D), H(D|S), I(S;D), flip_rate, mean_time_shift.
    口径 (回溯 idea53-theory-mi.py): S/D 取瓶颈类 (argmax), 非 (类, 占比) 元组."""
    pairs = [(surface(f)[0], deep(spec, f)[0]) for f in ws]
    h_d = H(pairs)
    h_d_given_s = H_cond(pairs, 0, 1)
    i_sd = h_d - h_d_given_s
    flips = sum(1 for a, b in pairs if a != b)
    shifts = sum(abs(deep(spec, f)[1] - surface(f)[1]) for f in ws)
    return {'H_D_bits': round(h_d, 4), 'H_D_given_S_bits': round(h_d_given_s, 4),
            'I_S_D_bits': round(i_sd, 4), 'flip_rate': round(flips / len(ws), 4),
            'mean_time_shift': round(shifts / len(ws), 4)}


def reproduce_anchors():
    """锚①: D 三例复现 (model_ok). 返回 [(case, expect, got, match), ...]."""
    repro = []
    sp = SPECS['T5000']
    _, s1 = deep(sp, {'fp4': .5, 'fp16': .5, 'scalar': 0., 'bw': 0.})
    repro.append(('T5000 50/50', 'FP16 80%', f'{s1:.3f}', abs(s1 - .8) < .03))
    _, s2 = deep(sp, {'fp4': .7, 'fp16': .3, 'scalar': 0., 'bw': 0.})
    repro.append(('T5000 70/30', 'FP16 63%', f'{s2:.3f}', abs(s2 - .63) < .03))
    sp5 = SPECS['5090']; fc = .6
    fs = (2 / 3) * (fc / sp5['fp16']) * sp5['scalar']
    f3 = {'fp4': 0., 'fp16': fc, 'scalar': fs, 'bw': 0.}
    T0 = sum(f3[c] / sp5[c] for c in COMPS)
    ss = (f3['scalar'] / sp5['scalar']) / T0
    sp5h = dict(sp5); sp5h['scalar'] /= 2
    T1 = sum(f3[c] / sp5h[c] for c in COMPS)
    repro.append(('5090 标量40%+issue砍半', '标量40%, 慢40%',
                  f'scal={ss:.3f}, T1/T0={T1 / T0:.3f}',
                  abs(ss - .4) < .02 and abs(T1 / T0 - 1.4) < .02))
    return repro


def depth_gradient(ws, spec=SPECS['T5000']):
    """深度梯度: 深层独有信息 H(D|S) 随树深度 (rate 信息可访问性) 的变化.
    口径: 树越深越能拿到 rate 信息 → 表面判断越接近深层 → 深层独有信息越少.
    L1/L2 = 仅 workload (表面=workload argmax) → H(D|S)=全量
    L3    = 部分 rate (scalar/bw 可测, 精度 rate 需 L4) → H(D|S)=中间
    L4    = 全 rate (表面=深层) → H(D|S)=0 (饱和, score 停止区分质量)
    饱和点 = 从 L4 往回第一个 H(D|S) 仍≈0 的层."""
    out = {}
    for depth, info in DEPTH_INFO.items():
        if info == 'deep':
            out[depth] = {'info': info, 'H_D_given_S_bits': 0.0,
                          'note': 'rate 全可访问, 深层独有信息=0 (饱和)'}
        elif info == 'surface':
            pairs = [(surface(f)[0], deep(spec, f)[0]) for f in ws]
            out[depth] = {'info': info,
                          'H_D_given_S_bits': round(H_cond(pairs, 0, 1), 4),
                          'note': '仅 workload, 深层独有信息=全量'}
        else:
            def partial(f):
                t = {c: f[c] / spec[c] for c in ('scalar', 'bw')}
                t.update({c: f[c] for c in ('fp4', 'fp16')})  # 精度 rate 未访问→=1
                return max(t, key=t.get)
            pairs = [(partial(f), deep(spec, f)[0]) for f in ws]
            out[depth] = {'info': info,
                          'H_D_given_S_bits': round(H_cond(pairs, 0, 1), 4),
                          'note': '部分 rate (scalar/bw), 精度 rate 未访问'}
    sat = None
    for d in (3, 2, 1):
        if out[d]['H_D_given_S_bits'] < 1e-6:
            sat = d
        else:
            break
    return out, sat


def score_trees():
    """子步 2 入口: 对现有 GPU run 树打结构得分.
    树得分 = 该树可达深度 × 域 H(D|S) 的乘积口径: 树越深越能拿到 rate 信息,
    结构得分 = 1 - H(D|S_at_depth)/H(D|S_full) (1=满分, 0=纯表面)."""
    sys.path.insert(0, '/Users/a1-6/Desktop/workspace/pfb/modules/F-theory/research')
    import importlib.util
    spec = importlib.util.spec_from_file_location('common',
        '/Users/a1-6/Desktop/workspace/pfb/modules/F-theory/research/idea53_common.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    trees = m.load_trees()
    ws = sample_workloads(1000)
    # 各深度的残余深层独有信息 (T5000 口径)
    dg, _ = depth_gradient(ws)
    resid_by_depth = {1: dg[1]['H_D_given_S_bits'], 2: dg[2]['H_D_given_S_bits'],
                      3: dg[3]['H_D_given_S_bits'], 4: 0.0}
    full = resid_by_depth[1]
    out = {}
    for name, ts in trees.items():
        rows = []
        for tid, root, nodes in ts:
            levels = sorted({nd.get('level') for nd in nodes if nd.get('level')},
                            key=lambda x: int(x[1]))
            maxd = int(levels[-1][1]) if levels else 0
            maxd = min(max(1, maxd), 4)  # clamp 到 1-4
            resid = resid_by_depth[maxd]
            rows.append({'tree': tid, 'max_depth': maxd, 'n_nodes': len(nodes),
                         'residual_H_D_given_S': round(resid, 4),
                         'structural_score': round(1 - resid / full, 4) if full else 0.0})
        out[name] = rows
    return out, full


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--trees', action='store_true', help='对现有 GPU run 树打结构得分')
    ap.add_argument('--out', default=None, help='JSON 输出路径')
    args = ap.parse_args()

    print('=' * 70)
    print('idea53 机械评分器 — 复现验证')
    print('=' * 70)

    # 锚①: D 三例
    repro = reproduce_anchors()
    ok = all(r[3] for r in repro)
    print(f'\n[锚①] D 三例复现: model_ok={ok}')
    for c, e, g, mm in repro:
        print(f'  {c}: expect={e} got={g} match={mm}')

    # 锚②③: 论文两数 + flat 对照
    ws = sample_workloads(N, SEED)
    per_hw = {g: score(SPECS[g], ws) for g in SPECS}
    per_hw['flat_control'] = score(FLAT, ws)

    print(f'\n[锚②③] 论文两数复现 (flip 0.43-0.56 / MI H(D|S) 0.71-0.77 bits):')
    print(f"{'hw':14} {'H(D)':>6} {'H(D|S)':>8} {'I(S;D)':>7} {'flip':>7} {'shift':>7}")
    for g in list(SPECS) + ['flat_control']:
        a = per_hw[g]
        print(f"{g:14} {a['H_D_bits']:>6} {a['H_D_given_S_bits']:>8} "
              f"{a['I_S_D_bits']:>7} {a['flip_rate']:>7} {a['mean_time_shift']:>7}")

    # 机械判定 (容差 0.005: 论文值 0.43/0.56/0.71/0.77 为 2 位小数舍入)
    flips = [per_hw[g]['flip_rate'] for g in SPECS]
    mis = [per_hw[g]['H_D_given_S_bits'] for g in SPECS]
    flat = per_hw['flat_control']
    TOL = 0.005
    flip_ok = all(0.43 - TOL <= f <= 0.56 + TOL for f in flips)
    mi_ok = all(0.71 - TOL <= m <= 0.77 + TOL for m in mis)
    flat_ok = flat['flip_rate'] < 0.001 and flat['H_D_given_S_bits'] < 0.001
    verdict = (f"flip 范围 {min(flips):.4f}-{max(flips):.4f} (论文 0.43-0.56, 容差±{TOL}) "
               f"{'✓' if flip_ok else '✗'}; "
               f"MI H(D|S) 范围 {min(mis):.4f}-{max(mis):.4f} (论文 0.71-0.77, 容差±{TOL}) "
               f"{'✓' if mi_ok else '✗'}; "
               f"flat 对照 flip={flat['flip_rate']:.4f} H(D|S)={flat['H_D_given_S_bits']:.4f} "
               f"(应=0.0000) {'✓' if flat_ok else '✗'}")
    print(f'\n[判定] {verdict}')

    # 深度梯度
    dg, sat = depth_gradient(ws)
    full = dg[1]['H_D_given_S_bits']
    print(f'\n[深度梯度] 深层独有信息 H(D|S) 随树深度 (T5000 口径, full={full:.4f}):')
    for d in sorted(dg):
        r = dg[d]
        print(f"  L{d} ({r['info']:8s}): H(D|S)={r['H_D_given_S_bits']:.4f}  {r['note']}")
    print(f'  饱和点: L{sat if sat else "无 (L3 仍>0, L4 才饱和)"} (score 停止区分质量的层)')

    result = {'anchors': {'model_ok': ok,
        'reproduce': [{'case': c, 'expect': e, 'got': g, 'match': mm}
                      for c, e, g, mm in repro],
        'flip_range': [min(flips), max(flips)], 'flip_ok': flip_ok,
        'mi_range': [min(mis), max(mis)], 'mi_ok': mi_ok,
        'flat': flat, 'flat_ok': flat_ok},
        'per_hardware': per_hw,
        'depth_gradient': {str(k): v for k, v in dg.items()},
        'saturation_depth': sat}

    if args.trees:
        tree_scores, full = score_trees()
        result['tree_scores'] = tree_scores
        result['full_H_D_given_S'] = round(full, 4)
        print(f'\n[树结构得分] (子步 2 入口, full H(D|S)={full:.4f}):')
        for name, rows in tree_scores.items():
            print(f'  {name}: {len(rows)} 树')
            for r in rows[:3]:
                print(f"    {r['tree'][:40]:40s} depth={r['max_depth']} "
                      f"score={r['structural_score']:.4f} (residual={r['residual_H_D_given_S']:.4f})")
            if len(rows) > 3:
                print(f'    ... +{len(rows)-3} 树')

    out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   'idea53-scorer-result.json')
    with open(out, 'w') as fp:
        json.dump(result, fp, ensure_ascii=False, indent=1)
    print(f'\n[落盘] {out}')
    print(f'\n[总判定] 复现={"成功" if (ok and flip_ok and mi_ok and flat_ok) else "失败"} '
          f'(锚① {ok} / 锚② {flip_ok and mi_ok} / 锚③ {flat_ok})')
    return 0 if (ok and flip_ok and mi_ok and flat_ok) else 1


if __name__ == '__main__':
    sys.exit(main())

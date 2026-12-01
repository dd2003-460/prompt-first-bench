#!/usr/bin/env python3
"""idea53 机械评分器 — 主导机制稳定性第二判据族扫描 (机械层线 #37116ef2 子步 5, 2026-12-02).

目的: 验证 argmax 型域的主导机制 (argmax 贡献最大的机制) 在参数扫描下是否稳定。
与 flip 族判据 (flip ∈ [0.28, 0.71]) 正交: flip 族覆盖翻转型域, 本判据族覆盖
argmax 不翻的域 (如气象域 latent 恒主导).

口径 (与 idea53-scorer-crossdomain.py 同构, 域无关):
  主导机制 m(θ) = D 判断中 argmax 贡献最大的机制 (per-scan-point)
  主导度 dom(θ) = 主导机制的样本占比 (N 个样本中 m 为该机制的比例)
  贡献分布 contrib(θ) = 各机制样本占比 (Counter / N)
  top1-top2 差 gap(θ) = contrib[top1] - contrib[top2]

判据 (预注册, 先写后跑 — idea53-dominant-mechanism-stability-prereg-20261202.md):
  C1 主导机制身份稳定: 扫描 K 点中 m(θ) 身份不变的点占比 ≥ 80%
  C2 主导度带: 稳定点上 dom(θ) ≥ 0.70
  C3 top1-top2 差带: 稳定点上 gap(θ) ≥ 0.10
  域级判定:
    flip 族通过 → 翻转型 (量级可判)
    flip 族不过 + C1∧C2∧C3 全过 → 机制稳定/量级不稳 (降级, 不否决)
    flip 族不过 + 任一不过 → 不稳定 (否决)

域集 (复用子步 3 域定义):
  cyc_D1_S0arm (气象, 主验证): 强度 I ∈ [50, 130] kt, 20 点, N=2000/点
  Q7_storage (交叉验证/负对照): egress 比例 p ∈ [0.2, 1.0], 5 点, N=2000/点
  Q6_network (交叉验证/负对照): s ∈ [200KB, 2MB], 5 点, N=2000/点

负对照 (预注册):
  1. 打乱对照: 气象域机制贡献打乱重配 → C1 应失败 (身份切换 > 50%)
  2. 单机制对照: 1 机制贡献恒 100% → C1/C2/C3 全过 (dom=1.0, gap=1.0)
  3. 平票对照: 2 机制贡献恒 50/50 → C3 应失败 (gap=0 < 0.10)

用法:
  python3 idea53-scorer-dominant-mechanism-scan.py            # 跑三域扫描 + 三负对照
  python3 idea53-scorer-dominant-mechanism-scan.py --out X    # 指定输出
"""
import json, os, random, argparse
from collections import Counter

SEED = 42
N_PER_POINT = 2000


# ---------- 气象域 (cyc_D1_S0arm, 复用子步 3 定义) ----------
# 4 机制: latent / friction / shear / outflow
# 强度 I ~ U[50, 130] kt 调制 friction 权重 (I>100: friction×1.2; I<60: latent×1.3)

CIC_MECH = ['latent', 'friction', 'shear', 'outflow']


def cic_contributions(rng, I):
    """返回 4 机制贡献 dict (给定强度 I)."""
    latent = rng.uniform(50, 70)
    friction = rng.uniform(30, 50)
    shear = rng.uniform(5, 15)
    outflow = rng.uniform(2, 8)
    if I > 100:
        friction *= 1.2
    elif I < 60:
        latent *= 1.3
    return {'latent': latent, 'friction': friction, 'shear': shear, 'outflow': outflow}


def cic_dominant(I, n=N_PER_POINT, seed=SEED):
    """扫描点: 固定强度 I, N 个样本 → 主导机制身份/主导度/贡献分布/gap."""
    rng = random.Random(seed)
    winners = Counter()
    for _ in range(n):
        w = cic_contributions(rng, I)
        winners[max(w, key=w.get)] += 1
    total = sum(winners.values())
    contrib = {m: winners.get(m, 0) / total for m in CIC_MECH}
    ranked = sorted(contrib.items(), key=lambda x: -x[1])
    m = ranked[0][0]
    dom = ranked[0][1]
    gap = ranked[0][1] - ranked[1][1]
    return {'I': I, 'm': m, 'dom': round(dom, 4), 'gap': round(gap, 4),
            'contrib': {k: round(v, 4) for k, v in contrib.items()}}


# ---------- Q7 存储域 (交叉验证/负对照) ----------
# 3 方案: all_flash / layered / cloud
# egress 比例 p: p 比例样本 egress=public, (1-p) 比例 egress=intranet
# 主导机制 = 赢家方案 (argmax 成本最低)

Q7_STORE = {'all_flash': 523, 'layered': 341, 'cloud': 200}
Q7_F_RANGE = (1.2, 1.805)
Q7_EGRESS_PUB = 0.50
Q7_EGRESS_VOL = 600.0
Q7_HOT_FRAC = 0.3
Q7_MECH = ['all_flash', 'layered', 'cloud']


def q7_winner(f, egress):
    cost = {k: v * f for k, v in Q7_STORE.items()}
    if egress == 'public':
        cost['cloud'] += Q7_EGRESS_PUB * Q7_EGRESS_VOL
        cost['layered'] += Q7_EGRESS_PUB * Q7_EGRESS_VOL * Q7_HOT_FRAC
    return min(cost, key=cost.get)


def q7_dominant(p, n=N_PER_POINT, seed=SEED):
    """扫描点: 固定 egress 比例 p, N 个样本 → 主导方案/主导度/贡献分布/gap."""
    rng = random.Random(seed)
    winners = Counter()
    for _ in range(n):
        f = rng.uniform(*Q7_F_RANGE)
        egress = 'public' if rng.random() < p else 'intranet'
        winners[q7_winner(f, egress)] += 1
    total = sum(winners.values())
    contrib = {m: winners.get(m, 0) / total for m in Q7_MECH}
    ranked = sorted(contrib.items(), key=lambda x: -x[1])
    m = ranked[0][0]
    dom = ranked[0][1]
    gap = ranked[0][1] - ranked[1][1]
    return {'p': p, 'm': m, 'dom': round(dom, 4), 'gap': round(gap, 4),
            'contrib': {k: round(v, 4) for k, v in contrib.items()}}


# ---------- Q6 网络域 (交叉验证/负对照) ----------
# 2 方案: cdn / self_built
# s (object size) 扫描: 固定 s, h ~ U[0.85, 0.97]
# 主导机制 = 赢家方案 (成本最低)

Q6_CDN_PER_K = 0.10
Q6_SELF_PER_K = 1.4
Q6_H_RANGE = (0.85, 0.97)
Q6_TRAFFIC_PB = 1.0
Q6_MECH = ['cdn', 'self_built']


def q6_winner(s_bytes, h, traffic_pb):
    cdn_cost = Q6_CDN_PER_K * s_bytes / 1e3
    self_cost = Q6_SELF_PER_K * s_bytes * (1 - h) / 1e3 + 0.3 * traffic_pb
    return 'self_built' if self_cost < cdn_cost else 'cdn'


def q6_dominant(s_bytes, n=N_PER_POINT, seed=SEED):
    """扫描点: 固定 s, N 个样本 (h 随机) → 主导方案/主导度/贡献分布/gap."""
    rng = random.Random(seed)
    winners = Counter()
    for _ in range(n):
        h = rng.uniform(*Q6_H_RANGE)
        winners[q6_winner(s_bytes, h, Q6_TRAFFIC_PB)] += 1
    total = sum(winners.values())
    contrib = {m: winners.get(m, 0) / total for m in Q6_MECH}
    ranked = sorted(contrib.items(), key=lambda x: -x[1])
    m = ranked[0][0]
    dom = ranked[0][1]
    gap = ranked[0][1] - ranked[1][1]
    return {'s_bytes': s_bytes, 'm': m, 'dom': round(dom, 4), 'gap': round(gap, 4),
            'contrib': {k: round(v, 4) for k, v in contrib.items()}}


# ---------- 判据评估 ----------

def evaluate_criteria(points):
    """C1/C2/C3 判据评估 (points: list of per-point dicts)."""
    k = len(points)
    # C1: 主导机制身份不变点占比 ≥ 80%
    mech_counts = Counter(p['m'] for p in points)
    top_mech, top_count = mech_counts.most_common(1)[0]
    c1_ratio = top_count / k
    c1_pass = c1_ratio >= 0.80
    # 稳定点 = m == top_mech 的点
    stable_pts = [p for p in points if p['m'] == top_mech]
    # C2: 稳定点上 dom ≥ 0.70
    c2_pass = all(p['dom'] >= 0.70 for p in stable_pts) if stable_pts else False
    c2_min = min((p['dom'] for p in stable_pts), default=0.0)
    # C3: 稳定点上 gap ≥ 0.10
    c3_pass = all(p['gap'] >= 0.10 for p in stable_pts) if stable_pts else False
    c3_min = min((p['gap'] for p in stable_pts), default=0.0)
    return {
        'K': k, 'top_mech': top_mech, 'top_count': top_count,
        'c1_ratio': round(c1_ratio, 4), 'c1_pass': c1_pass,
        'c2_pass': c2_pass, 'c2_min_dom': round(c2_min, 4),
        'c3_pass': c3_pass, 'c3_min_gap': round(c3_min, 4),
        'all_pass': c1_pass and c2_pass and c3_pass,
        'mech_counts': dict(mech_counts)}


# ---------- 负对照 ----------

def neg_shuffle_cyc(n=N_PER_POINT, seed=SEED):
    """打乱对照: 气象域机制贡献打乱重配 → C1 应失败."""
    rng = random.Random(seed)
    points = []
    # 20 个扫描点 (同气象域 I 网格)
    for i in range(20):
        I = 50 + i * (130 - 50) / 19
        winners = Counter()
        for _ in range(n):
            w = cic_contributions(rng, I)
            # 打乱: 随机分配贡献值给机制
            vals = list(w.values())
            rng.shuffle(vals)
            shuffled = dict(zip(CIC_MECH, vals))
            winners[max(shuffled, key=shuffled.get)] += 1
        total = sum(winners.values())
        contrib = {m: winners.get(m, 0) / total for m in CIC_MECH}
        ranked = sorted(contrib.items(), key=lambda x: -x[1])
        points.append({'I': I, 'm': ranked[0][0], 'dom': round(ranked[0][1], 4),
                       'gap': round(ranked[0][1] - ranked[1][1], 4),
                       'contrib': {k: round(v, 4) for k, v in contrib.items()}})
    return points


def neg_single_mech(n=N_PER_POINT, seed=SEED):
    """单机制对照: 1 机制贡献恒 100% → C1/C2/C3 全过."""
    points = []
    for i in range(5):
        points.append({'idx': i, 'm': 'only', 'dom': 1.0, 'gap': 1.0,
                       'contrib': {'only': 1.0}})
    return points


def neg_tie(n=N_PER_POINT, seed=SEED):
    """平票对照: 2 机制贡献恒 50/50 → C3 应失败 (gap=0)."""
    points = []
    for i in range(5):
        points.append({'idx': i, 'm': 'A', 'dom': 0.5, 'gap': 0.0,
                       'contrib': {'A': 0.5, 'B': 0.5}})
    return points


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    args = ap.parse_args()

    print('=' * 70)
    print('idea53 主导机制稳定性第二判据族 — 参数扫描')
    print('=' * 70)

    result = {'seed': SEED, 'n_per_point': N_PER_POINT,
              'pre_registered_criteria': {
                  'C1_identity_stable': '≥80% 扫描点主导机制身份不变',
                  'C2_dominance_band': '稳定点上 dom ≥ 0.70',
                  'C3_gap_band': '稳定点上 gap ≥ 0.10',
                  'domain_verdict': 'flip不过 + C1∧C2∧C3全过 → 机制稳定/量级不稳 (降级)',
                  'note': '先写后跑, 不事后调 (预注册 idea53-dominant-mechanism-stability-prereg-20261202.md)'},
              'domains': {}, 'neg_controls': {}}

    # --- 气象域 (主验证): I ∈ [50, 130], 20 点 ---
    print('\n[cyc_D1_S0arm] 强度 I 扫描 (20 点)')
    cyc_points = []
    for i in range(20):
        I = 50 + i * (130 - 50) / 19
        pt = cic_dominant(I)
        cyc_points.append(pt)
        print(f"  I={I:6.2f}  m={pt['m']:8s}  dom={pt['dom']:.4f}  gap={pt['gap']:.4f}")
    cyc_crit = evaluate_criteria(cyc_points)
    result['domains']['cyc_D1_S0arm'] = {'points': cyc_points, 'criteria': cyc_crit}
    print(f"  C1={cyc_crit['c1_pass']} (ratio={cyc_crit['c1_ratio']:.2f}, top={cyc_crit['top_mech']})  "
          f"C2={cyc_crit['c2_pass']} (min_dom={cyc_crit['c2_min_dom']:.4f})  "
          f"C3={cyc_crit['c3_pass']} (min_gap={cyc_crit['c3_min_gap']:.4f})  "
          f"全过={cyc_crit['all_pass']}")

    # --- Q7 存储域 (交叉验证/负对照): p ∈ [0.2, 1.0], 5 点 ---
    print('\n[Q7_storage] egress 比例 p 扫描 (5 点, 负对照)')
    q7_points = []
    for p in [0.2, 0.4, 0.6, 0.8, 1.0]:
        pt = q7_dominant(p)
        q7_points.append(pt)
        print(f"  p={p:.1f}  m={pt['m']:10s}  dom={pt['dom']:.4f}  gap={pt['gap']:.4f}")
    q7_crit = evaluate_criteria(q7_points)
    result['domains']['Q7_storage'] = {'points': q7_points, 'criteria': q7_crit}
    print(f"  C1={q7_crit['c1_pass']} (ratio={q7_crit['c1_ratio']:.2f}, top={q7_crit['top_mech']})  "
          f"C2={q7_crit['c2_pass']}  C3={q7_crit['c3_pass']}  全过={q7_crit['all_pass']}")

    # --- Q6 网络域 (交叉验证/负对照): s ∈ [200KB, 2MB], 5 点 ---
    print('\n[Q6_network] s 扫描 (5 点, 负对照)')
    q6_points = []
    for s in [200e3, 600e3, 1.0e6, 1.4e6, 2.0e6]:
        pt = q6_dominant(s)
        q6_points.append(pt)
        print(f"  s={pt['s_bytes']:8.0f}  m={pt['m']:10s}  dom={pt['dom']:.4f}  gap={pt['gap']:.4f}")
    q6_crit = evaluate_criteria(q6_points)
    result['domains']['Q6_network'] = {'points': q6_points, 'criteria': q6_crit}
    print(f"  C1={q6_crit['c1_pass']} (ratio={q6_crit['c1_ratio']:.2f}, top={q6_crit['top_mech']})  "
          f"C2={q6_crit['c2_pass']}  C3={q6_crit['c3_pass']}  全过={q6_crit['all_pass']}")

    # --- 负对照 ---
    print('\n[负对照 1: 打乱] 气象域机制贡献打乱 → C1 应失败')
    neg1_pts = neg_shuffle_cyc()
    neg1_crit = evaluate_criteria(neg1_pts)
    result['neg_controls']['shuffle_cyc'] = {'points': neg1_pts, 'criteria': neg1_crit,
                                             'expect': 'C1 失败 (身份切换 > 50%)',
                                             'actual_c1_pass': neg1_crit['c1_pass']}
    print(f"  C1={neg1_crit['c1_pass']} (ratio={neg1_crit['c1_ratio']:.2f})  "
          f"预期失败={'✓' if not neg1_crit['c1_pass'] else '✗'}")

    print('\n[负对照 2: 单机制] 1 机制恒 100% → C1/C2/C3 全过')
    neg2_pts = neg_single_mech()
    neg2_crit = evaluate_criteria(neg2_pts)
    result['neg_controls']['single_mech'] = {'points': neg2_pts, 'criteria': neg2_crit,
                                             'expect': 'C1/C2/C3 全过',
                                             'actual_all_pass': neg2_crit['all_pass']}
    print(f"  全过={neg2_crit['all_pass']}  预期全过={'✓' if neg2_crit['all_pass'] else '✗'}")

    print('\n[负对照 3: 平票] 2 机制恒 50/50 → C3 应失败')
    neg3_pts = neg_tie()
    neg3_crit = evaluate_criteria(neg3_pts)
    result['neg_controls']['tie_50_50'] = {'points': neg3_pts, 'criteria': neg3_crit,
                                           'expect': 'C3 失败 (gap=0 < 0.10)',
                                           'actual_c3_pass': neg3_crit['c3_pass']}
    print(f"  C3={neg3_crit['c3_pass']}  预期失败={'✓' if not neg3_crit['c3_pass'] else '✗'}")

    # --- 总判 ---
    cyc_all = result['domains']['cyc_D1_S0arm']['criteria']['all_pass']
    q7_all = result['domains']['Q7_storage']['criteria']['all_pass']
    q6_all = result['domains']['Q6_network']['criteria']['all_pass']
    result['verdict'] = {
        'cyc_D1_S0arm': ('机制稳定/量级不稳 (降级通过)' if cyc_all
                         else '不稳定 (否决)') + ' [效度降级: D 骨架=S0 arm 非一手 gold]',
        'Q7_storage': ('机制稳定 (与 flip 族交叉验证)' if q7_all
                       else '翻转型 (C1 不过, 符合预期, 由 flip 族覆盖)'),
        'Q6_network': ('机制稳定 (与 flip 族交叉验证)' if q6_all
                       else '翻转型 (C1 不过, 符合预期, 由 flip 族覆盖)'),
        'note': '气象域不计入三域总判 (效度降级), 单独段; Q7/Q6 为负对照 (验证稳定性族不误判翻转型域)'}
    print(f"\n[总判] 气象: {result['verdict']['cyc_D1_S0arm']}")
    print(f"[总判] Q7: {result['verdict']['Q7_storage']}")
    print(f"[总判] Q6: {result['verdict']['Q6_network']}")

    out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   'idea53-dominant-mechanism-scan-result.json')
    with open(out, 'w') as fp:
        json.dump(result, fp, ensure_ascii=False, indent=1)
        fp.write('\n')
    print(f'\n[落盘] {out}')
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())

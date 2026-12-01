#!/usr/bin/env python3
"""idea53 机械评分器 — 子步 B: Q7 egress 占比敏感性扫描 (机械层线 #37116ef2, 2026-12-01).

目的: 闭合 Q7 判定 — Q7 flip 0.2382 差带下界 0.042 (子步 3), 归因 egress 离散开关
(public/intranet 二元) 稀释。本脚本扫 egress public 占比 p, 回答: Q7 是"接近通过"
(存在 p 使 flip 入带) 还是"结构性不入带" (全 p 不入带)。

口径 (与 idea53-scorer-crossdomain.py Q7 域同构, 只改 egress 采样):
  S = 表面判断: f=1.0, egress=intranet → 中性 → layered (与子步 3 一致)
  D = 深层判断: f ~ U[1.2, 1.805], egress ~ Bernoulli(p) (public 概率 = p)
  flip rate = P(S != D)
  H(D) = D 的边缘熵 (跨域 S 为无参常量, H(D|S) 退化为 H(D), I(S;D)=0 结构性,
    裁决 4b3de62e; 本脚本输出同口径标注 H_D_given_S_degenerate=true)
  判据带 (与子步 3 一致, 不变): flip ∈ [0.28, 0.71]

预注册 (先写后跑, 不事后调 — Lead 裁决 b887d773):
  扫描网格: p ∈ {0.2, 0.4, 0.6, 0.8, 1.0} (5 档, 子步 3 的 p=0.5 为参照点不重跑)
  N=40000, seed=42 (与子步 3 一致)
  判据带: flip ∈ [0.28, 0.71] (不变)
  判定标准:
    存在档位使 flip 入带 → Q7 判"条件通过 (egress 占比敏感)", 记录入带档位区间
    全档位不入带 → Q7 判"结构性不入带", 归因 egress 离散开关稀释,
      Q7 移出总判 (与气象同等待遇: 单独段+效度标注)

用法:
  python3 idea53-scorer-q7-egress-scan.py            # 跑 5 档扫描
  python3 idea53-scorer-q7-egress-scan.py --out X    # 指定输出
"""
import json, math, os, random, argparse
from collections import Counter

SEED = 42
N = 40000

# 预注册扫描网格 (先写后跑)
P_GRID = [0.2, 0.4, 0.6, 0.8, 1.0]
FLIP_BAND = (0.28, 0.71)


# ---------- Q7 域参数 (与 idea53-scorer-crossdomain.py 完全一致) ----------

Q7_STORE = {'all_flash': 523, 'layered': 341, 'cloud': 200}  # ¥/月 存储基线
Q7_F_RANGE = (1.2, 1.805)   # 容量放大因子区间 (gold 1.805)
Q7_EGRESS_PUB = 0.50        # ¥/GB (public)
Q7_EGRESS_VOL = 600.0       # GB/月 出流量
Q7_HOT_FRAC = 0.3           # layered 热数据占比 (受 egress 影响)


def q7_winner(f, egress):
    cost = {k: v * f for k, v in Q7_STORE.items()}
    if egress == 'public':
        cost['cloud'] += Q7_EGRESS_PUB * Q7_EGRESS_VOL
        cost['layered'] += Q7_EGRESS_PUB * Q7_EGRESS_VOL * Q7_HOT_FRAC
    return min(cost, key=cost.get)


def q7_surface():
    return q7_winner(1.0, 'intranet')  # 中性 → layered


def q7_deep(rng, p):
    return q7_winner(rng.uniform(*Q7_F_RANGE),
                     'public' if rng.random() < p else 'intranet')


def H(pairs):
    """pairs: list of (a, b) -> H(b) bits."""
    cnt = Counter(b for _, b in pairs)
    n = len(pairs)
    return -sum((v / n) * math.log2(v / n) for v in cnt.values())


def flip_rate(pairs):
    return sum(1 for a, b in pairs if a != b) / len(pairs)


def score_pairs(pairs):
    h_d = H(pairs)
    # 跨域 S 为无参常量 → H(D|S) 退化为 H(D), I(S;D)=0 结构性 (裁决 4b3de62e)
    return {'H_D_bits': round(h_d, 4), 'H_D_given_S_bits': round(h_d, 4),
            'H_D_given_S_degenerate': True,
            'I_S_D_bits': 0.0,
            'flip_rate': round(flip_rate(pairs), 4)}


def run_p(p, n=N, seed=SEED):
    rng = random.Random(seed)
    s = q7_surface()
    pairs = [(s, q7_deep(rng, p)) for _ in range(n)]
    return score_pairs(pairs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    args = ap.parse_args()

    print('=' * 70)
    print('idea53 子步 B — Q7 egress 占比敏感性扫描 (p ∈ %s, N=%d, seed=%d)'
          % (P_GRID, N, SEED))
    print('=' * 70)

    result = {
        'seed': SEED, 'n': N,
        'pre_registered_criteria': {
            'p_grid': P_GRID,
            'flip_band': list(FLIP_BAND),
            'n_seed': '与子步 3 一致 (N=40000, seed=42)',
            'note': '先写后跑, 不事后调 (Lead 裁决 b887d773)',
            'label_correction_4b3de62e': "S 为无参常量 (per-domain 固定中性判断), 条件熵 H(D|S) 退化为边缘熵 H(D), I(S;D)=0 是数学必然 (S 无熵) 不是测量结果。原 'H_D_given_S_bits' 字段数值本身有效, 标签改标 H_D; H 带判据量的是 H(D) 非 H(D|S)。",
            'decision_rule': '存在档位 flip 入带 → Q7 条件通过 (egress 占比敏感), 记录入带档位区间; 全档位不入带 → Q7 结构性不入带, 归因 egress 离散开关稀释, Q7 移出总判 (单独段+效度标注)'
        },
        'reference_substep3': {'p': 0.5, 'flip_rate': 0.2382,
                               'note': '子步 3 已跑 (commit e532cc597), 不重跑, 仅参照'},
        'scan': {},
    }

    in_band = []
    for p in P_GRID:
        sc = run_p(p)
        ok = FLIP_BAND[0] <= sc['flip_rate'] <= FLIP_BAND[1]
        result['scan'][f'p={p}'] = {'H_D_bits': sc['H_D_bits'],
                                    'H_D_given_S_bits': sc['H_D_given_S_bits'],
                                    'H_D_given_S_degenerate': True,
                                    'I_S_D_bits': 0.0,
                                    'flip_rate': sc['flip_rate'],
                                    'flip_ok': ok}
        if ok:
            in_band.append(p)
        print(f"  p={p}:  flip={sc['flip_rate']:.4f}  H(D)={sc['H_D_bits']:.4f}  "
              f"入带[0.28,0.71]={'✓' if ok else '✗'}")

    if in_band:
        verdict = ('条件通过 (egress 占比敏感): 入带档位 p ∈ %s' % in_band)
    else:
        verdict = ('结构性不入带: 全档位 (p ∈ %s) flip 均 < 0.28 下界, 归因 egress 离散开关稀释; '
                   'Q7 移出总判 (单独段+效度标注, 与气象同等待遇)' % P_GRID)
    result['verdict'] = {
        'Q7': verdict,
        'in_band_p': in_band,
        'note': '判定标准 = 预注册 decision_rule (先写后跑)',
    }
    print(f"\n[判定] {verdict}")

    out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   'idea53-q7-egress-scan-result.json')
    with open(out, 'w') as fp:
        json.dump(result, fp, ensure_ascii=False, indent=1)
        fp.write('\n')
    print(f'\n[落盘] {out}')
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())

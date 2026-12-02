#!/usr/bin/env python3
"""
idea53 GPU 域 Q_A 域内深度/极限探测（2026-12-02, worker）

预注册：idea53-tree-score-gpu-deepdive-prereg-20261202.md（commit 92574cbbb 在先）
定位声明：idea53-tree-score-positioning-20261202.md（commit 90f1102ae）

产出：
1. D1 Q_A 分布形态（mean/median/stdev/min/max/IQR + 按组）
2. D2 组间 Q_A 均值差（描述性）
3. D3 节点级 flip 机制（level 分布 + 量级档位对，描述性）
4. D4 Q_A 与树结构参数关系（Spearman ρ + 按组，描述性）

数据源：batch2 结果 JSON（tree_scores）+ 重新跑 compute_qa 提取逐节点 flip 明细。
"""

import json
import re
import sys
import os
import glob
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ============================================================
# 0. 复用批 2 基础设施
# ============================================================
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import importlib.util
_spec_b2 = importlib.util.spec_from_file_location(
    'b2', str(BASE / 'idea53-tree-score-validity-batch2.py'))
b2 = importlib.util.module_from_spec(_spec_b2)
_spec_b2.loader.exec_module(b2)

compute_qa = b2.compute_qa
load_trees_dedup = b2.load_trees_dedup
_level_num = b2._level_num
_max_depth = b2._max_depth
_node_flip = b2._node_flip
_precompute_node_cache = b2._precompute_node_cache
_find_surface_cached = b2._find_surface_cached
_magnitude_band = b2._magnitude_band
to_base = b2.to_base
UNIT_DIM = b2.UNIT_DIM


def _spearman_rho(x: List[float], y: List[float]) -> Optional[float]:
    """Spearman rank correlation. Returns None if n<3 or zero variance."""
    n = len(x)
    if n < 3 or len(y) != n:
        return None
    if len(set(x)) < 2 or len(set(y)) < 2:
        return None
    def rank(vals):
        sorted_idx = sorted(range(n), key=lambda i: vals[i])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vals[sorted_idx[j + 1]] == vals[sorted_idx[i]]:
                j += 1
            avg_rank = (i + j) / 2.0 + 1
            for k in range(i, j + 1):
                ranks[sorted_idx[k]] = avg_rank
            i = j + 1
        return ranks
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx) ** 0.5
    vy = sum((b - my) ** 2 for b in ry) ** 0.5
    if vx == 0 or vy == 0:
        return None
    return cov / (vx * vy)


def _content_signature(nodes) -> str:
    """内容签名：(id, level, claim 前 200 字) 排序后哈希。用于组 ③ 40 run → 1 唯一树去重。"""
    import hashlib
    items = sorted(
        (str(nd.get('id')), str(nd.get('level')), (nd.get('claim') or '')[:200])
        for nd in nodes
    )
    return hashlib.md5(
        json.dumps(items, ensure_ascii=False).encode()
    ).hexdigest()[:12]


def _dedup_by_content(trees: Dict[str, list]) -> Dict[str, list]:
    """
    组 ③ stage-ablation：40 run 同树不同 id（load_trees_dedup 按 id 去重不合并）。
    按内容签名合并为 1 棵唯一树（取首个 id）。预注册 §2 口径：③ 40→1，合计 31。
    其他组不动。
    """
    stage_key = '③stage-ablation GPU域(L1-L5)'
    if stage_key not in trees:
        return trees
    by_sig = {}
    for tree_id, root, nodes in trees[stage_key]:
        sig = _content_signature(nodes)
        if sig not in by_sig:
            by_sig[sig] = (tree_id, root, nodes)
    trees[stage_key] = sorted(by_sig.values(), key=lambda x: x[0])
    return trees


def main():
    print("=" * 60)
    print("idea53 GPU 域 Q_A 域内深度/极限探测")
    print("=" * 60)

    # 1. 加载树（去重口径，同 batch2 + 组 ③ 内容去重 40→1）
    print("\n[1] 加载树（Lead 5ab85248 去重口径 + 组 ③ 内容去重）")
    trees = load_trees_dedup()
    trees = _dedup_by_content(trees)
    all_trees = []
    for group, tl in trees.items():
        for tree_id, root, nodes in tl:
            all_trees.append((group, tree_id, root, nodes))
        print(f"  {group}: {len(tl)} 树")
    print(f"  合计: {len(all_trees)} 唯一树")

    # 2. 每树 Q_A + 逐节点 flip 明细
    print("\n[2] 每树 Q_A + 逐节点 flip 明细")
    tree_data = []
    for group, tree_id, root, nodes in all_trees:
        qa = compute_qa(nodes, rule='main')
        md = _max_depth(nodes)
        # 逐节点 flip 明细（含 level + 量级档位）
        cache = _precompute_node_cache(nodes)
        flip_details = []
        for nd in nodes:
            nid = nd.get('id')
            if not nid or nid not in cache:
                continue
            d_vals = cache[nid]['vals']
            if not d_vals:
                continue
            surface_id = _find_surface_cached(nid, cache, 'main')
            if surface_id is None:
                continue
            s_vals = cache[surface_id]['vals']
            flip = _node_flip(s_vals, d_vals)
            if flip is None:
                continue
            # 量级档位
            d_bands = set()
            for v, u in d_vals:
                bv = to_base(v, u)
                if bv is not None:
                    d_bands.add(_magnitude_band(bv))
            s_bands = set()
            for v, u in s_vals:
                bv = to_base(v, u)
                if bv is not None:
                    s_bands.add(_magnitude_band(bv))
            flip_details.append({
                'node_id': nid,
                'surface_id': surface_id,
                'flip': flip,
                'level': _level_num(nd),
                'd_bands': sorted(d_bands),
                's_bands': sorted(s_bands),
            })
        tree_data.append({
            'group': group,
            'tree_id': tree_id,
            'n_nodes': len(nodes),
            'max_depth': md,
            'q_a': qa['q_a'],
            'n_flip': qa['n_flip'],
            'n_judgeable': qa['n_judgeable'],
            'insufficient': qa['insufficient'],
            'flip_details': flip_details,
        })
        print(f"  [{group[:2]}] {tree_id[:34]:34s} md={md} "
              f"Q_A={qa['q_a']:.3f}({qa['n_flip']}/{qa['n_judgeable']}) "
              f"flip_nodes={len(flip_details)}")

    # 3. D1 Q_A 分布形态
    print("\n[3] D1 Q_A 分布形态")
    # 排除退化树（n_judgeable < 5）
    valid = [t for t in tree_data if not t['insufficient']]
    degenerate = [t for t in tree_data if t['insufficient']]
    qas = [t['q_a'] for t in valid]
    d1 = {
        'n_valid': len(valid),
        'n_degenerate': len(degenerate),
        'degenerate_ids': [t['tree_id'] for t in degenerate],
        'q_a_mean': round(statistics.mean(qas), 4) if qas else None,
        'q_a_median': round(statistics.median(qas), 4) if qas else None,
        'q_a_stdev': round(statistics.stdev(qas), 4) if len(qas) > 1 else 0.0,
        'q_a_min': min(qas) if qas else None,
        'q_a_max': max(qas) if qas else None,
    }
    if len(qas) >= 4:
        sorted_qas = sorted(qas)
        n = len(sorted_qas)
        q1_idx = (n - 1) * 0.25
        q3_idx = (n - 1) * 0.75
        q1 = sorted_qas[int(q1_idx)]
        q3 = sorted_qas[int(q3_idx)]
        d1['q_a_iqr'] = round(q3 - q1, 4)
    # 偏度 / 峰度（描述性）
    if len(qas) >= 3:
        m = statistics.mean(qas)
        s = statistics.stdev(qas)
        if s > 0:
            skew = sum(((x - m) / s) ** 3 for x in qas) / len(qas)
            kurt = sum(((x - m) / s) ** 4 for x in qas) / len(qas) - 3
            d1['q_a_skewness'] = round(skew, 4)
            d1['q_a_kurtosis'] = round(kurt, 4)
    # 按组
    by_group = defaultdict(list)
    for t in valid:
        by_group[t['group']].append(t['q_a'])
    d1['by_group'] = {}
    for g, vals in sorted(by_group.items()):
        d1['by_group'][g] = {
            'n': len(vals),
            'mean': round(statistics.mean(vals), 4),
            'stdev': round(statistics.stdev(vals), 4) if len(vals) > 1 else 0.0,
            'min': min(vals),
            'max': max(vals),
        }
    # D1 判据：stdev > 0 且 min < 0.5 < max
    d1_pass = (d1['q_a_stdev'] > 0 and
               d1['q_a_min'] is not None and d1['q_a_max'] is not None and
               d1['q_a_min'] < 0.5 < d1['q_a_max'])
    d1['pass'] = d1_pass
    print(f"  有效树: {d1['n_valid']}, 退化树: {d1['n_degenerate']}")
    print(f"  Q_A: mean={d1['q_a_mean']} median={d1['q_a_median']} "
          f"stdev={d1['q_a_stdev']} min={d1['q_a_min']} max={d1['q_a_max']}")
    if 'q_a_iqr' in d1:
        print(f"  IQR={d1['q_a_iqr']} skew={d1.get('q_a_skewness')} kurt={d1.get('q_a_kurtosis')}")
    for g, info in d1['by_group'].items():
        print(f"    {g}: n={info['n']} mean={info['mean']} stdev={info['stdev']}")
    print(f"  D1 判据: {'PASS' if d1_pass else 'FAIL'} (stdev>0 且 min<0.5<max)")

    # 4. D2 组间 Q_A 均值差（描述性）
    print("\n[4] D2 组间 Q_A 均值差（描述性）")
    d2 = {}
    groups = sorted(by_group.keys())
    if len(groups) >= 2:
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                g1, g2 = groups[i], groups[j]
                m1 = statistics.mean(by_group[g1])
                m2 = statistics.mean(by_group[g2])
                diff = m1 - m2
                d2[f"{g1} vs {g2}"] = {
                    'mean_1': round(m1, 4), 'mean_2': round(m2, 4),
                    'diff': round(diff, 4),
                    'n_1': len(by_group[g1]), 'n_2': len(by_group[g2]),
                }
                print(f"  {g1} vs {g2}: {m1:.4f} vs {m2:.4f} (diff={diff:+.4f})")
    else:
        print("  组数 < 2，跳过")
    d2_pass = any(abs(v['diff']) > 0.05 for v in d2.values()) if d2 else False
    d2['any_diff_gt_0.05'] = d2_pass
    print(f"  任一组合差 > 0.05: {d2_pass}（描述性，不判 PASS/FAIL）")

    # 5. D3 节点级 flip 机制（描述性）
    print("\n[5] D3 节点级 flip 机制（描述性）")
    # 5a. flip 节点 level 分布 vs 全节点 level 分布
    all_levels = []
    flip_levels = []
    for t in valid:
        for fd in t['flip_details']:
            all_levels.append(fd['level'])
            if fd['flip']:
                flip_levels.append(fd['level'])
    # 全节点 level 分布（含无数值节点）
    all_node_levels = []
    for t in valid:
        for fd in t['flip_details']:
            pass  # flip_details 只有含数值且可判对的节点
    # 用 flip_details 的 level 作为"可判对节点"的 level 分布
    judgeable_levels = Counter(all_levels)
    flip_level_counter = Counter(flip_levels)
    d3 = {
        'n_judgeable_nodes': len(all_levels),
        'n_flip_nodes': len(flip_levels),
        'judgeable_level_dist': dict(sorted(judgeable_levels.items())),
        'flip_level_dist': dict(sorted(flip_level_counter.items())),
    }
    # flip 率按 level
    d3['flip_rate_by_level'] = {}
    for lv in sorted(judgeable_levels.keys()):
        n_j = judgeable_levels[lv]
        n_f = flip_level_counter.get(lv, 0)
        d3['flip_rate_by_level'][lv] = {
            'n_judgeable': n_j, 'n_flip': n_f,
            'flip_rate': round(n_f / n_j, 4) if n_j > 0 else None,
        }
        print(f"    level {lv}: flip {n_f}/{n_j} = {n_f/n_j:.3f}" if n_j > 0 else f"    level {lv}: n=0")
    # 5b. flip 量级档位对
    band_pairs = Counter()
    for t in valid:
        for fd in t['flip_details']:
            if fd['flip']:
                for sb in fd['s_bands']:
                    for db in fd['d_bands']:
                        band_pairs[(sb, db)] += 1
    d3['flip_band_pairs'] = {f"S={k[0]} D={k[1]}": v for k, v in band_pairs.most_common(20)}
    print(f"  flip 量级档位对 (top 10):")
    for k, v in list(d3['flip_band_pairs'].items())[:10]:
        print(f"    {k}: {v}")
    # 5c. 组间 flip 机制差异
    d3['by_group_flip_rate'] = {}
    for t in valid:
        g = t['group']
        if g not in d3['by_group_flip_rate']:
            d3['by_group_flip_rate'][g] = {'n_flip': 0, 'n_judgeable': 0}
        d3['by_group_flip_rate'][g]['n_flip'] += t['n_flip']
        d3['by_group_flip_rate'][g]['n_judgeable'] += t['n_judgeable']
    for g, info in d3['by_group_flip_rate'].items():
        info['flip_rate'] = round(info['n_flip'] / info['n_judgeable'], 4) if info['n_judgeable'] > 0 else None
        print(f"    {g}: flip {info['n_flip']}/{info['n_judgeable']} = {info['flip_rate']}")
    # D3 描述性判据：flip level 分布与全节点 level 分布 Spearman ρ
    if len(set(all_levels)) >= 3:
        levels_sorted = sorted(set(all_levels))
        all_dist = [judgeable_levels.get(lv, 0) for lv in levels_sorted]
        flip_dist = [flip_level_counter.get(lv, 0) for lv in levels_sorted]
        rho_level = _spearman_rho(all_dist, flip_dist)
        d3['spearman_rho_level_dist'] = round(rho_level, 4) if rho_level is not None else None
        print(f"  flip level 分布 vs 可判对 level 分布 Spearman ρ = {d3['spearman_rho_level_dist']}")
    else:
        d3['spearman_rho_level_dist'] = None
        print("  level 种类 < 3，跳过 Spearman")
    d3['descriptive'] = True
    print(f"  D3 描述性（不判 PASS/FAIL）")

    # 6. D4 Q_A 与树结构参数关系（描述性）
    print("\n[6] D4 Q_A 与树结构参数关系（描述性）")
    d4 = {}
    # Q_A vs n_nodes
    x_nodes = [t['n_nodes'] for t in valid]
    y_qa = [t['q_a'] for t in valid]
    rho_nodes = _spearman_rho(x_nodes, y_qa)
    d4['q_a_vs_n_nodes'] = {
        'spearman_rho': round(rho_nodes, 4) if rho_nodes is not None else None,
        'n': len(valid),
    }
    print(f"  Q_A vs n_nodes: Spearman ρ = {d4['q_a_vs_n_nodes']['spearman_rho']} (n={len(valid)})")
    # Q_A vs max_depth（按 depth 分组）
    by_depth = defaultdict(list)
    for t in valid:
        by_depth[t['max_depth']].append(t['q_a'])
    d4['q_a_by_depth'] = {}
    for md, vals in sorted(by_depth.items()):
        d4['q_a_by_depth'][str(md)] = {
            'n': len(vals),
            'mean': round(statistics.mean(vals), 4),
            'stdev': round(statistics.stdev(vals), 4) if len(vals) > 1 else 0.0,
        }
        print(f"    depth={md}: n={len(vals)} mean={statistics.mean(vals):.4f}")
    # depth 组间差
    depths = sorted(by_depth.keys())
    if len(depths) >= 2:
        d_diff = statistics.mean(by_depth[depths[0]]) - statistics.mean(by_depth[depths[-1]])
        d4['depth_group_diff'] = round(d_diff, 4)
        print(f"  depth 组间差 (min vs max): {d_diff:+.4f}")
    # Q_A vs n_judgeable
    x_jud = [t['n_judgeable'] for t in valid]
    rho_jud = _spearman_rho(x_jud, y_qa)
    d4['q_a_vs_n_judgeable'] = {
        'spearman_rho': round(rho_jud, 4) if rho_jud is not None else None,
        'n': len(valid),
    }
    print(f"  Q_A vs n_judgeable: Spearman ρ = {d4['q_a_vs_n_judgeable']['spearman_rho']} (n={len(valid)})")
    # 按组分别计算
    d4['by_group'] = {}
    for g in sorted(by_group.keys()):
        g_trees = [t for t in valid if t['group'] == g]
        if len(g_trees) >= 3:
            gx = [t['n_nodes'] for t in g_trees]
            gy = [t['q_a'] for t in g_trees]
            gr = _spearman_rho(gx, gy)
            d4['by_group'][g] = {
                'n': len(g_trees),
                'q_a_vs_n_nodes_rho': round(gr, 4) if gr is not None else None,
            }
    d4['descriptive'] = True
    print(f"  D4 描述性（不判 PASS/FAIL）")

    # 7. 汇总
    print("\n[7] 汇总")
    result = {
        'verification_target': 'Q_A 在有效域（GPU 推理链树）内的分布形态 + 节点级 flip 机制 + Q_A 与树结构参数关系',
        'boundary_statement': '限于 GPU 推理链树（Q_A 有效域），不跨域。不重新验证结构效度（批 2 已 PASS），深挖有效域内分布特征和 flip 机制。',
        'n_trees_total': len(tree_data),
        'n_valid': d1['n_valid'],
        'n_degenerate': d1['n_degenerate'],
        'degenerate_ids': d1['degenerate_ids'],
        'd1_distribution': d1,
        'd2_group_diff': d2,
        'd3_flip_mechanism': d3,
        'd4_structure_params': d4,
        'summary': {
            'd1_pass': d1_pass,
            'd2_descriptive': True,
            'd3_descriptive': True,
            'd4_descriptive': True,
            'note': 'D1 为唯一可判判据（PASS/FAIL）。D2-D4 描述性（报告数字+机制解释，不判 PASS/FAIL）。',
        },
        'd1_mechanism_explanation': (
            'D1 FAIL 机制解释（预注册纪律：判据不过→记录机制解释，不静默改判据）：'
            'Q_A 在 GPU 推理链树有效域内分布压缩（min=0.561, max=0.8022, mean=0.69, stdev=0.0553），'
            'min > 0.5 故 "min<0.5<max" 不成立。'
            '机制：GPU 推理链树的 surface-vs-deep flip 率结构性偏高（0.56-0.80），'
            '因 GPU 推理链中间节点含数值推导，surface（BFS 最近数值祖先）与 deep（节点自身）'
            '量级档位常不一致（如 S=1 vs D=0, S=1 vs D=1 同档但比值超 ±10% 带）。'
            'Q_A 是有效结构效度指标（批 2 A1/A4/A5 PASS）但在有效域内区分度有限'
            '（IQR=0.0621, 偏度≈0 近正态但范围窄）。'
            'D1 判据 "min<0.5<max" 预设 Q_A 应跨越 0.5 中点，但 GPU 域 Q_A 系统性偏高'
            '（均值 0.69），未跨越 0.5。这不是 Q_A 无效，而是有效域内 Q_A 分布形态特征。'
            '结论：Q_A 在有效域内是低区分度结构效度指标（非高区分度），'
            '可作为域内结构一致性描述统计，不宜作为跨树排序/筛选工具。'
        ),
        'prereg': 'idea53-tree-score-gpu-deepdive-prereg-20261202.md（commit 92574cbbb）',
        'positioning': 'idea53-tree-score-positioning-20261202.md（commit 90f1102ae）',
    }
    out_path = BASE / 'idea53-tree-score-gpu-deepdive-result.json'
    with open(out_path, 'w') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"  结果已写入: {out_path}")
    print(f"\n  D1: {'PASS' if d1_pass else 'FAIL'}")
    print(f"  D2: 描述性（任一组合差>0.05: {d2_pass}）")
    print(f"  D3: 描述性")
    print(f"  D4: 描述性")
    print("=" * 60)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
idea53 树级 score 效度补强 — 批 1（2026-12-02, worker）

产出：
1. 每树可判对节点分母（数值解析器 + surface 估计构造规则）
2. 解析器 3 锚点单测（A4）
3. C 稳定性统计（复用子步 3 扫描数据，加主导机制身份逐点记录 + C1 稳定性统计）

判据：分母 ≥5/树 且 ≥50% 树达标 → 批 2 做 A；否则 A 降级、B 升主。

预注册：idea53-tree-score-validity-prereg-20261202.md（commit 0502765f8）

数据口径：复用 idea53_common.load_trees()（与 idea53-scorer-trees.py 同口径），
保证 73 树节点集与子步 2 结果一致。节点字段：id / claim / level / parent_ids(list) /
corrected_claim / evidence。text_of = claim+evidence+corrected_claim。
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# 复用 idea53_common（与子步 2 评分器同口径）
sys.path.insert(0, '/Users/a1-6/Desktop/workspace/pfb/modules/F-theory/research')
import importlib.util
_spec = importlib.util.spec_from_file_location(
    'idea53_common',
    '/Users/a1-6/Desktop/workspace/pfb/modules/F-theory/research/idea53_common.py')
_common = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_common)

load_trees = _common.load_trees
text_of = _common.text_of

# ============================================================
# 1. 数值解析器
# ============================================================

# 数值 token（支持千分位逗号 + 小数）
_NUM = r'(\d{1,3}(?:,\d{3})+|\d+\.?\d*)'

# 硬件量单位模式（与子步 2 l4_quality 的数值正则对齐 + 扩展）。
# 每个 pattern 含两个捕获组：
#   group(1) = 区间下限（可选，"X-Y unit" 中的 X，可能为 None）
#   group(2) = 主数值（紧邻单位者）
# 区间处理：单位前若出现 "lo-hi"，lo 与 hi 都计入（同单位）。
UNIT_PATTERNS = {
    'GB': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*GB',
    'TB': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*TB',
    'MB': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*MB',
    'GB/s': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*GB/s',
    'TB/s': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*TB/s',
    'tokens/s': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*tokens?/s',
    'tok/s': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*tok/s',
    'bytes': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*bytes',
    'PFLOPS': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*PFLOPS',
    'TFLOPS': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*TFLOPS',
    'FLOPS': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*FLOPS',
    'GHz': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*GHz',
    'MHz': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*MHz',
    'W': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*W\b',
    # $ 前缀单位："$15,000-$20,000" 与 "$15,000"
    '$': r'\$' + _NUM + r'(?:\s*[-–]\s*\$?' + _NUM + r')?',
    '%': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*%',
    'ms': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*ms',
    'us': r'(?:' + _NUM + r'\s*[-–]\s*)?' + _NUM + r'\s*us',
}


def _clean_num(s: Optional[str]) -> Optional[float]:
    if s is None:
        return None
    s = s.replace(',', '')
    try:
        return float(s)
    except ValueError:
        return None


def parse_numeric_claim(claim: str) -> List[Dict]:
    """解析 claim 中的数值量（量 + 单位 + 值），支持区间与千分位。"""
    numerics = []
    for unit, pattern in UNIT_PATTERNS.items():
        for m in re.finditer(pattern, claim, re.IGNORECASE):
            # $ 单位：group(1)=主值, group(2)=区间上界（可选）
            if unit == '$':
                vals = [m.group(1), m.group(2)]
            else:
                # 一般单位：group(1)=区间下限（可选）, group(2)=主值
                vals = [m.group(1), m.group(2)]
            for raw in vals:
                v = _clean_num(raw)
                if v is not None:
                    numerics.append({'value': v, 'unit': unit, 'raw': m.group(0)})
    return numerics


def has_numeric(claim: str) -> bool:
    """判断 claim 是否含可解析数值量。"""
    return len(parse_numeric_claim(claim)) > 0


def node_text(nd: Dict) -> str:
    """节点全文（与子步 2 同口径：claim+evidence+corrected_claim）。"""
    return text_of(nd)


# ============================================================
# 2. Surface 估计构造规则（Lead 裁决 ①，预注册 §4 全文）
# ============================================================

def _level_num(nd: Dict) -> int:
    lv = nd.get('level')
    if isinstance(lv, str) and lv.startswith('L'):
        try:
            return int(lv[1:])
        except ValueError:
            return 99
    return 99


def find_surface_estimate(node: Dict, nodes_by_id: Dict, tree_nodes: List[Dict]) -> Optional[Dict]:
    """
    找节点 N 的 surface 估计 S（预注册 §4 规则全文）。

    规则：
    1. S = N 的最近一个含数值的前驱节点的 claim 值（无 rate 修正的粗值）。
       前驱 = 沿 parent_ids（DAG，多父）BFS 可达的祖先节点。
       "最近" = BFS 跳数最小（父链最短）。
    2. 边界 case：
       - 前驱链无含数值节点 → 返回 None（不可判对，不进分母）。
       - 多个等距前驱（同跳数）→ 取深度最浅者（level 最小）；
         仍并列 → 取 id 字典序最小者（确定性 tie-break）。
    3. D = N 的 claim 值（本节点，含精确参数/公式的修正值）。
    """
    node_id = node.get('id')
    if not node_id:
        return None

    # BFS 沿 parent_ids 向上，记录每个祖先的最小跳数
    from collections import deque
    dist = {node_id: 0}
    q = deque([node_id])
    while q:
        cur = q.popleft()
        cur_nd = nodes_by_id.get(cur)
        if cur_nd is None:
            continue
        for pid in (cur_nd.get('parent_ids') or []):
            if pid not in dist:
                dist[pid] = dist[cur] + 1
                q.append(pid)

    # 收集所有含数值的前驱祖先（排除自身）
    candidates = []
    for anc_id, d in dist.items():
        if anc_id == node_id or d == 0:
            continue
        anc = nodes_by_id.get(anc_id)
        if anc is None:
            continue
        if has_numeric(node_text(anc)):
            candidates.append((d, _level_num(anc), anc_id, anc))

    if not candidates:
        return None

    # 最近 = 跳数最小；并列 = level 最浅；再并列 = id 字典序
    candidates.sort(key=lambda x: (x[0], x[1], x[2]))
    return candidates[0][3]


# ============================================================
# 3. 可判对节点分母计算
# ============================================================

def compute_judgeable_nodes(nodes: List[Dict]) -> Tuple[int, List[Dict]]:
    """
    计算树内可判对节点数（分母）。

    可判对 = 本节点含可解析数值 且 存在 surface 估计（含数值前驱）。
    返回: (分母, 可判对节点列表)
    """
    nodes_by_id = {nd.get('id'): nd for nd in nodes if nd.get('id')}
    judgeable = []
    for nd in nodes:
        if not has_numeric(node_text(nd)):
            continue
        surface = find_surface_estimate(nd, nodes_by_id, nodes)
        if surface is None:
            continue
        judgeable.append({
            'node_id': nd.get('id'),
            'level': nd.get('level'),
            'surface_node_id': surface.get('id'),
            'surface_level': surface.get('level'),
        })
    return len(judgeable), judgeable


# ============================================================
# 4. 解析器 3 锚点单测（A4）
# ============================================================

def test_parser_anchors() -> bool:
    """
    解析器 3 个人工推导锚点节点判分全对（同论文 §6 做法）。
    任一锚点错 → 解析器不可信，全批作废重跑。
    """
    anchors = [
        ("24GB VRAM", [(24.0, 'GB')]),
        ("50-80 tokens/s", [(50.0, 'tokens/s'), (80.0, 'tokens/s')]),
        ("$15,000-$20,000", [(15000.0, '$'), (20000.0, '$')]),
    ]

    all_pass = True
    for claim, expected in anchors:
        parsed = parse_numeric_claim(claim)
        parsed_values = [(p['value'], p['unit']) for p in parsed]
        for exp_val, exp_unit in expected:
            if (exp_val, exp_unit) not in parsed_values:
                print(f"  ✗ 锚点失败: {claim!r} — 期望 ({exp_val}, {exp_unit!r}) 未找到，实际={parsed_values}")
                all_pass = False
        if all_pass:
            print(f"  ✓ 锚点通过: {claim!r}")

    return all_pass


# ============================================================
# 5. C 稳定性统计（复用子步 3 扫描数据）
# ============================================================

def compute_c_stability(scan_result: Dict, domain: str = 'cyc_D1_S0arm') -> Dict:
    """
    计算主导机制稳定性（C1 判据）。

    输入: 子步 3 扫描数据（idea53-dominant-mechanism-scan-result.json）。
    数据结构: domains.<domain>.points = [{I, m, dom, gap, contrib:{mech:val}}, ...]
      - m = 主导机制身份（argmax contrib）
      - contrib = 各机制贡献
    输出: {c1_pass, identity_invariance_rate, dominant_mechanism_by_point, tie_break_points}
    """
    points = scan_result.get('domains', {}).get(domain, {}).get('points', [])
    dominant_by_point = []
    tie_break_count = 0

    for point in points:
        contrib = point.get('contrib', {})
        if not contrib:
            continue
        # 主导机制身份：优先用扫描器记录的 m；缺失则取 contrib argmax
        m = point.get('m')
        if m is None:
            m = max(contrib.items(), key=lambda x: x[1])[0]
        # tie-break: top1-top2 贡献差 < 10% → 判无稳定主导机制
        sorted_contribs = sorted(contrib.items(), key=lambda x: x[1], reverse=True)
        top1_val = sorted_contribs[0][1]
        top2_val = sorted_contribs[1][1] if len(sorted_contribs) > 1 else 0.0
        if top1_val > 0 and (top1_val - top2_val) / top1_val < 0.10:
            tie_break_count += 1
            dominant_by_point.append('no_stable_dominant')
        else:
            dominant_by_point.append(m)

    if not dominant_by_point:
        return {'c1_pass': False, 'identity_invariance_rate': 0.0,
                'dominant_mechanism_by_point': [], 'tie_break_points': 0,
                'domain': domain}

    mech_counts = Counter(dominant_by_point)
    most_common_mech, most_common_count = mech_counts.most_common(1)[0]
    identity_invariance_rate = most_common_count / len(dominant_by_point)
    c1_pass = identity_invariance_rate >= 0.80

    return {
        'c1_pass': c1_pass,
        'identity_invariance_rate': identity_invariance_rate,
        'dominant_mechanism_by_point': dominant_by_point,
        'tie_break_points': tie_break_count,
        'dominant_mechanism_mode': most_common_mech,
        'domain': domain,
    }


# ============================================================
# 6. 主流程
# ============================================================

def main():
    print("=" * 60)
    print("idea53 树级 score 效度补强 — 批 1")
    print("=" * 60)

    # 6.1 解析器锚点单测
    print("\n[1] 解析器 3 锚点单测（A4）")
    anchors_pass = test_parser_anchors()
    if not anchors_pass:
        print("  ✗ 解析器锚点失败 — 全批作废重跑")
        sys.exit(1)
    print("  ✓ 解析器锚点全过")

    # 6.2 每树可判对节点分母（复用 load_trees 同口径）
    print("\n[2] 每树可判对节点分母")
    trees = load_trees()
    denominators = []
    total_nodes = 0
    total_numeric = 0
    for group, tree_list in trees.items():
        for tree_id, root_text, nodes in tree_list:
            denom, judgeable = compute_judgeable_nodes(nodes)
            n_num = sum(1 for nd in nodes if has_numeric(node_text(nd)))
            total_nodes += len(nodes)
            total_numeric += n_num
            denominators.append({
                'group': group,
                'tree': tree_id,
                'n_nodes': len(nodes),
                'n_numeric': n_num,
                'denominator': denom,
                'judgeable_nodes': judgeable,
            })
            print(f"  [{group[:2]}] {tree_id[:40]:40s} 节点={len(nodes):4d} "
                  f"数值={n_num:4d} 分母={denom:3d}")

    # 6.3 判据: 分母 ≥5/树 且 ≥50% 树达标
    n_trees = len(denominators)
    n_pass = sum(1 for d in denominators if d['denominator'] >= 5)
    pass_rate = n_pass / n_trees if n_trees > 0 else 0.0
    batch2_go = pass_rate >= 0.50

    print(f"\n  总节点={total_nodes} 含数值节点={total_numeric}")
    print(f"  判据: 分母 ≥5/树 且 ≥50% 树达标")
    print(f"  结果: {n_pass}/{n_trees} 树达标 ({pass_rate:.1%})")
    print(f"  批 2 决策: {'GO (A 为主)' if batch2_go else 'NO-GO (A 降级, B 升主)'}")

    # 6.4 C 稳定性统计（复用子步 3 主导机制扫描数据，气象域主验证）
    print("\n[3] C 稳定性统计（复用子步 3 扫描数据，气象域 cyc_D1_S0arm）")
    base = Path(__file__).resolve().parent
    scan_path = base / 'idea53-dominant-mechanism-scan-result.json'
    if scan_path.exists():
        with open(scan_path) as f:
            scan_result = json.load(f)
        c_stability = compute_c_stability(scan_result, domain='cyc_D1_S0arm')
        c_stability['source'] = scan_path.name
        print(f"  数据源: {scan_path.name}")
        print(f"  C1 判据: {'PASS' if c_stability['c1_pass'] else 'FAIL'}")
        print(f"  身份不变率: {c_stability['identity_invariance_rate']:.2%}")
        print(f"  主导机制(mode): {c_stability.get('dominant_mechanism_mode')}")
        print(f"  tie-break 点数: {c_stability['tie_break_points']}")
    else:
        print(f"  ✗ 未找到扫描数据: {scan_path}")
        c_stability = {'c1_pass': False, 'identity_invariance_rate': 0.0,
                       'dominant_mechanism_by_point': [], 'tie_break_points': 0,
                       'source': None, 'domain': 'cyc_D1_S0arm'}

    # 6.5 输出结果
    result = {
        'anchors_pass': anchors_pass,
        'total_nodes': total_nodes,
        'total_numeric_nodes': total_numeric,
        'denominators': denominators,
        'n_trees': n_trees,
        'n_pass': n_pass,
        'pass_rate': pass_rate,
        'batch2_go': batch2_go,
        'c_stability': c_stability,
    }

    output_path = base / 'idea53-tree-score-validity-batch1-result.json'
    with open(output_path, 'w') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n  结果已写入: {output_path}")

    return result


if __name__ == '__main__':
    main()

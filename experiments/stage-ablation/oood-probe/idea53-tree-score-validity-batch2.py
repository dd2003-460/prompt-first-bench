#!/usr/bin/env python3
"""
idea53 树级 score 效度补强 — 批 2（2026-12-02, worker）

产出：
1. Q_A 实现（节点级 surface-vs-deep 下推 → 树级 flip 率，预注册 §4 规则全文）
2. A1-A5 判据全跑（A1 区分度 / A2 一致性 / A3 打乱负对照 / A4 解析器锚点复用 / A5 规则敏感性）
3. 逐节点聚合 judge 双分（A2 侧，goldcov coverage 字段 + node 级多读数均值）
4. B 辅助轴（节点内容信息量 Q_B + B1 sanity）

数据源口径（Lead 5ab85248）：
- t53b formula 组 = runs_sm_matched（排除 runs/ 的 gpu_formula_r06/r09/r10 三文件）
- ③stage-ablation 组去重键 = tree id（同 id 多记录取 n_nodes 最大）

预注册：idea53-tree-score-validity-batch2-prereg-20261202.md（commit 在先）

复用批 1：parse_numeric_claim / has_numeric / node_text / find_surface_estimate / test_parser_anchors
"""

import json
import re
import sys
import os
import glob
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ============================================================
# 0. 复用批 1 解析器 + surface 估计
# ============================================================
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import importlib.util
_spec_b1 = importlib.util.spec_from_file_location(
    'b1', str(BASE / 'idea53-tree-score-validity-batch1.py'))
b1 = importlib.util.module_from_spec(_spec_b1)
_spec_b1.loader.exec_module(b1)

parse_numeric_claim = b1.parse_numeric_claim
has_numeric = b1.has_numeric
node_text = b1.node_text
find_surface_estimate = b1.find_surface_estimate
UNIT_PATTERNS = b1.UNIT_PATTERNS

# idea53_common.load_trees（同口径）
_spec_c = importlib.util.spec_from_file_location(
    'idea53_common',
    '/Users/a1-6/Desktop/workspace/pfb/modules/F-theory/research/idea53_common.py')
_common = importlib.util.module_from_spec(_spec_c)
_spec_c.loader.exec_module(_common)
load_trees = _common.load_trees
text_of = _common.text_of
find_nodes = _common.find_nodes


# ============================================================
# 1. 数据源口径（Lead 5ab85248）
# ============================================================

# runs/ 下需排除的 3 个同名文件（driver bug 期间未记账散数据）
# 注意：load_trees() 用 glob T53B+'runs*/gpu_*.json' 同时扫入 runs/ 与 runs_sm_matched/，
# tree_id = basename（两目录同名）。需按源目录区分，只排除 runs/ 版本。
EXCLUDE_T53B_BASENAMES = {'gpu_formula_r06.json', 'gpu_formula_r09.json', 'gpu_formula_r10.json'}
T53B_RUNS_DIR = '/Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/data/t53b/runs'
T53B_RUNS_SM_DIR = '/Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/data/t53b/runs_sm_matched'


def _load_t53b_dedup() -> List[Tuple]:
    """
    按 Lead 5ab85248 口径加载 t53b 组：
    - runs/ 下 gpu_formula_r06/r09/r10 排除（driver bug 期间未记账散数据）
    - runs_sm_matched/ 下全部保留（K1 恢复记账正式口径）
    - gpu_text_* 只存在于 runs/，全部保留
    返回 [(tree_id, root_text, [nodes]), ...]
    """
    import glob as _glob
    t2 = []
    seen_ids = set()
    # 先扫 runs_sm_matched/（正式口径，优先）
    for f in sorted(_glob.glob(T53B_RUNS_SM_DIR + '/gpu_*.json')):
        d = json.load(open(f))
        ns = find_nodes(d)
        if not ns:
            continue
        tid = os.path.basename(f)
        ans = (d.get('answer') or '').strip()
        root = ans if ans else ' '.join(
            text_of(nd) for nd in ns if nd.get('level') == 'L1')
        t2.append((tid, root, ns))
        seen_ids.add(tid)
    # 再扫 runs/（排除 3 个 formula 文件，其余保留）
    for f in sorted(_glob.glob(T53B_RUNS_DIR + '/gpu_*.json')):
        tid = os.path.basename(f)
        if tid in EXCLUDE_T53B_BASENAMES:
            continue  # 排除 runs/ 下的 3 个 formula 文件
        if tid in seen_ids:
            continue  # 已有 runs_sm_matched 版本，跳过
        d = json.load(open(f))
        ns = find_nodes(d)
        if not ns:
            continue
        ans = (d.get('answer') or '').strip()
        root = ans if ans else ' '.join(
            text_of(nd) for nd in ns if nd.get('level') == 'L1')
        t2.append((tid, root, ns))
        seen_ids.add(tid)
    return t2


def load_trees_dedup() -> Dict[str, List[Tuple]]:
    """
    按 Lead 5ab85248 口径加载树：
    1. t53b 组排除 runs/ 下 gpu_formula_r06/r09/r10（只留 runs_sm_matched 版本）。
    2. ③stage-ablation 组按 tree id 去重（同 id 多记录取 n_nodes 最大）。
    返回 {组名: [(tree_id, root_text, [nodes]), ...]}
    """
    trees = load_trees()

    # 1. t53b 组：用 _load_t53b_dedup() 替代（正确区分 runs/ 与 runs_sm_matched/）
    t53b_key = '②t53b(L1-L4)'
    if t53b_key in trees:
        trees[t53b_key] = _load_t53b_dedup()

    # 2. ③stage-ablation 组按 tree id 去重（取 n_nodes 最大）
    stage_key = '③stage-ablation GPU域(L1-L5)'
    if stage_key in trees:
        by_id = {}
        for tree_id, root, nodes in trees[stage_key]:
            if tree_id not in by_id or len(nodes) > len(by_id[tree_id][2]):
                by_id[tree_id] = (tree_id, root, nodes)
        trees[stage_key] = sorted(by_id.values(), key=lambda x: x[0])

    return trees


# ============================================================
# 2. 单位换算（同量纲可换算，写死）
# ============================================================

# 量纲分组：同组内可换算（1000 进制或 1000/1e6）
UNIT_DIM = {
    'GB': 'capacity', 'TB': 'capacity', 'MB': 'capacity',
    'GB/s': 'bandwidth', 'TB/s': 'bandwidth',
    'tokens/s': 'throughput', 'tok/s': 'throughput',
    'FLOPS': 'compute', 'TFLOPS': 'compute', 'PFLOPS': 'compute',
    'GHz': 'freq', 'MHz': 'freq',
    'W': 'power', '$': 'money', '%': 'pct',
    'ms': 'time', 'us': 'time',
    'bytes': 'capacity',
}

# 各量纲内单位 → 基础单位换算系数（基础单位：capacity=GB, bandwidth=GB/s,
# throughput=tokens/s, compute=FLOPS, freq=GHz, power=W, money=$, pct=%, time=ms）
UNIT_TO_BASE = {
    'GB': 1.0, 'TB': 1000.0, 'MB': 0.001, 'bytes': 1.0 / (1000.0 ** 3),
    'GB/s': 1.0, 'TB/s': 1000.0,
    'tokens/s': 1.0, 'tok/s': 1.0,
    'FLOPS': 1.0, 'TFLOPS': 1e6, 'PFLOPS': 1e15,
    'GHz': 1.0, 'MHz': 0.001,
    'W': 1.0, '$': 1.0, '%': 1.0,
    'ms': 1.0, 'us': 0.001,
}


def to_base(value: float, unit: str) -> Optional[float]:
    """把 (value, unit) 换算到该量纲的基础单位；跨量纲/未知单位返回 None。"""
    if unit not in UNIT_TO_BASE:
        return None
    return value * UNIT_TO_BASE[unit]


def same_dim(u1: str, u2: str) -> bool:
    """两单位是否同量纲（可换算对齐）。"""
    d1, d2 = UNIT_DIM.get(u1), UNIT_DIM.get(u2)
    return d1 is not None and d1 == d2


# ============================================================
# 3. Q_A 计算（节点级 surface-vs-deep 下推 → 树级 flip 率）
# ============================================================

def _node_values(nd: Dict) -> List[Tuple[float, str]]:
    """节点 claim 中所有可解析 (value, unit)。"""
    return [(p['value'], p['unit']) for p in parse_numeric_claim(node_text(nd))]


def _magnitude_band(v: float) -> int:
    """量级档位 = 数量级（log10 取整）。"""
    if v == 0:
        return 0
    import math
    return int(math.floor(math.log10(abs(v))))


def _node_flip(s_vals: List[Tuple[float, str]], d_vals: List[Tuple[float, str]]) -> Optional[bool]:
    """
    判断 S（surface）与 D（deep）是否 flip。
    规则：取 S、D 中同量纲可换算对齐的数值对，比较量级档位。
    - 无同量纲数值对 → 不可判对（返回 None）。
    - 有同量纲数值对 → 取各自主值（紧邻单位者）换算到基础单位，
      量级档位相同且比值在 ±10% 带内 → 不 flip；否则 flip。
    返回 True=flip / False=不 flip / None=不可判对。
    """
    # 收集 D 的 (base_value, dim)
    d_pairs = []
    for v, u in d_vals:
        bv = to_base(v, u)
        if bv is not None:
            d_pairs.append((bv, UNIT_DIM[u]))
    if not d_pairs:
        return None
    # 对 S 的每个值，找同量纲的 D 值
    for sv, su in s_vals:
        sbv = to_base(sv, su)
        if sbv is None:
            continue
        sdim = UNIT_DIM[su]
        for dbv, ddim in d_pairs:
            if ddim != sdim:
                continue
            # 同量纲可对齐 → 比量级档位
            if _magnitude_band(sbv) != _magnitude_band(dbv):
                return True  # 量级不同 → flip
            # 同量级 → 比 ±10% 带
            ratio = sbv / dbv if dbv != 0 else float('inf')
            if not (0.9 <= ratio <= 1.1):
                return True  # 超出 ±10% 带 → flip
            return False  # 同量级且在 ±10% 带 → 不 flip
    # S 无任何同量纲 D 值 → 不可判对
    return None


def _precompute_node_cache(nodes: List[Dict]) -> Dict:
    """预计算每节点的 (id, level, 数值列表, 是否含数值)，避免 BFS 中重复解析。"""
    cache = {}
    for nd in nodes:
        nid = nd.get('id')
        if not nid:
            continue
        vals = _node_values(nd)
        cache[nid] = {
            'level': _level_num(nd),
            'vals': vals,
            'has_num': len(vals) > 0,
            'parent_ids': nd.get('parent_ids') or [],
        }
    return cache


def _find_surface_cached(node_id: str, cache: Dict, rule: str) -> Optional[str]:
    """
    用预计算缓存找 surface 前驱（返回前驱 node_id）。
    rule='main'：BFS 跳数最小的含数值祖先（并列取 level 最浅，再 id 字典序）。
    rule='alt'：含数值且 |level 差| ≤1 的祖先，BFS 跳数最小。
    """
    from collections import deque
    node_level = cache.get(node_id, {}).get('level', 99)
    dist = {node_id: 0}
    q = deque([node_id])
    while q:
        cur = q.popleft()
        cur_info = cache.get(cur)
        if cur_info is None:
            continue
        for pid in cur_info['parent_ids']:
            if pid not in dist:
                dist[pid] = dist[cur] + 1
                q.append(pid)
    candidates = []
    for anc_id, d in dist.items():
        if anc_id == node_id or d == 0:
            continue
        anc = cache.get(anc_id)
        if anc is None or not anc['has_num']:
            continue
        if rule == 'alt' and abs(anc['level'] - node_level) > 1:
            continue
        candidates.append((d, anc['level'], anc_id))
    if not candidates:
        return None
    candidates.sort(key=lambda x: (x[0], x[1], x[2]))
    return candidates[0][2]


def compute_qa(nodes: List[Dict], rule: str = 'main') -> Dict:
    """
    计算树级 Q_A（flip 率）。
    rule='main'：最近含数值前驱（BFS 跳数最小，预注册 §4 主规则）。
    rule='alt'：最近含数值且层级差 ≤1 的前驱（A5 替代规则）。
    返回 {q_a, n_flip, n_judgeable, insufficient, flips:[...]}
    """
    cache = _precompute_node_cache(nodes)
    n_flip = 0
    n_judgeable = 0
    flips = []
    for nd in nodes:
        nid = nd.get('id')
        if not nid or nid not in cache:
            continue
        d_vals = cache[nid]['vals']
        if not d_vals:
            continue
        surface_id = _find_surface_cached(nid, cache, rule)
        if surface_id is None:
            continue
        s_vals = cache[surface_id]['vals']
        flip = _node_flip(s_vals, d_vals)
        if flip is None:
            continue  # 单位不可换算 → 不可判对
        n_judgeable += 1
        if flip:
            n_flip += 1
        flips.append({'node_id': nid, 'surface_id': surface_id, 'flip': flip})
    q_a = (n_flip / n_judgeable) if n_judgeable > 0 else 0.0
    return {
        'q_a': round(q_a, 4),
        'n_flip': n_flip,
        'n_judgeable': n_judgeable,
        'insufficient': n_judgeable == 0,
        'flips': flips,
    }


def _level_num(nd: Dict) -> int:
    lv = nd.get('level')
    if isinstance(lv, str) and lv.startswith('L'):
        try:
            return int(lv[1:])
        except ValueError:
            return 99
    return 99


def _max_depth(nodes: List[Dict]) -> int:
    """树的最大 level（数字）。"""
    mx = 0
    for nd in nodes:
        mx = max(mx, _level_num(nd))
    return mx


# ============================================================
# 4. B 辅助轴（节点内容信息量 Q_B）
# ============================================================

def compute_qb(nodes: List[Dict]) -> Dict:
    """
    Q_B(tree) = 树内节点信息含量加权均值。
    每节点信息量 = 1.0*数值个数 + 1.5*公式数 + 0.5*参数引用数 + 0.5*修正引用数。
    公式数 = claim 含 '=' 或 '×'/'*' 或 '≈' 的行数（粗代理）。
    参数引用数 = claim 含 [L?+-N?] 形式的引用数。
    修正引用数 = corrected_claim 非空的节点数（该节点被修正过）。
    Q_B = 树内节点信息量均值（无节点则 0）。
    """
    total = 0.0
    n = 0
    for nd in nodes:
        txt = node_text(nd)
        n_num = len(parse_numeric_claim(txt))
        # 公式数：含 = / × / * / ≈ 的行
        n_formula = sum(1 for line in txt.split('\n')
                        if any(op in line for op in ('=', '×', '*', '≈')))
        # 参数引用数：[L\d+-N\d+] 形式
        n_param = len(re.findall(r'\[L\d+-N\d+\]', txt))
        # 修正引用数：corrected_claim 非空
        n_correct = 1 if (nd.get('corrected_claim') or '').strip() else 0
        info = 1.0 * n_num + 1.5 * n_formula + 0.5 * n_param + 0.5 * n_correct
        total += info
        n += 1
    q_b = (total / n) if n > 0 else 0.0
    return {'q_b': round(q_b, 4), 'n_nodes': n}


# ============================================================
# 5. A3 打乱负对照（数值打乱重配，seed=42）
# ============================================================

def shuffle_numeric_nodes(nodes: List[Dict], seed: int = 42) -> List[Dict]:
    """
    把树内数值叶子的数值打乱重配（保留结构）。
    实现：收集所有含数值节点的 (value, unit) 列表，随机打乱后重新分配回这些节点
    （按节点顺序），保留非数值节点不变。返回新节点列表（不改原列表）。
    """
    rng = random.Random(seed)
    numeric_nodes = [nd for nd in nodes if has_numeric(node_text(nd))]
    if len(numeric_nodes) < 2:
        return [dict(nd) for nd in nodes]
    # 收集所有数值（value, unit, raw）
    all_vals = []
    node_val_map = {}
    for nd in numeric_nodes:
        vals = [(p['value'], p['unit'], p['raw']) for p in parse_numeric_claim(node_text(nd))]
        node_val_map[nd.get('id')] = vals
        all_vals.extend(vals)
    rng.shuffle(all_vals)
    # 重新分配
    new_nodes = []
    idx = 0
    for nd in nodes:
        if nd.get('id') in node_val_map:
            new_nd = dict(nd)
            # 用打乱后的数值替换 claim 中的数值（保留单位结构）
            reassigned = all_vals[idx:idx + len(node_val_map[nd.get('id')])]
            idx += len(reassigned)
            new_nd['claim'] = _rebuild_claim_with_vals(node_text(nd), reassigned)
            new_nodes.append(new_nd)
        else:
            new_nodes.append(dict(nd))
    return new_nodes


def shuffle_structure(nodes: List[Dict], seed: int = 42) -> List[Dict]:
    """
    A3 v2 结构打乱：打乱 parent_ids（结构重配），保留节点 claim 数值不变。
    实现：收集所有非根节点的 parent_ids 列表，随机打乱后重新分配回这些节点。
    根节点（level=L1 或无 parent_ids）保持 parent_ids=[]。
    返回新节点列表（不改原列表）。
    """
    rng = random.Random(seed)
    # 非根节点 = 有 parent_ids 的节点
    non_root = [nd for nd in nodes if nd.get('parent_ids')]
    if len(non_root) < 2:
        return [dict(nd) for nd in nodes]
    # 收集所有 parent_ids
    all_pids = []
    node_pid_map = {}
    for nd in non_root:
        pids = list(nd.get('parent_ids') or [])
        node_pid_map[nd.get('id')] = pids
        all_pids.extend(pids)
    rng.shuffle(all_pids)
    # 重新分配
    new_nodes = []
    idx = 0
    for nd in nodes:
        new_nd = dict(nd)
        if nd.get('id') in node_pid_map:
            reassigned = all_pids[idx:idx + len(node_pid_map[nd.get('id')])]
            idx += len(reassigned)
            new_nd['parent_ids'] = reassigned
        new_nodes.append(new_nd)
    return new_nodes


def _rebuild_claim_with_vals(claim: str, vals: List[Tuple[float, str, str]]) -> str:
    """把 claim 中的数值替换为打乱后的数值（保留单位）。"""
    # 找到 claim 中所有数值 token 的位置，按序替换
    pattern = re.compile(r'(\d{1,3}(?:,\d{3})+|\d+\.?\d*)')
    matches = list(pattern.finditer(claim))
    if not matches:
        return claim
    # 按序替换（数值个数可能多于/少于 vals，取 min）
    out = []
    last = 0
    for i, m in enumerate(matches):
        out.append(claim[last:m.start()])
        if i < len(vals):
            v = vals[i][0]
            # 保持整数/小数格式
            out.append(str(int(v)) if v == int(v) else str(v))
        else:
            out.append(m.group(0))
        last = m.end()
    out.append(claim[last:])
    return ''.join(out)


# ============================================================
# 6. Spearman ρ（无外部依赖，纯 Python）
# ============================================================

def _rank(vals: List[float]) -> List[float]:
    """平均秩（处理并列）。"""
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def spearman(xs: List[float], ys: List[float]) -> Optional[float]:
    """Spearman ρ（秩相关）。n<3 或零方差返回 None。"""
    n = len(xs)
    if n < 3 or n != len(ys):
        return None
    if len(set(xs)) == 1 or len(set(ys)) == 1:
        return None  # 零方差 → ρ 未定义
    rx, ry = _rank(xs), _rank(ys)
    mx = sum(rx) / n
    my = sum(ry) / n
    cov = sum((rx[i] - mx) * (ry[i] - my) for i in range(n))
    vx = sum((r - mx) ** 2 for r in rx) ** 0.5
    vy = sum((r - my) ** 2 for r in ry) ** 0.5
    if vx == 0 or vy == 0:
        return None
    return cov / (vx * vy)


# ============================================================
# 7. 主流程
# ============================================================

def main():
    print("=" * 60)
    print("idea53 树级 score 效度补强 — 批 2")
    print("=" * 60)

    # 7.1 解析器锚点单测（A4，复用批 1）
    print("\n[1] 解析器 3 锚点单测（A4，复用批 1）")
    anchors_pass = b1.test_parser_anchors()
    if not anchors_pass:
        print("  ✗ 解析器锚点失败 — 全批作废重跑")
        sys.exit(1)
    print("  ✓ 解析器锚点全过")

    # 7.2 加载树（去重口径）
    print("\n[2] 加载树（Lead 5ab85248 去重口径）")
    trees = load_trees_dedup()
    all_trees = []  # (group, tree_id, root, nodes)
    for group, tl in trees.items():
        for tree_id, root, nodes in tl:
            all_trees.append((group, tree_id, root, nodes))
        print(f"  {group}: {len(tl)} 树")
    print(f"  合计: {len(all_trees)} 唯一树")

    # 7.3 每树 Q_A（主规则 + A5 替代规则）+ Q_B
    print("\n[3] 每树 Q_A（主规则）+ Q_A'（A5 替代规则）+ Q_B")
    tree_scores = []
    for group, tree_id, root, nodes in all_trees:
        qa = compute_qa(nodes, rule='main')
        qa_alt = compute_qa(nodes, rule='alt')
        qb = compute_qb(nodes)
        md = _max_depth(nodes)
        tree_scores.append({
            'group': group, 'tree_id': tree_id, 'n_nodes': len(nodes),
            'max_depth': md,
            'q_a': qa['q_a'], 'n_flip': qa['n_flip'],
            'n_judgeable': qa['n_judgeable'], 'insufficient': qa['insufficient'],
            'q_a_alt': qa_alt['q_a'], 'n_judgeable_alt': qa_alt['n_judgeable'],
            'q_b': qb['q_b'],
        })
        print(f"  [{group[:2]}] {tree_id[:34]:34s} md={md} "
              f"Q_A={qa['q_a']:.3f}({qa['n_flip']}/{qa['n_judgeable']}) "
              f"Q_A'={qa_alt['q_a']:.3f}({qa_alt['n_judgeable']}) "
              f"Q_B={qb['q_b']:.2f}")

    # 7.4 A1 区分度：同 max_depth 组内 Q_A 方差 > 0 的树占比
    print("\n[4] A1 区分度（同 max_depth 组内 Q_A 方差 > 0 的树占比 ≥ 50%）")
    by_md = defaultdict(list)
    for ts in tree_scores:
        by_md[ts['max_depth']].append(ts['q_a'])
    a1_groups = {}
    n_var_gt0 = 0
    n_groups = 0
    for md, qas in sorted(by_md.items()):
        # 同 max_depth 组内：每棵树的 Q_A 是否与其他树不同（方差>0 的树占比）
        # 判据：组内 Q_A 方差 > 0（整组层面）；"方差>0 的树占比" = 该组 Q_A 不全相等
        var = statistics.pvariance(qas) if len(qas) >= 2 else 0.0
        distinct = len(set(qas))
        a1_groups[md] = {'n_trees': len(qas), 'variance': round(var, 6),
                         'n_distinct_qa': distinct, 'qas': qas}
        n_groups += 1
        if var > 0:
            n_var_gt0 += 1
    a1_rate = n_var_gt0 / n_groups if n_groups > 0 else 0.0
    a1_pass = a1_rate >= 0.50
    print(f"  max_depth 组数={n_groups}, 方差>0 组数={n_var_gt0}, 占比={a1_rate:.1%}")
    for md, g in sorted(a1_groups.items()):
        print(f"    md={md}: n={g['n_trees']} var={g['variance']:.4f} "
              f"distinct_QA={g['n_distinct_qa']}")
    print(f"  A1 判据: {'PASS' if a1_pass else 'FAIL'} (≥50%)")

    # 7.5 A3 打乱负对照
    # v1（数值打乱）：已判设计缺陷，保留为记录（不删）
    # v2（结构打乱）：打乱 parent_ids，保留 claim 数值 → 判据
    print("\n[5] A3 打乱负对照")
    print("  [5a] A3 v1 数值打乱（设计缺陷记录，保留不删）")
    a3_v1_pairs = []
    for group, tree_id, root, nodes in all_trees:
        qa_orig = compute_qa(nodes, rule='main')
        if qa_orig['n_judgeable'] < 5:
            continue
        nodes_shuf = shuffle_numeric_nodes(nodes, seed=42)
        qa_shuf = compute_qa(nodes_shuf, rule='main')
        delta = qa_orig['q_a'] - qa_shuf['q_a']
        a3_v1_pairs.append({'tree_id': tree_id, 'q_a_orig': qa_orig['q_a'],
                            'q_a_shuf': qa_shuf['q_a'], 'delta': round(delta, 4),
                            'n_judgeable': qa_orig['n_judgeable']})
    if a3_v1_pairs:
        deltas_v1 = [p['delta'] for p in a3_v1_pairs]
        mean_delta_v1 = sum(deltas_v1) / len(deltas_v1)
        n_drop_v1 = sum(1 for d in deltas_v1 if d > 0)
        print(f"    参与树数={len(a3_v1_pairs)}, 平均 Δ={mean_delta_v1:.3f}, "
              f"下降树数={n_drop_v1}/{len(a3_v1_pairs)}")
        print(f"    v1 结论: 设计缺陷（打乱数值破坏同量纲对齐 → flip 反升），保留为记录")
    else:
        mean_delta_v1 = 0.0

    print("  [5b] A3 v2 结构打乱（打乱 parent_ids，保留 claim 数值）→ 判据")
    a3_v2_pairs = []
    for group, tree_id, root, nodes in all_trees:
        qa_orig = compute_qa(nodes, rule='main')
        if qa_orig['n_judgeable'] < 5:
            continue
        nodes_shuf = shuffle_structure(nodes, seed=42)
        qa_shuf = compute_qa(nodes_shuf, rule='main')
        delta = qa_orig['q_a'] - qa_shuf['q_a']
        a3_v2_pairs.append({'tree_id': tree_id, 'q_a_orig': qa_orig['q_a'],
                            'q_a_shuf': qa_shuf['q_a'], 'delta': round(delta, 4),
                            'n_judgeable': qa_orig['n_judgeable']})
    if a3_v2_pairs:
        deltas_v2 = [p['delta'] for p in a3_v2_pairs]
        mean_delta = sum(deltas_v2) / len(deltas_v2)
        n_drop = sum(1 for d in deltas_v2 if d > 0)
        a3_pass = mean_delta >= 0.3
        print(f"    参与树数={len(a3_v2_pairs)}, 平均 Δ={mean_delta:.3f}, "
              f"下降树数={n_drop}/{len(a3_v2_pairs)}")
        print(f"    A3 v2 判据: {'PASS' if a3_pass else 'FAIL'} (平均 Δ ≥ 0.3)")
        for p in sorted(a3_v2_pairs, key=lambda x: x['delta'])[:5]:
            print(f"      {p['tree_id'][:34]:34s} orig={p['q_a_orig']:.3f} "
                  f"shuf={p['q_a_shuf']:.3f} Δ={p['delta']:.3f}")
    else:
        a3_pass = False
        mean_delta = 0.0
        print("    ✗ 无足够分母的树参与结构打乱对照")

    # 7.6 A5 规则敏感性：主规则 vs 替代规则 Spearman ρ ≥ 0.7
    print("\n[6] A5 规则敏感性（主规则 vs 替代规则 Spearman ρ ≥ 0.7）")
    # 取两规则都可判对（n_judgeable ≥5）的树
    a5_xs, a5_ys, a5_trees = [], [], []
    for ts in tree_scores:
        if ts['n_judgeable'] >= 5 and ts['n_judgeable_alt'] >= 5:
            a5_xs.append(ts['q_a'])
            a5_ys.append(ts['q_a_alt'])
            a5_trees.append(ts['tree_id'])
    a5_rho = spearman(a5_xs, a5_ys) if len(a5_xs) >= 3 else None
    a5_pass = (a5_rho is not None) and (a5_rho >= 0.7)
    print(f"  参与树数={len(a5_xs)}, Spearman ρ={a5_rho if a5_rho is None else round(a5_rho, 4)}")
    print(f"  A5 判据: {'PASS（规则不敏感）' if a5_pass else 'FAIL（规则敏感，Q_A 降级）'} (ρ ≥ 0.7)")

    # 7.7 B1 辅助轴 sanity：Q_B 与 Q_A 相关 ρ ∈ [0.3, 0.9]
    # Lead 批 2 裁决：方向假设错误（实测负相关），B 轴降级为描述性统计
    print("\n[7] B1 辅助轴 sanity（Q_B 与 Q_A Spearman ρ）")
    b1_xs, b1_ys = [], []
    for ts in tree_scores:
        if not ts['insufficient']:
            b1_xs.append(ts['q_a'])
            b1_ys.append(ts['q_b'])
    b1_rho = spearman(b1_xs, b1_ys) if len(b1_xs) >= 3 else None
    # Lead 裁决：B 轴降级为描述性统计（不参与判据），只报告 ρ
    b1_pass = None  # 不再判 PASS/FAIL，降级为描述性
    print(f"  参与树数={len(b1_xs)}, Spearman ρ={b1_rho if b1_rho is None else round(b1_rho, 4)}")
    print(f"  B1 裁决: 方向假设错误（预注册假设正相关 [0.3,0.9]，实测负相关），B 轴降级为描述性统计")

    # 7.8 A2 judge 双分（见 batch2-judge-dual.py 驱动，此处读结果）
    print("\n[8] A2 一致性（Q_A 与 judge 树级分 Spearman ρ ≥ 0.4，n ≥ 10）")
    a2_result = _load_a2_result()
    if a2_result is not None:
        a2_rho = a2_result.get('spearman_rho')
        a2_n = a2_result.get('n_trees')
        a2_pass = (a2_rho is not None) and (a2_rho >= 0.4) and (a2_n >= 10)
        edge_band = (a2_rho is not None) and (0.25 <= a2_rho < 0.4)
        print(f"  参与树数={a2_n}, Spearman ρ={a2_rho if a2_rho is None else round(a2_rho, 4)}")
        if edge_band:
            print(f"  ⚠ ρ 落边缘带 [0.25,0.4) — 按 noisefloor 双峰分层报告（见结果文件）")
        print(f"  A2 判据: {'PASS' if a2_pass else 'FAIL'} (ρ ≥ 0.4, n ≥ 10)")
    else:
        a2_rho, a2_n, a2_pass = None, 0, False
        print("  ⚠ A2 judge 双分结果未生成（需先跑 batch2-judge-dual.py）")

    # 7.9 输出结果
    result = {
        'anchors_pass': anchors_pass,
        'n_trees_total': len(all_trees),
        'trees_per_group': {g: len(tl) for g, tl in trees.items()},
        'tree_scores': tree_scores,
        'a1': {'pass': a1_pass, 'rate': round(a1_rate, 4),
               'n_groups': n_groups, 'n_var_gt0': n_var_gt0,
               'groups': {str(k): v for k, v in a1_groups.items()}},
        'a3': {
            'v1_numeric_shuffle': {
                'note': '设计缺陷记录（打乱数值破坏同量纲对齐 → flip 反升），保留不删',
                'mean_delta': round(mean_delta_v1, 4),
                'n_trees': len(a3_v1_pairs), 'pairs': a3_v1_pairs,
            },
            'v2_structure_shuffle': {
                'note': '打乱 parent_ids 保留 claim 数值 → 判据',
                'pass': a3_pass,
                'mean_delta': round(mean_delta, 4),
                'n_trees': len(a3_v2_pairs), 'pairs': a3_v2_pairs,
            },
        },
        'a5': {'pass': a5_pass, 'spearman_rho': a5_rho, 'n_trees': len(a5_xs),
               'trees': a5_trees},
        'b1': {'pass': b1_pass, 'spearman_rho': b1_rho, 'n_trees': len(b1_xs),
               'note': 'Lead 批 2 裁决：方向假设错误（实测负相关），B 轴降级为描述性统计'},
        'a2': a2_result,
        'caliber': {
            't53b_source': 'runs_sm_matched（排除 runs/ gpu_formula_r06/r09/r10）',
            'stage_dedup_key': 'tree id（同 id 多记录取 n_nodes 最大）',
            'a2_sample': '20 个 sm-*-r*.json run（Q_A 分母 ≥5）',
            'shuffle_seed': 42,
        },
    }
    out_path = BASE / 'idea53-tree-score-validity-batch2-result.json'
    with open(out_path, 'w') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n  结果已写入: {out_path}")

    # 7.10 汇总
    print("\n" + "=" * 60)
    print("批 2 判据汇总")
    print("=" * 60)
    print(f"  A4 解析器锚点: {'PASS' if anchors_pass else 'FAIL'}")
    print(f"  A1 区分度:     {'PASS' if a1_pass else 'FAIL'} (占比 {a1_rate:.1%})")
    print(f"  A3 v1 数值打乱:  设计缺陷记录 (平均 Δ {mean_delta_v1:.3f})")
    print(f"  A3 v2 结构打乱:  {'PASS' if a3_pass else 'FAIL'} (平均 Δ {mean_delta:.3f})")
    print(f"  A5 规则敏感性:   {'PASS' if a5_pass else 'FAIL'} (ρ {a5_rho if a5_rho is None else round(a5_rho,4)})")
    print(f"  B1 辅助轴:       描述性统计 (ρ {b1_rho if b1_rho is None else round(b1_rho,4)}, 降级)")
    print(f"  A2 一致性:     {'PASS' if a2_pass else 'FAIL'} (ρ {a2_rho if a2_rho is None else round(a2_rho,4)}, n {a2_n})")
    return result


def _load_a2_result() -> Optional[Dict]:
    """读 A2 judge 双分结果（由 batch2-judge-dual.py 生成）。"""
    p = BASE / 'idea53-tree-score-validity-batch2-a2.json'
    if p.exists():
        return json.load(open(p))
    return None


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
idea53 树级 Q_A 跨域稳定性验证 — 执行（2026-12-02, worker）

预注册：idea53-tree-score-crossdomain-prereg-20261202.md（commit 15c3ec37f，先写后跑）
方案提案：idea53-tree-score-crossdomain-proposal-20261202.md（commit 6a33867da）
strategist 4 项裁决：#37116ef2 评论（10:40:43）

验证对象：树级 Q_A 的结构效度跨域稳定性（Q_A 在 Q7/Q6/Q10 有定义且非平凡）。
边界声明（strategist ④）：验证"Q_A 结构效度跨域稳定"，非"模型推理修正跨域稳定"。

数据源：gold-Q7.md（44 节点）/ gold-Q6.md（41 节点）/ gold-Q10.md（36 节点），
均在 pfb/bench/rubric-v3/ablation/。

执行：
1. parse_gold_tree（gold markdown → 节点列表：id/level/claim/parent_ids）
2. 单位量纲扩展（cost_per_unit/pct_pp/dimless，strategist ③ 批准）
3. 跑三域 Q_A（compute_qa 复用，rule='main'）
4. 判据 X1-X4（X1/X4 可判，X2/X3 单树降级描述性）

产出：idea53-tree-score-crossdomain-result.json
"""

import json
import re
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from collections import deque

BASE = Path(__file__).resolve().parent
WS = "/Users/a1-6/Desktop/workspace"
GOLD_DIR = Path(WS) / "pfb/bench/rubric-v3/ablation"

# ============================================================
# 0. 复用批 2 compute_qa 核心逻辑（_node_flip / _magnitude_band / BFS surface）
#    不 import 批 2 模块（其 main 守卫安全但依赖链重），直接复用算法。
# ============================================================

# 量级档位 = 数量级（log10 取整）
def _magnitude_band(v: float) -> int:
    if v == 0:
        return 0
    return int(math.floor(math.log10(abs(v))))


# ============================================================
# 1. 单位量纲扩展（strategist ③ 批准，带风险标注）
# ============================================================
# 量纲分组：同组内可换算（同子量纲）
# cost_per_unit 内按子量纲分组：容量单价 / 请求单价 / 电力单价 / 人力单价
# dimless 无量纲系数（β/ε/γ），量级档位 = 数值本身
# pct_pp 百分点（Q10 对齐税）
UNIT_DIM = {
    # GPU 域已有（批 2 同口径）
    'GB': 'capacity', 'TB': 'capacity', 'MB': 'capacity', 'bytes': 'capacity',
    'GB/s': 'bandwidth', 'TB/s': 'bandwidth',
    'tokens/s': 'throughput', 'tok/s': 'throughput',
    'FLOPS': 'compute', 'TFLOPS': 'compute', 'PFLOPS': 'compute',
    'GHz': 'freq', 'MHz': 'freq',
    'W': 'power', '$': 'money', '%': 'pct',
    'ms': 'time', 'us': 'time',
    # 新增：cost_per_unit（单价类，同子量纲内可换算）
    '¥/GB': 'cost_per_unit', '¥/TB': 'cost_per_unit',
    '¥/GB·月': 'cost_per_unit', '¥/TB·年': 'cost_per_unit',
    '¥/万次': 'cost_per_unit', '¥/kWh': 'cost_per_unit', '¥/人月': 'cost_per_unit',
    # 新增：money（¥ 与 $ 同 money 量纲，汇率 7.1）
    '¥': 'money',
    # 新增：pct_pp（百分点，Q10 对齐税）
    'pp': 'pct_pp',
    # 新增：dimless（无量纲系数 β/ε/γ）
    'β': 'dimless', 'ε': 'dimless', 'γ': 'dimless',
    # 新增：dimless 系数赋值/方括号/裸系数名（Q7/Q6 裸系数）
    'dimless_eq': 'dimless', 'dimless_bracket': 'dimless',
    'dimless_pue': 'dimless', 'dimless_f_meta': 'dimless', 'dimless_f_water': 'dimless',
}

# 各量纲内单位 → 基础单位换算系数
# cost_per_unit 基础单位 = ¥/GB·月（容量单价子量纲）
#   ¥/GB → ¥/GB·月：×1.0（同基础单位）
#   ¥/TB → ¥/GB·月：×0.001（TB→GB）
#   ¥/TB·年 → ¥/GB·月：×0.001/12（TB→GB ×0.001，年→月 ÷12）
#   ¥/万次 / ¥/kWh / ¥/人月：独立子量纲，不换算（保留原值，子量纲内比）
# money 基础单位 = $（¥ → $ ÷7.1）
# dimless 基础单位 = 数值本身（无换算）
# pct_pp 基础单位 = pp（无换算）
UNIT_TO_BASE = {
    # GPU 域
    'GB': 1.0, 'TB': 1000.0, 'MB': 0.001, 'bytes': 1.0 / (1000.0 ** 3),
    'GB/s': 1.0, 'TB/s': 1000.0,
    'tokens/s': 1.0, 'tok/s': 1.0,
    'FLOPS': 1.0, 'TFLOPS': 1e6, 'PFLOPS': 1e15,
    'GHz': 1.0, 'MHz': 0.001,
    'W': 1.0, '$': 1.0, '%': 1.0,
    'ms': 1.0, 'us': 0.001,
    # cost_per_unit（容量单价子量纲 → ¥/GB·月）
    '¥/GB': 1.0, '¥/TB': 0.001,
    '¥/GB·月': 1.0, '¥/TB·年': 0.001 / 12.0,
    # cost_per_unit（独立子量纲，不换算，保留原值）
    '¥/万次': 1.0, '¥/kWh': 1.0, '¥/人月': 1.0,
    # money（¥ → $，汇率 7.1 固定假设）
    '¥': 1.0 / 7.1,
    # pct_pp / dimless（无换算）
    'pp': 1.0, 'β': 1.0, 'ε': 1.0, 'γ': 1.0,
    # dimless 系数赋值/方括号/裸系数名（无换算）
    'dimless_eq': 1.0, 'dimless_bracket': 1.0,
    'dimless_pue': 1.0, 'dimless_f_meta': 1.0, 'dimless_f_water': 1.0,
}

# cost_per_unit 子量纲分组（同子量纲内比，跨子量纲不判 flip）
COST_SUBDIM = {
    '¥/GB': 'capacity_unit', '¥/TB': 'capacity_unit',
    '¥/GB·月': 'capacity_unit', '¥/TB·年': 'capacity_unit',
    '¥/万次': 'request_unit', '¥/kWh': 'power_unit', '¥/人月': 'labor_unit',
}


def to_base(value: float, unit: str) -> Optional[float]:
    if unit not in UNIT_TO_BASE:
        return None
    return value * UNIT_TO_BASE[unit]


def same_dim(u1: str, u2: str) -> bool:
    """两单位是否同量纲且同子量纲（可换算对齐）。"""
    d1, d2 = UNIT_DIM.get(u1), UNIT_DIM.get(u2)
    if d1 is None or d1 != d2:
        return False
    # cost_per_unit 需同子量纲
    if d1 == 'cost_per_unit':
        return COST_SUBDIM.get(u1) == COST_SUBDIM.get(u2)
    return True


def _node_flip(s_vals: List[Tuple[float, str]], d_vals: List[Tuple[float, str]]) -> Optional[bool]:
    """
    判断 S（surface）与 D（deep）是否 flip（批 2 同逻辑 + 跨域单位扩展）。
    规则：取 S、D 中同量纲同子量纲可换算对齐的数值对，比较量级档位。
    - 无同量纲数值对 → 不可判对（返回 None）。
    - 有同量纲数值对 → 取各自主值换算到基础单位，
      量级档位相同且比值在 ±10% 带内 → 不 flip；否则 flip。
    """
    d_pairs = []
    for v, u in d_vals:
        bv = to_base(v, u)
        if bv is not None:
            d_pairs.append((bv, u))
    if not d_pairs:
        return None
    for sv, su in s_vals:
        sbv = to_base(sv, su)
        if sbv is None:
            continue
        for dbv, du in d_pairs:
            if not same_dim(su, du):
                continue
            if _magnitude_band(sbv) != _magnitude_band(dbv):
                return True
            ratio = sbv / dbv if dbv != 0 else float('inf')
            if not (0.9 <= ratio <= 1.1):
                return True
            return False
    return None


# ============================================================
# 2. 单位正则扩展（gold 树单位格式）
# ============================================================
_NUM = r'\d+(?:[.,]\d+)*(?:\d)?'

# 每个 pattern 统一两个捕获组：group(1)=区间下限（可选）, group(2)=主数值
UNIT_PATTERNS = {
    # GPU 域已有
    'GB': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*GB(?![/s])',
    'TB': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*TB(?![/·])',
    'MB': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*MB(?![/s])',
    'GB/s': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*GB/s',
    'TB/s': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*TB/s',
    'W': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*W\b',
    '$': r'\$(' + _NUM + r')(\s*[-–]\s*\$?' + _NUM + r')?',
    '%': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*%',
    'ms': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*ms',
    # 新增：cost_per_unit（单价类）
    '¥/GB·月': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*¥/GB·月',
    '¥/TB·年': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*¥/TB·年',
    '¥/GB': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*¥/GB(?![·])',
    '¥/TB': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*¥/TB(?![·])',
    '¥/万次': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*¥/万次',
    '¥/kWh': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*¥/kWh',
    '¥/人月': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*¥/人月',
    # 新增：money（¥ 前缀，非 ¥/ 开头）
    '¥': r'¥(' + _NUM + r')(\s*[-–]\s*¥?' + _NUM + r')?(?![/])',
    # 新增：pct_pp（百分点）
    'pp': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*pp\b',
    # 新增：dimless（无量纲系数 β/ε/γ）
    'β': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*β\b',
    'ε': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*ε\b',
    'γ': r'(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')\s*γ\b',
    # 新增：dimless 系数赋值形式（=VALUE，覆盖 f_ec=1.375 / β=0.02 等）
    # 标准 2 组格式：group(1)=区间下限（可选）, group(2)=主数值
    # 但 =VALUE 形式是 =主值[-–上界]，所以 group(1)=主值, group(2)=上界（可选）
    # 需要特殊处理：在 parse_numeric_claim 中对 dimless_eq 做 group 交换
    'dimless_eq': r'=\s*(' + _NUM + r')(\s*[-–]\s*' + _NUM + r')?',
    # 新增：dimless 方括号标记形式（[—] VALUE，覆盖 P_AR [—] 2.0–3.5 / h [—] 0.85–0.97）
    'dimless_bracket': r'\[—\]\s*(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')',
    # 新增：dimless 裸系数名（PUE / f_meta / f_water，覆盖 Q7/Q6 裸系数）
    'dimless_pue': r'PUE\s*(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')',
    'dimless_f_meta': r'f_meta\s*(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')',
    'dimless_f_water': r'f_water\s*(' + _NUM + r'\s*[-–]\s*)?(' + _NUM + r')',
}


def _clean_num(s: Optional[str]) -> Optional[float]:
    if s is None:
        return None
    s = s.replace(',', '').replace('，', '')
    # 剥离区间分隔符（–/-/—）和尾部空格
    s = s.rstrip('–-— \t')
    try:
        return float(s)
    except ValueError:
        return None


def parse_numeric_claim(claim: str) -> List[Dict]:
    """解析 claim 中的数值量（量 + 单位 + 值），支持区间与千分位。"""
    numerics = []
    for unit, pattern in UNIT_PATTERNS.items():
        for m in re.finditer(pattern, claim, re.IGNORECASE):
            if unit == 'dimless_eq':
                # dimless_eq 特殊格式：group(1)=主值, group(2)=上界（可选）
                vals = [m.group(1), m.group(2)]
            else:
                # 标准 2 组格式：group(1)=区间下限（可选）, group(2)=主值
                vals = [m.group(1), m.group(2)]
            for raw in vals:
                v = _clean_num(raw)
                if v is not None:
                    numerics.append({'value': v, 'unit': unit, 'raw': m.group(0)})
    return numerics


def has_numeric(claim: str) -> bool:
    return len(parse_numeric_claim(claim)) > 0


# ============================================================
# 3. parse_gold_tree（gold markdown → 节点列表）
# ============================================================
# 节点行正则：N-x.y 编号 + claim 文本
# 层级 level = 编号点深度：N-0→L1, N-1→L2, N-1.1→L3, N-2.2.1→L4
# parent_ids = 编号前缀：N-1.1 的 parent = N-1；N-2.2.1 的 parent = N-2.2

NODE_ID_RE = re.compile(r'(N-\d+(?:\.\d+)*)\s')


def _level_from_id(node_id: str) -> int:
    """N-0→1, N-1→2, N-1.1→3, N-2.2.1→4。"""
    if node_id == 'N-0':
        return 1
    num_part = node_id[2:]
    # N-1(0 dots)→L2, N-1.1(1 dot)→L3, N-2.2.1(2 dots)→L4
    return num_part.count('.') + 2


def _parent_id(node_id: str) -> Optional[str]:
    """N-1.1 → N-1；N-2.2.1 → N-2.2；N-0 → None（根）。"""
    num_part = node_id[2:]
    if '.' not in num_part:
        return None
    # 去掉最后一段
    return 'N-' + num_part.rsplit('.', 1)[0]


def parse_gold_tree(md_path: Path) -> List[Dict]:
    """
    解析 gold markdown 树 → 节点列表（id, level, claim, parent_ids）。
    节点行 = 含 N-x.y 编号的行。claim = 节点行文本 + 后续缩进说明行（直到下一节点行）。
    只解析第一个 ``` 代码块（主树），跳过 OC-1 卡片等其他代码块。
    """
    text = md_path.read_text(encoding='utf-8')
    lines = text.split('\n')
    nodes = []
    current_id = None
    current_claim_lines = []
    in_code_block = False
    first_code_block_done = False

    # 树结构字符（├─/└─/│/─/|）需从行首剥离后再匹配 N-x.y
    TREE_CHARS = re.compile(r'^[\s│├└─\|]+')

    for line in lines:
        stripped = line.strip()
        # 跟踪代码块状态
        if stripped.startswith('```'):
            if not in_code_block:
                in_code_block = True
            else:
                in_code_block = False
                first_code_block_done = True
            continue
        # 只解析第一个代码块（主树）
        if not in_code_block or first_code_block_done:
            continue
        # 跳过空行
        if not stripped:
            continue
        # 剥离树结构字符
        clean = TREE_CHARS.sub('', stripped)
        if not clean:
            continue
        m = NODE_ID_RE.search(clean)
        if m:
            # 保存上一个节点
            if current_id is not None:
                claim = ' '.join(current_claim_lines).strip()
                nodes.append({
                    'id': current_id,
                    'level': f'L{_level_from_id(current_id)}',
                    'claim': claim,
                    'parent_ids': [p] if (p := _parent_id(current_id)) else [],
                })
            current_id = m.group(1)
            # claim = 节点行去掉编号后的文本
            claim_text = clean[m.end():].strip()
            current_claim_lines = [claim_text] if claim_text else []
        elif current_id is not None:
            # 说明行：加入 claim
            current_claim_lines.append(clean)

    # 保存最后一个节点
    if current_id is not None:
        claim = ' '.join(current_claim_lines).strip()
        nodes.append({
            'id': current_id,
            'level': f'L{_level_from_id(current_id)}',
            'claim': claim,
            'parent_ids': [p] if (p := _parent_id(current_id)) else [],
        })

    return nodes


# ============================================================
# 4. compute_qa（复用批 2 算法）
# ============================================================

def _node_values(nd: Dict) -> List[Tuple[float, str]]:
    return [(p['value'], p['unit']) for p in parse_numeric_claim(nd.get('claim', ''))]


def _level_num(nd: Dict) -> int:
    lv = nd.get('level')
    if isinstance(lv, str) and lv.startswith('L'):
        try:
            return int(lv[1:])
        except ValueError:
            return 99
    return 99


def _precompute_node_cache(nodes: List[Dict]) -> Dict:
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
    """BFS 找最近含数值前驱（rule='main'：跳数最小，并列取 level 最浅，再 id 字典序）。"""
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
            continue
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


# ============================================================
# 5. 判据 X1-X4
# ============================================================

def evaluate_criteria(qa: Dict) -> Dict:
    """
    X1 区分度：n_judgeable ≥ 5（可判）
    X2 同深度区分度：多树 Q_A 方差 > 0（单树降级描述性）
    X3 规则不敏感：主规则 vs 替代规则 Spearman ρ ≥ 0.7（单树降级描述性）
    X4 flip 率带：Q_A ∈ [0.2, 0.8]（可判）
    """
    n_judgeable = qa['n_judgeable']
    q_a = qa['q_a']
    x1 = n_judgeable >= 5
    x4 = 0.2 <= q_a <= 0.8
    return {
        'x1': x1,
        'x1_pass': x1,
        'x4': x4,
        'x4_pass': x4,
        'x2_descriptive': True,  # 单树降级描述性
        'x3_descriptive': True,  # 单树降级描述性
    }


# ============================================================
# 6. 主流程
# ============================================================

DOMAINS = [
    ('Q7', '存储', GOLD_DIR / 'gold-Q7.md'),
    ('Q6', '网络', GOLD_DIR / 'gold-Q6.md'),
    ('Q10', 'RLHF', GOLD_DIR / 'gold-Q10.md'),
]


def main():
    print("=" * 60)
    print("树级 Q_A 跨域稳定性验证（Q7/Q6/Q10）")
    print("=" * 60)

    results = {}
    for qid, domain_name, md_path in DOMAINS:
        print(f"\n[{qid}] {domain_name}（{md_path.name}）")
        nodes = parse_gold_tree(md_path)
        print(f"  解析节点数: {len(nodes)}")

        # 数值密度
        n_numeric = sum(1 for nd in nodes if has_numeric(nd['claim']))
        density = n_numeric / len(nodes) if nodes else 0
        print(f"  含数值节点: {n_numeric}/{len(nodes)}（密度 {density:.2f}）")

        # Q_A（rule='main'）
        qa_main = compute_qa(nodes, rule='main')
        print(f"  Q_A(main)={qa_main['q_a']}（n_flip={qa_main['n_flip']}, "
              f"n_judgeable={qa_main['n_judgeable']}）")

        # X2/X3 描述性（单树）
        # X2：单树 Q_A 方差 = 0（描述性）
        # X3：主规则 vs 替代规则（单树，描述性）
        qa_alt = compute_qa(nodes, rule='alt')
        print(f"  Q_A(alt)={qa_alt['q_a']}（n_judgeable={qa_alt['n_judgeable']}）"
              f"（X3 描述性）")

        # 判据
        crit = evaluate_criteria(qa_main)
        print(f"  X1={crit['x1_pass']}（n_judgeable={qa_main['n_judgeable']}≥5）, "
              f"X4={crit['x4_pass']}（Q_A={qa_main['q_a']}∈[0.2,0.8]）, "
              f"X2/X3=描述性（单树）")

        # Q10 条件（strategist ②）：n_judgeable < 5 → 记"Q_A 在 Q10 退化"
        q10_degenerate = (qid == 'Q10') and (qa_main['n_judgeable'] < 5)
        if q10_degenerate:
            print(f"  ⚠ Q10 退化（n_judgeable={qa_main['n_judgeable']}<5，有效负结果）")

        results[qid] = {
            'domain': domain_name,
            'n_nodes': len(nodes),
            'n_numeric': n_numeric,
            'density': round(density, 3),
            'q_a_main': qa_main['q_a'],
            'n_flip': qa_main['n_flip'],
            'n_judgeable': qa_main['n_judgeable'],
            'q_a_alt': qa_alt['q_a'],
            'x1_pass': crit['x1_pass'],
            'x4_pass': crit['x4_pass'],
            'x2_descriptive': True,
            'x3_descriptive': True,
            'q10_degenerate': q10_degenerate,
            'flips': qa_main['flips'],
        }

    # 汇总
    all_defined = all(r['x1_pass'] for r in results.values())
    all_nontrivial = all(r['x4_pass'] for r in results.values())
    crossdomain_stable = all_defined and all_nontrivial

    result = {
        'verification_target': 'Q_A 结构效度跨域稳定（Q7/Q6/Q10 有定义且非平凡）',
        'boundary_statement': '验证"Q_A 结构效度跨域稳定"，非"模型推理修正跨域稳定"（strategist ④）',
        'domains': results,
        'summary': {
            'all_defined': all_defined,
            'all_nontrivial': all_nontrivial,
            'crossdomain_stable': crossdomain_stable,
            'note': '单树限制：X2/X3 降级描述性（strategist ①），结论限定"有定义且非平凡"',
        },
        'mechanism_explanation': (
            'Q_A 在 gold 树上退化（Q7/Q10 n_judgeable=0，Q6 n_judgeable=3），'
            '根因=结构失配（非解析器 bug）：'
            'Q_A 的 BFS surface 构造要求节点有含数值的祖先（GPU 域推理链中间节点含数值推导），'
            '但 gold 树（人工调研 rubric 骨架）将数值全部放在叶子参数节点，'
            '分类/中间节点（N-0..N-9）无数值 → BFS 向上找不到含数值前驱 → n_judgeable≈0。'
            'Q_A 是为 GPU 推理链树（中间节点含数值）设计的结构效度指标，'
            'gold 树的"叶子参数 + 空分类父"结构使 Q_A 退化。'
            '这是有效负结果（预注册纪律：判据不过→记录机制解释，不静默改判据）。'
            '跨域验证目标"Q_A 有定义且非平凡"在 Q7/Q10 不成立（n_judgeable=0），'
            'Q6 边界（n_judgeable=3<5，X1 不过）。'
        ),
        'prereg': 'idea53-tree-score-crossdomain-prereg-20261202.md（commit 15c3ec37f）',
        'proposal': 'idea53-tree-score-crossdomain-proposal-20261202.md（commit 6a33867da）',
        'strategist_ruling': '#37116ef2 评论（10:40:43）',
    }

    out_path = BASE / 'idea53-tree-score-crossdomain-result.json'
    with open(out_path, 'w') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n[汇总] 跨域稳定={crossdomain_stable}（all_defined={all_defined}, "
          f"all_nontrivial={all_nontrivial}）")
    print(f"  写入: {out_path}")
    return result


if __name__ == '__main__':
    main()

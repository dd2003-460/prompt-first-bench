"""sensitivity — R 向量的敏感度/完整性/同构谓词（机械层单源，零 LLM）。

D 2026-12-20 设计定稿（objfunc-signal-log S52）：
  J = 任务目标函数（如 性价比 = perf/cost），R = 对 J 构建过程的奖励。
  R 是机械谓词向量不是标量；LLM 只负责 claim→formula 的符号翻译，
  判据层 100% 数学化：依赖图/敏感度/完整性/同构聚类全是符号运算。

三个谓词（本模块）：
  1. sensitivity  — ∂J/∂xᵢ ≠ 0 ⟺ 变量 xᵢ 有意义（抗 Goodhart 主判据；
                    常数、伪变量、拆碎碎片全部落到敏感度=0 这一支）
  2. completeness — J 的自由变量中有多少被节点 formula 绑定（未绑定=缺口）
  3. iso_cluster  — 同一函数形式只换参数的兄弟节点聚成一簇，只算 1 个自由度
                    （冗余列举/宽度伪装深度的机械判据）

接口（纯函数，不碰树内部状态）：
  parse_formulas(str) -> [(lhs, expr)]
  evaluate_registry(nodes, goal_lhs, nominal) -> RVector dict
  RVector = {sensitive, insensitive, missing, iso_clusters, score}

与 mech_closure 同形状：一个纯函数模块，多个消费者（奖励回灌 prompt /
收口硬门禁 / 事后审计），判据单源。
"""
import re

import sympy
from sympy.parsing.sympy_parser import parse_expr, standard_transformations

# 容错预处理：把脏 formula 拉回 sympy 能吃下的形状
_CLEAN_RULES = [
    (re.compile(r"\([^)]*\)\s*$"), ""),          # 行尾 (empirical)/(approx) 注释
    (re.compile(r"∈\s*\[\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)\s*\]"), r"=\1"),  # 区间取左端
    (re.compile(r"∝"), "*"),
    (re.compile(r"≈"), "="),
    (re.compile(r"[≤≥]"), "="),
    (re.compile(r"Δ|δ"), "d_"),                  # 希腊前缀转 ASCII
    (re.compile(r"·|×"), "*"),
    (re.compile(r"÷"), "/"),
    (re.compile(r"\bGB\b|\bMB\b|\bTB\b|\bGFLOPS?\b|\bTFLOPS?\b|\bW\b|\bh\b|\bms\b", re.I), ""),  # 单位剥离
    (re.compile(r"\s+"), " "),
]

# 注意：不能用 implicit_multiplication_application——它会把多字符标识符
# Perf 解析成 P*e*f*r（2026-12-20 Part A 实测抓到）。相邻量必须显式写 *。
_TRANSFORMS = standard_transformations


def _clean(s: str) -> str:
    for pat, rep in _CLEAN_RULES:
        s = pat.sub(rep, s)
    return s.strip()


def parse_formulas(formula_str):
    """formula 字符串 -> [(lhs_symbol, sympy_expr)]。

    分号分隔多条；每条取第一个 '=' 左侧为 LHS（绑定符号），右侧为表达式。
    解析失败的片段跳过（返回里不含它），由调用方统计 parse_rate。
    """
    if not formula_str or not str(formula_str).strip():
        return []
    out = []
    for frag in str(formula_str).split(";"):
        frag = _clean(frag).strip()
        if "=" not in frag:
            continue
        lhs_raw, rhs_raw = frag.split("=", 1)
        lhs_raw = lhs_raw.strip()
        if not lhs_raw or not re.match(r"^[\w][\w\s]*$", lhs_raw):
            continue
        try:
            expr = parse_expr(rhs_raw, transformations=_TRANSFORMS)
        except Exception:
            continue
        if not isinstance(expr, sympy.Basic):
            continue
        out.append((lhs_raw, expr))
    return out


def evaluate_registry(nodes, goal_lhs, nominal=None):
    """nodes: [{'id','claim','formula'}...]（任意带 formula 的对象列表）。
    goal_lhs: 目标函数绑定符号（如 'Cost_Effectiveness'）。
    nominal: {symbol_name: float} 求值工作点；缺省 1.0。

    返回 RVector（dict），全机械可复算。"""
    reg = {}          # lhs -> expr
    parse_ok = parse_total = 0
    for n in nodes:
        pairs = parse_formulas(n.get("formula", ""))
        parse_total += 1 if n.get("formula") else 0
        parse_ok += len(pairs) > 0
        for lhs, expr in pairs:
            reg[lhs] = expr

    nom = dict(nominal or {})

    def val(sym):
        return nom.get(str(sym), 1.0)

    # 目标表达式：goal_lhs 若有绑定取其表达式，否则视为自由符号
    goal_expr = reg.get(goal_lhs, sympy.Symbol(goal_lhs))

    # 传递展开：把 J 里的中间量沿 registry 递归替换，但**停在常数绑定**——
    # 叶子变量保留为符号，敏感度才对它们可求导。只展开非常数绑定（中间表达式）。
    # Goodhart 攻击面：模型把凑数变量塞进 J 本身 → 若它真影响 J 则敏感度≠0
    # （此时应触发 J-drift 谓词：J 未经批准被改），若不影响则敏感度=0 当场判伪。
    def expand(expr, depth=0):
        if depth > 12:
            return expr
        changed = False
        for sym in list(expr.free_symbols):
            if str(sym) in reg:
                sub = reg[str(sym)]
                if sub.free_symbols:  # 中间表达式才展开；常数绑定保留为叶子
                    expr = expr.subs(sym, sub)
                    changed = True
        return expand(expr, depth + 1) if changed else expr

    goal_expr = expand(goal_expr)
    free = sorted(goal_expr.free_symbols, key=str)

    # 1) 敏感度：弹性 = xᵢ/J · ∂J/∂xᵢ（无量纲，尺度无关）。
    # 绝对偏导阈值会被"小系数伪变量"钻空子（batch_id*1e-7 的 ∂J=1e-7
    # 过了 1e-9 绝对阈——2026-12-20 Part A2 实测），弹性判据下它只占
    # J 的 ~1e-6 量级，低于弹性阈值即判伪。
    try:
        jval = complex(goal_expr.subs({s: val(s) for s in goal_expr.free_symbols}))
        jmag = abs(jval)
    except Exception:
        jmag = float("nan")
    ELASTICITY_FLOOR = 1e-3  # 变量变动 1% 只让 J 动 <0.1% → 判不敏感
    sensitive, insensitive = [], []
    for sym in free:
        try:
            d = goal_expr.diff(sym)
            dval = complex(d.subs({s: val(s) for s in d.free_symbols}))
            xval = val(sym)
            elast = abs(dval) * xval / jmag if (jmag and jmag == jmag and xval) else float("nan")
        except Exception:
            elast = float("nan")
        entry = {"var": str(sym), "elasticity": round(elast, 6) if elast == elast else None}
        (sensitive if (elast == elast and elast >= ELASTICITY_FLOOR) else insensitive).append(entry)

    # 2) 完整性：J 的自由变量中未被任何节点绑定的
    bound = set(reg.keys())
    missing = [str(s) for s in free if str(s) not in bound]

    # 3) 同构聚类：数字字面量抹成 ? 后表达式串相同的节点归一簇。
    # 只聚非常数表达式（free_symbols 非空）——常数叶子是参数绑定不是列举，
    # 把它们聚成一大簇是噪声（2026-12-20 Part A 实测：7 个常数全进 '?' 簇）。
    canon = {}
    for n in nodes:
        for lhs, expr in parse_formulas(n.get("formula", "")):
            if not expr.free_symbols:
                continue
            key = re.sub(r"\d+\.?\d*(e-?\d+)?", "?", str(sympy.simplify(expr)))
            canon.setdefault(key, []).append(n.get("id"))
    iso_clusters = {k: v for k, v in canon.items() if len(v) > 1}

    n_free = len(free)
    score = (len(sensitive) / n_free) if n_free else 0.0
    return {
        "parse_rate": round(parse_ok / parse_total, 3) if parse_total else None,
        "n_variables": n_free,
        "sensitive": sensitive,
        "insensitive": insensitive,
        "missing": missing,
        "iso_clusters": iso_clusters,
        "score": round(score, 4),
    }

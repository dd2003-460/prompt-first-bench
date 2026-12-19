"""evidence_tier — 信源分层机械层（零 LLM，单源）。

D 2026-12-19 指令（anti-enum 臂 KV 矛盾实证后）：
  "来源排序可以，并且真实推理只能用 0/1"
  —— verified 资格二值化：只有 tier 0/1 能支撑 verified，tier 2/3 上限 degraded；
     全序 0<1<2<3 只在矛盾裁决时作"谁更可信"输入。

背景（12-19 数据）：P3_VERIFY 的"经验事实排除条款"被 source=knowledge 豁免条款
绕穿——744 节点 87% 自标 knowledge，671MB 阵营（漏乘 32 层的错误值）全 verified
零检索；唯一真检索的 N358（16GB 正确值）反被判 degraded（检索到百度百科汉字词条）。
根因：source 由模型自填、无机械校验。本模块把 source 判定从模型手里收走：

tier 定义（通用层，L2 换题测试过——换成"调研口红市场"照样成立）：
  0 = 机械闭合：claim/formula 有显式等式且 mech_closure 全部通过
      （算术闭合 = 环内唯一的廉价真值，等价"实测"）
  1 = 权威来源：题面给定 (source=given) / 官方规格页 / arXiv / 论文
  2 = 转述：wiki / 博客 / UGC / 检索但来源无关 / 定性无来源
  3 = 无来源：含具体数值但零检索、无闭合等式（自标注后门堵死处）

分层：权威域名列表走域包注入（PFB_EVIDENCE_DOMAIN_FILE），
本文件零域词汇——通用层只认"有没有闭合等式 / 有没有检索 / 域名在不在
注入的权威列表里"。

机械规则（本模块是单源，verify 路径与事后回归脚本共用）：
  CAP    : tier 2/3 且 status==verified → degraded（附 [tier-cap] 证据）
  PROMOTE: tier 0 且 status==degraded 且无未消解矛盾 → verified
           （12-19 实证：N358 被"来源无关"误降，闭合通过即应回升）
  tier 1 不自动晋升：来源"相关性"需要判断（百度百科汉字词条 = 有检索但
  来源无关 = tier 2），机械层裁定不了，留给 LLM verify。
"""
import os
import re

from mech_closure import check_closures

# 含具体数值 = 经验性断言（自标注后门的触发条件）。
# L2 分层（12-19 自查：初版把 GB/FLOPS/tokens/s 焊进通用层 = 同款泄漏）：
# 通用层只认"数字 + 可选单位后缀"；单位词表由域包注入
# (PFB_EVIDENCE_UNITS_FILE, 每行一个单位, # 注释)。无单位词表时
# fallback 到裸数字——口红市场的 "$35/支"、"市占率 12%" 照样命中。
_UNITS_PATH = os.environ.get("PFB_EVIDENCE_UNITS_FILE", "")
_UNIT_WORDS = []
if _UNITS_PATH and os.path.exists(_UNITS_PATH):
    with open(_UNITS_PATH, encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#"):
                _UNIT_WORDS.append(_line)

if _UNIT_WORDS:
    _NUMERIC_CLAIM = re.compile(
        r"\d+(?:\.\d+)?\s*(?:" + "|".join(map(re.escape, _UNIT_WORDS)) + r")")
else:
    _NUMERIC_CLAIM = re.compile(r"\d+(?:\.\d+)?")

# 等式因子豁免集（strict 模式：这些值不需在 param_table 声明来源）。
# 通用层只含乘法单位元 1.0（数学公理，任何域成立）。
# 域特定定义常数（如 T0: 2 = FP16 字节/元素）由域包注入
# (PFB_EVIDENCE_CONSTANTS_FILE, 每行一个常数, # 注释)。
# 12-19 修：初版把 2.0 硬编码进通用层（"2 = 字节/元素"是 T0 域定义，
# 口红题里 "2支装/2折" 的 2 是真实业务量却被豁免）= 结构层偷藏域数据。
_EXEMPT_FACTORS: set = {1.0}
_CONSTANTS_PATH = os.environ.get("PFB_EVIDENCE_CONSTANTS_FILE", "")
if _CONSTANTS_PATH and os.path.exists(_CONSTANTS_PATH):
    with open(_CONSTANTS_PATH, encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#"):
                try:
                    _EXEMPT_FACTORS.add(float(_line))
                except ValueError:
                    pass

# 默认权威域名（通用学术/官方渠道，非域词汇）。
# 域包可通过 PFB_EVIDENCE_DOMAIN_FILE 追加（每行一个域名后缀，# 注释）。
_DEFAULT_AUTHORITATIVE_SUFFIXES: tuple[str, ...] = (
    "arxiv.org", "doi.org", "aclanthology.org", "openreview.net",
    "ieee.org", "acm.org", "nature.com", "sciencedirect.com",
    "springer.com", "wikipedia.org",
)


def _load_authoritative_suffixes() -> set:
    suffixes: set = set(_DEFAULT_AUTHORITATIVE_SUFFIXES)
    path = os.environ.get("PFB_EVIDENCE_DOMAIN_FILE", "")
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    suffixes.add(line.lower())
    return suffixes


_AUTH_SUFFIXES = _load_authoritative_suffixes()

# 题面值注册表：register_question_values(question) 在 run 开始时调，
# strict tier 0 判定时等式因子可豁免声明（题面给定的常数）。
_QUESTION_VALUES: set = set()


def register_question_values(question):
    """从题面解析数值常量（strict tier 0 的豁免集）。

    12-19 修: 初版硬编码 GB|TB|MB|万|亿|美元|元|ms|Hz = 同款域泄漏
    （与 _NUMERIC_CLAIM 初版同病，只修了一半）。改为复用 _UNIT_WORDS
    域包注入；无单位词表时 fallback 到裸数字（口红市场题面 "$35/支"
    照样注册）。
    """
    global _QUESTION_VALUES
    vals = set()
    if _UNIT_WORDS:
        pat = r"(\d+(?:\.\d+)?)\s*(?:" + "|".join(map(re.escape, _UNIT_WORDS)) + r")"
    else:
        pat = r"\d+(?:\.\d+)?"
    for m in re.finditer(pat, question or ""):
        try:
            vals.add(float(m.group(1) if m.lastindex else m.group(0)))
        except ValueError:
            pass
    _QUESTION_VALUES = vals
    return sorted(vals)


def _url_host(url):
    m = re.match(r"https?://([^/]+)", url or "")
    return m.group(1).lower() if m else ""


def _host_is_authoritative(url):
    host = _url_host(url)
    return any(host == s or host.endswith("." + s) for s in _AUTH_SUFFIXES)


def has_numeric_claim(claim):
    """claim 是否含具体数值（经验性断言的标志）。"""
    return bool(_NUMERIC_CLAIM.search(claim or ""))


def evidence_tier(node, strict: bool = False, registry=None):
    """机械判定节点证据层级 0-3。node 需有 claim/formula/source/retrieval_sources。

    strict=True 时 tier 0 收紧：等式里每个非 1/非 2 的因子必须在
    param_table 声明（source ∈ given/authoritative，或 ref 指向
    registry 中 status==verified 的上游节点）或题面值注册表里，
    否则只算"闭合"不算"实测"（降 tier 2）。这是防 N566 型错误的
    关键：N566 的等式机械闭合（536.87MB 确实是那个漏乘 32 层的式子的
    正确结果），但 32/8/128 这些架构常数没声明来源——strict 下抓得住。

    12-19 修（自查三处）：
    - 初版实现不查 param_table 的 source 字段（docstring 说要查）——
      模型自填 source=other 的声明也能过。现只认 given/authoritative。
    - symbolic 因子（如 "layers"）float() 直接崩——现按未声明处理
      （strict 要求 symbol 也进 param_table 带数值）。
    - ref 字段初版完全没消费——现支持 ref 指向上游 verified 节点
      （N358 型：8000 tokens/s、2MB 这类中间量来自上游已验证节点）。
      registry = {node_id: node}，None 时 ref 声明无效。
    """
    text = (getattr(node, "claim", "") or "") + " " + (getattr(node, "formula", "") or "")
    closures = check_closures(text)
    if closures and all(ok for _l, _r, _ratio, ok, _s in closures):
        if strict:
            # 只取等式链里的因子（check_closures 同款正则），不取叙述数字
            from mech_closure import _EQUATION
            factors = set()
            for m in _EQUATION.finditer(text):
                chain = m.group("chain")
                for x in re.split(r"[*×]", chain):
                    try:
                        v = float(x.strip().replace(",", ""))
                    except ValueError:
                        factors.add(x.strip())  # symbolic 因子：按未声明处理
                        continue
                    if v not in _EXEMPT_FACTORS:
                        factors.add(v)
                if m.group("div"):
                    try:
                        v = float(m.group("div").replace(",", ""))
                    except ValueError:
                        factors.add(m.group("div").strip())
                        continue
                    if v not in _EXEMPT_FACTORS:
                        factors.add(v)
                # 结果端 (res) 是算出来的，不需声明——只查输入常数
            declared = set()
            for p in (getattr(node, "param_table", None) or []):
                if not isinstance(p, dict):
                    continue
                src = p.get("source", "other")
                ref = str(p.get("ref", "") or "").strip()
                # ref 路径：上游节点已 verified = 该值有独立证据链
                if ref and registry is not None:
                    up = registry.get(ref)
                    if up is not None and getattr(up, "status", "") == "verified":
                        try:
                            declared.add(float(p.get("value")))
                        except (ValueError, TypeError):
                            pass
                        continue
                if src not in ("given", "authoritative"):
                    continue  # 自填 other/空 source 的声明不算数
                try:
                    declared.add(float(p.get("value")))
                except (ValueError, TypeError):
                    pass
            declared |= _QUESTION_VALUES
            if factors - declared:
                return 2  # 闭合但常数无声明来源：算术闭合≠实测
        return 0  # 机械闭合：算术闭合 = 环内廉价真值
    srcs = getattr(node, "retrieval_sources", None) or []
    if srcs:
        return 1 if any(_host_is_authoritative(s.get("url")) for s in srcs) else 2
    if (getattr(node, "source", "") or "") == "given":
        return 1  # 题面给定值 = 权威（无检索但非自标注）
    if has_numeric_claim(text):
        return 3  # 含具体数值 + 零来源 = 自标注后门
    return 2  # 定性断言无来源：转述档


TIER_NAMES = {0: "机械闭合(算术闭合=实测)", 1: "权威来源", 2: "转述/来源无关", 3: "无来源"}


def tier_line(node):
    """裁决 prompt / fact table 用的单行 tier 标注。"""
    t = evidence_tier(node)
    srcs = getattr(node, "retrieval_sources", None) or []
    src_desc = "; ".join(_url_host(s.get("url")) for s in srcs[:3]) or "无检索"
    return f"[证据层 tier={t} {TIER_NAMES[t]} | 来源: {src_desc}]"


def apply_tier_cap(nodes, strict: bool = False, registry=None):
    """tier 2/3 的 verified 节点强制降级。返回 [(id, old, new, tier)]。"""
    flips = []
    for n in nodes:
        t = evidence_tier(n, strict=strict, registry=registry)
        if t >= 2 and n.status == "verified":
            n.status = "degraded"
            n.evidence = f"[tier-cap t{t}] {n.evidence}"[:500]
            flips.append((n.id, "verified", "degraded", t))
    return flips


def promote_tier0(nodes, contradiction_ids=frozenset(), strict: bool = False, registry=None):
    """tier 0 且 degraded 且无未消解矛盾 → verified。返回 [(id, old, new)]。

    只升 tier 0（机械闭合通过）：tier 1 的"来源支持"需要相关性判断
    （N358 的百度百科汉字词条是 tier 2 的来源），机械层裁定不了，
    留给 LLM verify——所以晋升路径只有闭合这一条。
    """
    ups = []
    for n in nodes:
        if n.status != "degraded" or n.id in contradiction_ids:
            continue
        if evidence_tier(n, strict=strict, registry=registry) == 0:
            n.status = "verified"
            n.evidence = f"[tier-promote t0] {n.evidence}"[:500]
            ups.append((n.id, "degraded", "verified"))
    return ups

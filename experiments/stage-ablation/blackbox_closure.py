# -*- coding: utf-8 -*-
"""blackbox_closure.py — 黑盒收口模块（T8：状态机黑盒收口固化 + 外部遍历截止判定）。

设计依据（experiments/stage-ablation/blackbox-probe.py E1-E4 实验）：
- E1 (C 臂, commit 74b932a43)：全套 prompt（全景+原因+格式清单）→ 27b 产出
  14 承重黑盒表 + 全有限区间 + 数值重算
- E2 (OOD, commit 1180de908)：跨域部分崩塌 → 深度不可靠，需外部验证兜底
- E4 (B 臂, commit 04c977129)：动机句管存在性，格式清单管深度 → 两者都要
- D 12-06："不加限制=早停" → 截止判定必须外部化（外部遍历，非模型自评）

两个对外函数（签名即契约；s5_state_machine.py 只 import 这两个，不摸本模块内部）：
- build_blackbox_prompt(question, nodes) -> str
- check_blackbox_completeness(nodes, blackbox_report) -> dict

nodes 参数兼容 NodeRecord 对象（.status/.id 属性）和 dict（["status"]/["id"]）。
"""
import re
from collections import Counter


# ─────────────────────────────────────────────
# 内部 helper（不对外暴露）
# ─────────────────────────────────────────────

def _status(n) -> str:
    """取节点 status，兼容 NodeRecord 对象与 dict。"""
    st = getattr(n, "status", None)
    if st is None and isinstance(n, dict):
        st = n.get("status")
    return st or ""


def _nid(n) -> str:
    """取节点 id，兼容 NodeRecord 对象与 dict。"""
    v = getattr(n, "id", None)
    if v is None and isinstance(n, dict):
        v = n.get("id")
    return str(v) if v is not None else ""


def _id_in_text(nid: str, text: str) -> bool:
    """节点 id 是否出现在 text 里（带边界：N1 不误配 N10/N12 的前缀）。"""
    if not nid or not text:
        return False
    return re.search(re.escape(nid) + r"(?!\d)", text) is not None


# ─────────────────────────────────────────────
# 对外函数 1：merge 步 prompt 段
# ─────────────────────────────────────────────

def build_blackbox_prompt(question: str, nodes: list) -> str:
    """生成"任务全景 + 原因 + 黑盒收口指令①②③④"文本段（供 merge 步拼进 prompt 末尾）。

    全景数字从 nodes 的 status 分布自动生成（Counter：verified/degraded/pending）。
    模板参考 blackbox-probe.py 的 build_prompt()（E1 C 臂，L33-69），但只取
    【任务全景】【原因】【黑盒收口指令】三段——不含节点 claim 列表
    （merge 步已有各层 parts，节点信息不重复注入）。
    question 参数保留在签名里（契约稳定），当前模板不直接嵌入题目原文
    （merge prompt 前面已含【问题】段，避免重复 + 防泄漏面扩大）。
    """
    sc = Counter(_status(n) for n in nodes)
    n_ver = sc.get("verified", 0)
    n_deg = sc.get("degraded", 0)
    n_pen = sc.get("pending", 0)
    n_tot = len(nodes)
    # 枚举下限（D 12-06："不加限制=早停"——27b 自发只挑 5-8 个"最重要"黑盒，
    # 漏掉承重节点）。E1 实测全套指令下 27b 产出 14 个承重黑盒；
    # 下限取 degraded+pending 的 12%（123→15），给枚举一个外部锚点。
    n_floor = max(10, (n_deg + n_pen) * 3 // 25)
    return (
        f"【任务全景——你在做什么】\n"
        f"你正在为一棵 {n_tot} 节点的推理决策树写最终报告。"
        f"树中有 {n_ver} 个 verified 节点、{n_deg} 个 degraded 节点、{n_pen} 个 pending 节点。\n"
        f"degraded 节点意味着验证失败或证据不足——这些就是潜在的'黑盒'。\n\n"
        f"【原因——为什么需要黑盒表】\n"
        f"这棵树的结论建立在 {n_ver} 个 verified 节点上，"
        f"但 {n_deg} 个 degraded 节点中有些是承重的（它们的值被下游 verified 节点引用）。\n"
        f"如果不标注哪些 degraded 节点是承重的、给出不确定区间，结论的可靠性就无法评估。\n"
        f"不做黑盒收口 = 自信但可能错。\n\n"
        f"【黑盒收口指令——在报告末尾加一节 §黑盒收口】\n"
        f"列出：\n"
        f"① 逐个检查全部 degraded/pending 节点，把所有承重的（被 verified 节点引用，"
        f"或其值进入最终推荐结论的推导链）用表格全部列出——不要只挑你认为最重要的少数几个"
        f"（提前收手 = 漏掉承重黑盒，结论可靠性无法评估）。"
        f"表格第一列必须是该节点的原始节点 id（如 N21、N55，一行一个节点，"
        f"禁止 BB-1 这类自造标签，禁止把多个节点塞进一行）；"
        f"承重黑盒表至少列 {n_floor} 行（逐个过一遍 degraded/pending 节点，"
        f"凡被 verified 节点引用或进入推荐结论推导链的都算承重，宁多勿漏）；\n"
        f"② 每个承重黑盒给一个不确定区间（如 [0.5, 2.0]，必须是有限闭区间，禁止 [0,∞) 这类空区间）；\n"
        f"③ 每个黑盒给一个最便宜的测量方法（如'跑一次 n=4 的 decode 吞吐测试'）；\n"
        f"④ 如果所有承重黑盒都取最坏值，结论（最终推荐）是否翻转；"
        f"若不翻转，说明结论对该不确定性稳健；若翻转，指出哪个黑盒最关键。"
    )


# ─────────────────────────────────────────────
# 对外函数 2：外部遍历截止判定（纯 Python，不调 27b）
# ─────────────────────────────────────────────

def check_blackbox_completeness(nodes: list, blackbox_report: str) -> dict:
    """外部遍历截止判定（D 12-06："不加限制=早停" → 截止判定外部化）。

    纯 Python 图遍历，不调 27b。逻辑：
    ① 取所有 status∈{degraded,pending} 节点
    ② 对每个，检查其 node.id 是否出现在任何 status=verified 节点的
       claim/corrected_claim/evidence 字符串里（被引用 = 承重）
    ③ 检查该 node.id 是否出现在 blackbox_report 里
    ④ 被引用但未出现在报告 → 遗漏承重节点（missing 非空 = 收口未完成）

    返回 {total_degraded, referenced_by_verified, in_blackbox_table, missing}。
    total_degraded = degraded+pending 总数（口径同任务卡"取所有 status∈{degraded,pending}"）。
    """
    report = blackbox_report or ""
    dp = [n for n in nodes if _status(n) in ("degraded", "pending")]
    # verified 节点的引用文本池
    verified_blob = []
    for n in nodes:
        if _status(n) != "verified":
            continue
        for f in ("claim", "corrected_claim", "evidence"):
            t = getattr(n, f, None)
            if t is None and isinstance(n, dict):
                t = n.get(f)
            if t:
                verified_blob.append(t)
    blob = "\n".join(verified_blob)

    referenced, in_report, missing = [], [], []
    for n in dp:
        nid = _nid(n)
        if not nid:
            continue
        ref = _id_in_text(nid, blob)
        rep = _id_in_text(nid, report)
        if ref:
            referenced.append(nid)
        if rep:
            in_report.append(nid)
        if ref and not rep:
            missing.append(nid)
    return {
        "total_degraded": len(dp),
        "referenced_by_verified": referenced,
        "in_blackbox_table": in_report,
        "missing": missing,
    }

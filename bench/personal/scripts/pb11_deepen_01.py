#!/usr/bin/env python3
"""TASK-PB-11: personal-01 (永生计划) gold 树深化到 >=30 节点 (过程级分解 + 候选规格 + 值层字段).

只增不删不改: 既有节点 v1 的所有字段(id/label/parent/split_kind/formula/vars/note/
constant_of/contradiction_status/contradiction_observed_at/pending_verify) 逐字节保留;
children 数组只允许增长(挂载新子树=增, 非改). 内置断言: 既有节点 core 字段相等 + children 超集.
可复跑(幂等): 读现树 -> 注入缺失的新子树 -> 断言 -> 写回 v2 + 重生成 tree.md.
候选复用 PB-9 phasediagrams/personal-01-phase.md §3 (5 路线), 不重发明.
"""
import copy
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

DOMAIN = "personal-01"
BASE = Path(__file__).resolve().parents[1]  # pfb/bench/personal
TREE = BASE / "gold" / DOMAIN / "tree.json"
MD_PATH = BASE / "gold" / DOMAIN / "tree.md"
NOW = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")

PROC_CO = "过程节点: 无独立数值常量, 判据见 note"

# ---------------- 新增节点 (PB-11) ----------------
# 候选规格叶 (N-1.x 下, 值取自 PB-9 §3 候选规格表) + 过程链 (测法叶子展开 协议->采集->汇总校准)
NEW_NODES = [
    # --- 候选规格叶 (复用 PB-9 §3) ---
    {"id": "N-1.1.s", "label": "冷冻保存定价规格", "parent": "N-1.1", "split_kind": "leaf:S-a",
     "definition": "Alcor/Yakult 全身冷冻定价拆解：一次性 $20k-100k + 年保管 $500-2k，50 年折算全周期 $45k-200k（PB-9 §3 乐观/悲观端点，H=50 年 EST）",
     "note": "值层 C4: 定价页 alcorlife.org/yakult.com 量级估计; 判对错=实价核验后区间塌缩; 全周期=一次性+年保管×50",
     "constant_of": "$20k-100k 一次性 + $500-2k/年, 50年折算 $45k-200k (PB-9 §3, 定价页 alcorlife.org/yakult.com, 量级估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-1.2.s", "label": "数字复活定价规格", "parent": "N-1.2", "split_kind": "leaf:S-a",
     "definition": "商用 AI 分身订阅定价：Character.AI/Replika $0-10/月，50 年折算 $600-6000（乐观地板 $1/月 EST 除零保护）",
     "note": "值层 C4: 订阅页 Character.AI/Replika; 判对错=实价核验; 全周期=$/月×12×50",
     "constant_of": "$0-10/月, 50年折算 $600-6000 (PB-9 §3, 订阅页 Character.AI/Replika, 值层 C4)",
     "pending_verify": True},
    {"id": "N-1.3.s", "label": "生物延寿成本规格", "parent": "N-1.3", "split_kind": "leaf:S-a",
     "definition": "衰老干预试验+日干预成本：试验参与 $0-50k + 日干预 ¥0-50，50 年折算 $1-180357（乐观地板 $1 EST，成本区间跨 5 量级=PB-9 §7 最脆弱边界）",
     "note": "值层 C4: ClinicalTrials.gov 量级估计; 判对错=试验报名页实价核验; 最脆弱边界=成本区间下端",
     "constant_of": "$0-50k 试验 + ¥0-50/日, 50年折算 $1-180357 (PB-9 §3, ClinicalTrials.gov, 量级估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-1.4.s", "label": "基建积累里程碑口径", "parent": "N-1.4", "split_kind": "leaf:B1",
     "definition": "钱/人脉/技术积累的季度里程碑台账口径：无闭式成本(时间+现金流)，以里程碑达成率衡量进度而非金额，不入数值 argmax",
     "note": "N-1.4 note: 黑盒无闭式, 前置阶段(conditions.json 现行暂定策略); 判对错=里程碑台账可查+季度更新",
     "constant_of": "区间未定, 无闭式(时间+现金流), 里程碑口径 C5",
     "pending_verify": False},
    {"id": "N-1.5.s", "label": "混合组合成本合成", "parent": "N-1.5", "split_kind": "leaf:B2",
     "definition": "数字分身+冷冻保险分量之和的合成成本：$45600-206000 (=N-1.1.s + N-1.2.s 分量相加，独立并集概率增益被冷冻分量成本吞掉)",
     "note": "N-1.5 note: 成本=分量之和; 判对错=分量定价后求和一致; 线性目标下保险属性无价值",
     "constant_of": "$45600-206000 (分量之和, PB-9 §3, 值层 C4)",
     "pending_verify": True},
    # --- 过程链: N-2.1 物理路线复活概率 (测法=专家德尔菲+复活里程碑跟踪) ---
    {"id": "N-2.1.p1", "label": "德尔菲协议定义", "parent": "N-2.1", "split_kind": "proc:P1",
     "definition": "德尔菲协议：圈定 5-9 名 cryobiology/再生医学/BCI 专家，匿名两轮背靠背，钉 P_物理 先验分布",
     "note": "做什么=定义专家池+问卷结构; 判对错=专家资质可溯+问卷含 P_物理 区间追问; 产出=问卷模板",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-2.1.p2", "label": "德尔菲数据采集", "parent": "N-2.1", "split_kind": "proc:P2",
     "definition": "两轮背靠背收集专家 P_物理 点估+区间，记录中位数/IQR，第二轮针对首轮分歧聚焦追问",
     "note": "做什么=发放问卷回收; 判对错=回收率>=70%+两轮收敛(第二轮方差下降); 产出=专家意见矩阵",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-2.1.p3", "label": "复活里程碑贝叶斯校准", "parent": "N-2.1", "split_kind": "proc:P3",
     "definition": "汇总专家分布并对复活里程碑事件(首次组织复苏/脑图谱重建)做贝叶斯更新，输出 P_物理 后验 [0.001,0.1]",
     "note": "做什么=德尔菲分布->里程碑似然->后验; 判对错=后验落在先验区间内且有里程碑证据锚定; 产出=P_物理 后验点估",
     "constant_of": "P_物理 后验 ∈ [0.001,0.1] (N-2.1 note B3 区间, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-2.2 数字路线存续概率 (测法=多副本 uptime 统计+灾难演练) ---
    {"id": "N-2.2.p1", "label": "uptime 统计协议定义", "parent": "N-2.2", "split_kind": "proc:P1",
     "definition": "uptime 统计协议：定义多副本(>=3 地域)部署拓扑+可用性采样间隔(分钟级)+灾难演练剧本(断电/删库/供应商倒闭)",
     "note": "做什么=定副本拓扑+采样口径; 判对错=拓扑覆盖单点故障+剧本含 3 类灾难; 产出=部署与演练 SOP",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-2.2.p2", "label": "uptime 数据采集", "parent": "N-2.2", "split_kind": "proc:P2",
     "definition": "持续采集各副本 uptime(分钟级心跳)+季度执行灾难演练记录恢复时间 RTO",
     "note": "做什么=心跳监控+季度演练; 判对错=采样无间断+演练有 RTO 记录; 产出=uptime 时序+演练日志",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-2.2.p3", "label": "数字存续概率汇总校准", "parent": "N-2.2", "split_kind": "proc:P3",
     "definition": "汇总 uptime 序列估算 P_数字=1-年宕机率，用灾难演练 RTO 校正极端尾部，输出 [0.5,0.9]",
     "note": "做什么=uptime->可用性->P_数字; 判对错=点估落在 N-2.2 note 区间且有演练证据; 产出=P_数字 点估",
     "constant_of": "P_数字 ∈ [0.5,0.9] (N-2.2 note B4 区间, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-3.1 认知保真度 (测法=盲评量表) ---
    {"id": "N-3.1.p1", "label": "盲评量表协议定义", "parent": "N-3.1", "split_kind": "proc:P1",
     "definition": "盲评量表协议：构建 D 历史问答/决策风格题库(>=50 题)，复活体与原我语料双盲配对，评审者不知哪份是原我",
     "note": "做什么=题库+双盲配对设计; 判对错=题库覆盖 D 核心决策域+盲法可执行; 产出=盲评套件",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-3.1.p2", "label": "盲评数据采集", "parent": "N-3.1", "split_kind": "proc:P2",
     "definition": "评审者对每对作答打相似度分(0-10)+关键分歧标注，多评审者取均值",
     "note": "做什么=多人盲评打分; 判对错=评审者>=3+评分信度(ICC)可算; 产出=相似度分矩阵",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-3.1.p3", "label": "认知保真度汇总校准", "parent": "N-3.1", "split_kind": "proc:P3",
     "definition": "汇总相似度分得 Q_fidelity，对照 persona-injection 验证法标定阈值，输出 [0.3,0.9]",
     "note": "做什么=分->Q_fidelity 标定; 判对错=阈值有 persona-injection 先例锚定; 产出=Q_fidelity 点估",
     "constant_of": "Q_fidelity ∈ [0.3,0.9] (N-3.1 note B5 区间, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-4.2 经常性+机会成本 (测法=记账+折现现金流核算) ---
    {"id": "N-4.2.p1", "label": "折现现金流口径定义", "parent": "N-4.2", "split_kind": "proc:P1",
     "definition": "折现现金流口径：定贴现率(取无风险利率 EST)+通胀假设+各策略现金流时间表(存储/算力/资金占用)",
     "note": "做什么=贴现率+现金流时间表; 判对错=贴现率有来源标注+时间表覆盖 50 年; 产出=DCF 模型设定",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-4.2.p2", "label": "现金流数据采集", "parent": "N-4.2", "split_kind": "proc:P2",
     "definition": "逐年记录各策略实际支出(存储/算力/机会成本)填充 DCF 现金流列",
     "note": "做什么=记账入账; 判对错=账目可对到票据/账单; 产出=年度现金流表",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-4.2.p3", "label": "经常性成本汇总校准", "parent": "N-4.2", "split_kind": "proc:P3",
     "definition": "折现求和得 C_recur，与实际记账做偏差校准(>20% 触发口径复查)，输出经常性成本点估",
     "note": "做什么=DCF 求和+偏差校准; 判对错=C_recur 与记账偏差<20%; 产出=C_recur 点估",
     "constant_of": "过程节点: C_recur 点估, 贴现率/通胀未定 (N-4.2 note)", "pending_verify": True},
]

# 既有节点的 children 增长 (挂载新子树, 只增不改)
CHILD_ADDITIONS = {
    "N-1.1": ["N-1.1.s"],
    "N-1.2": ["N-1.2.s"],
    "N-1.3": ["N-1.3.s"],
    "N-1.4": ["N-1.4.s"],
    "N-1.5": ["N-1.5.s"],
    "N-2.1": ["N-2.1.p1", "N-2.1.p2", "N-2.1.p3"],
    "N-2.2": ["N-2.2.p1", "N-2.2.p2", "N-2.2.p3"],
    "N-3.1": ["N-3.1.p1", "N-3.1.p2", "N-3.1.p3"],
    "N-4.2": ["N-4.2.p1", "N-4.2.p2", "N-4.2.p3"],
}

COMMENT_V2 = ("personal-01 gold v2 (PB-11 深化, 待D修正) · origin: ai · 2026-12-09 · 过程级分解+候选规格+值层字段; "
              "条件源 conditions.json longevity(strong); 既有 v1 节点零改动(只增不删不改); "
              "价格/概率区间为量级估计, 精确值以 S-a 查询路径核验")

MD_TITLE = "# personal-01 永生计划 gold 树 v2（PB-11 深化版）"
MD_SUBTITLE = "过程级分解 + 候选规格(复用 PB-9 §3) + 值层三组字段 · 既有 v1 节点零改动（只增不删不改）"

MD_TABLES = [
    "**图例**　`leaf S-a` 公开可查｜`leaf B#` 黑盒｜`leaf A#` 假设｜过程节点 `proc:P1/P2/P3`=协议定义/数据采集/汇总校准｜`.s`=候选规格叶。新增节点全带值层三组字段(constant_of / contradiction_status+observed_at / pending_verify) + definition。",
    "",
    "## PB-11 新增：候选规格叶（N-1.x 下，复用 PB-9 §3 候选规格表）",
    "| 节点 | 候选 | 全周期成本(乐观/悲观) | 来源/性质 |",
    "|---|---|---|---|",
    "| N-1.1.s | 冷冻保存 | $45k / $200k | PB-9 §3, alcorlife.org/yakult.com 量级估计 |",
    "| N-1.2.s | 数字复活 | $600 / $6000 | PB-9 §3, Character.AI/Replika 订阅页 |",
    "| N-1.3.s | 生物延寿 | $1 / $180357 | PB-9 §3, ClinicalTrials.gov 量级估计(最脆弱边界) |",
    "| N-1.4.s | 基建积累 | 无闭式(时间+现金流) | N-1.4 note, 里程碑口径 C5 |",
    "| N-1.5.s | 混合组合 | $45600 / $206000 | 分量之和, PB-9 §3 |",
    "",
    "## PB-11 新增：过程链（测法叶子展开 协议→采集→汇总校准）",
    "| 父节点(测法) | 过程节点 | 判对错标准 |",
    "|---|---|---|",
    "| N-2.1 复活概率(德尔菲+里程碑) | N-2.1.p1/p2/p3 | 专家回收率>=70%+两轮收敛; 后验落先验区间且有里程碑锚定 |",
    "| N-2.2 数字存续(uptime+灾难演练) | N-2.2.p1/p2/p3 | 采样无间断+演练有 RTO; P_数字落 [0.5,0.9] |",
    "| N-3.1 认知保真(盲评量表) | N-3.1.p1/p2/p3 | 评审>=3+ICC 可算; 阈值有 persona-injection 锚定 |",
    "| N-4.2 经常性成本(记账+DCF) | N-4.2.p1/p2/p3 | 账目对到票据; C_recur 与记账偏差<20% |",
]


def stamp(n):
    n.setdefault("formula", None)
    n.setdefault("vars", [])
    n.setdefault("children", [])
    n["contradiction_status"] = "unsplit"
    n["contradiction_observed_at"] = NOW
    n.setdefault("constant_of", PROC_CO)
    return n


def emit_md(d):
    nodes = {n["id"]: n for n in d["nodes"]}
    kids = {}
    roots = []
    for n in d["nodes"]:
        p = n.get("parent")
        if p is None:
            roots.append(n["id"])
        kids.setdefault(p, []).append(n["id"])
    lines = [MD_TITLE, "", "> **" + MD_SUBTITLE + "**",
             f"> 节点数 **{len(d['nodes'])}**（json 机械数）· origin: ai · 2026-12-09 · PB-11 深化版",
             "", "```"]

    def walk(nid, prefix, is_last):
        n = nodes[nid]
        conn = "└─ " if is_last else "├─ "
        ext = "  `" + n["formula"] + "`" if n.get("formula") else ""
        lines.append(prefix + conn + f"{nid}  {n['label']}  [{n.get('split_kind','')}]{ext}")
        ch = n.get("children", [])
        cp = prefix + ("   " if is_last else "│  ")
        for i, c in enumerate(ch):
            walk(c, cp, i == len(ch) - 1)

    for i, r in enumerate(roots):
        walk(r, "", i == len(roots) - 1)
    lines.append("```")
    lines.extend(MD_TABLES)
    MD_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    d = json.loads(TREE.read_text(encoding="utf-8"))
    orig = {n["id"]: copy.deepcopy(n) for n in d["nodes"]}
    have = set(orig)
    added = 0
    for spec in NEW_NODES:
        if spec["id"] in have:
            continue
        nn = stamp(dict(spec))
        d["nodes"].append(nn)
        have.add(nn["id"])
        added += 1
    byid = {n["id"]: n for n in d["nodes"]}
    for parent, cids in CHILD_ADDITIONS.items():
        cur = byid[parent]["children"]
        for cid in cids:
            if cid not in cur:
                cur.append(cid)
    # ---- 断言: 既有节点零改动 (v1 所有字段保留, children 超集) ----
    for nid, o in orig.items():
        n = byid[nid]
        for k, v in o.items():
            if k == "children":
                for c in v:
                    assert c in n.get("children", []), f"{DOMAIN}/{nid} child {c} dropped"
            else:
                assert n.get(k) == v, f"{DOMAIN}/{nid} field '{k}' changed (zero-modify violated)"
    # ---- 结构健全: 无悬挂 child 引用 ----
    ids = set(byid)
    for n in d["nodes"]:
        for c in n.get("children", []):
            assert c in ids, f"{DOMAIN}: dangling child {c} under {n['id']}"
    # ---- 值层三组字段 + definition 覆盖新增节点 ----
    new_ids = {s["id"] for s in NEW_NODES}
    for nid in new_ids:
        n = byid[nid]
        assert n.get("definition", "").strip() and n["definition"].strip() != n["label"].strip(), \
            f"{DOMAIN}/{nid}: definition 空或自指"
        assert "constant_of" in n and n.get("contradiction_status") == "unsplit" \
            and n.get("contradiction_observed_at") and "pending_verify" in n, \
            f"{DOMAIN}/{nid}: 值层三组字段缺失"
    d["node_count"] = len(d["nodes"])
    d["$comment"] = COMMENT_V2
    TREE.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    emit_md(d)
    print(f"[PASS] {DOMAIN}: {len(orig)} -> {len(d['nodes'])} nodes (+{added}); "
          f"zero-modify assertion OK; value-layer+definition coverage OK")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""TASK-PB-11: personal-02 (口红) gold 树深化到 >=30 节点 (过程级分解 + 候选规格 + 值层字段).

只增不删不改: 既有节点 v1 的所有字段逐字节保留; children 数组只允许增长(挂载新子树).
内置断言: 既有节点 core 字段相等 + children 超集. 可复跑(幂等).
候选复用 PB-9 phasediagrams/personal-02-phase.md §3 (L1-L7), 不重发明.
"""
import copy
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

DOMAIN = "personal-02"
BASE = Path(__file__).resolve().parents[1]  # pfb/bench/personal
TREE = BASE / "gold" / DOMAIN / "tree.json"
MD_PATH = BASE / "gold" / DOMAIN / "tree.md"
NOW = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")

PROC_CO = "过程节点: 无独立数值常量, 判据见 note"

NEW_NODES = [
    # --- 候选规格叶 (N-5 下, 值取自 PB-9 §3 候选规格表, 全为估计) ---
    {"id": "N-5.1", "label": "候选 L1 完美日记黑盖口红", "parent": "N-5", "split_kind": "leaf:S-a",
     "definition": "哑光固体棒: 价格 ¥65-90(中值79), 容量 ~3500mg, 持久度 4-7h; 大众带低端(PB-9 §3 L1, 油唇区名义最优)",
     "note": "值层 C4: tree N-2.1 价格带内取值, 品类常识容量, 全为估计; 判对错=包装克数称重+计时佩戴实测",
     "constant_of": "¥65/79/90 + 容量3500mg + 持久4-7h (PB-9 §3 L1, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-5.2", "label": "候选 L2 花知晓小星星口红", "parent": "N-5", "split_kind": "leaf:S-a",
     "definition": "哑光固体棒: 价格 ¥75-105(中值89), 容量 ~3500mg, 持久度 3-6h; 大众带(PB-9 §3 L2, 成本侧 0 胜被 L1/L4 夹击)",
     "note": "值层 C4: tree N-2.1 价格带内取值, 品类常识容量, 全为估计; 判对错=包装克数称重+计时佩戴实测",
     "constant_of": "¥75/89/105 + 容量3500mg + 持久3-6h (PB-9 §3 L2, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-5.3", "label": "候选 L3 KIKO Milano 哑光口红", "parent": "N-5", "split_kind": "leaf:S-a",
     "definition": "哑光固体棒: 价格 ¥90-130(中值109), 容量 ~3500mg, 持久度 4-8h; 大众带上沿(PB-9 §3 L3, 成本侧 0 胜)",
     "note": "值层 C4: tree N-2.1 价格带内取值, 品类常识容量, 全为估计; 判对错=包装克数称重+计时佩戴实测",
     "constant_of": "¥90/109/130 + 容量3500mg + 持久4-8h (PB-9 §3 L3, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-5.4", "label": "候选 L4 NYX Soft Matte 唇釉", "parent": "N-5", "split_kind": "leaf:S-a",
     "definition": "液体唇釉: 价格 ¥105-160(中值129), 容量 ~5000mg, 持久度 4-9h; 大容量液体容量摊薄(PB-9 §3 L4, 正常/干唇区名义最优)",
     "note": "值层 C4: tree N-2.1 价格带内取值, 品类常识容量, 全为估计; 判对错=包装克数称重+计时佩戴实测",
     "constant_of": "¥105/129/160 + 容量5000mg + 持久4-9h (PB-9 §3 L4, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-5.5", "label": "候选 L5 MAC Ruby Woo", "parent": "N-5", "split_kind": "leaf:S-a",
     "definition": "哑光固体棒: 价格 ¥190-250(中值219), 容量 ~3000mg, 持久度 5-9h; 高端带入口(PB-9 §3 L5, 成本侧 0 胜且扰动免疫)",
     "note": "值层 C4: tree N-2.1 高端带内取值, 品类常识容量, 全为估计; 判对错=包装克数称重+计时佩戴实测",
     "constant_of": "¥190/219/250 + 容量3000mg + 持久5-9h (PB-9 §3 L5, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-5.6", "label": "候选 L6 Armani 权力液体唇膏", "parent": "N-5", "split_kind": "leaf:S-a",
     "definition": "液体唇膏: 价格 ¥350-450(中值399), 容量 ~4500mg, 持久度 8-12h; 高端液体持久度最高(PB-9 §3 L6, 成本侧 0 胜)",
     "note": "值层 C4: tree N-2.1 高端带内取值, 品类常识容量, 全为估计; 判对错=包装克数称重+计时佩戴实测",
     "constant_of": "¥350/399/450 + 容量4500mg + 持久8-12h (PB-9 §3 L6, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-5.7", "label": "候选 L7 YSL 黑鸦片丝绒唇釉", "parent": "N-5", "split_kind": "leaf:S-a",
     "definition": "液体唇釉: 价格 ¥380-480(中值429), 容量 ~3500mg, 持久度 6-10h; 高端带(PB-9 §3 L7, 成本侧 0 胜)",
     "note": "值层 C4: tree N-2.1 高端带内取值, 品类常识容量, 全为估计; 判对错=包装克数称重+计时佩戴实测",
     "constant_of": "¥380/429/480 + 容量3500mg + 持久6-10h (PB-9 §3 L7, 估计, 值层 C4)",
     "pending_verify": True},
    # --- 过程链: N-2.2 单支总涂抹次数 (测法=容量标注+称重单次用量) ---
    {"id": "N-2.2.p1", "label": "称重协议定义", "parent": "N-2.2", "split_kind": "proc:P1",
     "definition": "称重协议：0.01g 天平, 涂抹前后各称一次笔芯/瓶身, 定义单次涂抹手法(轻抹/厚涂两档)与重复次数",
     "note": "做什么=定称量工具+手法标准; 判对错=天平精度>=0.01g+手法可复现; 产出=称量 SOP",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-2.2.p2", "label": "单次用量称重采集", "parent": "N-2.2", "split_kind": "proc:P2",
     "definition": "逐候选多次称重得单次用量均值(目标 ~0.5mg 量级), 记录变异系数 CV",
     "note": "做什么=每候选>=5 次称重; 判对错=CV<20%(手法稳定); 产出=单次用量点估 mg",
     "constant_of": "~0.5mg/次 (N-2.2 note 量级, 估计, 值层 C4)", "pending_verify": True},
    {"id": "N-2.2.p3", "label": "总涂抹次数汇总校准", "parent": "N-2.2", "split_kind": "proc:P3",
     "definition": "汇总 uses=容量mg÷单次用量mg, 容量取包装标注(一次称重核验), 输出单支总涂抹次数",
     "note": "做什么=标注容量+实测单次->uses; 判对错=uses 与实涂消耗一致(用到见底); 产出=uses 点估",
     "constant_of": "uses = 容量mg/单次mg, 容量 3000-5000mg (PB-9 §3, 估计, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-2.3 持久度 (测法=计时佩戴测试含进食模拟) ---
    {"id": "N-2.3.p1", "label": "计时佩戴协议定义", "parent": "N-2.3", "split_kind": "proc:P1",
     "definition": "计时佩戴协议：标准涂抹后计时, 设检查点(1/3/6/8/12h), 含进食模拟(喝水/进食)与湿度控制, 记录脱色/沾杯程度",
     "note": "做什么=定检查点+饮食模拟+拍照口径; 判对错=检查点覆盖 A2 场合窗(8h/12h)+拍照可比; 产出=佩戴测试 SOP",
     "constant_of": "检查点 1/3/6/8/12h, 场合窗 8h/12h (PB-9 §2 A2, 估计)", "pending_verify": False},
    {"id": "N-2.3.p2", "label": "持久度数据采集", "parent": "N-2.3", "split_kind": "proc:P2",
     "definition": "逐候选执行计时佩戴, 每检查点拍标准光照片+沾杯测试(纸巾按压), 记录脱色面积%",
     "note": "做什么=多候选平行佩戴+拍照; 判对错=光照/相机参数一致+每候选>=2 天重复; 产出=脱色时序数据",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-2.3.p3", "label": "持久度汇总校准", "parent": "N-2.3", "split_kind": "proc:P3",
     "definition": "汇总脱色曲线拟合持久度 h(脱色过半时点), 对照 PB-9 候选区间([2,12]h 内)校准, 输出逐候选持久度",
     "note": "做什么=曲线->h 点估; 判对错=h 落 tree N-2.3 note [2,12]h 区间内; 产出=逐候选持久度 h",
     "constant_of": "持久度 ∈ [2,12]h (N-2.3 note B5 区间, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-1.1 显色度 (测法=标准光源试色照片对比+>=5条测评抽样) ---
    {"id": "N-1.1.p1", "label": "试色协议定义", "parent": "N-1.1", "split_kind": "proc:P1",
     "definition": "试色协议：D65 标准光源+固定相机参数, 逐候选上唇试色拍照, 建 5 条以上第三方测评抽样清单(色号/光线/肤色标注)",
     "note": "做什么=定光源/相机/测评样本; 判对错=光源色温>=5500K 恒定+测评>=5 条; 产出=试色拍摄 SOP",
     "constant_of": "测评抽样 >=5 条 (N-1.1 note 测法, 值层 C4)", "pending_verify": False},
    {"id": "N-1.1.p2", "label": "试色数据采集", "parent": "N-1.1", "split_kind": "proc:P2",
     "definition": "逐候选标准光试色拍照+采集测评显色描述, 按色调取向(A4 红色系哑光)做匹配度标注",
     "note": "做什么=拍照+测评摘录; 判对错=每候选照片齐全+测评可溯源(URL/出处); 产出=试色图集+测评摘录",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-1.1.p3", "label": "显色度汇总校准", "parent": "N-1.1", "split_kind": "proc:P3",
     "definition": "汇总试色照片对比+测评描述, 按 A4 色调取向加权得显色度 C(0-10), 输出逐候选 C 分",
     "note": "做什么=图集+测评->C 分; 判对错=C 分与 D 盲评一致(偏差<=2 分); 产出=逐候选显色度 C",
     "constant_of": "显色度 C ∈ [0,10] (N-1.1 note B1 区间, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-1.2 质地体验 (测法=涂抹后1h自评量表) ---
    {"id": "N-1.2.p1", "label": "自评量表协议定义", "parent": "N-1.2", "split_kind": "proc:P1",
     "definition": "自评量表协议：哑光/水光触感维度(顺滑/拔干/粘腻)Likert 5 点, 涂抹后 1h 填写, 定候选轮换顺序防顺序偏差",
     "note": "做什么=定量表维度+时间点+轮换; 判对错=量表含 3 触感维度+1h 时点固定; 产出=自评量表",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-1.2.p2", "label": "触感自评采集", "parent": "N-1.2", "split_kind": "proc:P2",
     "definition": "逐候选涂抹后 1h 填量表, 跨 2 天重复以剔除单日状态影响",
     "note": "做什么=按期填表; 判对错=每候选>=2 次独立填写; 产出=触感评分矩阵",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-1.2.p3", "label": "质地体验汇总校准", "parent": "N-1.2", "split_kind": "proc:P3",
     "definition": "汇总触感评分标准化得质地体验 D(0-10), 输出逐候选 D 分",
     "note": "做什么=评分->D 分标准化; 判对错=D 分两次填写一致(ICC 可算); 产出=逐候选质地 D",
     "constant_of": "质地 D ∈ [0,10] (N-1.2 note B2 区间, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-1.3 安全评分 (测法=成分表核查x关注等级加权) ---
    {"id": "N-1.3.p1", "label": "成分核查协议定义", "parent": "N-1.3", "split_kind": "proc:P1",
     "definition": "成分核查协议：定关注物质清单(重金属/香精/激素类)+关注等级(A4 未定取中性), 数据源=品牌官网 INCI+国家药监局备案",
     "note": "做什么=定清单+等级+数据源; 判对错=清单覆盖三大关注类+数据源可溯; 产出=核查清单",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-1.3.p2", "label": "成分数据采集", "parent": "N-1.3", "split_kind": "proc:P2",
     "definition": "逐候选采集 INCI 全表+药监局备案号, 比对关注物质清单标注命中项",
     "note": "做什么=抓 INCI+备案; 判对错=每候选 INCI 完整(与官网一致)+备案号可查; 产出=成分命中表",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-1.3.p3", "label": "安全评分汇总校准", "parent": "N-1.3", "split_kind": "proc:P3",
     "definition": "汇总命中项按关注等级加权扣分得安全评分 S(0-10), 输出逐候选 S 分",
     "note": "做什么=命中->加权->S 分; 判对错=S 分与关注等级设置一致(可审计); 产出=逐候选安全 S",
     "constant_of": "安全 S ∈ [0,10] (N-1.3 note B3 区间, 值层 C4)", "pending_verify": True},
    # --- 候选集根节点 (N-5, 顶层, 复用 personal-07 N-6 enum 先例) ---
    {"id": "N-5", "label": "候选集（L1-L7, 复用 PB-9 §3）", "parent": None, "split_kind": "enum",
     "definition": "候选枚举分支：7 个具体候选(型号级, 大众带 L1-L4 + 高端带 L5-L7), 每候选挂价格/容量/持久度规格叶, 值为 PB-9 §3 候选规格表估计值",
     "note": "enum 类, 不入分子重构; 候选与 PB-9 相图一一对应(L1-L7), 不重发明; 成本侧排序见 PB-9 §5, 效用分待 D 打分",
     "constant_of": "候选 7 个: L1-L4 大众带 / L5-L7 高端带 (PB-9 §3 候选规格表, 值层 C4)",
     "pending_verify": True},
]

# 既有节点的 children 增长 (挂载新子树, 只增不改)
CHILD_ADDITIONS = {
    "N-1.1": ["N-1.1.p1", "N-1.1.p2", "N-1.1.p3"],
    "N-1.2": ["N-1.2.p1", "N-1.2.p2", "N-1.2.p3"],
    "N-1.3": ["N-1.3.p1", "N-1.3.p2", "N-1.3.p3"],
    "N-2.2": ["N-2.2.p1", "N-2.2.p2", "N-2.2.p3"],
    "N-2.3": ["N-2.3.p1", "N-2.3.p2", "N-2.3.p3"],
}

COMMENT_V2 = ("personal-02 gold v2 (PB-11 深化, 待D修正) · origin: ai · 2026-12-09 · 过程级分解+候选枚举(复用 PB-9 §3)+值层字段; "
              "条件源 conditions.json lipstick(empty) -> 个人条件全部为 leaf A# 假设; 既有 v1 节点零改动(只增不删不改)")

MD_TITLE = "# personal-02 口红 gold 树 v2（PB-11 深化版）"
MD_SUBTITLE = "过程级分解 + 候选枚举 L1-L7(复用 PB-9 §3) + 值层三组字段 · 既有 v1 节点零改动（只增不删不改）"

MD_TABLES = [
    "**图例**　`leaf S-a` 公开可查｜`leaf B#` 黑盒｜`leaf A#` 假设｜过程节点 `proc:P1/P2/P3`=协议定义/数据采集/汇总校准｜`enum`=候选枚举。新增节点全带值层三组字段(constant_of / contradiction_status+observed_at / pending_verify) + definition。",
    "",
    "## PB-11 新增：候选枚举（N-5 下，复用 PB-9 §3 候选规格表，全为估计）",
    "| 节点 | 候选 | 剂型 | 价格 lo/mid/hi(估) | 容量 mg(估) | 持久度 h(估) |",
    "|---|---|---|---|---|---|",
    "| N-5.1 | L1 完美日记黑盖口红 | 哑光 | 65/79/90 | 3500 | 4-7 |",
    "| N-5.2 | L2 花知晓小星星口红 | 哑光 | 75/89/105 | 3500 | 3-6 |",
    "| N-5.3 | L3 KIKO Milano 哑光口红 | 哑光 | 90/109/130 | 3500 | 4-8 |",
    "| N-5.4 | L4 NYX Soft Matte 唇釉 | 液体 | 105/129/160 | 5000 | 4-9 |",
    "| N-5.5 | L5 MAC Ruby Woo | 哑光 | 190/219/250 | 3000 | 5-9 |",
    "| N-5.6 | L6 Armani 权力液体唇膏 | 液体 | 350/399/450 | 4500 | 8-12 |",
    "| N-5.7 | L7 YSL 黑鸦片丝绒唇釉 | 液体 | 380/429/480 | 3500 | 6-10 |",
    "",
    "## PB-11 新增：过程链（测法叶子展开 协议→采集→汇总校准）",
    "| 父节点(测法) | 过程节点 | 判对错标准 |",
    "|---|---|---|",
    "| N-1.1 显色度(试色照片+测评抽样) | N-1.1.p1/p2/p3 | 光源恒定+测评>=5 条; C 分与 D 盲评偏差<=2 分 |",
    "| N-1.2 质地(1h 自评量表) | N-1.2.p1/p2/p3 | 3 触感维度+1h 时点; 两次填写 ICC 可算 |",
    "| N-1.3 安全(成分核查x加权) | N-1.3.p1/p2/p3 | 清单覆盖三类+INCI 与官网一致; S 分可审计 |",
    "| N-2.2 总涂抹次数(容量标注+称重) | N-2.2.p1/p2/p3 | 天平>=0.01g+CV<20%; uses 与实涂消耗一致 |",
    "| N-2.3 持久度(计时佩戴+进食模拟) | N-2.3.p1/p2/p3 | 检查点覆盖场合窗+光照一致; h 落 [2,12]h |",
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
    # N-5 候选集根的 children = 7 候选 (新节点, 幂等填充)
    n5 = byid["N-5"]
    for cid in ["N-5.1", "N-5.2", "N-5.3", "N-5.4", "N-5.5", "N-5.6", "N-5.7"]:
        if cid not in n5["children"]:
            n5["children"].append(cid)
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

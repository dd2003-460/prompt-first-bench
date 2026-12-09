#!/usr/bin/env python3
"""TASK-PB-11: personal-06 (运动鞋) gold 树深化到 >=30 节点 (过程级分解 + 候选规格 + 值层字段).

只增不删不改: 既有节点 v1 的所有字段逐字节保留; children 数组只允许增长(挂载新子树).
内置断言: 既有节点 core 字段相等 + children 超集. 可复跑(幂等).
候选复用 PB-9 phasediagrams/personal-06-phase.md §3 (K1-K9), 不重发明.
"""
import copy
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

DOMAIN = "personal-06"
BASE = Path(__file__).resolve().parents[1]  # pfb/bench/personal
TREE = BASE / "gold" / DOMAIN / "tree.json"
MD_PATH = BASE / "gold" / DOMAIN / "tree.md"
NOW = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")

PROC_CO = "过程节点: 无独立数值常量, 判据见 note"

NEW_NODES = [
    # --- 候选规格叶 (N-6 下, 值取自 PB-9 §3 候选规格表, 全为估计) ---
    {"id": "N-6.1", "label": "候选 K1 匹克态极闪现2", "parent": "N-6", "split_kind": "leaf:S-a",
     "definition": "公路跑鞋: 价格 ¥280-380(中值329), 鞋底寿命 350-550km(国产无标称取下沿); 入门大众档(PB-9 §3 K1, 24/27 格名义最优)",
     "note": "值层 C4: tree N-1.1 价格带内取值, 寿命估计(凭记忆未验证); 判对错=实穿累计里程后目测中底压缩",
     "constant_of": "¥280/329/380 + 寿命350-550km (PB-9 §3 K1, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-6.2", "label": "候选 K2 安踏马孔多冠军2", "parent": "N-6", "split_kind": "leaf:S-a",
     "definition": "公路跑鞋: 价格 ¥430-620(中值499), 鞋底寿命 450-700km; 大众档(PB-9 §3 K2, 公路区次优)",
     "note": "值层 C4: tree N-1.1 价格带内取值, 寿命估计; 判对错=实穿累计里程后目测中底压缩",
     "constant_of": "¥430/499/620 + 寿命450-700km (PB-9 §3 K2, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-6.3", "label": "候选 K3 李宁赤兔5", "parent": "N-6", "split_kind": "leaf:S-a",
     "definition": "公路跑鞋: 价格 ¥700-900(中值799), 鞋底寿命 500-800km; 公路带下沿(PB-9 §3 K3, 成本侧 0 胜)",
     "note": "值层 C4: tree N-1.1 价格带内取值, 寿命估计; 判对错=实穿累计里程后目测中底压缩",
     "constant_of": "¥700/799/900 + 寿命500-800km (PB-9 §3 K3, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-6.4", "label": "候选 K4 Nike Pegasus 41", "parent": "N-6", "split_kind": "leaf:S-a",
     "definition": "公路跑鞋: 价格 ¥780-1020(中值899), 鞋底寿命 550-850km; 国际常青款(PB-9 §3 K4, 成本侧 0 胜)",
     "note": "值层 C4: tree N-1.1 价格带内取值, 寿命估计(国际品牌标称量级凭记忆未验证); 判对错=实穿累计里程后目测中底压缩",
     "constant_of": "¥780/899/1020 + 寿命550-850km (PB-9 §3 K4, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-6.5", "label": "候选 K5 Saucony Ride 16", "parent": "N-6", "split_kind": "leaf:S-a",
     "definition": "公路跑鞋: 价格 ¥780-1020(中值899), 鞋底寿命 550-850km; 同价位同寿命档(PB-9 §3 K5, 成本侧 0 胜)",
     "note": "值层 C4: tree N-1.1 价格带内取值, 寿命估计; 判对错=实穿累计里程后目测中底压缩",
     "constant_of": "¥780/899/1020 + 寿命550-850km (PB-9 §3 K5, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-6.6", "label": "候选 K6 ASICS Novablast 5", "parent": "N-6", "split_kind": "leaf:S-a",
     "definition": "公路跑鞋: 价格 ¥950-1240(中值1090), 鞋底寿命 550-850km; 公路带上沿(PB-9 §3 K6, 成本侧 0 胜)",
     "note": "值层 C4: tree N-1.1 价格带内取值, 寿命估计; 判对错=实穿累计里程后目测中底压缩",
     "constant_of": "¥950/1090/1240 + 寿命550-850km (PB-9 §3 K6, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-6.7", "label": "候选 K7 Hoka Clifton 9", "parent": "N-6", "split_kind": "leaf:S-a",
     "definition": "公路跑鞋: 价格 ¥1130-1470(中值1295), 鞋底寿命 450-700km(软弹泡棉衰减较快); 公路带上沿(PB-9 §3 K7, 双重不利最易被淘汰)",
     "note": "值层 C4: tree N-1.1 价格带内取值, 寿命估计偏低; 判对错=实穿累计里程后目测中底压缩",
     "constant_of": "¥1130/1295/1470 + 寿命450-700km (PB-9 §3 K7, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-6.8", "label": "候选 K8 Adidas Ultraboost Light", "parent": "N-6", "split_kind": "leaf:S-a",
     "definition": "公路跑鞋: 价格 ¥1130-1470(中值1299), 鞋底寿命 500-800km; 高端带(PB-9 §3 K8, 成本侧 0 胜)",
     "note": "值层 C4: tree N-1.1 价格带内取值, 寿命估计; 判对错=实穿累计里程后目测中底压缩",
     "constant_of": "¥1130/1299/1470 + 寿命500-800km (PB-9 §3 K8, 估计, 值层 C4)",
     "pending_verify": True},
    {"id": "N-6.9", "label": "候选 K9 Salomon Speedcross 7", "parent": "N-6", "split_kind": "leaf:S-a",
     "definition": "越野跑鞋: 价格 ¥1040-1360(中值1190), 鞋底寿命 600-1000km; 越野带(tree 越野 ¥800-2000)(PB-9 §3 K9, ¥1500 越野格最优)",
     "note": "值层 C4: tree N-1.1 越野价格带内取值, 寿命估计; 判对错=实穿累计里程后目测中底压缩+胎面磨损",
     "constant_of": "¥1040/1190/1360 + 寿命600-1000km (PB-9 §3 K9, 估计, 值层 C4)",
     "pending_verify": True},
    # --- 过程链: N-1.2 鞋底寿命 (测法=累计里程后目测中底压缩+鞋底磨损) ---
    {"id": "N-1.2.p1", "label": "寿命追踪协议定义", "parent": "N-1.2", "split_kind": "proc:P1",
     "definition": "寿命追踪协议：定里程计量(GPS 表累计 km)+检查点(每 100km)+中底压缩判定标准(指压回弹/目测密度纹)+胎面磨损分级",
     "note": "做什么=定里程源+检查点+判定标准; 判对错=里程源连续无断层+判定标准可复现; 产出=寿命追踪 SOP",
     "constant_of": "检查点每 100km, 寿命区间 [500,1000]km (N-1.2 note B1 区间, 值层 C4)", "pending_verify": False},
    {"id": "N-1.2.p2", "label": "里程与磨损数据采集", "parent": "N-1.2", "split_kind": "proc:P2",
     "definition": "逐检查点记录累计里程+中底压缩程度+鞋底磨损照片, 直至中底压缩达退役阈值",
     "note": "做什么=定期拍照+记录; 判对错=每检查点照片齐全+里程与 GPS 表一致; 产出=里程-磨损时序",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-1.2.p3", "label": "鞋底寿命汇总校准", "parent": "N-1.2", "split_kind": "proc:P3",
     "definition": "汇总得 L_km(退役里程), 对照 PB-9 候选区间(350-1000km)校准, 输出逐候选寿命点估",
     "note": "做什么=时序->L_km 点估; 判对错=L_km 落 tree N-1.2 note [500,1000]km 附近(±30%)且有照片证据; 产出=逐候选 L_km",
     "constant_of": "L_km 点估 ∈ [500,1000]km (N-1.2 note B1 区间, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-2.1 缓震/支撑 (测法=长距离跑步疲劳度自评+专业测评) ---
    {"id": "N-2.1.p1", "label": "疲劳度自评协议定义", "parent": "N-2.1", "split_kind": "proc:P1",
     "definition": "疲劳度自评协议：定长距离测试(10km 匀速)+腿部疲劳 Likert 量表+候选轮换(随机顺序)+专业测评抽样清单(>=3 家)",
     "note": "做什么=定距离/量表/轮换/测评样本; 判对错=轮换随机化+测评>=3 家可溯源; 产出=疲劳测试 SOP",
     "constant_of": "测试距离 10km, 测评抽样 >=3 家 (N-2.1 note 测法, 值层 C4)", "pending_verify": False},
    {"id": "N-2.1.p2", "label": "缓震数据采集", "parent": "N-2.1", "split_kind": "proc:P2",
     "definition": "逐候选 10km 跑后填疲劳量表+采集专业测评缓震评分, 跨 2 周重复",
     "note": "做什么=跑后填表+测评摘录; 判对错=每候选>=2 次独立测试+测评可溯; 产出=疲劳评分矩阵",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-2.1.p3", "label": "缓震得分汇总校准", "parent": "N-2.1", "split_kind": "proc:P3",
     "definition": "汇总自评+专业测评加权得缓震/支撑 Cush(0-10), 输出逐候选 Cush 分",
     "note": "做什么=评分->Cush 标准化; 判对错=Cush 与自评/测评一致(偏差<=2 分); 产出=逐候选 Cush",
     "constant_of": "Cush ∈ [0,10] (N-2.1 note B2 区间, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-2.2 抓地 (测法=湿滑路面制动距离实测+测评) ---
    {"id": "N-2.2.p1", "label": "制动测试协议定义", "parent": "N-2.2", "split_kind": "proc:P1",
     "definition": "制动测试协议：定湿滑路面(洒水柏油)+起始速度(10km/h)+制动距离测量(标线间距)+重复次数, 对照测评抓地评分",
     "note": "做什么=定路面/速度/测量法; 判对错=路面湿润度可控+标线间距准确; 产出=制动测试 SOP",
     "constant_of": "起始速度 10km/h, 路面=洒水柏油 (N-2.2 note 测法, 值层 C4)", "pending_verify": False},
    {"id": "N-2.2.p2", "label": "抓地数据采集", "parent": "N-2.2", "split_kind": "proc:P2",
     "definition": "逐候选湿滑路面制动 3 次取最短制动距离+采集测评抓地评分",
     "note": "做什么=制动实测+测评摘录; 判对错=每候选>=3 次制动+测评可溯; 产出=制动距离+测评矩阵",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-2.2.p3", "label": "抓地得分汇总校准", "parent": "N-2.2", "split_kind": "proc:P3",
     "definition": "汇总制动距离(越短越好)+测评评分得抓地 Grip(0-10), 输出逐候选 Grip 分",
     "note": "做什么=制动距离->Grip 标准化; 判对错=Grip 与制动距离单调一致; 产出=逐候选 Grip",
     "constant_of": "Grip ∈ [0,10] (N-2.2 note B3 区间, 值层 C4)", "pending_verify": True},
    # --- 过程链: N-2.3 审美 (测法=外观投票+社群口碑) ---
    {"id": "N-2.3.p1", "label": "外观投票协议定义", "parent": "N-2.3", "split_kind": "proc:P1",
     "definition": "外观投票协议：定投票样本(>=10 人)+盲排(隐去品牌)+社群口碑抽样(小红书/跑团帖, 每候选>=5 条)",
     "note": "做什么=定样本量/盲法/口碑源; 判对错=投票>=10 人+盲排去品牌+口碑>=5 条可溯; 产出=投票 SOP",
     "constant_of": "投票样本 >=10 人, 口碑抽样 >=5 条/候选 (N-2.3 note 测法, 值层 C4)", "pending_verify": False},
    {"id": "N-2.3.p2", "label": "审美数据采集", "parent": "N-2.3", "split_kind": "proc:P2",
     "definition": "逐候选盲排投票(单选最佳)+采集社群口碑情感标注(正面/中性/负面)",
     "note": "做什么=投票+口碑摘录; 判对错=投票无品牌泄露+口碑情感标注一致(双人核对); 产出=得票率+口碑情感表",
     "constant_of": PROC_CO, "pending_verify": False},
    {"id": "N-2.3.p3", "label": "审美得分汇总校准", "parent": "N-2.3", "split_kind": "proc:P3",
     "definition": "汇总得票率+口碑情感加权得审美 Aes(0-10), 输出逐候选 Aes 分(权重随 A6 审美权重变)",
     "note": "做什么=得票+口碑->Aes 标准化; 判对错=Aes 与得票率单调一致; 产出=逐候选 Aes",
     "constant_of": "Aes ∈ [0,10] (N-2.3 note B4 区间, 值层 C4)", "pending_verify": True},
    # --- 候选集根节点 (N-6, 顶层, 复用 personal-07 N-6 enum 先例) ---
    {"id": "N-6", "label": "候选集（K1-K9, 复用 PB-9 §3）", "parent": None, "split_kind": "enum",
     "definition": "候选枚举分支：9 个具体候选(型号级, 公路 K1-K8 + 越野 K9), 每候选挂价格/鞋底寿命规格叶, 值为 PB-9 §3 候选规格表估计值",
     "note": "enum 类, 不入分子重构; 候选与 PB-9 相图一一对应(K1-K9), 不重发明; 成本侧排序见 PB-9 §5, 效用分待 D 打分",
     "constant_of": "候选 9 个: 公路 K1-K8 / 越野 K9 (PB-9 §3 候选规格表, 值层 C4)",
     "pending_verify": True},
]

# 既有节点的 children 增长 (挂载新子树, 只增不改)
CHILD_ADDITIONS = {
    "N-1.2": ["N-1.2.p1", "N-1.2.p2", "N-1.2.p3"],
    "N-2.1": ["N-2.1.p1", "N-2.1.p2", "N-2.1.p3"],
    "N-2.2": ["N-2.2.p1", "N-2.2.p2", "N-2.2.p3"],
    "N-2.3": ["N-2.3.p1", "N-2.3.p2", "N-2.3.p3"],
}

COMMENT_V2 = ("personal-06 gold v2 (PB-11 深化, 待D修正) · origin: ai · 2026-12-09 · 过程级分解+候选枚举(复用 PB-9 §3)+值层字段; "
              "条件源 conditions.json sneaker(empty) -> 个人条件全部为 leaf A# 假设; 既有 v1 节点零改动(只增不删不改)")

MD_TITLE = "# personal-06 运动鞋 gold 树 v2（PB-11 深化版）"
MD_SUBTITLE = "过程级分解 + 候选枚举 K1-K9(复用 PB-9 §3) + 值层三组字段 · 既有 v1 节点零改动（只增不删不改）"

MD_TABLES = [
    "**图例**　`leaf S-a` 公开可查｜`leaf B#` 黑盒｜`leaf A#` 假设｜过程节点 `proc:P1/P2/P3`=协议定义/数据采集/汇总校准｜`enum`=候选枚举。新增节点全带值层三组字段(constant_of / contradiction_status+observed_at / pending_verify) + definition。",
    "",
    "## PB-11 新增：候选枚举（N-6 下，复用 PB-9 §3 候选规格表，全为估计）",
    "| 节点 | 候选 | 类别 | 价格 lo/mid/hi(估) | 鞋底寿命 km(估) |",
    "|---|---|---|---|---|",
    "| N-6.1 | K1 匹克态极闪现2 | 公路 | 280/329/380 | 350-550 |",
    "| N-6.2 | K2 安踏马孔多冠军2 | 公路 | 430/499/620 | 450-700 |",
    "| N-6.3 | K3 李宁赤兔5 | 公路 | 700/799/900 | 500-800 |",
    "| N-6.4 | K4 Nike Pegasus 41 | 公路 | 780/899/1020 | 550-850 |",
    "| N-6.5 | K5 Saucony Ride 16 | 公路 | 780/899/1020 | 550-850 |",
    "| N-6.6 | K6 ASICS Novablast 5 | 公路 | 950/1090/1240 | 550-850 |",
    "| N-6.7 | K7 Hoka Clifton 9 | 公路 | 1130/1295/1470 | 450-700 |",
    "| N-6.8 | K8 Adidas Ultraboost Light | 公路 | 1130/1299/1470 | 500-800 |",
    "| N-6.9 | K9 Salomon Speedcross 7 | 越野 | 1040/1190/1360 | 600-1000 |",
    "",
    "## PB-11 新增：过程链（测法叶子展开 协议→采集→汇总校准）",
    "| 父节点(测法) | 过程节点 | 判对错标准 |",
    "|---|---|---|",
    "| N-1.2 鞋底寿命(累计里程+目测压缩) | N-1.2.p1/p2/p3 | 里程源连续+检查点齐全; L_km 落 [500,1000]km 附近(±30%) |",
    "| N-2.1 缓震(长距离疲劳自评+测评) | N-2.1.p1/p2/p3 | 轮换随机化+测评>=3 家; Cush 与自评偏差<=2 分 |",
    "| N-2.2 抓地(湿滑制动距离实测) | N-2.2.p1/p2/p3 | 路面湿润可控+每候选>=3 次; Grip 与制动距离单调一致 |",
    "| N-2.3 审美(外观投票+社群口碑) | N-2.3.p1/p2/p3 | 投票>=10 人盲排+口碑>=5 条; Aes 与得票率单调一致 |",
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
    # N-6 候选集根的 children = 9 候选 (新节点, 幂等填充)
    n6 = byid["N-6"]
    for cid in [f"N-6.{i}" for i in range(1, 10)]:
        if cid not in n6["children"]:
            n6["children"].append(cid)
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

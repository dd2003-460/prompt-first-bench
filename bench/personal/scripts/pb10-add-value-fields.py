#!/usr/bin/env python3
"""TASK-PB-10: personal gold 树值层字段补全 (constant_of/contradiction_status/pending_verify).

只加字段, 不改既有字段值, 不动节点结构。
constant_of 值从 note 原文抽取 (逐字, 不改数); 映射表手工核对自 note。
用法: python3 pb10-add-value-fields.py <domains...>  (如 personal-01 personal-02)
"""
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parents[3]  # pfb root (script 位于 pfb/bench/personal/scripts/)
NOW = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")

NO_VALUE = "区间未定, 查询路径见 note"

# 值域: 逐字摘自各 tree.json 的 note 字段 (来源标注: 定价页/规格页/公告/量级估计)
CONSTANT_OF = {
    "personal-01": {
        "N-1.1": "$20k-100k 一次性 + $500-2k/年保管 (定价页 alcorlife.org/yakult.com, 量级估计, 数值属值层 C4)",
        "N-1.2": "$0-10/月 (订阅页 Character.AI/Replika, 数值属值层 C4)",
        "N-1.3": "$0-50k 试验参与 + ¥0-50/日干预 (ClinicalTrials.gov, 量级估计, 数值属值层 C4)",
        "N-4.1": NO_VALUE,
        "N-5.1": NO_VALUE,
        "N-5.2": NO_VALUE,
    },
    "personal-02": {
        "N-2.1": "¥50-300 大众 / ¥300-600 高端 (定价页 淘宝/京东品牌旗舰店, 量级估计, 数值属值层 C4)",
    },
    "personal-03": {
        "N-1.1": "油车 ¥8万-30万 / 电车 ¥10万-35万 (经销商报价页 汽车之家/懂车帝, 量级估计, 数值属值层 C4)",
        "N-2.1": "交强险 ¥950 + 商业险 ¥2k-6k/年 (保险公司报价页+车险改革费率表, 量级估计, 数值属值层 C4)",
        "N-2.3": "油车 ¥3k-6k/年 / 电车 ¥1k-2k/年 (4S店保养工时价目+车主社区年报汇总, 量级估计, 数值属值层 C4)",
        "N-3.1": "40%-60% (中国汽车流通协会年度保值率报告, 量级估计, 数值属值层 C4)",
    },
    "personal-04": {
        "N-1.1": "¥5万-15万/m² (链家/贝壳挂牌价, 量级估计, 数值属值层 C4)",
        "N-1.3": "1%-3% (各地契税税率公告, 数值属值层 C4)",
        "N-2.1": NO_VALUE,
        "N-3.1": "[2%,3%]/年 (银行大额存单利率/财政部国债收益率曲线, 量级估计, 数值属值层 C4)",
    },
    "personal-05": {
        "N-1.1": "基础款¥50-200/裤¥200-500/外套¥500-2000 (京东/天猫品牌旗舰店, 量级估计, 数值属值层 C4)",
    },
    "personal-06": {
        "N-1.1": "公路跑¥500-1500/越野¥800-2000 (品牌官网/电商旗舰标价, 量级估计, 数值属值层 C4)",
    },
    "personal-07": {
        "N-1.1": "273-546 GB/s (Apple 官网 M 系列芯片规格页, 数值属值层 C4)",
        "N-1.2": "24-128 GB (Apple 官网配置页, 数值属值层 C4)",
        "N-1.3": "INT4≈14-16GB/FP8≈27-28GB (MLX/GGUF 社区量化基准, 量级估计, 数值属值层 C4)",
        "N-2.1": "MBP ¥1.5万-6万 / Win 机 ¥0.8万-2万 (Apple Store/京东官旗标价, 量级估计, 数值属值层 C4)",
        "N-6.1": NO_VALUE,
        "N-6.2": NO_VALUE,
        "N-6.3": NO_VALUE,
        "N-6.4": "二手 PCIe V100 ~¥1000 + 显卡坞带电源 ~¥600 (闲鱼二手成交价, 数值属值层 C4)",
        "N-6.5": NO_VALUE,
    },
    "personal-08": {
        "N-1.1": "旗舰¥4000-7000/中端¥1500-3000 (品牌官网/电商旗舰标价, 量级估计, 数值属值层 C4)",
    },
}


def process(dom: str) -> dict:
    p = BASE / "bench/personal/gold" / dom / "tree.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    cmap = CONSTANT_OF[dom]
    stats = {"sa": 0, "pv": 0, "no_value": 0, "nodes": len(d["nodes"]), "moe_missing_pv": []}
    for n in d["nodes"]:
        nid = n["id"]
        if n.get("split_kind") == "leaf:S-a":
            assert nid in cmap, f"{dom}/{nid}: S-a 无 constant_of 映射"
            n["constant_of"] = cmap[nid]
            stats["sa"] += 1
            if cmap[nid] == NO_VALUE:
                stats["no_value"] += 1
        if "量级估计" in n.get("note", ""):
            n["pending_verify"] = True
            stats["pv"] += 1
        n["contradiction_status"] = "unsplit"
        n["contradiction_observed_at"] = NOW
    # 校验: 量级估计节点必为 S-a (上一步已核), 且 S-a 必在映射表
    for n in d["nodes"]:
        if "量级估计" in n.get("note", "") and n.get("split_kind") != "leaf:S-a":
            stats["moe_missing_pv"].append(n["id"])
    tmp = p.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # 重载校验 json.load 通过 + 既有字段未被改动
    d2 = json.loads(tmp.read_text(encoding="utf-8"))
    orig = json.loads(p.read_text(encoding="utf-8"))
    for a, b in zip(orig["nodes"], d2["nodes"]):
        for k, v in a.items():
            assert b[k] == v, f"{dom}/{a['id']} 既有字段 {k} 被改动"
    tmp.unlink()
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return stats


def main():
    for dom in sys.argv[1:]:
        s = process(dom)
        print(dom, s)


if __name__ == "__main__":
    main()

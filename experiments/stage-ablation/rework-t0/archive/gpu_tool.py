#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gpu_tool.py — 封装 gpu-catalog 16 卡目录为查询接口（TASK-RBE-CE C1）

数据源：../gpu-catalog/catalog-nvidia.json（10 卡）+ catalog-amd-apple.json（6 卡）
族映射（按 vendor+generation 归 5 族，design.md 族骨架）：
  ① 消费级         nvidia + generation 以 GeForce 开头
  ② 数据中心       nvidia + generation 以 Tesla/Server 开头
  ③ AMD            vendor=AMD
  ④ Apple 统一内存  vendor=Apple
  ⑤ 非NV非AMD      其他厂商（兜底族；当前 catalog 无此类卡）
接口：list_families() / query_family(family) / query_model(model) / all_cards()
自测：python3 gpu_tool.py
  验收：query_family("数据中心") 含 V100；query_model("V100")["price_usd"]==2500
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOGS = [
    os.path.join(HERE, "..", "gpu-catalog", "catalog-nvidia.json"),
    os.path.join(HERE, "..", "gpu-catalog", "catalog-amd-apple.json"),
]

FAMILIES = [
    {"name": "消费级", "definition": "NVIDIA GeForce 消费级/桌面级 GPU（自购工作站/台式机档）"},
    {"name": "数据中心", "definition": "NVIDIA Tesla/Server 数据中心与服务级 GPU"},
    {"name": "AMD", "definition": "AMD GPU 加速器（Instinct 数据中心系列等）"},
    {"name": "Apple 统一内存", "definition": "Apple 统一内存 SoC（M 系，Mac Studio 等整机）"},
    {"name": "非NV非AMD", "definition": "不属于上述四族的其他厂商（Intel/高通/自研芯片等；预留族）"},
]
# 别名归一（小写、去空格后做双向子串匹配）
_ALIASES = {
    "消费级": ["消费级", "consumer", "geforce"],
    "数据中心": ["数据中心", "datacenter", "data-center", "server", "tesla"],
    "AMD": ["amd"],
    "Apple 统一内存": ["apple", "apple统一内存", "统一内存", "appleunifiedmemory"],
    "非NV非AMD": ["非nv非amd", "非NV非AMD", "other", "其他", "其它"],
}


def norm(s):
    """小写 + 去掉所有非字母数字字符（含中文保留），用于模糊匹配。"""
    return "".join(ch for ch in str(s).lower() if ch.isalnum())


def family_of(card):
    """按 vendor+generation 归族；未知厂商归 ⑤ 兜底族（design.md 失败降级：归最近族）。"""
    v = str(card.get("vendor", "")).lower()
    gen = str(card.get("generation", "")).lower()
    if v == "nvidia":
        if gen.startswith("geforce"):
            return "消费级"
        if gen.startswith(("tesla", "server")):
            return "数据中心"
    if v == "amd":
        return "AMD"
    if v == "apple":
        return "Apple 统一内存"
    return "非NV非AMD"


def _load():
    cards = []
    for p in CATALOGS:
        with open(p) as f:
            cards.extend(json.load(f)["cards"])
    return cards


_CARDS = _load()
_BY_MODEL_NORM = [(norm(c["model"]), c) for c in _CARDS]


def all_cards():
    return list(_CARDS)


def list_families():
    """返回 5 族骨架：[{name, definition}]（只给族名+定义，不给族内型号）。"""
    return [dict(f) for f in FAMILIES]


def _resolve_family(q):
    """最长别名匹配（精确 > 子串；同级取最长别名）。
    防止短别名子串误判（如 "非NV非AMD" 内含 "amd" 子串被误归 AMD 族）。"""
    qq = norm(q)
    if not qq:
        return None
    best = None  # (exact, alias_len, family)
    for fam in FAMILIES:
        for a in _ALIASES[fam["name"]]:
            na = norm(a)
            if not na:
                continue
            if na == qq:
                cand = (True, len(na), fam["name"])
            elif na in qq or qq in na:
                cand = (False, len(na), fam["name"])
            else:
                continue
            if best is None or cand[:2] > best[:2]:
                best = cand
    return best[2] if best else None


def query_family(family):
    """按族名（或别名）返回该族全部卡 [{model, vram_gb, price_usd, ...}]；未知族返回 []。"""
    fam = _resolve_family(family)
    if fam is None:
        return []
    return [dict(c) for c in _CARDS if family_of(c) == fam]


def query_model(model):
    """按型号模糊查单卡（大小写/空格不敏感，子串匹配）；无匹配返回 None。
    多命中时取名字长度最接近查询的（最具体的那条）。"""
    m = norm(model)
    if not m:
        return None
    hits = [c for nm, c in _BY_MODEL_NORM if m in nm]
    if not hits:
        return None
    if len(hits) == 1:
        return dict(hits[0])
    hits.sort(key=lambda c: (abs(len(norm(c["model"])) - len(m)), len(norm(c["model"]))))
    return dict(hits[0])


def selftest():
    errs = []
    fams = list_families()
    if len(fams) != 5:
        errs.append(f"list_families 应返回 5 族, got {len(fams)}")
    dc = query_family("数据中心")
    dc_models = [c["model"] for c in dc]
    if not any("V100" in m for m in dc_models):
        errs.append(f'query_family("数据中心") 未含 V100: {dc_models}')
    v100 = query_model("V100")
    if v100 is None or v100.get("price_usd") != 2500:
        errs.append(f'query_model("V100") price_usd 应为 2500, got {None if v100 is None else v100.get("price_usd")}')
    # 族分布完整性
    dist = {}
    for c in _CARDS:
        dist[family_of(c)] = dist.get(family_of(c), 0) + 1
    print(f"cards={len(_CARDS)} 族分布={dist}")
    for f in fams:
        n = len(query_family(f["name"]))
        print(f"  {f['name']}: {n} 卡 — {f['definition']}")
    if errs:
        print("SELFTEST FAIL:")
        for e in errs:
            print("  -", e)
        return 1
    print("SELFTEST PASS: query_family('数据中心') 含 V100; query_model('V100').price_usd==2500")
    return 0


if __name__ == "__main__":
    raise SystemExit(selftest())

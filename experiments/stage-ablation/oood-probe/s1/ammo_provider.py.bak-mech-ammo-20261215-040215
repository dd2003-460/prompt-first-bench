"""s1/ammo_provider.py — 域弹药提供者 (D 2026-12-11: 解耦——通用状态机不认识任何域关键词).

职责: 给定题面, 判断是否命中某"域", 命中则返回该域的确定性候选弹药(本地 KB 卡片清单)。
通用核心(s5_state_machine._recon_candidates) 只调 AmmoProvider.recon(question),
不写死任何域关键词、任何 KB 路径、任何卡片解析逻辑——那些全在本文件的 HardwareAmmoProvider 里。

新增域(如"芯片选型""数据库选型")= 新增一个 provider 子类并注册, 核心零改动。
"""
from __future__ import annotations
import json
from typing import Protocol, runtime_checkable


class AmmoProvider(Protocol):
    """域弹药提供者接口: 题面 → 候选弹药块(空串=该域不适用/无弹药, 不阻塞)。"""
    name: str

    def applicable(self, question: str) -> bool: ...
    def recon_block(self, question: str) -> str: ...


class HardwareAmmoProvider:
    """硬件选型域: 题面含硬件关键词 → 注入本地 KB 候选族清单(确定性弹药, 含 V100/3090)。

    2026-12-11 从 s5_state_machine._kb_candidate_lines/_recon_candidates 抽出:
    - 原 gate 是 qid=="gpu"(字面值永不匹配主线 qid) → 改题面关键词判定(已修)。
    - arxiv 关键词通道对硬件枚举 query 是垃圾(实测捞回 CERN 云室论文), 本地 KB 61 张卡为主弹药。
    """
    name = "hardware"
    # 硬件域触发关键词(域知识, 不属于通用核心)
    _HW_KEYWORDS = ("硬件", "GPU", "显卡", "加速卡", "推理卡", "GPU 选型")

    def applicable(self, question: str) -> bool:
        return any(k in question for k in self._HW_KEYWORDS)

    def _kb_card_lines(self) -> list[str]:
        from config import kb_card_paths  # s1/ 内相对 import
        lines: list[str] = []
        for fp in kb_card_paths():
            if not fp.exists():
                continue
            try:
                d = json.loads(fp.read_text())
            except Exception:
                continue
            cards = d if isinstance(d, list) else d.get("cards", d.get("data", []))
            for c in cards:
                if not isinstance(c, dict) or not c.get("name"):
                    continue
                spec = " | ".join(str(c[k]) for k in
                                  ("vendor", "arch", "mem_size", "mem_bw", "tdp")
                                  if c.get(k))
                lines.append(f"{c['name']} ({spec})" if spec else c["name"])
        return lines

    def recon_block(self, question: str) -> str:
        if not self.applicable(question):
            return ""
        lines = self._kb_card_lines()
        if not lines:
            return ""
        return (
            "【候选族清单（本地知识库，已核验规格）】本题域候选硬件的下限集合：这是最终候选树的覆盖下限，"
            "不是本轮分解的结构要求——清单里的具体型号不要直接拆成本轮子节点（实例数据按规则"
            "作为参数节点的值或下层节点处理）。分解时逐一判断是否纳入比较集合，不得因『不熟』而遗漏；"
            "清单外的型号可经检索补充，最终候选树（含下层）里每张卡要么出现、要么有显式排除理由。\n"
            + "\n".join(lines)
        )


# 注册表: 域 → provider。核心遍历这里, 不 import 任何具体域。
_PROVIDERS: list[AmmoProvider] = [HardwareAmmoProvider()]


def recon_block(question: str) -> str:
    """聚合所有已注册 provider 的弹药块(空 provider 跳过)。核心唯一入口。"""
    parts = [p.recon_block(question) for p in _PROVIDERS]
    return "\n".join(b for b in parts if b)

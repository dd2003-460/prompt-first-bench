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
            + "\n\n"
            + _MECHANISM_CHAIN_AMMO
        )


# 标准工程分解方法论弹药 (2026-12-15 lead): 教科书级分解轴, 只给方法论不给数值/公式。
# 与硬件 KB 卡片同机制 (ammo 通道, 按域触发) —— general 域知识注入, 非 gold 结构抄录:
# 每条都是 TCO 会计 / 可靠性工程 / Roofline 模型 / 利用率分析的标准分解维度。
_MECHANISM_CHAIN_AMMO = (
    "【标准工程分解轴（方法论提示，非本轮结构要求）】评估『固定预算下总吞吐』类硬件选型时，"
    "工业界标准做法会把以下每个量沿其构成机制展开成独立子节点，而不是只给一个笼统的汇总项：\n"
    "  ① 资本成本（CapEx）沿其价值衰减机制展开：一次性购买价、持有期摊销、期末残值/回收价值、"
    "故障导致的价值损失（基础失效率 + 随使用时长上升的磨损段失效率 + 材料临界损伤阈值）、"
    "以及市场价格波动对实际购入价的修正。每一机制一个子节点，各自有独立的参数与取值依据。\n"
    "  ② 有效利用率 = 业务需求占空比（设备实际被任务需求占用的时间比例）× 调度效率（被占用时间内"
    "硬件真正有效工作的比例）。两者是相乘关系，各为独立因子——占空比常是隐藏瓶颈，"
    "固定任务流（非 7×24 满载）下尤其要单独建模。\n"
    "  ③ Roofline 可达算力 = min(峰值算力, 峰值带宽 × 算术强度)；实际可达值还要乘以有效带宽利用率 "
    "η（访存模式决定：gather/非连续访问/小批量 kernel 的 η 显著低于顺序访存），"
    "即 有效算力 = min(P_peak, BW_eff × AI) 且 BW_eff = BW_peak × η。η 是独立参数，"
    "不同算子/访存模式取不同值。\n"
    "  ④ 有效吞吐 = 名义吞吐 × 通过率（做对比例）——通过率非 100% 时，做错的请求消耗的资源"
    "（重做开销）必须折算进有效吞吐，而不是只在成本侧记一笔。\n"
    "  ⑤ 带宽/显存准入下限：候选硬件必须满足『能装下权重+KV Cache 且带宽不低于某下限』"
    "才可进入比较集合——这是筛选门（硬约束），不是性能影响因素，二者要分开建模。\n"
    "  ⑥ 硬件故障失效率沿可靠性浴缸曲线（bathtub curve）三段展开，每段独立建模："
    "婴儿期（infant mortality，制造缺陷导致的早期高失效率，随时间快速下降）、"
    "恒定期（与工况无关的芯片固有随机失效率 λ₀，指数分布段，代表器件本征可靠性底线）、"
    "磨损期（wear-out，随累计应力单调上升的失效率，由热循环疲劳/电迁移/介质退化等"
    "累积损伤机制驱动，常呈 Weibull β>1 形态并在寿命末端出现加速上升的『悬崖』结构）。"
    "另需单独建模材料/介质的临界损伤阈值（critical damage D_crit：累积损伤量达到"
    "该阈值后失效概率陡增，对应裂纹扩展 Paris 律的第三段加速区）。\n"
    "以上每条是否适用由题面决定；适用者应在分解树的相应分支里展开到机制级（每个机制一个节点），"
    "不适用者在最终树里给显式排除理由。"
)


# 注册表: 域 → provider。核心遍历这里, 不 import 任何具体域。
_PROVIDERS: list[AmmoProvider] = [HardwareAmmoProvider()]


def recon_block(question: str) -> str:
    """聚合所有已注册 provider 的弹药块(空 provider 跳过)。核心唯一入口。"""
    parts = [p.recon_block(question) for p in _PROVIDERS]
    return "\n".join(b for b in parts if b)

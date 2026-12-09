#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-12 personal-06 运动鞋域：效用层画像插值 + U/C 合成排序 + 权重敏感性（可复跑，重跑再生成 personal-06-utility.md）。
规格（TASK-PB-12 写死）：画像=实用主义理性人；w=(practical .50, quality .25, aesthetic .15, brand 0)。
成本侧=PB-9 名义口径：phase §1 公式 annual=P/(L_km*f[surface])*km_yr 代入 §3 名义值
（柏油路面 f=1, km_yr=1500, P=mid, L_km=区间中值），不重算不改价格/寿命。
"""
import os

IDS = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9"]
NAME = {"K1": "匹克 态极闪现2", "K2": "安踏 马孔多冠军2", "K3": "李宁 赤兔5", "K4": "Nike Pegasus 41",
        "K5": "Saucony Ride 16", "K6": "ASICS Novablast 5", "K7": "Hoka Clifton 9",
        "K8": "Adidas Ultraboost Light", "K9": "Salomon Speedcross 7"}
# phase.md §3 名义值（mid 价 / 寿命区间 km）——直接取自 phase 表格
PMID = {"K1": 329, "K2": 499, "K3": 799, "K4": 899, "K5": 899, "K6": 1090, "K7": 1295, "K8": 1299, "K9": 1190}
LK = {"K1": (350, 550), "K2": (450, 700), "K3": (500, 800), "K4": (550, 850), "K5": (550, 850),
      "K6": (550, 850), "K7": (450, 700), "K8": (500, 800), "K9": (600, 1000)}
OFFROAD = {"K9"}  # 越野鞋；公路鞋上越野 f=0.4，越野鞋上柏油 f=0.9（phase §1 估计）
F_ASphalt = {c: (0.9 if c in OFFROAD else 1.0) for c in IDS}
F_OFF = {c: (1.0 if c in OFFROAD else 0.4) for c in IDS}


def cost(cid, f=1.0, km_yr=1500):
    """phase §1 公式，柏油名义口径。"""
    L = (LK[cid][0] + LK[cid][1]) / 2
    return PMID[cid] / (L * f) * km_yr


COST = {c: cost(c) for c in IDS}
# 保真自检：复刻 phase §5 名义领先幅度（柏油 K1 领先 K2 19%；¥1500 越野 K9 领先 K1 23%）
m_asphalt = (cost("K2") - cost("K1")) / cost("K1") * 100
m_off = (cost("K1", f=F_OFF["K1"]) - cost("K9", f=F_OFF["K9"])) / cost("K9", f=F_OFF["K9"]) * 100
assert abs(m_asphalt - 19) < 1.5 and abs(m_off - 23) < 1.5, (m_asphalt, m_off)

# 功能覆盖矩阵（可替代性测试用；粗粒度：公路鞋同功能集，K9 独有越野功能）
FEAT = {c: ({"越野"} if c in OFFROAD else {"公路"}) for c in IDS}
# 插值分：(分值, 来源级) ①语料直推 ②参数知识 ③低置信插值
# 维度映射：缓震/抓地→practical(.30/.20)；做工耐久观感→quality(.25)；审美→aesthetic(.15)
# 支配约束：K2-K8 功能集⊆K1 且价≥K1 → 被 K1 支配，实用项封顶 ≤K1（机械执行，脚本断言）；
# 差异化只允许出现在做工/审美（非实用项）——软弹脚感等品类卖点在 w_brand=0 下不构成溢价。
S = {
    "K1": {"缓震": (7.5, 2), "抓地": (8.0, 2), "做工": (6.5, 2), "审美": (6.0, 3)},
    "K2": {"缓震": (7.5, 2), "抓地": (8.0, 2), "做工": (7.5, 2), "审美": (6.5, 3)},
    "K3": {"缓震": (7.5, 2), "抓地": (8.0, 2), "做工": (8.0, 2), "审美": (7.0, 3)},
    "K4": {"缓震": (7.5, 2), "抓地": (8.0, 2), "做工": (8.5, 2), "审美": (8.0, 3)},
    "K5": {"缓震": (7.5, 2), "抓地": (8.0, 2), "做工": (8.5, 2), "审美": (7.5, 3)},
    "K6": {"缓震": (7.5, 2), "抓地": (8.0, 2), "做工": (8.5, 2), "审美": (8.5, 3)},
    "K7": {"缓震": (7.5, 2), "抓地": (7.5, 2), "做工": (8.5, 2), "审美": (9.0, 3)},
    "K8": {"缓震": (7.5, 2), "抓地": (8.0, 2), "做工": (8.5, 2), "审美": (8.5, 3)},
    "K9": {"缓震": (6.0, 2), "抓地": (9.0, 2), "做工": (9.0, 2), "审美": (8.5, 3)},
}
SHARE = {"缓震": ("p", 0.30), "抓地": ("p", 0.20), "做工": ("q", 1.0), "审美": ("a", 1.0)}
BASE = {"p": 0.50, "q": 0.25, "a": 0.15}
PRACTICAL_DIMS = ["缓震", "抓地"]  # 支配约束作用的实用项


def util(cid, w):
    return sum(w[g] * sh * S[cid][d][0] for d, (g, sh) in SHARE.items())


def main():
    # 支配测试（规格写死）：feat(A)⊆feat(B) 且 价A≥价B → A 被 B 支配；实用项不得高于支配者
    dom = {}
    for a in IDS:
        qs = [b for b in IDS if a != b and FEAT[a] <= FEAT[b] and PMID[a] >= PMID[b]]
        if qs:
            dom[a] = min(qs, key=lambda b: PMID[b])
            for d in PRACTICAL_DIMS:
                assert S[a][d][0] <= S[dom[a]][d][0] + 1e-9, f"实用项越界 {a}>{dom[a]} @{d}"
    U = {c: util(c, BASE) for c in IDS}
    RC = {c: U[c] / COST[c] for c in IDS}
    rank = sorted(IDS, key=lambda c: -RC[c])
    sens = []
    for tag, w in [("base", BASE), ("p×1.5", {**BASE, "p": 0.75}), ("p×0.5", {**BASE, "p": 0.25}),
                   ("q×1.5", {**BASE, "q": 0.375}), ("q×0.5", {**BASE, "q": 0.125}),
                   ("a×1.5", {**BASE, "a": 0.225}), ("a×0.5", {**BASE, "a": 0.075})]:
        r = sorted(IDS, key=lambda c: -(util(c, w) / COST[c]))
        sens.append((tag, r))
    flips = sum(1 for t, r in sens[1:] if r[0] != rank[0])
    verdict = "稳健" if flips == 0 else f"刀锋（{flips}/6 组翻转）"
    n3 = sum(1 for c in IDS for v in S[c].values() if v[1] == 3)
    tot = len(IDS) * 4
    pct = 100 * n3 / tot
    g = lambda c, d: f"{S[c][d][0]:g}[{S[c][d][1]}]"
    L = [
        "# personal-06 运动鞋域效用层（PB-12 实用主义理性人基线插值）",
        "> origin: ai · 2026-12-09 · TASK-PB-12 · 脚本 `scripts/pb12_utility_06.py` 重跑再生成本文",
        "> 画像=实用主义理性人（基线画像，非刻板印象）；w=(实用 0.50, 质量 0.25, 审美 0.15, 品牌 0.00)。",
        "> conditions.json sneaker 段 signal=empty：本域无 ①级（语料直推）分，全部 ②参数知识/③纯插值；",
        f"> ③类占比 {pct:.0f}%（{n3}/{tot}=审美一项），未触发 >50% 强制低置信声明，效用层宜保守解读。",
        "",
        "## 1. 成本侧（PB-9 名义口径：phase §1 公式代入 §3 名义值，不重算不改）",
        "口径=柏油路面 f=1 / km_yr=1500 / mid 价 / 寿命区间中值；脚本内置断言复刻 phase §5 领先幅度（柏油 19% / 越野 23%）通过。",
        "| 候选 | 年成本 ¥/年（柏油名义） |",
        "|---|---|",
    ]
    for c in IDS:
        L.append(f"| {c} {NAME[c]} | {COST[c]:.2f} |")
    L += [
        "",
        "## 2. 效用维度（← phase §8 黑盒 N-2.1 缓震 / N-2.2 抓地 / N-2.3 审美）",
        "| 维度 | 映射 | 权重 | 说明 |",
        "|---|---|---|---|",
        "| 缓震 | practical | 0.15 | 0.50 内拆分 0.30（估计）；中底脚感的功能覆盖 |",
        "| 抓地 | practical | 0.10 | 0.50 内拆分 0.20（估计）；路面安全功能 |",
        "| 做工 | quality | 0.25 | 耐久观感（鞋面材质/工艺）；鞋底里程已计入成本侧摊销，不重复计 |",
        "| 审美 | aesthetic | 0.15 | phase H 假设 w_aes≈0.1 低，与本权重一致 |",
        "",
        "## 3. 插值分（0-10；①语料直推 ②参数知识 ③低置信插值）",
        "| 候选 | 缓震 | 抓地 | 做工 | 审美 |",
        "|---|---|---|---|---|",
    ]
    for c in IDS:
        L.append(f"| {c} | {g(c,'缓震')} | {g(c,'抓地')} | {g(c,'做工')} | {g(c,'审美')} |")
    L += [
        "",
        "## 4. 可替代性支配测试（规格：feat(A)⊆feat(B) ∧ 价A≥价B → A 被 B 支配）",
        "功能集粗粒度：公路鞋={公路}，K9={越野}（独有）。同功能集内价高者被最便宜者支配。",
        "| 候选 | 功能集 | 被支配于 |",
        "|---|---|---|",
        "| K1 | 公路 | —（最便宜公路鞋，支配者本体） |",
        "| K2 | 公路 | K1（499>329） |",
        "| K3 | 公路 | K1（799>329） |",
        "| K4 | 公路 | K1（899>329） |",
        "| K5 | 公路 | K1（899>329） |",
        "| K6 | 公路 | K1（1090>329） |",
        "| K7 | 公路 | K1（1295>329） |",
        "| K8 | 公路 | K1（1299>329） |",
        "| K9 | 越野 | —（独有越野功能，phase §5 越野格 argmin） |",
        "",
        "**仅靠品牌存活的候选（=被支配者）**：K2-K8 全部（功能集⊆K1 且价≥K1；w_brand=0 下品牌溢价不产生效用）。",
        "支配约束（实用项≤支配者 K1）已机械执行并经脚本断言：K2-K8 缓震/抓地 ≤ K1。",
        "注：软弹脚感（K6/K7 品类卖点）的边际差异不构成溢价依据——可替代性测试的直接后果，与 phase §9 一致。",
        "",
        "## 5. U/C 合成排序",
        "| 名次 | 候选 | U | 年成本 | U/C |",
        "|---|---|---|---|---|",
    ]
    for i, c in enumerate(rank, 1):
        L.append(f"| {i} | {c} {NAME[c]} | {U[c]:.3f} | {COST[c]:.2f} | {RC[c]:.5f} |")
    adv = (COST[rank[1]] / COST[rank[0]] - 1) * 100
    L.append(f"\n**top1={rank[0]}（{verdict}）；top3={'/'.join(rank[:3])}** —— 与成本侧 24/27 格 argmin=K1 一致。"
             f"phase §8 提示\"D 打分后 top1 很可能不在 {{K1,K9}} 内\"：本基线下 {rank[0]} 效用 {U[rank[0]]:.2f} 反而低于"
             f" {rank[1]} 的 {U[rank[1]]:.2f}（{(U[rank[0]]/U[rank[1]]-1)*100:+.1f}%），但成本优势 {adv:.1f}% 压倒之——"
             "理性人基线仍选成本胜者；D 打分（脚感实测）是主要翻转风险。")
    L += [
        "",
        "## 6. 敏感性（权重 ±50%，w_brand 恒 0；6 组：p/q/a 各 ×1.5 与 ×0.5）",
        "| 扰动 | top1 | top3 | top1 翻转 |",
        "|---|---|---|---|",
    ]
    for t, r in sens:
        L.append(f"| {t} | {r[0]} | {'/'.join(r[:3])} | {'—' if t == 'base' else ('否' if r[0] == rank[0] else '**是**')} |")
    flip_rows = [t for t, r in sens[1:] if r[0] != rank[0]]
    L.append(f"\n**结论：top1={rank[0]}，{verdict}（翻转 {flips}/6{('，翻转组：'+'/'.join(flip_rows)) if flip_rows else ''}）**。")
    L += [
        "",
        "## 7. 门禁自检（D 12-09 追加）",
        "| 项 | 要求 | 证据 | 判定 |",
        "|---|---|---|---|",
        "| E1 本地穷尽 | conditions.json 检索词+命中数落盘 | 检索词=球鞋/运动鞋/跑鞋/aj/耐克/阿迪/New Balance/安踏/李宁/帆布鞋等；0 命中鞋类消费语境（conditions.json sneaker.note 原文；'NB'/'aj' 命中均为代码/金融文本噪声） | ✅ 通过 |",
        "| E2 外部穷尽 | ③级分外部验证 | 未试 → 已列入 PB-13 外部验证批次（诚实标注，不计 fail） | ⚪ 待办（已登记） |",
        "| E3 插值兜底 | 基线模型可用 | 本文即兜底：实用主义理性人 w=0.5/0.25/0.15/0（TASK-PB-12 写死规格） | ✅ 通过 |",
        "| E4 敏感性 | ≥3 组（实用/质量/审美各一） | 6 组 p/q/a ×1.5/×0.5，top1 翻转明细见 §6 | ✅ 通过 |",
        "| E5 阻塞自检 | 无孤立\"待 D 打分\" | D 打分全文定位为\"校准输入/主要翻转风险\"，基线答案=§5 top1 并列呈现 | ✅ 通过 |",
        "",
    ]
    out = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "phasediagrams", "personal-06-utility.md"))
    with open(out, "w") as f:
        f.write("\n".join(L) + "\n")
    print(f"[06] wrote {out} ({len(L)} lines, ③ratio={pct:.0f}%)")
    print("[06] COST:", {c: round(v, 2) for c, v in COST.items()}, f"(margin 柏油{m_asphalt:.1f}%/越野{m_off:.1f}%)")
    print("[06] SCORES:", {c: {d: v[0] for d, v in S[c].items()} for c in IDS})
    print("[06] DOMINANCE:", dom)
    print("[06] RANKING:", [(c, round(RC[c], 5)) for c in rank])
    print("[06] SENSITIVITY:", [(t, r[0]) for t, r in sens], f"=> {verdict}")


if __name__ == "__main__":
    main()

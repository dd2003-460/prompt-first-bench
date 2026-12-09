#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-9 personal-02 口红域 · 成本侧相图（可复跑核验脚本）
方法: TASK-PB-9 + phasediagrams/personal-07-phase.md 模板
目标函数 (tree N-0/N-2): annual_cost = W*P/(uses*pers_adj)*52*freq
  uses     = capacity_mg / 0.5mg (tree N-2.2 单次用量 ~0.5mg, 估计)
  W        = 参照妆效窗 h (A2 场合: 日常 8 / 正式 12)
  pers_adj = 持久度 h × 肤质修正 (A1, 估计)
  无可行性裁剪: 低持久度单调抬高年化成本(补涂增多), 保证每格有 argmin
效用侧 N-1.1 显色 / N-1.2 质地 / N-1.3 安全 均为 0-10 黑盒 → 本图剔除, 需 D 打分
所有价格/规格为估计 (tree note 价格带 + 品类常识), 无网络。
输出: PARAMS / CELLS / BANDS / WINS / SENSITIVITY
"""
CANDS = [
    # (id, name, 剂型, (P_lo,P_mid,P_hi), 容量mg, (pers_lo,pers_hi)h)
    ("L1", "完美日记 黑盖口红", "哑光", (65, 79, 90), 3500, (4.0, 7.0)),
    ("L2", "花知晓 小星星口红", "哑光", (75, 89, 105), 3500, (3.0, 6.0)),
    ("L3", "KIKO Milano 哑光口红", "哑光", (90, 109, 130), 3500, (4.0, 8.0)),
    ("L4", "NYX Soft Matte 唇釉", "液体", (105, 129, 160), 5000, (4.0, 9.0)),
    ("L5", "MAC Ruby Woo", "哑光", (190, 219, 250), 3000, (5.0, 9.0)),
    ("L6", "Armani 权力液体唇膏", "液体", (350, 399, 450), 4500, (8.0, 12.0)),
    ("L7", "YSL 黑鸦片丝绒唇釉", "液体", (380, 429, 480), 3500, (6.0, 10.0)),
]
BUDGETS = [150, 300, 600]                     # A3 单价预算上限 (假设 <=300, 展开放宽到高端)
WINDOWS = (("日常", 8.0), ("正式", 12.0))      # A2 场合 → 参照妆效窗 h
SKINS = ("正常", "干唇", "油唇")
SKIN_MUL = {"正常": {"哑光": 1.0, "液体": 1.0},
            "干唇": {"哑光": 0.8, "液体": 1.0},
            "油唇": {"哑光": 1.1, "液体": 0.9}}  # 估计
FREQS = [1, 3, 7]                            # A4 每周次数 (缩放年度支出, 不改 argmin)
SWIPE_MG = 0.5


def evaluate(mode, perturb=None):
    """mode: nom/opt/pes; perturb=(cid,var,factor). 返回 {cell:(best,second,marg,vals)}"""
    res = {}
    for b in BUDGETS:
        for sk in SKINS:
            for wn, W in WINDOWS:
                for f in FREQS:
                    vals = {}
                    for cid, name, cls, (plo, pmid, phi), cap, (pl, ph) in CANDS:
                        if pmid > b:
                            continue
                        mul = SKIN_MUL[sk][cls]
                        P = pmid if mode == "nom" else (plo if mode == "opt" else phi)
                        ps = ((pl + ph) / 2 if mode == "nom" else (ph if mode == "opt" else pl)) * mul
                        if perturb and perturb[0] == cid:
                            if perturb[1] == "pers":
                                ps *= perturb[2]
                            else:
                                P *= perturb[2]
                        uses = cap / SWIPE_MG
                        vals[cid] = W * P / (uses * ps) * 52 * f
                    assert vals, f"cell ({b},{sk},{wn},{f}) 全体不可行"
                    srt = sorted(vals.items(), key=lambda kv: kv[1])
                    best, second = srt[0], (srt[1] if len(srt) > 1 else None)
                    marg = (second[1] - best[1]) / best[1] * 100 if second else float("inf")
                    res[(b, sk, wn, f)] = (best[0], second[0] if second else "-", marg, vals)
    return res


def main():
    nom = evaluate("nom")
    opt = evaluate("opt")
    pes = evaluate("pes")
    cells = list(nom.keys())
    print("=== PARAMS ===")
    print(f"axes: budget={BUDGETS} x skin={list(SKINS)} x window={[str(w)+'h' for _, w in WINDOWS]} x freq={FREQS}")
    print(f"cells={len(cells)} (<=200)")
    print("=== CELLS ===")
    nband = 0
    for c in cells:
        b, sk, wn, f = c
        bn, sn, mn, _ = nom[c]
        bo, so, mo, _ = opt[c]
        bp, sp, mp, _ = pes[c]
        band = 1 if bo != bp else 0
        nband += band
        print(f"b={b:<4} {sk:<3} {wn:<3} f={f} | nom:{bn}(2nd:{sn},{mn:.0f}%) opt:{bo} pes:{bp} band={band}")
    print("=== BANDS ===")
    bands = [c for c in cells if opt[c][0] != pes[c][0]]
    print(f"COUNT {len(bands)}/{len(cells)} = {len(bands) / len(cells) * 100:.1f}%")
    pat = {}
    for c in bands:
        b, sk, wn, f = c
        pat.setdefault((b, sk, wn), []).append((c, nom[c][0], opt[c][0], pes[c][0]))
    for (b, sk, wn), items in sorted(pat.items()):
        nn = ",".join(sorted(set(i[1] for i in items)))
        oo = ",".join(sorted(set(i[2] for i in items)))
        pp = ",".join(sorted(set(i[3] for i in items)))
        print(f"b={b} {sk} {wn}: cells={len(items)} nom={nn} opt->{oo} pes->{pp}")
    print("=== WINS ===")
    wins = {}
    for c in cells:
        wins[nom[c][0]] = wins.get(nom[c][0], 0) + 1
    for cid in sorted(wins, key=lambda k: (-wins[k], k)):
        print(f"{cid}: {wins[cid]}/{len(cells)} cells")
    print("=== SENSITIVITY ===")
    for cid in [c[0] for c in CANDS]:
        for var, fac in (("pers", 1.3), ("pers", 0.7), ("price", 1.3), ("price", 0.7)):
            pert = evaluate("nom", perturb=(cid, var, fac))
            flips = [c for c in cells if pert[c][0] != nom[c][0]]
            sig = {}
            for c in flips:
                sig[(c[0], c[1], c[2])] = sig.get((c[0], c[1], c[2]), 0) + 1
            desc = "; ".join(f"b={bb} {ss} {ww}" for (bb, ss, ww) in sorted(sig))
            print(f"{cid} {var}x{fac}: flips={len(flips)}/{len(cells)} [{desc}]")


if __name__ == "__main__":
    main()

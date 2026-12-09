#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-9 personal-06 运动鞋域 · 成本侧相图（可复跑核验脚本）
方法: TASK-PB-9 + phasediagrams/personal-07-phase.md 模板
目标函数 (tree N-0/N-1): annual_cost = P/(L_km * f[surface]) * km_yr
  f[surface] = 路面对中底/鞋底寿命的折减 (估计): 公路鞋碎石路胎面磨损快,
               越野鞋公路胎面略浪费 → 分鞋类×路面矩阵
  L_km = 鞋底寿命 km, 区间 [500,1000] (tree B1), 逐候选估计
效用侧 N-2.1 缓震 Cush / N-2.2 抓地 Grip / N-2.3 审美 Aes 均 0-10 黑盒 → 本图剔除, 需 D 打分
所有价格/规格为估计 (tree note 价格带 + 品类常识), 无网络。
输出: PARAMS / CELLS / BANDS / WINS / SENSITIVITY
"""
CANDS = [
    # (id, name, 类别, (Plo,Pmid,Phi), (Llo,Lhi)km)
    ("K1", "匹克 态极闪现2", "公路", (280, 329, 380), (350, 550)),
    ("K2", "安踏 马孔多冠军2", "公路", (430, 499, 620), (450, 700)),
    ("K3", "李宁 赤兔5", "公路", (700, 799, 900), (500, 800)),
    ("K4", "Nike Pegasus 41", "公路", (780, 899, 1020), (550, 850)),
    ("K5", "Saucony Ride 16", "公路", (780, 899, 1020), (550, 850)),
    ("K6", "ASICS Novablast 5", "公路", (950, 1090, 1240), (550, 850)),
    ("K7", "Hoka Clifton 9", "公路", (1130, 1295, 1470), (450, 700)),
    ("K8", "Adidas Ultraboost Light", "公路", (1130, 1299, 1470), (500, 800)),
    ("K9", "Salomon Speedcross 7", "越野", (1040, 1190, 1360), (600, 1000)),
]
ROAD_F = {"公路": {"柏油": 1.0, "混合": 0.85, "越野": 0.4},
          "越野": {"柏油": 0.9, "混合": 0.95, "越野": 1.0}}  # 估计: 公路鞋上越野=无齿底+碎石冲击双重损耗
BUDGETS = [500, 1000, 1500]         # A5 单双预算 (假设 500-1500)
SURFS = ("柏油", "混合", "越野")     # A3 路面
KMYRS = [500, 1500, 3000]          # A4 年里程 (缩放年度支出, 不改 argmin)


def evaluate(mode, perturb=None):
    """mode: nom/opt/pes; perturb=(cid,'life'|'price',factor). 返回 {cell:(best,second,marg,vals)}"""
    res = {}
    for b in BUDGETS:
        for sf in SURFS:
            for ky in KMYRS:
                vals = {}
                for cid, name, cls, (plo, pmid, phi), (llo, lhi) in CANDS:
                    if pmid > b:
                        continue
                    P = pmid if mode == "nom" else (plo if mode == "opt" else phi)
                    L = (llo + lhi) / 2 if mode == "nom" else (lhi if mode == "opt" else llo)
                    if perturb and perturb[0] == cid:
                        if perturb[1] == "life":
                            L *= perturb[2]
                        else:
                            P *= perturb[2]
                    vals[cid] = P / (L * ROAD_F[cls][sf]) * ky
                assert vals, f"cell ({b},{sf},{ky}) 全体不可行"
                srt = sorted(vals.items(), key=lambda kv: kv[1])
                best, second = srt[0], srt[1]
                res[(b, sf, ky)] = (best[0], second[0], (second[1] - best[1]) / best[1] * 100, vals)
    return res


def main():
    nom = evaluate("nom")
    opt = evaluate("opt")
    pes = evaluate("pes")
    cells = list(nom.keys())
    print("=== PARAMS ===")
    print(f"axes: budget={BUDGETS} x surface={list(SURFS)} x km_yr={KMYRS}")
    print(f"cells={len(cells)} (<=200)")
    print("=== CELLS ===")
    for c in cells:
        b, sf, ky = c
        bn, sn, mn, _ = nom[c]
        bo, so, mo, _ = opt[c]
        bp, sp, mp, _ = pes[c]
        band = 1 if bo != bp else 0
        print(f"b={b:<5} {sf:<3} km={ky:<5} | nom:{bn}(2nd:{sn},{mn:.0f}%) opt:{bo} pes:{bp} band={band}")
    print("=== BANDS ===")
    bands = [c for c in cells if opt[c][0] != pes[c][0]]
    print(f"COUNT {len(bands)}/{len(cells)} = {len(bands) / len(cells) * 100:.1f}%")
    pat = {}
    for c in bands:
        b, sf, ky = c
        pat.setdefault((b, sf), []).append((c, nom[c][0], opt[c][0], pes[c][0]))
    for (b, sf), items in sorted(pat.items()):
        nn = ",".join(sorted(set(i[1] for i in items)))
        oo = ",".join(sorted(set(i[2] for i in items)))
        pp = ",".join(sorted(set(i[3] for i in items)))
        kms = "/".join(str(i[0][2]) for i in items)
        print(f"b={b} {sf} (km={kms}): cells={len(items)} nom={nn} opt->{oo} pes->{pp}")
    print("=== WINS ===")
    wins = {}
    for c in cells:
        wins[nom[c][0]] = wins.get(nom[c][0], 0) + 1
    for cid in sorted(wins, key=lambda k: (-wins[k], k)):
        print(f"{cid}: {wins[cid]}/{len(cells)} cells")
    print("=== SENSITIVITY ===")
    for cid in [c[0] for c in CANDS]:
        for var, fac in (("life", 1.3), ("life", 0.7), ("price", 1.3), ("price", 0.7)):
            pert = evaluate("nom", perturb=(cid, var, fac))
            flips = [c for c in cells if pert[c][0] != nom[c][0]]
            sig = {}
            for c in flips:
                sig[(c[0], c[1])] = sig.get((c[0], c[1]), 0) + 1
            desc = "; ".join(f"b={bb} {ss}" for (bb, ss) in sorted(sig))
            print(f"{cid} {var}x{fac}: flips={len(flips)}/{len(cells)} [{desc}]")


if __name__ == "__main__":
    main()

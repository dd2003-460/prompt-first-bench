#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PB-9 personal-05 穿搭域 · 成本侧相图（可复跑核验脚本）
方法: TASK-PB-9 + phasediagrams/personal-07-phase.md 模板
目标函数 (tree N-0/N-1): C_w = P_outfit / (N_wear * cov * g_care)
  cov    = Σ(候选适用场合占比 × A3 场合分布) — 建模假设: 不匹配场合消耗穿着机会,
           等效穿着次数打折 (估计, 非树内公式; 树内 Cov 在效用侧, 此处借用到成本侧)
  g_care = 洗护强度对面料档位的耐久折扣 (A6, 估计: 平价面料暴力洗衰减更快)
  N_wear = 单套耐用穿着次数 = min(各单品) 口径, 区间 [10,100] (tree B1)
效用侧 N-2.1 审美 A / N-2.2 舒适 Cm [0,10] 黑盒, N-2.3 场合覆盖 Cov 半主观 → 本图剔除, 需 D 打分
所有价格/规格为估计 (tree note 价格带 + 品类常识), 无网络。
输出: PARAMS / CELLS / BANDS / WINS / SENSITIVITY
"""
CANDS = [
    # (id, name, (Plo,Pmid,Phi), 面料档, (休闲,办公,正式)适用占比, (Nlo,Nhi))
    ("S1", "优衣库AIRism T恤+修身牛仔裤+摇粒绒外套", (420, 477, 540), "平价", (0.8, 0.5, 0.0), (20, 50)),
    ("S2", "优衣库U圆领毛衣+阔腿裤+轻羽绒", (790, 897, 1000), "中端", (0.7, 0.6, 0.1), (25, 60)),
    ("S3", "安踏速干T+束脚裤+李宁风衣", (520, 597, 680), "平价", (0.9, 0.2, 0.0), (30, 70)),
    ("S4", "海澜之家衬衫+西裤+西装外套", (1400, 1597, 1800), "中端", (0.3, 0.8, 0.7), (20, 50)),
    ("S5", "MUJI有机棉T+斜纹裤+风衣", (1570, 1794, 2030), "高端", (0.6, 0.7, 0.3), (30, 70)),
    ("S6", "COS针织衫+西裤+羊毛西装外套", (2370, 2697, 3040), "高端", (0.5, 0.8, 0.6), (40, 100)),
]
SCENES = (("办公重", (0.4, 0.5, 0.1)), ("正式重", (0.3, 0.3, 0.4)), ("休闲重", (0.6, 0.2, 0.2)))
CARES = ("温和", "暴力")
CARE_G = {"温和": {"平价": 1.0, "中端": 1.0, "高端": 1.0},
          "暴力": {"平价": 0.5, "中端": 0.7, "高端": 0.9}}  # 估计
BUDGETS = [2000, 4000, 8000]  # A5 年度衣橱预算; 过滤 P_mid<=budget/2 (一年至少买得起两套)


def evaluate(mode, perturb=None):
    """mode: nom/opt/pes; perturb=(cid,'nw'|'price',factor). 返回 {cell:(best,second,marg,vals)}"""
    res = {}
    for b in BUDGETS:
        for sc, mix in SCENES:
            for ca in CARES:
                vals = {}
                for cid, name, (plo, pmid, phi), grade, cov, (nlo, nhi) in CANDS:
                    if pmid > b / 2:
                        continue
                    P = pmid if mode == "nom" else (plo if mode == "opt" else phi)
                    N = (nlo + nhi) / 2 if mode == "nom" else (nhi if mode == "opt" else nlo)
                    if perturb and perturb[0] == cid:
                        if perturb[1] == "nw":
                            N *= perturb[2]
                        else:
                            P *= perturb[2]
                    g = CARE_G[ca][grade]
                    cm = sum(a * m for a, m in zip(cov, mix))
                    assert cm > 0, f"{cid} 在 {sc} 场合覆盖为 0"
                    vals[cid] = P / (N * cm * g)
                assert vals, f"cell ({b},{sc},{ca}) 全体不可行"
                srt = sorted(vals.items(), key=lambda kv: kv[1])
                best, second = srt[0], srt[1]
                res[(b, sc, ca)] = (best[0], second[0], (second[1] - best[1]) / best[1] * 100, vals)
    return res


def main():
    nom = evaluate("nom")
    opt = evaluate("opt")
    pes = evaluate("pes")
    cells = list(nom.keys())
    print("=== PARAMS ===")
    print(f"axes: budget={BUDGETS} x scene={list(s for s, _ in SCENES)} x care={list(CARES)}")
    print(f"cells={len(cells)} (<=200)")
    print("=== CELLS ===")
    for c in cells:
        b, sc, ca = c
        bn, sn, mn, _ = nom[c]
        bo, so, mo, _ = opt[c]
        bp, sp, mp, _ = pes[c]
        band = 1 if bo != bp else 0
        print(f"b={b:<5} {sc:<4} {ca:<3} | nom:{bn}(2nd:{sn},{mn:.0f}%) opt:{bo} pes:{bp} band={band}")
    print("=== BANDS ===")
    bands = [c for c in cells if opt[c][0] != pes[c][0]]
    print(f"COUNT {len(bands)}/{len(cells)} = {len(bands) / len(cells) * 100:.1f}%")
    pat = {}
    for c in bands:
        b, sc, ca = c
        pat.setdefault((b, sc), []).append((c, nom[c][0], opt[c][0], pes[c][0]))
    for (b, sc), items in sorted(pat.items()):
        nn = ",".join(sorted(set(i[1] for i in items)))
        oo = ",".join(sorted(set(i[2] for i in items)))
        pp = ",".join(sorted(set(i[3] for i in items)))
        cares = "/".join(sorted(set(c[2] for c in (i[0] for i in items))))
        print(f"b={b} {sc} ({cares}): cells={len(items)} nom={nn} opt->{oo} pes->{pp}")
    print("=== WINS ===")
    wins = {}
    for c in cells:
        wins[nom[c][0]] = wins.get(nom[c][0], 0) + 1
    for cid in sorted(wins, key=lambda k: (-wins[k], k)):
        print(f"{cid}: {wins[cid]}/{len(cells)} cells")
    print("=== SENSITIVITY ===")
    for cid in [c[0] for c in CANDS]:
        for var, fac in (("nw", 1.3), ("nw", 0.7), ("price", 1.3), ("price", 0.7)):
            pert = evaluate("nom", perturb=(cid, var, fac))
            flips = [c for c in cells if pert[c][0] != nom[c][0]]
            sig = {}
            for c in flips:
                sig[(c[0], c[1])] = sig.get((c[0], c[1]), 0) + 1
            desc = "; ".join(f"b={bb} {ss}" for (bb, ss) in sorted(sig))
            print(f"{cid} {var}x{fac}: flips={len(flips)}/{len(cells)} [{desc}]")


if __name__ == "__main__":
    main()

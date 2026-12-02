#!/usr/bin/env python3
"""Q9 阈值重标定补全（任务卡 modules/D-decomp-state-machine/T53-bus/budget-q9-recalib/TASK.md 阶段 1 步骤 1/2）

背景: threshold-recalibration-20261127.json 当时 scan 未跑完, budgets_done 只有 [50,100]。
本脚本: 复用 q9_threshold_recalibrate.py 的生成逻辑（同 sim 计算 / 同 sweep 口径 / 同 round 规则）,
对全 12 run（50/100/150/300 × 3）重算, 并:
  1. 先核对 50/100 两档复算值与原盘值一致（一致才允许覆盖写回, 防口径漂移）;
  2. 补 150/300 两档 sweep/matrix/gate_sweep;
  3. 保留原文件全部既有字段（note/gate_best_sim/negative_control 等）,
     gate_best_sim 按同一机械口径全 12 run 重算（原值只基于 50/100, 单调不降, 只增不删）;
  4. 追加 selection 节: 阈值选择/降级判定（逐条引 prereg 条款, 见 design doc §4.1/§4.3/§4.4）。
只重算 embedding 相似度, 不重跑 SM, 零 LLM 调用, 不碰 run json / quarantine。
"""
import json, glob, re, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sentence_transformers import SentenceTransformer
from judge_v1 import load_run_nodes

HERE = os.path.dirname(os.path.abspath(__file__))
SCAN_DIR = os.path.join(HERE, "..", "data", "q9-budget-scan")
GOLD = os.path.join(HERE, "..", "data", "gold-q9-units.json")
OUT = os.path.join(SCAN_DIR, "threshold-recalibration-20261127.json")
THRESHOLDS = [0.50, 0.55, 0.60, 0.62, 0.65, 0.70]  # 沿用 recalibration 文件原网格
EXPECT_BUDGETS = [50, 100, 150, 300]


def compute(model, units, gate_uids):
    """与 q9_threshold_recalibrate.py 完全同口径的机械提取。返回 (result_dict, runs)。"""
    gid = [u["unit_id"] for u in units]
    runs = []
    for p in sorted(glob.glob(os.path.join(SCAN_DIR, "q9-*.json"))):
        m = re.match(r"q9-(\d+)-r(\d+)-", os.path.basename(p))
        if m:
            runs.append((int(m.group(1)), int(m.group(2)), p))
    sim_cache = {}
    for b, r, p in runs:
        nodes = load_run_nodes(p)
        ne = model.encode([n["claim"] for n in nodes], normalize_embeddings=True)
        ge = model.encode([u["text"] for u in units], normalize_embeddings=True)
        sim_cache[(b, r)] = ne @ ge.T
    budgets = sorted({b for b, _, _ in runs})
    result = {"budgets_done": budgets, "gate_best_sim": {},
              "threshold_sweep": {}, "matrices": {}, "gate_sweep": {}}
    for g in gid:
        gi = gid.index(g)
        vals = [float(sim[:, gi].max()) for sim in sim_cache.values()]
        result["gate_best_sim"][g] = round(max(vals), 3) if vals else None
    for thr in THRESHOLDS:
        sweep, matrices, gate_sweep = {}, {}, {}
        for b in budgets:
            reps = [(b, rr) for rr in range(1, 4) if (b, rr) in sim_cache]
            hits, ghits = {}, {}
            for g in gid:
                gi = gid.index(g)
                n = sum(1 for br in reps if (sim_cache[br] >= thr)[:, gi].any())
                hits[g] = round(n / len(reps), 2)
            for g in gate_uids:
                ghits[g] = hits[g]
            matrices[str(b)] = hits
            sweep[str(b)] = round(sum(hits.values()) / len(gid), 3)
            gate_sweep[str(b)] = round(sum(ghits.values()) / len(gate_uids), 3)
        result["threshold_sweep"][f"{thr:.2f}"] = sweep
        result["matrices"][f"{thr:.2f}"] = matrices
        result["gate_sweep"][f"{thr:.2f}"] = gate_sweep
    return result, runs


def main():
    old = json.load(open(OUT))
    model = SentenceTransformer("BAAI/bge-m3")
    gold = json.load(open(GOLD))
    units = gold["units"]
    jmap = {u["j_id"]: u["unit_id"] for u in units if u.get("j_id")}
    gate_uids = [jmap[j] for j in gold["gate_units"] if j in jmap]
    assert len(gate_uids) == 11, f"expect 11 gate units, got {len(gate_uids)}"

    new, runs = compute(model, units, gate_uids)
    assert new["budgets_done"] == EXPECT_BUDGETS, f"budgets 不齐: {new['budgets_done']}"
    assert len(runs) == 12, f"expect 12 runs, got {len(runs)}"

    # ---- 门禁 1: 50/100 原值核对（复算值必须与盘上原值一致, 防口径漂移）----
    for sec in ("threshold_sweep", "matrices", "gate_sweep"):
        for t in [f"{th:.2f}" for th in THRESHOLDS]:
            for b in ("50", "100"):
                ov, nv = old[sec][t][b], new[sec][t][b]
                assert ov == nv, f"口径漂移 {sec}[{t}][{b}]: 原 {ov} != 复算 {nv}"
    print("[check] 50/100 两档 sweep/matrix/gate_sweep 复算与原盘值全一致 ✓")

    # ---- 合并: 保留原文件既有字段, 覆盖机械提取节 ----
    merged = dict(old)
    for k in ("budgets_done", "gate_best_sim", "threshold_sweep", "matrices", "gate_sweep"):
        merged[k] = new[k]
    merged["note"] = (old["note"] + "; 2026-11-29 补全: budgets_done 4 档齐全 "
                      "(150/300 sweep 由 q9_threshold_recalibrate_complete.py 同口径重算, "
                      "50/100 原值核对一致后保留); gate_best_sim 按全 12 run 同口径重算")

    # ---- 阈值选择/降级判定（prereg 引用, 非自由发挥）----
    # 判据（任务卡阶段 1 步骤 3, 引 design doc §4.1 无效判据 / §4.3 / §4.4 caveat 2）:
    #   存在阈值使 cov 在 4 档上有区分度（非全档饱和 ≥0.80、非全档 <0.10, 且 rep 级方向可判）
    #   → 采用该阈值; 否则判定 cov 轴在 Q9 域无效, judge 降级为旁证, inst 轴为主信号。
    # 逐阈值机械检查（rep 级方向可判 = 每段 3×3=9 rep 配对方向一致 ≥7, §4.1 条件 1 同口径）。
    # rep 级命中需 sim_cache（compute 返回的 matrices 是 rep 均值, 拿不到 rep 级）, 同口径再 encode 一遍。
    segs = [("50", "100"), ("100", "150"), ("150", "300")]
    gid = [u["unit_id"] for u in units]
    sim_cache = {}
    for b, r, p in runs:
        nodes = load_run_nodes(p)
        ne = model.encode([n["claim"] for n in nodes], normalize_embeddings=True)
        ge = model.encode([u["text"] for u in units], normalize_embeddings=True)
        sim_cache[(b, r)] = ne @ ge.T
    thr_report = []
    for th in THRESHOLDS:
        t = f"{th:.2f}"
        sweep = new["threshold_sweep"][t]
        seg_agree = []
        for lo, hi in segs:
            agree = 0
            for rlo in range(1, 4):
                for rhi in range(1, 4):
                    slo = sum(1 for g in gid if (sim_cache[(int(lo), rlo)] >= th)[:, gid.index(g)].any())
                    shi = sum(1 for g in gid if (sim_cache[(int(hi), rhi)] >= th)[:, gid.index(g)].any())
                    agree += 1 if slo <= shi else 0
            seg_agree.append(agree)
        n_cons = sum(1 for a in seg_agree if a >= 7)
        vals = [sweep[str(b)] for b in EXPECT_BUDGETS]
        saturated = all(v >= 0.80 for v in vals)
        dead = all(v < 0.10 for v in vals)
        directional = n_cons >= 3  # §4.1 条件 1: 4 段中 ≥3 段方向一致（本批 4 档 = 3 段）
        verdict = ("饱和" if saturated else "全档<0.10" if dead
                   else ("有区分度+rep级方向可判" if directional else "有区分度但rep级方向不可判"))
        thr_report.append({"threshold": t, "cov_leaf_sweep": sweep,
                           "gate_sweep": new["gate_sweep"][t],
                           "seg_rep_agree": dict(zip([f"{a}<{b}" for a, b in segs], seg_agree)),
                           "n_consistent_segs": n_cons,
                           "saturated_ge_0.80": saturated, "all_lt_0.10": dead,
                           "directional_at_rep_level": directional, "verdict": verdict})
        print(f"  thr={t}: cov=" + " ".join(f"b{b}={sweep[str(b)]}" for b in EXPECT_BUDGETS)
              + f" | seg_agree={seg_agree} | {verdict}")

    candidates = [r for r in thr_report
                  if not r["saturated_ge_0.80"] and not r["all_lt_0.10"] and r["directional_at_rep_level"]]
    if candidates:
        # 选 rep 级方向一致段数最多者; 并列取 cov 跨档极差最大者（区分度最强）
        best = max(candidates, key=lambda r: (r["n_consistent_segs"],
                                              max(r["cov_leaf_sweep"].values()) - min(r["cov_leaf_sweep"].values())))
        decision = {
            "outcome": "threshold_selected",
            "selected_threshold": best["threshold"],
            "basis": best,
            "prereg_refs": [
                "§4.1 无效判据: cov 全档<0.10 / 全档≥0.80 且无拐点 = 无效; 本判定避开两极端",
                "§4.1 条件 1: rep 级方向一致性（≥7/9 per seg, ≥3/4 segs）为方向可判口径",
                "§4.3: 本任务 = §4.3 预注册诊断分支本身（COS_THRESHOLD 按 Q9 域 sim 分布重标定→重判 §4.1）",
            ],
        }
    else:
        decision = {
            "outcome": "cov_axis_invalid_q9",
            "selected_threshold": None,
            "basis": thr_report,
            "prereg_refs": [
                "§4.1 无效判据: 所有候选阈值下 cov 仍无区分力（全档<0.10 或 rep 级方向不可判）",
                "§4.3: 诊断分支 = 重标定后重判 §4.1; 重标定后仍无效 → 不硬选阈值, 转降级判定",
                "§4.4 caveat 2 (judge 族): bge-m3 0.70 阈值 gpu 域标定; 本文件 negative_control 已证"
                " Q9 域正负 sim 分布重叠（pos p50 0.588 ≈ neg p50 0.587）→ 仪器无区分力, 非阈值可调问题",
                "任务卡阶段 1 步骤 3 分支 2: 判定「cov 轴在 Q9 域无效, judge 降级为旁证, inst 轴（零 LLM 机械）为主信号」",
            ],
        }
    merged["selection"] = decision
    merged["selection"]["note"] = ("阈值选择/降级判定（2026-11-29, 任务卡 budget-q9-recalib 阶段 1 步骤 3）; "
                                   "逐阈值机械检查, 无自由发挥; 判定引用 prereg 条款见 prereg_refs")

    json.dump(merged, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"-> {OUT}")
    print(f"[decision] outcome={decision['outcome']} selected={decision['selected_threshold']}")


if __name__ == "__main__":
    main()

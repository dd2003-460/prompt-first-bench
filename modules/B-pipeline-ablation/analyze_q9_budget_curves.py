#!/usr/bin/env python3
"""Q9 预算扫描: 补评分 4 run (150-r3/300-r1/r2/r3) → 12/12 覆盖 → 三轴曲线 + B*.
任务卡: modules/D-decomp-state-machine/T53-bus/budget-base-path/TASK.md 阶段 1 (03-exec)。

复用 (不重写):
- judge_v1.load_run_nodes / layer_coverage / judge_run (cov 轴, bge-m3 本地, 零 LLM)
- q9_formula_instantiation_probe 的 SIG 机械判分结构 (inst 轴, 零 LLM)
  → 直接复用其已落盘 per-run 结果 (formula-instantiation-probe-20261127.json, 10 run)
- analyze_q9e_scan.build_result (gate 矩阵/主端点/阈值诊断, 原样复用)
本脚本 = 薄 wrapper: 对缺失 4 run 补 cov 评分 + 合并 inst + 三轴曲线 + B* + §3.4 约束绑定。

口径 (设计文档 tasks/B-pipeline-ablation/stage-ablation/budget-control-experiment-design-20261128.md):
- cov_leaf = 命中 gold 叶 unit 数 / 21 (叶=21, 非 37; §3.1)
- cov_gate = 命中 gate 叶数 / 11 (J1-J5+J9-J14, lexicographic 硬门)
- cov_trunk / cov_detail = 命中 depth≤2 (16 units) / depth≥3 (21 units) 的 gold unit 比例 (§3.2 保真度)
- inst = 21 个 gold 定义式实例化数 / 21 (SIG 机械判分, 与 cov 正交)
- B* (§3.3): 最小档 s.t. 相邻段边际增益 Δy/Δbudget < θ_pareto=0.01/节点; 三轴分别判。
  无塌方段 → B*=None (未饱和); 首段即塌 → B*=首档。
- §3.4 约束绑定: stop_reason = budget_cap (realized==budget) / depth_ceiling (realized<budget
  且末节点 level==L4) / model_stop (其余)。§1.2 重锚纪律: |realized-budget|/budget>15% → x 轴用 realized。
- 719 档: 无真 run (D 11-27 15:50 停扫, 伪产物在 quarantine-20261127/) → 曲线按 4 档 (50/100/150/300),
  719 缺失 = 效度注记 (设计文档 §4.5/§0), 不阻塞判决。
只读 run json + gold, 不写 run json, 不调 LLM。
输出: data/q9-budget-scan/analysis.json (12/12) + data/q9-budget-scan/analysis-curves-20261128.json
"""
import glob, json, os, re, sys, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "research"))
from judge_v1 import load_run_nodes, layer_coverage, judge_run
from analyze_q9e_scan import (parse_runs, build_result, load_model,
                              SCAN_DIR, GOLD, OUT, BUDGETS)

# research/ 下 q9_formula_instantiation_probe 的单一事实源签名
from q9_gold_signatures import SIG  # noqa: E402

CURVES_OUT = os.path.join(SCAN_DIR, "analysis-curves-20261128.json")
INST_PROBE = os.path.join(SCAN_DIR, "formula-instantiation-probe-20261127.json")
THETA_PARETO = 0.01  # §3.3: 0.01/节点
REANCHOR_TOL = 0.15  # §1.2: |realized-budget|/budget > 15% → x 轴重锚 realized
N_LEAVES = 21        # gold 叶 unit 数
N_GATES = 11         # gate 叶数 (J1-J5 + J9-J14)
# 判决口径 4 档 (719 缺失, 不补跑)
JUDGE_BUDGETS = [50, 100, 150, 300]


def score_cov(b, r, p, model, units):
    """单 run cov 轴: layer_coverage (bge-m3, 零 LLM) + judge_run total (参考轴)."""
    nodes = load_run_nodes(p)
    _, c_detail = layer_coverage(nodes, units, model)
    jr = judge_run(p, model=model, gold_units=units)
    return {"confirmed": set(c_detail["confirmed_ids"]),
            "sim_median": c_detail["sim_median"],
            "total": jr["total_score"]}


def inst_probe_run(f):
    """单 run inst 机械判分 — 与 q9_formula_instantiation_probe.probe_run 同构 (SIG 正则签名, 零 LLM).
    复用其签名源 (q9_gold_signatures.SIG); 探针落盘时 300-r2/r3 尚未跑完, 这两 run 由此函数补判,
    口径与 10 run 完全一致 (同 SIG, 同 claim 拼接, 同行级 mention/instantiated 判法)."""
    r = json.load(open(f))
    nodes = r.get("nodes", [])
    text = "\n".join((n.get("claim") or "") for n in nodes)
    per_j = {}
    for jid, cp, ip in SIG:
        c = re.compile(cp, re.I)
        i = re.compile(ip, re.I)
        ment = len(c.findall(text))
        inst = 0
        for line in text.split("\n"):
            if c.search(line) and i.search(line):
                inst += 1
        per_j[jid] = {"mention": ment > 0, "instantiated": inst > 0, "n_inst": inst}
    return {"n_inst": sum(1 for v in per_j.values() if v["instantiated"]),
            "n_ment": sum(1 for v in per_j.values() if v["mention"]), "per_j": per_j}


def inst_probe_rows(runs):
    """已落盘 inst 探针 (10 run) + 缺失 run (300-r2/r3) 同口径补判 → 全 12 run."""
    d = json.load(open(INST_PROBE))
    out = {}
    for row in d["per_run"]:
        m = re.match(r"q9-(\d+)-r(\d+)", row["file"])
        out[(int(m.group(1)), int(m.group(2)))] = {
            "n_inst": row["n_inst"], "n_ment": row["n_ment"], "per_j": row["per_j"]}
    for b, r, p in runs:
        if (b, r) not in out:
            out[(b, r)] = inst_probe_run(p)
            print(f"  inst 补判 q9-{b}-r{r} (SIG 机械, 同探针口径): "
                  f"inst={out[(b,r)]['n_inst']}/21 mention={out[(b,r)]['n_ment']}/21")
    return out


def stop_reason(budget, realized, last_level):
    """§3.4: budget_cap (realized==budget) / depth_ceiling (realized<budget 且末节点 L4) / model_stop."""
    if realized == budget:
        return "budget_cap"
    if last_level == "L4":
        return "depth_ceiling"
    return "model_stop"


def compute_bstar(budgets, y_by_budget, theta=THETA_PARETO):
    """§3.3: 最小档 s.t. 相邻段 Δy/Δbudget < theta. 无塌方段 → None (未饱和); 首段即塌 → 首档."""
    segs = []
    for i in range(1, len(budgets)):
        db = budgets[i] - budgets[i - 1]
        dy = y_by_budget[budgets[i]] - y_by_budget[budgets[i - 1]]
        slope = dy / db if db else float("inf")
        segs.append({"seg": f"{budgets[i-1]}->{budgets[i]}", "dy": round(dy, 6),
                     "db": db, "slope": round(slope, 6)})
    bstar = None
    for i, s in enumerate(segs):
        if s["slope"] < theta:
            bstar = budgets[i] if i == 0 else budgets[i + 1]
            break
    return bstar, segs


def main():
    gold = json.load(open(GOLD))
    units, gate_ids = gold["units"], gold["gate_units"]
    assert len(gate_ids) == 11
    jmap = {u["j_id"]: u["unit_id"] for u in units if u.get("j_id")}
    gate_uids = [jmap[j] for j in gate_ids if j in jmap]
    assert len(gate_uids) == 11
    leaf_uids = {u["unit_id"] for u in units if u["kind"] == "leaf"}
    trunk_uids = {u["unit_id"] for u in units if u["depth"] <= 2}
    detail_uids = {u["unit_id"] for u in units if u["depth"] >= 3}
    assert len(leaf_uids) == N_LEAVES and len(gate_uids) == N_GATES
    assert len(trunk_uids) == 16 and len(detail_uids) == 21, "trunk/detail 口径须与 §3.2 一致"

    # --- 1. 补评分 4 run (150-r3/300-r1/r2/r3), 已记分 8 run 复用 analysis.json ---
    runs = parse_runs()
    assert len(runs) == 12, f"期望 12 真 run, 实得 {len(runs)}"
    prev = json.load(open(OUT))
    prev_keys = set()
    for b in BUDGETS:
        for r in range(1, 4):
            if prev["n_runs_per_budget"].get(str(b), prev["n_runs_per_budget"].get(b, 0)) >= r:
                prev_keys.add((b, r))
    missing = [(b, r, p) for (b, r, p) in runs if (b, r) not in prev_keys]
    print(f"[curves] 已记分 {len(prev_keys)} run, 待补 {len(missing)}: "
          f"{[(b, r) for (b, r, _) in missing]}")
    model = load_model()
    per_run = {}
    for b, r, p in missing:
        per_run[(b, r)] = score_cov(b, r, p, model, units)
        print(f"  scored q9-{b}-r{r}: n_confirmed={len(per_run[(b,r)]['confirmed'])}/37 "
              f"total={per_run[(b,r)]['total']:.4f}")
    # 已记分 8 run: 复用 analysis.json 的 gate_matrix/sim_medians 反推不可行 → 重算 cov
    # (bge-m3 本地 CPU, 8 run 仅 ~1-2 min; 保证 12/12 同一管线同一口径, 不混两批结果)
    for b, r, p in runs:
        if (b, r) not in per_run:
            per_run[(b, r)] = score_cov(b, r, p, model, units)
            print(f"  rescored q9-{b}-r{r} (复用管线重算, 口径统一): "
                  f"n_confirmed={len(per_run[(b,r)]['confirmed'])}/37")
    assert len(per_run) == 12

    # --- 2. analysis.json: 12/12 全覆盖 (build_result 原样复用) ---
    result = build_result(per_run, gate_uids)
    json.dump(result, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(f"[curves] → {OUT} (n_runs_per_budget={result['n_runs_per_budget']})")

    # --- 3. 三轴 per-run 明细 + 档级聚合 + B* + §3.4 约束绑定 ---
    inst_rows = inst_probe_rows(runs)
    assert set(inst_rows) == set(per_run), f"inst 探针须覆盖全部 12 run: {set(inst_rows) ^ set(per_run)}"
    per_run_detail = {}
    for (b, r) in sorted(per_run):
        conf = per_run[(b, r)]["confirmed"]
        nodes = load_run_nodes([p for (bb, rr, p) in runs if (bb, rr) == (b, r)][0])
        realized = len(nodes)
        last_level = nodes[-1]["depth"]  # load_run_nodes 已把 level L4 → depth 4
        last_level = f"L{nodes[-1]['depth']}"
        sr = stop_reason(b, realized, last_level)
        d = {
            "file": os.path.basename([p for (bb, rr, p) in runs if (bb, rr) == (b, r)][0]),
            "budget": b, "rep": r, "realized": realized, "stop_reason": sr,
            "cov_leaf": round(len(conf & leaf_uids) / N_LEAVES, 4),
            "cov_gate": round(len(conf & set(gate_uids)) / N_GATES, 4),
            "cov_trunk": round(len(conf & trunk_uids) / len(trunk_uids), 4),
            "cov_detail": round(len(conf & detail_uids) / len(detail_uids), 4),
            "inst": round(inst_rows[(b, r)]["n_inst"] / 21, 4),
            "n_inst": inst_rows[(b, r)]["n_inst"],
            "n_ment": inst_rows[(b, r)]["n_ment"],
            "judge_total": per_run[(b, r)]["total"],
            "sim_median": per_run[(b, r)]["sim_median"],
            "confirmed_units": sorted(conf),
        }
        per_run_detail[f"q9-{b}-r{r}"] = d

    # 档级: 3 reps 均值 (n=3 标注; CI 只作参考不作判决依据, §4.4 caveat 1)
    def mean_of(vals):
        vals = [v for v in vals if v is not None]
        return round(statistics.mean(vals), 4) if vals else None

    curves = {}
    for b in JUDGE_BUDGETS:
        reps = [per_run_detail[f"q9-{b}-r{r}"] for r in range(1, 4)]
        curves[str(b)] = {
            "n": 3,
            "realized": [x["realized"] for x in reps],
            "stop_reasons": [x["stop_reason"] for x in reps],
            "cov_leaf": mean_of([x["cov_leaf"] for x in reps]),
            "cov_gate": mean_of([x["cov_gate"] for x in reps]),
            "cov_trunk": mean_of([x["cov_trunk"] for x in reps]),
            "cov_detail": mean_of([x["cov_detail"] for x in reps]),
            "inst": mean_of([x["inst"] for x in reps]),
            "judge_total": mean_of([x["judge_total"] for x in reps]),
            "sim_median": mean_of([x["sim_median"] for x in reps]),
        }

    # B* (§3.3, 三轴分别判, x 轴 = budget 参数; 重锚纪律见下)
    bstar = {}
    for axis in ("cov_leaf", "inst", "cov_gate"):
        ys = {b: curves[str(b)][axis] for b in JUDGE_BUDGETS}
        bs, segs = compute_bstar(JUDGE_BUDGETS, ys)
        bstar[axis] = {"B_star": bs, "segments": segs,
                       "note": "x 轴=budget 参数 (Q9 域 realized≈budget, 300-r1 realized=298 差 0.7% 未触发重锚)"}

    # §3.4 约束绑定分布 + 重锚纪律 + 单调性 (rep 级方向一致性, §4.1 条件 1 的输入)
    binding = {}
    for b in JUDGE_BUDGETS:
        reps = [per_run_detail[f"q9-{b}-r{r}"] for r in range(1, 4)]
        n_noncap = sum(1 for x in reps if x["stop_reason"] != "budget_cap")
        dev = max(abs(x["realized"] - b) / b for x in reps)
        binding[str(b)] = {
            "stop_reason_dist": {sr: sum(1 for x in reps if x["stop_reason"] == sr)
                                 for sr in ("budget_cap", "depth_ceiling", "model_stop")},
            "n_non_budget_cap": n_noncap,
            "exclude_from_monotonicity": n_noncap >= 2,  # §3.4 预注册剔除规则
            "max_realized_dev": round(dev, 4),
            "reanchor_to_realized": dev > REANCHOR_TOL,
        }

    # §4.1 条件 1 输入: 相邻档 rep 级方向一致性 (cov_leaf/inst 两轴, 4 段)
    mono = {}
    for axis in ("cov_leaf", "inst"):
        segs = []
        for i in range(1, len(JUDGE_BUDGETS)):
            lo, hi = JUDGE_BUDGETS[i - 1], JUDGE_BUDGETS[i]
            pairs = [(per_run_detail[f"q9-{lo}-r{r1}"][axis],
                      per_run_detail[f"q9-{hi}-r{r2}"][axis])
                     for r1 in range(1, 4) for r2 in range(1, 4)]
            agree = sum(1 for (a, c) in pairs if a <= c)
            segs.append({"seg": f"{lo}<{hi}", "agree": agree, "n": 9,
                         "consistent": agree >= 7})
        mono[axis] = {"segments": segs,
                      "n_consistent_segs": sum(1 for s in segs if s["consistent"]),
                      "pass": sum(1 for s in segs if s["consistent"]) >= 3}

    out = {
        "_doc": "Q9 预算扫描三轴曲线 + B* + 约束绑定 (脚本生成, 不手抄). "
                "口径见 tasks/B-pipeline-ablation/stage-ablation/budget-control-experiment-design-20261128.md §3/§4. "
                "719 档无真 run (D 停扫决策), 曲线按 4 档 50/100/150/300.",
        "judge_budgets": JUDGE_BUDGETS,
        "theta_pareto": THETA_PARETO,
        "per_run": per_run_detail,
        "curves": curves,
        "bstar": bstar,
        "constraint_binding": binding,
        "monotonicity_rep_level": mono,
        "caveats": [
            "719 档缺失 (D 11-27 15:50 停扫决策, 伪产物 quarantine-20261127/): 判决按 4 档, 上界档不可测 = 效度注记",
            "n=3 只定拐点位置不定强度 (§4.4 caveat 5); 档级数字为 3 reps 均值, CI 只作参考",
            "judge_total 为补偿性口径 (judge_v1 加权求和 vs gold v2 lexicographic), 参考轴不用于主判决",
            "题面 = v0 风格 (非 11-26 冻结 v1): 判决限机制形状 (曲线斜率/拐点位置), 非 cov 绝对值",
            "inst 轴 = SIG 机械判分 (零 LLM, 正则签名概念级近似), 与 cov (bge-m3 0.70) 正交",
        ],
    }
    json.dump(out, open(CURVES_OUT, "w"), ensure_ascii=False, indent=1)
    print(f"[curves] → {CURVES_OUT}")
    for b in JUDGE_BUDGETS:
        c = curves[str(b)]
        print(f"  b{b:>3}: cov_leaf={c['cov_leaf']} cov_gate={c['cov_gate']} "
              f"inst={c['inst']} trunk={c['cov_trunk']} detail={c['cov_detail']} "
              f"stop={c['stop_reasons']}")
    for axis in ("cov_leaf", "inst", "cov_gate"):
        print(f"  B*_{axis} = {bstar[axis]['B_star']}")
    print(f"  单调性: " + " ".join(f"{a}:{mono[a]['n_consistent_segs']}/4" for a in ("cov_leaf", "inst")))


if __name__ == "__main__":
    main()

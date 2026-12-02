"""R5e 固化门禁 步骤3（修正版）: 判分, 37 节点 gold, 6/6 口径。
修正: score_per_node_judge.py 输出键是 verdicts（旧 baseline 脚本才是 covered_nodes）。
两个口径:
  A. 生产版全跑 sm-t0-r5e-prod-r1.json（卡步骤2 产物, 树重生成）
  B. 生产版同基线灌入 sm-t0-r5e-prod-seeded-r1.json（臂实现一致性的公平对照, 与 exp 同基线）
对照: 实验版 sm-t0-r5e-r1（31/37, L4 6/6）。
卡验收3: L4 命中 ≥ 实验版（6/6 口径）。卡约束: 同族判官绝对值不可信, 人工判读 5 概念为主。
产物: sm-t0-r5e-prod-seeded-r1-goldcov.json + r5e-gate-step3-score.json（覆盖）
"""
import json, subprocess, sys, time, os
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
OP = f"{AB}/oood-probe"
GOLD37 = os.path.normpath(f"{AB}/../../bench/rubric-v3/ablation/gold-tree.md")
assert os.path.exists(GOLD37), GOLD37

def _rows(d):
    # score_per_node_judge.py → verdicts(有 hit 字段); 旧 baseline 脚本 → covered_nodes(成员即 hit, 无 hit 字段)
    if d.get("verdicts"):
        return [(r["gold_id"], bool(r.get("hit"))) for r in d["verdicts"]]
    if d.get("covered_nodes"):
        return [(r["gold_id"], True) for r in d["covered_nodes"]]
    return []

def l4_hits(d):
    return sorted(g for g, h in _rows(d) if g.count(".") >= 3 and h)

def total(d):
    rows = _rows(d)
    hit = sum(1 for _, h in rows if h)
    # 旧 baseline 脚本只列 covered 节点(无 miss 列表), 总数取 gold_total; 新脚本 verdicts 是全量
    den = d.get("gold_total") if (not d.get("verdicts") and d.get("gold_total")) else len(rows)
    return (hit, den)

# A. 生产版全跑（已判分）
prod_full_fp = f"{OP}/sm-t0-r5e-prod-r1-goldcov.json"
assert os.path.exists(prod_full_fp)
pf = json.load(open(prod_full_fp))
ph, pt = total(pf)
pl4 = l4_hits(pf)

# B. 生产版同基线灌入（需判分, ~5min; 已判分则复用）
seeded_run = f"{OP}/sm-t0-r5e-prod-seeded-r1.json"
seeded_cov = f"{OP}/sm-t0-r5e-prod-seeded-r1-goldcov.json"
t0 = time.time()
if os.path.exists(seeded_cov):
    print("[step3] 复用已判分 seeded goldcov（不重跑判官）", flush=True)
else:
    r = subprocess.run([sys.executable, f"{OP}/score_per_node_judge.py",
                        "--run", seeded_run, "--out", seeded_cov, "--gold", GOLD37, "--sleep", "0.5"],
                       capture_output=True, text=True)
    print(r.stdout[-1500:], flush=True)
    if r.returncode != 0:
        print("STDERR:", r.stderr[-1500:]); raise SystemExit(f"score failed rc={r.returncode}")
sd = json.load(open(seeded_cov))
sh, st = total(sd)
sl4 = l4_hits(sd)

# 实验版参考
exp = json.load(open(f"{OP}/sm-t0-r5e-r1-goldcov.json"))
eh, et = total(exp)
el4 = l4_hits(exp)

ev = {
    "step": "judge-score",
    "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "gold": GOLD37, "n_gold": pf.get("n_gold"),
    "judge": "qwen3.8-27b-mtp（同族, 绝对值不可信, 人工判读 5 概念为主）",
    "prod_full": {"file": "sm-t0-r5e-prod-r1.json", "total": f"{ph}/{pt}", "l4": pl4, "n_l4": len(pl4),
                  "note": "全跑(树重生成), L4 受树结构差异混淆"},
    "prod_seeded": {"file": "sm-t0-r5e-prod-seeded-r1.json", "total": f"{sh}/{st}", "l4": sl4, "n_l4": len(sl4),
                    "note": "同基线灌入(臂实现一致性公平对照, 与 exp 同基线同父节点)"},
    "exp_ref": {"file": "sm-t0-r5e-r1.json", "total": f"{eh}/{et}", "l4": el4, "n_l4": len(el4)},
    "wall_sec": round(time.time() - t0, 1),
    # 卡验收3 判据: L4 ≥ 实验版。用公平口径(同基线 seeded)为主判据。
    "pass_seeded": (len(sl4) >= len(el4)),
    "pass_full": (len(pl4) >= len(el4)),
    "pass": (len(sl4) >= len(el4)),
    "verdict_note": (
        f"同基线口径: 生产臂 L4 {len(sl4)}/6 vs 实验臂 {len(el4)}/6 → "
        + ("达标(≥实验版)" if len(sl4) >= len(el4) else "低于实验版")
        + f" | 全跑口径: {len(pl4)}/6(树重生成混淆)"
    ),
}
json.dump(ev, open(f"{OP}/r5e-gate-step3-score.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(ev, ensure_ascii=False, indent=1))
print(f"\n[step3] PASS(seeded)={ev['pass_seeded']} PASS(full)={ev['pass_full']} → r5e-gate-step3-score.json", flush=True)

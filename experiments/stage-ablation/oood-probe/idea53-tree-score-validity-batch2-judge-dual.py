#!/usr/bin/env python3
"""
idea53 树级 score 效度补强 — 批 2 A2 judge 双分驱动（2026-12-02, worker）

口径（预注册 §5 逐节点聚合，17:43 修订）：
- 树级 judge 分 = goldcov `coverage` 字段（不新造整树分）。
- A2 样本 = 20 个 sm-*-r*.json run（Q_A 分母 ≥5）。
- node 级多读数均值（≥2 次重判取均值）：每个 run 跑 2 次重判（score_gold_coverage.py，
  temp=0），取两次 coverage 均值作为该 run 的 judge 树级分。
- A2 判据：Q_A 与 judge 树级分 Spearman ρ ≥ 0.4（n ≥ 10）。
- ρ 边缘带 [0.25,0.4)：按 noisefloor 双峰分层报告。

judge 调用：score_gold_coverage.py（localhost:8787, qwen3.8-27b-mtp, temp=0, max_tokens=8000）。
每个 run 需指定其 qid 对应的 gold 树 + landmarks（q2/q3 用预设，t0/q17/a2-d4 用 gold-snapshot）。

产出：idea53-tree-score-validity-batch2-a2.json
  {n_trees, spearman_rho, rows:[{run, q_a, judge_cov_mean, cov_r1, cov_r2, ...}], edge_band, stratified}
"""

import json
import os
import sys
import glob
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional

BASE = Path(__file__).resolve().parent
WS = "/Users/a1-6/Desktop/workspace"

# 复用批 2 主脚本的 Q_A 计算 + Spearman
import importlib.util
_spec = importlib.util.spec_from_file_location(
    'b2', str(BASE / 'idea53-tree-score-validity-batch2.py'))
b2 = importlib.util.module_from_spec(_spec)
# 防止 main() 被触发：batch2.py 的 main 在 __main__ 守卫内，import 安全
_spec.loader.exec_module(b2)

compute_qa = b2.compute_qa
spearman = b2.spearman

# ============================================================
# gold 树 + landmarks 配置（按 qid 族）
# ============================================================
# q2/q3 用 score_gold_coverage.py 内置预设（--qid）
# t0/q17/a2-d4 用 gold-snapshot 的 gold 树 + 自定义 landmarks
GOLD_SNAPSHOT = BASE / 'gold-snapshot-20261130'
# t0 = inference-infra（框架题）, q17/a2-d4 也属推理基础设施族
T0_GOLD = str(GOLD_SNAPSHOT / 'inference-infra' / 'tree.md')

# t0 landmarks（从 score_gold_coverage.py 预设 t0 沿用 — 但预设只有 q2/q3，
# t0 用 gold-snapshot + 反推 to_gold_n=30, gold_total=37, 见 noisefloor-run.py 口径）
# 为简化：t0/q17/a2-d4 统一用 inference-infra gold，gold_total 按 noisefloor 口径。
# landmarks 用 noisefloor 的 t0-landmarks.json（若存在）
T0_LANDMARKS = BASE / 't0-landmarks.json'


def run_judge(run_fp: str, out_fp: str, qid: str) -> Optional[Dict]:
    """调 score_gold_coverage.py 判一个 run，返回 goldcov dict（失败返回 None）。"""
    cmd = ["python3", str(BASE / "score_gold_coverage.py"),
           "--run", run_fp, "--out", out_fp]
    if qid in ("q2", "q3"):
        cmd += ["--qid", qid]
    else:
        # t0/q17/a2-d4：自定义 gold（inference-infra）+ landmarks
        cmd += ["--qid-label", qid, "--gold", T0_GOLD, "--gold-total", "37",
                "--to-gold-n", "30"]
        if T0_LANDMARKS.exists():
            cmd += ["--landmarks-json", str(T0_LANDMARKS)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0 or not os.path.exists(out_fp):
        print(f"  FAIL {os.path.basename(run_fp)}: {r.stderr[-300:]}", flush=True)
        return None
    return json.load(open(out_fp))


def get_qid(run_fp: str) -> str:
    """从 run 文件名提取 qid 族（q2/q3/t0/q17/a2-d4）。"""
    base = os.path.basename(run_fp)
    if base.startswith('sm-q2'):
        return 'q2'
    if base.startswith('sm-q3'):
        return 'q3'
    if base.startswith('sm-q17'):
        return 'q17'
    if base.startswith('sm-a2-d4'):
        return 'a2-d4'
    if base.startswith('sm-t0'):
        return 't0'
    return 't0'  # 默认


# 域匹配约束（Lead 批 2 裁决）：
# a2-d4 族（4 run）+ q17 族（3 run）的 L1 claim 属物理/热传导域，非 inference-infra 域
# → judge coverage=0（gold 不匹配，正确行为）→ 剔除
NON_INFRA_QIDS = {'a2-d4', 'q17'}


def main():
    print("=" * 60)
    print("批 2 A2 judge 双分驱动（20 run × 2 重判）")
    print("=" * 60)

    # 1. 找出 A2 样本：20 个 sm run（Q_A 分母 ≥5）
    run_files = sorted(glob.glob(str(BASE / "sm-*-r*.json")))
    run_files = [f for f in run_files
                 if 'goldcov' not in f and 'pernode' not in f]
    print(f"\n[1] 候选 run 数: {len(run_files)}")

    # 2. 每个 run 算 Q_A（分母 ≥5 才进 A2 样本）
    # 域匹配约束（Lead 批 2 裁决）：剔除非 inference-infra 域 run（a2-d4 + q17 族）
    samples = []
    excluded = []
    for f in run_files:
        d = json.load(open(f))
        ns = d.get('nodes', [])
        qa = compute_qa(ns, rule='main')
        if qa['n_judgeable'] < 5:
            continue
        qid = get_qid(f)
        if qid in NON_INFRA_QIDS:
            excluded.append({'run': os.path.basename(f), 'qid': qid,
                             'reason': '非 inference-infra 域（L1 claim 属物理/热传导域）'})
            continue
        samples.append({'run': os.path.basename(f), 'path': f,
                        'qid': qid, 'q_a': qa['q_a'],
                        'n_judgeable': qa['n_judgeable']})
    print(f"[2] A2 样本（Q_A 分母 ≥5 + 域匹配）: {len(samples)} run")
    if excluded:
        print(f"    剔除 {len(excluded)} 个非 inference-infra 域 run:")
        for e in excluded:
            print(f"      {e['run']} ({e['qid']}): {e['reason']}")
    for s in samples:
        print(f"    {s['run']:30s} qid={s['qid']:6s} Q_A={s['q_a']:.3f} "
              f"(分母 {s['n_judgeable']})")

    # 3. 每个 run 跑 2 次重判，取 coverage 均值
    print(f"\n[3] judge 双分（{len(samples)} run × 2 重判 = "
          f"{len(samples) * 2} 次 judge 调用，~20s/次）")
    rows = []
    for i, s in enumerate(samples):
        covs = []
        for k in range(2):
            out_fp = str(BASE / f"_a2_rejudge_{s['run'].replace('.json','')}_r{k+1}.json")
            print(f"  [{i+1}/{len(samples)}] {s['run']} 重判 {k+1}/2 "
                  f"{time.strftime('%H:%M:%S')}", flush=True)
            g = run_judge(s['path'], out_fp, s['qid'])
            if g is not None:
                covs.append(g.get('coverage', 0.0))
            else:
                covs.append(None)
            # 清理临时文件
            if os.path.exists(out_fp):
                os.remove(out_fp)
        valid_covs = [c for c in covs if c is not None]
        if len(valid_covs) < 2:
            print(f"    ⚠ {s['run']} 重判不足 2 次（{len(valid_covs)}），跳过")
            continue
        cov_mean = sum(valid_covs) / len(valid_covs)
        rows.append({'run': s['run'], 'qid': s['qid'], 'q_a': s['q_a'],
                     'judge_cov_mean': round(cov_mean, 4),
                     'cov_r1': covs[0], 'cov_r2': covs[1],
                     'n_judgeable': s['n_judgeable']})
        print(f"    → {s['run']}: Q_A={s['q_a']:.3f} "
              f"judge_cov_mean={cov_mean:.4f} (r1={covs[0]}, r2={covs[1]})")

    # 4. Spearman ρ（Q_A vs judge_cov_mean）
    xs = [r['q_a'] for r in rows]
    ys = [r['judge_cov_mean'] for r in rows]
    rho = spearman(xs, ys) if len(xs) >= 3 else None
    n = len(rows)
    a2_pass = (rho is not None) and (rho >= 0.4) and (n >= 10)
    edge_band = (rho is not None) and (0.25 <= rho < 0.4)

    # 5. 边缘带分层报告（noisefloor 双峰：稳定臂/模糊臂）
    stratified = None
    if edge_band:
        # 按 judge_cov_mean 高低分两臂（中位数分割）
        med = sorted(ys)[len(ys) // 2]
        stable = [r for r in rows if r['judge_cov_mean'] >= med]
        fuzzy = [r for r in rows if r['judge_cov_mean'] < med]
        stratified = {
            'note': 'ρ 落边缘带 [0.25,0.4)，按 noisefloor 双峰分层（judge_cov_mean 中位数分割）',
            'stable_arm': {'n': len(stable),
                           'rho': spearman([r['q_a'] for r in stable],
                                           [r['judge_cov_mean'] for r in stable])},
            'fuzzy_arm': {'n': len(fuzzy),
                          'rho': spearman([r['q_a'] for r in fuzzy],
                                          [r['judge_cov_mean'] for r in fuzzy])},
        }

    result = {
        'n_trees': n,
        'spearman_rho': round(rho, 4) if rho is not None else None,
        'a2_pass': a2_pass,
        'edge_band': edge_band,
        'stratified': stratified,
        'rows': rows,
        'excluded': excluded,
        'judge': 'qwen3.8-27b-mtp temp=0（同族判官，置信度封顶中）',
        'caliber': '逐节点聚合，goldcov coverage 字段，node 级 2 次重判取均值 + 域匹配约束（剔除非 inference-infra 域 run）',
        'judged_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
    }
    out_path = BASE / 'idea53-tree-score-validity-batch2-a2.json'
    with open(out_path, 'w') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n[4] A2 结果: n={n}, Spearman ρ={rho if rho is None else round(rho,4)}, "
          f"PASS={a2_pass}, edge_band={edge_band}")
    print(f"  写入: {out_path}")
    return result


if __name__ == '__main__':
    main()

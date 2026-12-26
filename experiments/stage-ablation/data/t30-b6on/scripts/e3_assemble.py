"""E3: B4 建模报告装配 (t30-b6on, 12-27)。

输入: e1-coverage-delta.json (覆盖差值表) + e2-b3-electric-check.json (数值验证)
     + 3 份 sm-b6on 收据 (公式树) + 基线 t30-b2c-semantic-coverage.json
产出: ../report/modeling-report.md (三表: 覆盖/数值/口径 + 公式树附录)
用法: python3 e3_assemble.py
"""
import os, json, datetime

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULT = os.path.join(EXP, "result")
REPORT_DIR = os.path.join(EXP, "report")
OOD = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe"


def load(name):
    fp = os.path.join(RESULT, name)
    return json.load(open(fp)) if os.path.exists(fp) else None


def main():
    delta = load("e1-coverage-delta.json")
    e2 = load("e2-b3-electric-check.json")
    os.makedirs(REPORT_DIR, exist_ok=True)
    L = []
    A = L.append
    A("# T30 建模报告 (B6 门禁臂, b6on)")
    A(f"\n# origin: ai · 装配于 {datetime.datetime.now().astimezone().isoformat(timespec='seconds')} · 装配器 e3_assemble.py (机械, 无 LLM)")
    A("\n**臂**: b6on = 基线配置 + `use_coverage_gate=True` (环内覆盖门禁: 3 顶层收口量 B2c 判据 < 2/3 → 定向 rework → 重判, 至达标/显式放弃, S95 无硬顶)")
    A("**模型**: qwen3.8-27b-mtp @ 127.0.0.1:8787 · max_nodes=160 · 模板 p1h_index_structfirst · webllm broken-flag (纯本地)")
    A("**判据强度**: same_family_relative (27b 判 27b, 自指环残留; 只主张相对量, 不主张绝对覆盖)")

    # ── 表 1: 覆盖 ──
    A("\n## 表 1 · 覆盖 (B2c 10 真等式量, 门禁臂 vs 基线)")
    if delta:
        A(f"\n基线 (无门禁, 冷缓存复现 8e2005211): **{delta['baseline']['total']}/30** (per_run {delta['baseline']['per_run']})")
        A(f"门禁臂 b6on: **{delta['summary']['b6on_total']}/30** · net {delta['summary']['net_delta']:+d} (+{delta['summary']['gains']}/-{delta['summary']['losses']}) → **{delta['summary']['verdict']}**")
        A("\n| 轮 | b6on 覆盖 | 基线覆盖 | +GAIN | -LOSS | 候选节点数 |")
        A("|---|---|---|---|---|---|")
        for rep, v in delta["per_round"].items():
            if v["status"] != "OK":
                A(f"| r{rep} | MISSING | {delta['baseline']['per_run'].get(rep)} | - | - | - |")
                continue
            base = delta["baseline"]["per_run"].get(rep)
            A(f"| r{rep} | {v['covered']}/10 | {base}/10 | {v['gains']} | {v['losses']} | {v['n_candidates']} |")
        A("\n### 逐量明细 (gain/loss 行)")
        A("\n| 轮 | 量 | 标签 | b6on | 基线 | Δ | b6on 命中节点 |")
        A("|---|---|---|---|---|---|---|")
        for rep, v in delta["per_round"].items():
            if v["status"] != "OK":
                continue
            for x in v["rows"]:
                if x["delta"] == "same":
                    continue
                A(f"| r{rep} | {x['qid']} | {x['qlabel'][:18]} | {x['b6on_covered']} | {x['baseline_covered']} | {x['delta']} | {x['b6on_node']} |")
    else:
        A("\n[e1-coverage-delta.json 缺失 — E1 未完成]")

    # ── 表 2: 数值 ──
    A("\n## 表 2 · 数值验证 (B3, 电费分量层口径)")
    if e2:
        nc = e2["numeric_check"]
        A(f"\n口径: {e2['caliber']}")
        A(f"t0 锚点 (cost-point-v100.json, self-measured 2026-12-18): 功率 {e2['t0_anchor']['power_w']}W · 电价 {e2['t0_anchor']['price_cny_kwh']}元/kWh · 实测 {e2['t0_anchor']['measured_cny_per_hour']}元/h · 容差 ±{e2['t0_anchor']['tolerance']:.0%}")
        A(f"\n| 层 | 判据 | 结果 |")
        A(f"|---|---|---|")
        A(f"| L1 结构 | 树中存在电费分量节点 | {e2['verdict']['l1_all']} |")
        A(f"| L2 公式 | 乘法结构 (功耗×电价) | {e2['verdict']['l2_all']} |")
        A(f"| L3 数值 | 模型 {nc['model_value']} vs 实测 {nc['measured']} (rel_err {nc['rel_err']:.2%} ≤ 10%) | {nc['pass']} |")
        A(f"\n**总体: {e2['verdict']['overall']}**")
        A("\n| 轮 | L1 | L2 | 最佳节点 | 结构 |")
        A("|---|---|---|---|---|")
        for rep, v in e2["per_round"].items():
            bn = v.get("best_node") or {}
            A(f"| r{rep} | {v.get('l1_elec_node')} | {v.get('l2_mult_structure')} | {bn.get('node_id','-')} | {bn.get('structure','-')} |")
        A("\n[残留-E2b] 根量 c_pass 全口径验证需补 CapEx 参数 (购买价/折旧年限), 不阻塞首版。")
    else:
        A("\n[e2-b3-electric-check.json 缺失 — E2 未完成]")

    # ── 表 3: 口径声明 ──
    A("\n## 表 3 · 口径声明 (S88)")
    A("""
1. **覆盖判据**: B2c 概念级语义判据 (27b judge 判 27b 树)。同族自指环残留 — 覆盖读数只作相对量 (门禁臂 vs 基线臂同判据), 不作绝对能力宣称。
2. **数值口径**: 电费分量层 (t0 锚点无 CapEx, 根量 c_pass 不直接比)。t0 电价 0.6 元/kWh 是 ③类假设 (未验证, 参数化可换)。
3. **基线可比性**: 基线 12/30 经冷缓存重跑复现 (8e2005211, n=2 一致), 非单次抖动。
4. **独立性**: 门禁 rework prompt 只给语义缺口, 不给 gold 公式本体 (t30-b6a-gate-test 3/3 验证)。ISS-001 修复 (980a716b7): 原例子 '每小时总成本=一次性+持续性' 与 gold N-1 同构构成结构泄露, 已换为 '总能量消耗=功率×时间' (与 N-0/N-1/N-3 运算结构均不同构); 本次 run 全部在修复后执行。
5. **gate 口径 vs 验收口径 (ISS-002)**: 环内 gate 判 3 个顶层收口量 (N-0/N-1/N-3) 阈值 2/3, 是 rework 触发器 (廉价代理); 环外验收判 B2c 10 量 ≥8/10, 是金标准。gate 通过是验收的必要非充分条件 — gate 放行 ≠ 验收达标, 本报告以表 1 的 10 量口径为准。
6. **webllm**: broken-flag (纯本地, 无外源检索) — 覆盖上限受 27b 自身知识约束。
""")

    # ── 附录: 公式树 (每轮前 30 个有公式节点) ──
    A("\n## 附录 · 公式树 (每轮前 30 个有公式节点)")
    for rep in ["1", "2", "3"]:
        fp = os.path.join(RESULT, f"sm-b6on-27b-r{rep}.json")
        if not os.path.exists(fp):
            A(f"\n### r{rep}: 收据缺失")
            continue
        d = json.load(open(fp))
        cov_ev = [e for e in d.get("rework_events", []) if e.get("type") == "coverage_rework"]
        A(f"\n### r{rep} ({d['n_nodes']} 节点, {d['wall_sec']}s, state={d['final_state']}, coverage_rework events={len(cov_ev)})")
        A("\n| id | level | formula (截断) |")
        A("|---|---|---|")
        n_shown = 0
        for n in d["nodes"]:
            f = (n.get("formula") or "").strip()
            if not f or n["id"] == "ROOT":
                continue
            A(f"| {n['id']} | {n['level']} | {f[:70]} |")
            n_shown += 1
            if n_shown >= 30:
                break
    out_fp = os.path.join(REPORT_DIR, "modeling-report.md")
    open(out_fp, "w").write("\n".join(L) + "\n")
    print(f"[e3] report → {out_fp} ({len(L)} 行)")


if __name__ == "__main__":
    main()

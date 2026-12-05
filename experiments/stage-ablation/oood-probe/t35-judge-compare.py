#!/usr/bin/env python3
"""T35 确证对照: 对 T35 run 跑 mech_formula_judge, 与 T26/T27 基线对照。
用法: python3 t35-judge-compare.py
  1. 跑 judge: mech_formula_judge.py sm-t0-r5e-conv-nobudget-T35.json -o mech-judge-T35.json
  2. 对照表: T26 / T27 / T35 的 parseable_frac + derivation_consistency + memorization_suspect
  判读: T35 parseable_frac 应 ≥ T27(0.954); L3c 不应劣化。
  注意: T35 与 T27 唯一差异 = synthesize_answer 内联 prompt 注入 T35 公式声明段
  (分解/rework/T22 合成配置完全一致), 故 Δ 可归因于 prompt 声明。
"""
import json, subprocess, sys
from pathlib import Path

BASE = Path(__file__).parent
TREE = BASE / "sm-t0-r5e-conv-nobudget-T35.json"
# 同版本原则: T35 臂也用修复后 judge 产物(T35-G 修后), 与 T27 regression 基线同 judge 版本
JUDGE_OUT = BASE / "mech-judge-T35-fixed.json"
# 2026-12-05: T27 基线改用 regression 版(含 T30+T35-G 修复的当前 judge 产物)。
# 旧 mech-judge-T27.json 是 12-04 pre-T30 judge 跑的, 已归档 archive/stale-baselines/
# (版本漂移事故根因: 跨 judge 版本比分导致 L2 "翻倍"假象)。
BASELINES = [("T26", BASE / "mech-judge-T26.json"), ("T27", BASE / "mech-judge-T27-regression.json")]

def main():
    if not TREE.exists():
        print(f"FAIL: {TREE.name} 不存在, T35 run 未完成"); sys.exit(1)
    if not JUDGE_OUT.exists():
        print("[judge] running mech_formula_judge ...")
        r = subprocess.run([sys.executable, str(BASE / "mech_formula_judge.py"),
                            str(TREE), "-o", str(JUDGE_OUT)],
                           capture_output=True, text=True, timeout=600)
        print(r.stdout[-500:], r.stderr[-500:])
        assert r.returncode == 0, "judge failed"
    rows = []
    for tag, fp in [*BASELINES, ("T35", JUDGE_OUT)]:
        d = json.loads(fp.read_text())
        s = d.get("summary", {})
        rows.append({
            "arm": tag,
            "parseable_frac": s.get("parseable_frac"),
            "derivation_consistency": s.get("derivation_consistency"),
            "memorization_suspect": s.get("memorization_suspect"),
            "closure_by_chain": s.get("closure_by_chain"),
            "mid_anchor_pass": s.get("mid_anchor_pass"),
        })
    receipt = {"probe": "T35 确证对照 (judge L1/L3c vs T26/T27 基线)", "rows": rows}
    (BASE / "t35-judge-compare-receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1))
    print(json.dumps(rows, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()

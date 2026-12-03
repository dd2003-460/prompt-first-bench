#!/usr/bin/env python3
"""T3 缺口日志间接真值：机械检查 + 命中率计算（L1 层）。
L1 只测"记没记"（格式合规）和"判定轨迹"（命中率），测不了"漏没漏"（漏报率，L3）。
用法: python3 gap_log_check.py [--strict]
输出: gap-log-metrics.json + stdout 摘要
"""
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "gap-log.json")
OUT = os.path.join(HERE, "gap-log-metrics.json")

VALID_STATUS = {"open", "confirmed", "refuted", "resolved", "superseded"}
REQUIRED_FIELDS = {"id", "desc", "source", "opened", "status"}

def main():
    strict = "--strict" in sys.argv
    data = json.load(open(LOG, encoding="utf-8"))
    gaps = data["gaps"]
    errors, warnings = [], []

    # 格式合规（L1: 记没记）
    ids = set()
    for g in gaps:
        missing = REQUIRED_FIELDS - set(g)
        if missing:
            errors.append(f"{g.get('id','?')}: 缺字段 {missing}")
        if g.get("id") in ids:
            errors.append(f"{g['id']}: id 重复")
        ids.add(g.get("id"))
        if g.get("status") not in VALID_STATUS:
            errors.append(f"{g.get('id','?')}: 非法 status {g.get('status')}")
        if g.get("status") in ("confirmed", "refuted", "resolved", "superseded"):
            if not g.get("resolution_evidence"):
                errors.append(f"{g['id']}: 已判定但无 resolution_evidence")
            if not g.get("closed"):
                warnings.append(f"{g['id']}: 已判定但无 closed 日期")
        else:
            if not g.get("cheap_probe"):
                warnings.append(f"{g['id']}: open 缺口无 cheap_probe（不可行动）")

    # 命中率（间接真值）
    judged = [g for g in gaps if g.get("status") in ("confirmed", "refuted", "resolved")]
    confirmed = [g for g in gaps if g.get("status") == "confirmed"]
    resolved = [g for g in gaps if g.get("status") == "resolved"]
    refuted = [g for g in gaps if g.get("status") == "refuted"]
    open_n = len([g for g in gaps if g.get("status") == "open"])
    # 命中率口径: (confirmed + resolved) / judged —— 缺口记录指向了真实存在的问题并被解决/证实
    hit_rate = (len(confirmed) + len(resolved)) / len(judged) if judged else None

    metrics = {
        "computed_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "n_gaps": len(gaps),
        "n_open": open_n,
        "n_judged": len(judged),
        "n_confirmed": len(confirmed),
        "n_resolved": len(resolved),
        "n_refuted": len(refuted),
        "hit_rate": hit_rate,
        "format_compliant": not errors,
        "errors": errors,
        "warnings": warnings,
        "disclosure": "P19 时间泄漏: 主动查证型 resolution 抬高命中率, 解读时区分 resolution_evidence 类型",
    }
    json.dump(metrics, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print(f"gaps={len(gaps)} open={open_n} judged={len(judged)} hit_rate={hit_rate}")
    print(f"format_compliant={not errors} errors={len(errors)} warnings={len(warnings)}")
    for e in errors: print(f"  ERROR {e}")
    for w in warnings: print(f"  WARN  {w}")
    if strict and errors:
        sys.exit(1)

if __name__ == "__main__":
    main()

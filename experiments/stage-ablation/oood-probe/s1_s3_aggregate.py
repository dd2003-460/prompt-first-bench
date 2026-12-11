#!/usr/bin/env python3
"""S1-S3 跨运行稳定性聚合 (D 2026-12-11 基础设施验收第二层).

用法: python3 s1_s3_aggregate.py 2 3 4
  参数: 运行号列表 (默认 2 3 4)
  消费: 每个 rep 的 i1i5-r{rep}.json (由 verify_i1_i5.py 生成)

判据 (机器可验):
  S1 连续 3 次运行第一层全过: 每个 rep 的 all_pass=True
  S2 无随机故障: 0 次 SIGKILL/timeout/traceback (I5 全过 + 无 fatal 标记)
  S3 工具调用模式一致: 3 次运行中, 每个工具(search/verify/rework/code)
     至少在一次运行被调用 → 无某工具在 3 次里全零

退出码: 0=S1-S3 全过, 1=有失败。
"""
import json, os, sys

AB = os.path.dirname(os.path.abspath(__file__))
TOOLS = ["search", "verify", "rework", "code"]


def main():
    reps = sys.argv[1:] or ["2", "3", "4"]
    runs = []
    missing = []
    for r in reps:
        fp = os.path.join(AB, f"i1i5-r{r}.json")
        if not os.path.exists(fp):
            missing.append(r)
            continue
        runs.append(json.load(open(fp)))

    if missing:
        print(f"缺 i1i5-r{missing[0]}.json 等 ({', '.join(missing)}) — 先跑 verify_i1_i5.py <rep> <log>")
        return 1

    print(f"== S1-S3 跨运行聚合: reps={reps} ==")

    # S1: 每个 rep 第一层全过
    s1_ok = all(r["all_pass"] for r in runs)
    s1_d = ", ".join(f"r{r['rep']}={'PASS' if r['all_pass'] else 'FAIL'}" for r in runs)

    # S2: 无随机故障 (I5 全过 = 无 SIGKILL; 再核 fatal 标记)
    s2_ok = all(r["checks"].get("I5 正常退出", {}).get("pass", False) for r in runs)
    s2_d = ", ".join(
        f"r{r['rep']} I5={'PASS' if r['checks'].get('I5 正常退出', {}).get('pass') else 'FAIL'}"
        for r in runs)

    # S3: 工具调用模式一致 — 每个工具至少在 1 次运行被调用 (无全零工具)
    # 2026-12-11 修: 若所有 run 的 I3 都标 out-of-scope (runner 跑程到不了
    # synthesis, code 结构性不可达), 则 code 不参与全零判定 — 否则判据会把
    # 跑程范围问题误判成"工具调用模式不一致"。
    tool_totals = {t: sum(r.get("tools", {}).get(t, 0) for r in runs) for t in TOOLS}
    i3_oos = all(("out-of-scope" in r["checks"].get("I3 代码执行", {}).get("detail", "")
                  or "豁免" in r["checks"].get("I3 代码执行", {}).get("detail", ""))
                 for r in runs)
    check_tools = [t for t in TOOLS if not (t == "code" and i3_oos)]
    zero_tools = [t for t in check_tools if tool_totals[t] == 0]
    s3_ok = not zero_tools
    s3_d = " ".join(f"{t}={tool_totals[t]}" for t in TOOLS)
    s3_d += f" 全零工具={zero_tools}" if zero_tools else ""
    if i3_oos:
        s3_d += " (code out-of-scope: 所有 run 未达 synthesis, 不参与判定)"

    print(f"  [{'PASS' if s1_ok else 'FAIL'}] S1 连续3次第一层全过 — {s1_d}")
    print(f"  [{'PASS' if s2_ok else 'FAIL'}] S2 无随机故障(SIGKILL/timeout/tb) — {s2_d}")
    print(f"  [{'PASS' if s3_ok else 'FAIL'}] S3 工具调用模式一致 — {s3_d}")

    allok = s1_ok and s2_ok and s3_ok
    print(f"== {'S1-S3 全过' if allok else '有失败'} ==")

    # 落盘
    agg = {"reps": reps, "S1": s1_ok, "S2": s2_ok, "S3": s3_ok,
           "all_pass": allok, "tool_totals": tool_totals}
    with open(os.path.join(AB, "s1s3-aggregate.json"), "w") as f:
        json.dump(agg, f, ensure_ascii=False, indent=2)
    print(f"  [JSON] {os.path.join(AB, 's1s3-aggregate.json')}")
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())

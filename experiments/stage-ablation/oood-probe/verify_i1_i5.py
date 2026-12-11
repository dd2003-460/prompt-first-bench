#!/usr/bin/env python3
"""I1-I5 机械验证 (D 2026-12-11 基础设施验收第一层: 单次运行工具链可用).

用法: python3 verify_i1_i5.py <rep> [log_file]
  rep: 运行号 (2/3/4), 对应 sm-t0-mech8-r{rep}.json
  log_file: 可选, 进程 stdout 日志 (I1/I2/I3 的调用证据)

判据 (机器可验):
  I1 检索被调用且返回非空: 日志 [RECON]/[ADAPTIVE-SEARCH]/[EGO-DIRECT] 成功行 ≥1
  I2 核验被调用: 日志 verify/rework/edge-reclassify 行 ≥1
  I3 代码执行被调用且返回数值: 日志 [SM] CODE 行 ≥1 (synthesis 阶段)
  I4 分解正常完成: sm-t0-mech8-r{rep}.json parseable, n_nodes>0
  I5 进程正常退出: 输出文件存在 (runner 只在正常结束才写) + 无 SIGKILL 痕迹

退出码: 0=全过, 1=有失败。
"""
import json, os, re, sys

AB = os.path.dirname(os.path.abspath(__file__))


def main():
    if len(sys.argv) < 2:
        print("用法: verify_i1_i5.py <rep> [log_file]"); return 1
    rep = sys.argv[1]
    log = sys.argv[2] if len(sys.argv) > 2 else ""
    out_fp = os.path.join(AB, f"sm-t0-mech8-r{rep}.json")
    results = {}

    logtext = ""
    if log and os.path.exists(log):
        logtext = open(log, errors="replace").read()

    # I1: 检索调用且非空
    i1_pat = re.findall(r"\[(RECON|ADAPTIVE-SEARCH|EGO-DIRECT)\][^\n]*(ok|成功|来源|sources|queries)", logtext)
    i1_n = len(i1_pat)
    # recon 候选注入 (域弹药) 也算检索通道
    i1_kb = len(re.findall(r"\[RECON\] (域弹药|KB 候选)", logtext))
    results["I1 检索非空"] = (i1_n + i1_kb) >= 1, f"调用行={i1_n} 域弹药注入={i1_kb}"

    # I2: 核验 (verify/rework/edge-reclassify)
    i2_n = len(re.findall(r"rework|edge-reclassify|\[SM\] verify", logtext))
    results["I2 核验触发"] = i2_n >= 1, f"行={i2_n}"

    # I3: 代码执行
    i3_n = len(re.findall(r"\[SM\] CODE", logtext))
    results["I3 代码执行"] = i3_n >= 1, f"[SM] CODE 行={i3_n}"

    # I4: 输出 json parseable + nodes>0
    i4_ok, i4_d = False, "输出文件不存在"
    if os.path.exists(out_fp):
        try:
            d = json.load(open(out_fp))
            n = d.get("n_nodes", len(d.get("nodes", [])))
            i4_ok = n > 0
            i4_d = f"n_nodes={n} state={d.get('final_state')} wall={d.get('wall_sec')}s"
        except Exception as e:
            i4_d = f"parse 失败: {e}"
    results["I4 分解完成"] = i4_ok, i4_d

    # I5: 正常退出 (输出文件存在 = runner 走完; 日志无 SIGKILL/traceback 终止)
    i5_sigkill = bool(re.search(r"EXIT=-9|Killed: 9", logtext))
    i5_tb = bool(re.search(r"Traceback \(most recent call last\)", logtext))
    results["I5 正常退出"] = os.path.exists(out_fp) and not i5_sigkill, \
        f"输出={'有' if os.path.exists(out_fp) else '无'} SIGKILL={i5_sigkill} traceback={i5_tb}(非致命可忽略)"

    # 各工具调用计数 (S3 跨运行一致性用)
    tools = {
        "search": len(re.findall(r"\[RECON\]|\[ADAPTIVE-SEARCH\]|\[EGO-DIRECT\]", logtext)),
        "verify": len(re.findall(r"\[SM\] parent.*NOT verified|\[SM\] parent.*verified|\[SM\] verify", logtext)),
        "rework": len(re.findall(r"rework", logtext)),
        "code": len(re.findall(r"\[SM\] CODE", logtext)),
        "llm_calls": len(re.findall(r"\[LLM\] call start", logtext)),
    }

    # 汇总
    print(f"== I1-I5 验证 rep={rep} ==")
    allok = True
    for k, (ok, d) in results.items():
        allok &= ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {k} — {d}")
    print(f"== {'全过' if allok else '有失败'} ==")

    # JSON 落盘 (s1_s3_aggregate.py 消费)
    json_fp = os.path.join(AB, f"i1i5-r{rep}.json")
    with open(json_fp, "w") as f:
        json.dump({
            "rep": rep,
            "all_pass": allok,
            "checks": {k: {"pass": ok, "detail": d} for k, (ok, d) in results.items()},
            "tools": tools,
        }, f, ensure_ascii=False, indent=2)
    print(f"  [JSON] {json_fp}")
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())

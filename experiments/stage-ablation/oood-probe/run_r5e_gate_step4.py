"""R5e 固化门禁 步骤4: 域门控负测试（非算力域=气旋, flag=True, 期望零触发）。
输入: sm-cyclone-flagon-r1.json + logs/r5e-gate-cyclone-r1.log
判据: 日志无 r5e 节点（n_r5e_nodes==0）= 域门控生效 = pass。
      若 n_r5e_nodes>0 = 非算力域也触发 = 域门控缺失 = fail（如实报）。
产物: oood-probe/r5e-gate-step4-negative.json
"""
import json, re, time, os
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe"

run_fp = f"{AB}/sm-cyclone-flagon-r1.json"
log_fp = f"{AB}/logs/r5e-gate-cyclone-r1.log"

d = json.load(open(run_fp))
log = open(log_fp).read() if os.path.exists(log_fp) else ""

r5e_nodes = [n for n in d["nodes"] if n.get("source") == "r5e-agent"]
n_r5e = len(r5e_nodes)

# 从日志抓候选父节点行 + 每父节点新增行
cand_line = next((l.strip() for l in log.splitlines() if "rework-contradiction: 候选父节点" in l), "")
per_parent = [l.strip() for l in log.splitlines() if re.search(r"rework-contradiction N[\d.]+: LLM 返回", l)]
triggered = "rework-contradiction: 候选父节点" in log

# 域门控分析: 气旋树无算力关键词候选 → 生产代码 fallback 到全部 L3
compute_re = re.compile(r"(TFLOP|GFLOP|FLOPS|MFU|算力|计算能力)", re.I)
digit_re = re.compile(r"\d")
l3 = [n for n in d["nodes"] if n["level"] == "L3"]
compute_cands = [n for n in d["nodes"]
                 if n["level"] in ("L2", "L3")
                 and compute_re.search(n["claim"]) and digit_re.search(n["claim"])]
fallback_fired = (len(compute_cands) == 0 and len(l3) > 0)

ev = {
    "step": "domain-gate-negative",
    "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "question_domain": "非算力（热带气旋物理机制）",
    "flag": d.get("flag"),
    "n_nodes": d.get("n_nodes"),
    "n_l3": len(l3),
    "n_compute_keyword_cands": len(compute_cands),
    "fallback_to_all_L3": fallback_fired,
    "rework_arm_triggered_in_log": triggered,
    "candidate_line": cand_line,
    "per_parent_new": per_parent,
    "n_r5e_nodes": n_r5e,
    "r5e_node_claims": [n["claim"][:80] for n in r5e_nodes],
    "zero_trigger": (n_r5e == 0),
    "pass": (n_r5e == 0),
    "verdict_note": (
        "零 r5e 节点(卡判据'日志无 r5e 节点'满足)。"
        if n_r5e == 0 else
        f"非算力域触发了 {n_r5e} 个 r5e 节点 → 域门控缺失。"
    ),
    "gate_mechanism": (
        "注意: rework 臂【确实触发】了(日志有 rework-contradiction 行), 因为生产 _rework_contradiction "
        "无代码级域门控——仅 flag + 算力关键词启发式, 启发式无候选时 fallback 到全部 L3(本例 12 个)。"
        "零 r5e 节点源于 LLM 对物理机制节点返回 0 个诊断维度(内容自觉), 而非域门控拦截。"
        "即: 结果层面零触发(pass), 但'域门控'机制层面并未真正门控(12 次 LLM 调用被白白烧掉)。"
        "若 D 的验收 4 意图是'非算力域不触发 rework 臂', 则当前实现不满足——需补代码级域门控。"
    ),
}
out_fp = f"{AB}/r5e-gate-step4-negative.json"
json.dump(ev, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(json.dumps(ev, ensure_ascii=False, indent=1))
print(f"\n[step4] PASS={ev['pass']} (zero_trigger={ev['zero_trigger']}) → {out_fp}", flush=True)

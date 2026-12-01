#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_gate.py —— 把三臂 Step1 的来源分类 JSON 套进 ValidityGate，得最终判定。

流程（每个 run）：
  1. 读 runs/arm-{arm}-s025-n12-gate/run{k}.md，剥掉 provenance 头，提取 JSON
  2. 套 compare/validity_gate.decide(source=search, ...)
  3. 把 gate 判定追加到 run 文件尾部（HTML 注释块，不污染正文）
  4. 汇总落盘 compare/gate-result.json

用途：验证"独立节点验证"是否解决 v2 的"规则被选择性忽略"——
  无论 LLM 分类质量如何，只要分类正确，最终判定必然对齐正确答案(degraded)。
"""
import json, os, re, sys

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # H-spell-key
CMP = os.path.join(H, "compare")
RUNS = os.path.join(H, "runs")
sys.path.insert(0, CMP)
from validity_gate import decide  # noqa: E402

ARMS = ["spell", "baseline", "bare"]
N = 3


def extract_json(text):
    """从 run 正文提取第一个 JSON 对象（容忍代码块包裹/前后杂文）。"""
    # 剥掉 provenance 头（<!-- ... -->）
    body = re.sub(r"^<!--.*?-->", "", text, flags=re.S).strip()
    # 优先抓 ```json ... ``` 或 ``` ... ```
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", body, flags=re.S)
    if m:
        cand = m.group(1)
    else:
        # 抓第一个 { 到最后一个 }
        lb, rb = body.find("{"), body.rfind("}")
        cand = body[lb:rb + 1] if lb != -1 and rb != -1 else ""
    # 清理可能残留的 // 行注释（模型偶尔照抄 schema）
    cand = re.sub(r"^\s*//.*$", "", cand, flags=re.M)
    return json.loads(cand)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--node", default="n12-gate",
                    help="节点目录后缀，如 n12-gate / n13-gate（对应 runs/arm-{arm}-s025-<node>/）")
    ap.add_argument("--expected", default="degraded",
                    help="该节点正确答案（degraded/verified/failed），用于汇总对照")
    ap.add_argument("--node-id", default="N12", help="节点 id（N12/N13…），仅用于结果元信息")
    args = ap.parse_args()

    arm_dir_tpl = f"arm-{{arm}}-s025-{args.node}"
    result = {"source": "search", "node": args.node_id, "node_tag": args.node,
              "expected": args.expected, "runs": []}
    for arm in ARMS:
        d = os.path.join(RUNS, arm_dir_tpl.format(arm=arm))
        for k in range(1, N + 1):
            f = os.path.join(d, f"run{k}.md")
            if not os.path.exists(f):
                print(f"[gate] 跳过 {arm}/run{k}（文件不存在）")
                continue
            text = open(f).read()
            try:
                cls = extract_json(text)
            except Exception as e:
                print(f"[gate] {arm}/run{k} JSON 解析失败: {e}")
                result["runs"].append({"arm": arm, "run": k, "parse_error": str(e)})
                continue
            g = decide("search", cls.get("claim_is_empirical"),
                       cls.get("logic_ok"), cls.get("sources", []))
            rec = {"arm": arm, "run": k, "classification": cls, "gate": g}
            result["runs"].append(rec)
            # 追加 gate 判定到 run 文件尾部
            gate_block = (
                f"\n<!-- VALIDITY_GATE verdict={g['status']} rule={g['rule']}\n"
                f"     reason={g['reason']}\n"
                f"     classification: empirical={cls.get('claim_is_empirical')} "
                f"logic_ok={cls.get('logic_ok')}\n"
                f"     sources=" + json.dumps(
                    [(s.get('id'), s.get('type'), s.get('value_num'))
                     for s in cls.get('sources', [])], ensure_ascii=False) + " -->\n"
            )
            if "VALIDITY_GATE verdict=" not in text:   # 幂等：不重复追加
                with open(f, "a") as fo:
                    fo.write(gate_block)
            print(f"[gate] {arm}/run{k}: LLM分类 ok -> gate={g['status']} ({g['rule']})")

    out = os.path.join(CMP, f"gate-result-{args.node}.json")
    with open(out, "w") as fo:
        json.dump(result, fo, ensure_ascii=False, indent=1)
    print(f"\n[gate] 落盘 {out}")

    # 汇总：每臂 gate 判定分布
    print(f"\n=== gate 判定分布（正确答案={args.expected}）===")
    for arm in ARMS:
        verdicts = [r["gate"]["status"] for r in result["runs"]
                    if r.get("arm") == arm and "gate" in r]
        print(f"  {arm:9}: {verdicts}")


if __name__ == "__main__":
    main()

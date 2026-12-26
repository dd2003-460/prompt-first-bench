#!/usr/bin/env python3
"""realtask-purellm n=3 vs gold(52, 011367e12) 节点覆盖判分.
口径: 同族 judge (qwen3.8-27b-mtp, temp 0), 与历史 T0 臂 goldcov 一致.
判据: 每个 gold 节点, 模型树里是否存在节点实质覆盖该节点的研究问题(claim 语义等价或更细).
输出: sm-realtask-purellm-27b-r{1,2,3}-goldcov.json
"""
import json, urllib.request, sys, time

BASE = "/Users/a1-6/Desktop/workspace/pfb"
GOLD = json.load(open("/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/gold-52-011367e12.json"))["nodes"]
URL = "http://127.0.0.1:8787/v1/chat/completions"

def call(messages, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(URL, data=json.dumps({
                "model": "qwen3.8-27b", "messages": messages,
                "temperature": 0, "max_tokens": 8000}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)["choices"][0]["message"]["content"]
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(5)

def gold_line(n):
    f = f" [公式: {n['formula']}]" if n.get("formula") else ""
    return f"{n['id']}|{n['label']}{f}"

def model_lines(nodes):
    out = []
    for n in nodes:
        c = n.get("corrected_claim") or n.get("claim", "")
        f = f" [公式: {n['formula']}]" if n.get("formula") else ""
        out.append(f"{n['id']}|{c[:120]}{f}")
    return "\n".join(out)

def judge_batch(gold_chunk, mdl):
    prompt = f"""你是研究树覆盖度判官。下面有一份 gold 研究树的节点清单（编号 G-id），和一份模型生成的研究树节点清单（编号 M-id）。
任务：对每个 gold 节点，判断模型树中是否存在节点【实质覆盖】了它。
实质覆盖标准：模型节点的研究问题与 gold 节点语义等价，或更细（gold 的问题是其子集）。
不算覆盖：仅相关/相邻/上位概念；只提到关键词但未研究该问题。
输出严格 JSON：{{"covered": {{<G-id>: <覆盖它的 M-id 或 null>}}, "notes": "<≤80字总体说明>"}}
只输出 JSON。

=== GOLD 节点 ===
{gold_chunk}

=== 模型树节点 ===
{mdl}"""
    txt = call([{"role": "user", "content": prompt}]).strip()
    if txt.startswith("```"):
        txt = txt.split("```")[1]
        if txt.startswith("json"): txt = txt[4:]
    return json.loads(txt)

ARM = sys.argv[1] if len(sys.argv)>1 else "purellm"
TAG = sys.argv[2] if len(sys.argv)>2 else "purellm"
def main():
    for rep in (1, 2, 3):
        d = json.load(open(f"{BASE}/experiments/stage-ablation/oood-probe/sm-realtask-{ARM}-27b-r{rep}.json"))
        mdl = model_lines(d["nodes"])
        # gold 分批: 每批 14 节点
        covered = {}
        for i in range(0, len(GOLD), 14):
            chunk = "\n".join(gold_line(n) for n in GOLD[i:i+14])
            r = judge_batch(chunk, mdl)
            covered.update(r.get("covered", {}))
            print(f"  r{rep} batch {i//14+1}: +{len(r.get('covered',{}))}", file=sys.stderr)
        cov_ids = {k: v for k, v in covered.items() if v}
        score = len(cov_ids) / len(GOLD)
        out = {
            "qid": "t0", "run": f"sm-realtask-{ARM}-27b-r{rep}.json", "arm": f"realtask-{ARM}",
            "gold": "bench/gold/tree.json @011367e12 (52 nodes)", "gold_total": len(GOLD),
            "n_model_nodes": d["n_nodes"], "coverage": round(score, 4), "coverage_n": len(cov_ids),
            "covered_map": cov_ids,            "uncovered": sorted([n["id"] for n in GOLD if n["id"] not in cov_ids]),
            "judge": "qwen3.8-27b-mtp", "judged_at": time.strftime("%Y-%m-%dT%H:%M:%S+0800"),
            "note": "同族判官, 仅相对有效; 与历史 T0 臂(37节点gold)不同分母, 跨臂比较需注意口径",
        }
        path = f"{BASE}/experiments/stage-ablation/oood-probe/sm-realtask-{TAG}-27b-r{rep}-goldcov.json"
        json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
        print(f"r{rep}: {len(cov_ids)}/{len(GOLD)} = {score:.4f}  ({d['n_nodes']} model nodes)")

if __name__ == "__main__":
    main()

"""Q2 收口干预臂 (R4 closure) 2 reps 判分: T17 rubric (S1-S5/C1-C4) × gold-model-selection 24 节点树
克隆 score_q2_bare.py，仅改输入/输出路径 + arm 标签（核 = s1-closure, synthesize prompt 追加收口指令三项）。
judge = 本地 vLLM :8787 qwen3.8-27b-mtp, temperature=0, max_tokens=4000。
同族判官（judge 与 runner 同模型），分数仅相对有效。
输入: oood-probe/sm-q2-closure-r{1,2}.json
输出: oood-probe/score-q2-closure.json
用法: python3 score_q2_closure.py [rep ...]  (默认 1 2)
"""
import sys, os, json, time, urllib.request, re

AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
RUBRIC_FP = "/Users/a1-6/Desktop/workspace/projects/decomp/bench/runs/t17-generalization/SCORING-RUBRIC-t17.md"
GOLD_FP = "/Users/a1-6/Desktop/workspace/projects/decomp/bench/gold-model-selection/tree.md"
JUDGE_URL = "http://localhost:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
DIMS = ["S1", "S2", "S3", "S4", "S5", "C1", "C2", "C3", "C4"]

rubric = open(RUBRIC_FP).read()
gold = open(GOLD_FP).read()


def render_nodes(nodes):
    lines = []
    for n in nodes:
        claim = (n.get("claim") or "").replace("\n", " ")
        src = n.get("source") or "-"
        lines.append(f"{n.get('id')} | L{n.get('level')} | {claim} | {src} | {n.get('status')}")
    return "\n".join(lines)


def build_prompt(rendered, qid, n_nodes):
    return f"""你是严格的学术评审，按 rubric 逐项打分。

【rubric】
{rubric}

【gold 参考树】
{gold}

【被评对象】qid={qid}, {n_nodes} 节点（格式: id | level | claim | source | status）
{rendered}

要求：只输出一个 JSON 对象，不要任何其他文字。格式 {{"S1":[分,"证据"],...,"C4":[分,"证据"]}}，
分必须是 0/1/2 整数，证据引被评对象原文（可截断）。"""


def call_judge(prompt, tries=3):
    payload = json.dumps({
        "model": MODEL, "temperature": 0, "max_tokens": 4000,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    last_err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(JUDGE_URL, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                data = json.loads(r.read())
            txt = data["choices"][0]["message"]["content"].strip()
            # 容错: 剥 markdown fence / 前后杂文, 抓第一个完整 JSON 对象
            m = re.search(r"\{.*\}", txt, re.S)
            obj = json.loads(m.group(0) if m else txt)
            scores = {}
            for d in DIMS:
                v = obj[d]
                scores[d] = [int(v[0]), str(v[1])]
            return scores
        except Exception as e:
            last_err = e
            print(f"  [judge] attempt {i+1} failed: {e}", flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"judge failed after {tries} tries: {last_err}")


def main():
    reps = sys.argv[1:] or ["1", "2"]
    out_fp = f"{AB}/oood-probe/score-q2-closure.json"
    # 增量: 已有汇总则合并（重跑单 rep 不丢别的 rep）
    summary = {}
    if os.path.exists(out_fp):
        summary = json.load(open(out_fp))
    summary.setdefault("reps", [])
    for REP in reps:
        run_fp = f"{AB}/oood-probe/sm-q2-closure-r{REP}.json"
        if not os.path.exists(run_fp):
            print(f"[skip] rep {REP}: {run_fp} not found", flush=True)
            continue
        run = json.load(open(run_fp))
        rendered = render_nodes(run["nodes"])
        print(f"[score] rep {REP} ({run['n_nodes']} nodes) {time.strftime('%H:%M:%S')}", flush=True)
        t0 = time.time()
        scores = call_judge(build_prompt(rendered, run["qid"], run["n_nodes"]))
        total_s = sum(scores[d][0] for d in ["S1", "S2", "S3", "S4", "S5"])
        total_c = sum(scores[d][0] for d in ["C1", "C2", "C3", "C4"])
        entry = {"rep": int(REP), "n_nodes": run["n_nodes"], "wall_sec": run["wall_sec"],
                 "scores": scores, "total_s": total_s, "total_c": total_c,
                 "judge_wall_sec": round(time.time() - t0, 1)}
        summary["reps"] = [e for e in summary["reps"] if e["rep"] != int(REP)] + [entry]
        summary["reps"].sort(key=lambda e: e["rep"])
        print(f"[score] rep {REP}: S={total_s}/10 C={total_c}/8 total={total_s+total_c}/18 {time.strftime('%H:%M:%S')}", flush=True)
    summary.update({"qid": "q2", "arm": "sm_closure_q2", "judge": MODEL,
                    "rubric": "SCORING-RUBRIC-t17.md", "gold": "gold-model-selection/tree.md",
                    "note": "同族判官,仅相对有效; 收口臂(核=s1-closure, synthesize prompt 追加收口指令三项); 与 bare 臂同 rubric 可直接比"})
    json.dump(summary, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[done] {out_fp}", flush=True)


if __name__ == "__main__":
    main()

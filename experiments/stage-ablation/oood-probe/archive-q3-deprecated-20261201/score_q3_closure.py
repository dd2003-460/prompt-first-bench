#!/usr/bin/env python3
"""Q3 收口干预臂 (R4 closure) T17 rubric 判分: judge = qwen3.8-27b-mtp @ localhost:8787 (temperature=0, max_tokens=4000).
克隆 score_q3_bare.py，仅改输入/输出路径 + arm 标签（核 = s1-closure, synthesize prompt 追加收口指令三项）。
- 渲染 sm-q3-closure-r{N}.json 的 nodes 为 markdown (每节点一行: id | level | claim | source | status)
- prompt = 严格学术评审 + 【rubric】SCORING-RUBRIC-t17.md 全文 + 【gold 参考树】gold-inference-infra/tree.md 全文 + 【被评对象】rendered nodes
- 要求 judge 只输出 JSON {"S1":[分,"证据"],...,"C4":[分,"证据"]}, 0/1/2 整数, 证据引被评对象原文
- 调用失败重试 2 次 (共 3 次尝试)
- 同族判官: judge 与 runner 同模型, 分数仅相对有效
输出: score-q3-closure.json + 原始 judge 响应 judge-q3-closure-r{N}.raw.json (不提交)
"""
import json, os, re, sys, time, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
WS = "/Users/a1-6/Desktop/workspace"
RUBRIC = f"{WS}/projects/decomp/bench/runs/t17-generalization/SCORING-RUBRIC-t17.md"
GOLD = f"{WS}/projects/decomp/bench/gold-inference-infra/tree.md"
JUDGE_URL = "http://localhost:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
KEYS = ["S1", "S2", "S3", "S4", "S5", "C1", "C2", "C3", "C4"]

rubric = open(RUBRIC, encoding="utf-8").read().strip()
gold = open(GOLD, encoding="utf-8").read().strip()


def render_nodes(d):
    lines = [f"# 被评对象 ({d['qid']}, arm={d['arm']}, n_nodes={d['n_nodes']}, wall_sec={d['wall_sec']}, final_state={d['final_state']})",
             f"题面: {d['question']}", "", "节点列表 (id | level | claim | source | status):"]
    for n in d["nodes"]:
        lines.append(f"{n['id']} | {n['level']} | {n['claim']} | {n.get('source')} | {n.get('status')}")
    return "\n".join(lines)


def build_prompt(rendered):
    return (
        "你是严格的学术评审，按 rubric 逐项打分。\n\n"
        f"【rubric】\n{rubric}\n\n"
        f"【gold 参考树】\n{gold}\n\n"
        f"【被评对象】\n{rendered}\n\n"
        "评分要求：\n"
        "1. 对 S1,S2,S3,S4,S5,C1,C2,C3,C4 九项逐项打分，每项 0/1/2 整数（严格按 rubric 的 0/1/2 分档定义，宁紧勿松）。\n"
        "2. 每项附一句证据，必须引用【被评对象】中的原文（节点 claim 片段）；若被评对象中完全没有相关内容，证据写『未出现』并给 0 分。\n"
        "3. C 项按 rubric 中 inference-infra 域的定义对照 gold 参考树打分。\n"
        '4. 只输出一个 JSON 对象，不要任何其他文字，格式：{"S1":[分,"证据"],"S2":[分,"证据"],"S3":[分,"证据"],"S4":[分,"证据"],"S5":[分,"证据"],"C1":[分,"证据"],"C2":[分,"证据"],"C3":[分,"证据"],"C4":[分,"证据"]}'
    )


def parse_judge_json(text):
    """从 judge 输出抽 JSON 对象并校验 9 项齐全、分数为 0/1/2 整数。"""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON object in judge output: {text[:200]}")
    obj = json.loads(m.group(0))
    scores = {}
    for k in KEYS:
        if k not in obj:
            raise ValueError(f"missing key {k}")
        v = obj[k]
        if not isinstance(v, list) or len(v) != 2:
            raise ValueError(f"bad value for {k}: {v!r}")
        s, ev = v
        si = int(s)
        if si not in (0, 1, 2):
            raise ValueError(f"score out of range for {k}: {si}")
        scores[k] = [si, str(ev)]
    return scores


def judge_call(prompt):
    payload = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 4000,
    }).encode("utf-8")
    req = urllib.request.Request(JUDGE_URL, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        d = json.loads(r.read().decode("utf-8"))
    msg = d["choices"][0]["message"]
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning") or ""
    # thinking 模型: 主答案在 content; 若 content 为空则退回 reasoning
    return content if content.strip() else reasoning, d


def score_rep(rep):
    fp = os.path.join(BASE, f"sm-q3-closure-r{rep}.json")
    d = json.load(open(fp, encoding="utf-8"))
    rendered = render_nodes(d)
    prompt = build_prompt(rendered)
    last_err = None
    for attempt in range(3):  # 1 + 2 retries
        try:
            text, raw = judge_call(prompt)
            scores = parse_judge_json(text)
            json.dump({"rep": rep, "prompt_chars": len(prompt), "raw_response": raw,
                       "parsed_scores": scores, "attempts": attempt + 1,
                       "judged_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
                      open(os.path.join(BASE, f"judge-q3-closure-r{rep}.raw.json"), "w"),
                      ensure_ascii=False, indent=1)
            return d, scores
        except Exception as e:
            last_err = e
            print(f"[judge] rep {rep} attempt {attempt+1} failed: {e}; retry in 5s", flush=True)
            time.sleep(5)
    raise RuntimeError(f"judge failed for rep {rep} after 3 attempts: {last_err}")


def main():
    reps = sys.argv[1:] or ["1", "2"]
    out_reps = []
    for rep in reps:
        d, scores = score_rep(rep)
        total_s = sum(scores[k][0] for k in KEYS[:5])
        total_c = sum(scores[k][0] for k in KEYS[5:])
        out_reps.append({"rep": int(rep), "n_nodes": d["n_nodes"], "wall_sec": d["wall_sec"],
                         "final_state": d["final_state"],
                         "scores": scores, "total_s": total_s, "total_c": total_c})
        print(f"[scored] rep {rep}: S={total_s}/10 C={total_c}/8 total={total_s+total_c}/18 "
              f"(nodes={d['n_nodes']}, wall={d['wall_sec']}s)", flush=True)
    out = {
        "qid": "q3",
        "arm": "sm_closure_q3",
        "reps": out_reps,
        "judge": "qwen3.8-27b-mtp",
        "rubric": "SCORING-RUBRIC-t17.md",
        "gold": "gold-inference-infra/tree.md",
        "note": "同族判官,仅相对有效; 收口臂(核=s1-closure, synthesize prompt 追加收口指令三项); 与 bare 臂同 rubric 可直接比",
    }
    out_fp = os.path.join(BASE, "score-q3-closure.json")
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[written] {out_fp}", flush=True)


if __name__ == "__main__":
    main()

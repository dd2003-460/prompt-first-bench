"""spec-demo-v1: 规范端到端演示实验。

2 提示臂 (direct/hinted) × 3 算术题, 27b 本地。
臂差异 = prompt 构造: hinted 臂在题面后加一句通用提示。
LLM 调用 import 自共享 harness (ablation_harness.call_llm), 不复制。
"""
import itertools, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
EXP_ROOT = os.path.dirname(HERE)
HARNESS_DIR = os.path.join(os.path.dirname(os.path.dirname(EXP_ROOT)),
                           "experiments", "stage-ablation")
sys.path.insert(0, HARNESS_DIR)
from ablation_harness import call_llm  # noqa: E402  共享 harness, import 不复制

MANIFEST = json.load(open(os.path.join(EXP_ROOT, "manifest.json")))

# 题面: 纯算术, 答案唯一, 便于肉眼核验 (本实验目的是验证管道, 不是验证模型)
QUESTIONS = {
    "demo-q1": "计算 37 * 24 的值, 最后一行只写数字。",
    "demo-q2": "计算 128 + 456 - 100 的值, 最后一行只写数字。",
    "demo-q3": "计算 (15 + 25) * 3 的值, 最后一行只写数字。",
}

ANSWERS = {"demo-q1": 888, "demo-q2": 484, "demo-q3": 120}

HINT = "\n提示: 先列出计算步骤, 再给出结果。"


def build_prompt(arm, qid):
    p = QUESTIONS[qid]
    return p + (HINT if arm == "hinted" else "")


def run_cell(arm, qid, rnd):
    t0 = time.time()
    prompt = build_prompt(arm, qid)
    out, usage = call_llm(prompt,
                          max_tokens=MANIFEST["fixed"]["max_tokens"],
                          timeout=120, retries=1,
                          temperature=MANIFEST["fixed"]["temp"],
                          enable_thinking=MANIFEST["fixed"].get("enable_thinking", False))
    # 机械抽取: 最后一个纯数字 token
    digits = [tok for tok in reversed(out.replace(",", "").split()) if tok.lstrip("-").isdigit()]
    parsed = int(digits[0]) if digits else None
    return {
        "exp_id": MANIFEST["exp_id"],
        "arm": arm, "question": qid, "round": rnd,
        "prompt_chars": len(prompt),
        "elapsed_s": round(time.time() - t0, 1),
        "tokens": usage,
        "model_out": out[-400:],
        "parsed_answer": parsed,
        "expected": ANSWERS[qid],
        "correct": parsed == ANSWERS[qid],
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }


def main():
    v = MANIFEST["variables"]
    cells = list(itertools.product(*[v[k] for k in ("arm", "question", "round")]))
    print(f"[{MANIFEST['exp_id']}] grid = {len(cells)} 格: {cells}")
    for arm, qid, rnd in cells:
        out = os.path.join(EXP_ROOT, f"result/{arm}-{qid}-r{rnd}.json")
        data = run_cell(arm, qid, rnd)
        json.dump(data, open(out, "w"), ensure_ascii=False, indent=2)
        print(f"  done {arm}-{qid}-r{rnd} correct={data['correct']} -> {os.path.basename(out)}")
    m = json.load(open(os.path.join(EXP_ROOT, "manifest.json")))
    m["status"] = "done"
    json.dump(m, open(os.path.join(EXP_ROOT, "manifest.json"), "w"), ensure_ascii=False, indent=2)
    print("manifest.status -> done")


if __name__ == "__main__":
    main()

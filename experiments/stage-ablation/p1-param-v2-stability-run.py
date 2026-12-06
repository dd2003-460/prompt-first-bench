#!/usr/bin/env python3
"""P1 参数化 prompt v2 · 稳定性 round2/3/4（同题同 prompt，temp=0.7, max_tokens=8000）。

- 复用 p1-param-v2-run.py 的逻辑（call_llm + extract_json + 解析失败重试 temp=0.3）
- 原始输出: p1-param-v2-round{N}-raw.txt；解析成功: p1-param-v2-round{N}-raw.parsed.json
- 两轮都解析失败 → 如实报 FAIL，退出码 1
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ablation_harness import call_llm  # noqa: E402

PROMPT_MD = Path("/Users/a1-6/Desktop/workspace/projects/AI-计算科学/"
                 "D1-persona-align/tasks/understanding-d/prompts/P1_decompose_param.md")


def extract_json(text):
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if m:
        text = m.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            text = text[start:end + 1]
    return json.loads(text)


def run_round(round_n, prompt):
    raw_out = HERE / f"p1-param-v2-round{round_n}-raw.txt"
    parsed_out = raw_out.with_suffix(".parsed.json")
    last_err = None
    for attempt, temp in enumerate([0.7, 0.3]):
        print(f"[round{round_n} try {attempt+1}] temperature={temp}", flush=True)
        content, usage = call_llm(prompt, max_tokens=8000, temperature=temp,
                                  retries=1, enable_thinking=False)
        raw_out.write_text(content, encoding="utf-8")
        print(f"  out_len={len(content)} usage={usage} raw -> {raw_out.name}", flush=True)
        try:
            obj = extract_json(content)
            assert "nodes" in obj and "variables" in obj
            parsed_out.write_text(
                json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  PARSE_OK nodes={len(obj['nodes'])} "
                  f"variables={len(obj['variables'])} temp={temp}", flush=True)
            return True
        except Exception as e:  # noqa: BLE001
            last_err = e
            print(f"  PARSE_FAIL: {e}", flush=True)
    print(f"[round{round_n}] ALL_FAILED last_err={last_err}", flush=True)
    return False


def main():
    rounds = [int(a) for a in sys.argv[1:]] or [2, 3, 4]
    tpl = PROMPT_MD.read_text(encoding="utf-8")
    question = json.load(open(HERE / "runs-s5-sm-l4-disambig.json"))["question"]
    prompt = tpl.replace("{question}", question)
    print(f"prompt_len={len(prompt)}", flush=True)
    ok = True
    for r in rounds:
        if not run_round(r, prompt):
            ok = False
    print(f"DONE ok={ok} rounds={rounds}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

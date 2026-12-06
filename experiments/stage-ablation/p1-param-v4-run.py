#!/usr/bin/env python3
"""P1 参数化 prompt v4 · round1 单次分解 run（27b @ 127.0.0.1:8787）。

- prompt: projects/.../P1_decompose_param_v4.md（{question} 占位符）
- question: runs-s5-sm-l4-disambig.json 的 question 字段
- 参数: max_tokens=8000, temperature=0.7, enable_thinking=False
- 原始输出落盘 p1-param-v4-round1-raw.txt（解析失败重试 temp=0.3 覆盖写）
- 解析成功时另存 p1-param-v4-round1-raw.parsed.json（{variables, nodes}）
- 复用 ablation_harness.call_llm（curl 硬超时 + 反缓存扰动）
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ablation_harness import call_llm  # noqa: E402

PROMPT_MD = Path("/Users/a1-6/Desktop/workspace/projects/AI-计算科学/"
                 "D1-persona-align/tasks/understanding-d/prompts/"
                 "P1_decompose_param_v4.md")
RAW_OUT = HERE / "p1-param-v4-round1-raw.txt"


def extract_json(text):
    """从输出中提取 JSON 对象（容忍 ```json 围栏/前后杂文）。"""
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if m:
        text = m.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            text = text[start:end + 1]
    return json.loads(text)


def main():
    tpl = PROMPT_MD.read_text(encoding="utf-8")
    question = json.load(open(HERE / "runs-s5-sm-l4-disambig.json"))["question"]
    prompt = tpl.replace("{question}", question)
    print(f"prompt_len={len(prompt)}", flush=True)

    last_err = None
    for attempt, temp in enumerate([0.7, 0.3]):
        print(f"[try {attempt+1}] temperature={temp}", flush=True)
        content, usage = call_llm(prompt, max_tokens=8000, temperature=temp,
                                  retries=1, enable_thinking=False)
        RAW_OUT.write_text(content, encoding="utf-8")
        print(f"  out_len={len(content)} usage={usage} raw -> {RAW_OUT.name}", flush=True)
        try:
            obj = extract_json(content)
            assert "nodes" in obj and "variables" in obj
            n_nodes = len(obj["nodes"])
            n_vars = len(obj["variables"])
            RAW_OUT.with_suffix(".parsed.json").write_text(
                json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"PARSE_OK nodes={n_nodes} variables={n_vars} temp={temp}", flush=True)
            return 0
        except Exception as e:  # noqa: BLE001
            last_err = e
            print(f"  PARSE_FAIL: {e}", flush=True)
    print(f"ALL_FAILED last_err={last_err}", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""B2 裁决执行器：按 memory-write-protocol.md 的裁决原则，调本地 27b 出裁决。

用法：python3 adjudicate.py <candidate.json>
candidate.json = {"candidate": str, "evidence": [str]}
输出：打印 {"verdict": "allow|reject", "reason": str} JSON 到 stdout。

裁决 prompt 原则（见 memory-write-protocol.md 第 3 节）：
- 证据不足必须 reject，宁缺毋滥
- 只裁"能不能写"，不改写内容
- 不可证伪的泛化 reject
- 冲突：新证据更强→新胜；强度相当→reject 新的并登记冲突
"""
import json
import sys
import urllib.request

API = "http://127.0.0.1:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"

PROMPT_TMPL = """你是长期记忆写入裁决者。按以下协议裁决一条候选记忆能否写入长期记忆。

# 裁决原则（必须严格遵守）
1. 证据不足必须 reject，宁缺毋滥：candidate 的每个关键断言都必须能被 evidence 列表中至少一条可验证 handle（文件路径/commit/输出片段）支撑。evidence 为空、或引用不可定位 → reject。
2. 只裁"能不能写"，不改写内容：内容质量差（表述不清）也 reject，理由注明。
3. 不可证伪的泛化 reject：长期记忆只收可被未来证据反驳/确认的事实陈述（"是"），不收设计主张/价值判断（"应该"类）。
4. 冲突消解：若 candidate 与某条已知旧记忆矛盾——新证据更强（refs 更多或更新鲜）→ allow 新的（reason 注明取代哪条旧记忆）；强度相当 → reject 新的（reason 注明"与 <旧记忆> 冲突，强度相当，已登记冲突"）。
5. 只输出一个 JSON 对象，格式：{"verdict": "allow" 或 "reject", "reason": "一句话理由（引用具体证据或缺失点）"}。不要输出任何其他文本。

# 当前相关旧记忆（供冲突检查；无则写"无"）
无

# 候选记忆
candidate: __CANDIDATE__

evidence:
__EVIDENCE_BLOCK__

裁决：
"""


def call_api(prompt: str) -> str:
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": 1024,
    }).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read())
    return data["choices"][0]["message"]["content"]


def extract_json(text: str) -> dict:
    """从模型输出里抠出第一个 JSON 对象（容忍前后多余文本）。"""
    text = text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(f"输出中无 JSON 对象: {text[:200]}")
    return json.loads(text[start:end + 1])


def main() -> int:
    if len(sys.argv) != 2:
        print("用法: python3 adjudicate.py <candidate.json>")
        return 2
    cand = json.loads(open(sys.argv[1], encoding="utf-8").read())
    candidate = cand.get("candidate", "")
    evidence = cand.get("evidence", []) or []
    if not candidate:
        print("ERROR: candidate 为空")
        return 2
    ev_block = "\n".join(f"- {e}" for e in evidence) if evidence else "(空列表)"
    prompt = PROMPT_TMPL.replace("__CANDIDATE__", candidate).replace("__EVIDENCE_BLOCK__", ev_block)
    try:
        raw = call_api(prompt)
    except Exception as e:
        print(f"FAIL: API 调用失败: {e}")
        return 1
    try:
        verdict = extract_json(raw)
    except Exception as e:
        print(f"FAIL: 无法解析裁决 JSON: {e}\nraw: {raw[:500]}")
        return 1
    verdict.setdefault("verdict", "reject")
    verdict.setdefault("reason", "(模型未给理由)")
    print(json.dumps(verdict, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

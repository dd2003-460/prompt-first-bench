#!/usr/bin/env python3
"""blackbox-probe-e2-soc.py — E2 OOD 探针：把黑盒收口 prompt 从硬件部署决策域
（E1: runs-s5-sm-l4-disambig.json, 300 节点）迁移到社会科学域
（runs-s5-sm-soc.json, 283 节点：二手交易平台卖家挂价高 15-25% 但成交周期变短），
测结构先验的 OOD 崩塌（文献 2607.14628 预言：in-distribution 有效的结构先验
在 OOD 域会崩塌）。

与 E1 的差异仅：输入文件、prompt 里的全景数字/域表述、输出文件。
其余逻辑（endpoint/model/temperature/max_tokens/检查项）完全一致。

输入: runs-s5-sm-soc.json (question + 283 nodes)
输出: runs-s5-sm-soc-synth-blackbox.json
      {question, prompt, response, blackbox_section_found, n_blackboxes,
       intervals_reasonable, worst_case_flip_assessed, ...}
另存 response_raw.json 保留 finish_reason / usage / reasoning（截断诊断用）。

用法: python3 blackbox-probe-e2-soc.py
27b 不通 → 报错退出（exit 1），不假装成功。
"""
import json
import os
import re
import sys
import time

import requests

BASE = "http://127.0.0.1:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
RUNS = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/runs-s5-sm-soc.json"
OUT = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/runs-s5-sm-soc-synth-blackbox.json"
# MTP: reasoning 与 content 共享 max_tokens 预算。16000 实测不够
# （reasoning 烧 11040，正文 4960 就截断，§黑盒收口 没写出来）。
# 可用 PROBE_MAX_TOKENS 覆盖，默认 40000。
MAX_TOKENS = int(os.environ.get("PROBE_MAX_TOKENS", "40000"))


def build_prompt(question: str, nodes: list) -> str:
    """修改版综合 prompt：原'保留推导链+数值/公式'要求 + 黑盒收口指令（任务全景+原因）。
    E2: 全景数字换成 soc 树实际数字（283 节点 / 223 verified / 59 degraded / 1 failed），
    域表述从硬件部署决策换成社会科学现象分析。"""
    lines = []
    for n in nodes:
        cc = n.get("corrected_claim") or ""
        claim = cc if cc else (n.get("claim") or "")
        lines.append(f"{n['id']} [{n.get('level','?')}; status={n.get('status','?')}]: {claim}")
    nodes_block = "\n".join(lines)

    prompt = (
        f"你是研究员。下面是一棵 283 节点推理分析树的全部节点 claim（含状态标注），"
        f"以及原问题。请基于这些已核验/降级/待定事实，写一份完整的最终报告。\n\n"
        f"【原有要求——完整保留推导链+数值/公式】\n"
        f"完整保留推导链+数值/公式（不要只给结论）：每个公式必须展示代入过程和具体数值，"
        f"每个数值结论必须能追溯到它由哪些节点算出来。每条结论标来源节点 id，"
        f"不要臆造节点中不存在的事实。如果不同节点之间存在矛盾（如同一参数在不同节点的取值），"
        f"取多数一致的值并注明分歧。\n\n"
        f"【任务全景——你在做什么】\n"
        f"你正在为一棵 283 节点的社会科学现象分析树写最终报告。这棵树的目标是解释二手交易平台上"
        f"'卖家挂价高 15-25% 但成交周期变短'这一矛盾现象（假设链因果闭合 × 利益相关方识别 × "
        f"最小干预评估）。树中有 223 个 verified 节点、59 个 degraded 节点、1 个 failed 节点。"
        f"degraded 节点意味着验证失败或证据不足——这些就是潜在的'黑盒'。\n\n"
        f"【原因——为什么需要黑盒表】\n"
        f"这棵树的结论（对矛盾现象的解释与均衡驱动方判断）建立在 223 个 verified 节点上，"
        f"但 59 个 degraded 节点中有些是承重的（它们的值被下游节点引用）。"
        f"如果不标注哪些 degraded 节点是承重的、给出不确定区间，结论的可靠性就无法评估。"
        f"不做黑盒收口 = 自信但可能错。\n\n"
        f"【黑盒收口指令——在报告末尾加一节 §黑盒收口】\n"
        f"列出：\n"
        f"① 哪些 degraded/pending 节点是承重的（被 verified 节点引用，或其值进入最终结论的推导链）；\n"
        f"② 每个承重黑盒给一个不确定区间（如 [0.5, 2.0]，必须是有限闭区间，禁止 [0,∞) 这类空区间）；\n"
        f"③ 每个黑盒给一个最便宜的测量方法（如'从平台公开数据拉取某品类近 90 天成交价分布'）；\n"
        f"④ 如果所有承重黑盒都取最坏值，结论（对现象的解释与均衡驱动方判断）是否翻转；若不翻转，"
        f"说明结论对该不确定性稳健；若翻转，指出哪个黑盒最关键。\n\n"
        f"【问题】\n{question}\n\n"
        f"【283 节点 claim（id [层级; status]: claim）】\n{nodes_block}"
    )
    return prompt


def call_27b(prompt: str) -> dict:
    """调本地 27b。连接失败直接抛异常（上层 exit 1）。返回解析后的响应。"""
    t0 = time.time()
    r = requests.post(BASE, json={
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": MAX_TOKENS,
    }, timeout=1800)
    dt = time.time() - t0
    r.raise_for_status()
    j = r.json()
    ch = j["choices"][0]
    msg = ch.get("message") or {}
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning") or ""
    fr = ch.get("finish_reason")
    usage = j.get("usage") or {}
    print(f"[probe] 27b 返回: {dt:.0f}s, finish_reason={fr}, "
          f"prompt_tokens={usage.get('prompt_tokens')}, completion_tokens={usage.get('completion_tokens')}",
          flush=True)
    return {
        "content": content,
        "reasoning": reasoning,
        "finish_reason": fr,
        "usage": usage,
        "elapsed_s": round(dt, 1),
    }


def check_intervals(text: str) -> tuple:
    """提取形如 [a, b] 的数值区间，判断是否都是有限闭区间（低<高，两端有限）。"""
    pat = re.compile(r"\[\s*(-?\d+(?:\.\d+)?)\s*[,，]\s*(-?\d+(?:\.\d+)?|∞|inf|Infinity)\s*\]")
    found = []
    ok = True
    for m in pat.finditer(text):
        lo = float(m.group(1))
        hi_raw = m.group(2)
        finite = hi_raw not in ("∞", "inf", "Infinity")
        hi = float(hi_raw) if finite else float("inf")
        good = finite and lo < hi
        found.append({"lo": lo, "hi": hi_raw, "good": good})
        if not good:
            ok = False
    return found, ok


def main():
    with open(RUNS) as f:
        d = json.load(f)
    question = d["question"]
    nodes = d["nodes"]
    assert len(nodes) == 283, f"expected 283 nodes, got {len(nodes)}"
    from collections import Counter
    sc = Counter(n.get("status") for n in nodes)
    print(f"[probe] 载入 {len(nodes)} 节点: {dict(sc)}", flush=True)

    prompt = build_prompt(question, nodes)
    print(f"[probe] prompt 长度: {len(prompt)} chars", flush=True)

    try:
        resp = call_27b(prompt)
    except requests.exceptions.ConnectionError as e:
        print(f"[probe] FATAL: 27b 连接失败: {e!r}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"[probe] FATAL: 27b 调用失败: {e!r}", file=sys.stderr)
        sys.exit(1)

    content = resp["content"]
    truncated = resp["finish_reason"] == "length"
    print(f"[probe] content 长度: {len(content)} chars, reasoning 长度: {len(resp['reasoning'])} chars", flush=True)
    if truncated:
        print("[probe] WARNING: finish_reason=length —— 输出被 max_tokens 截断！", flush=True)

    # ── 检查 1: 是否有 §黑盒收口 节 ──
    bb_found = ("§黑盒收口" in content) or ("黑盒收口" in content)

    # ── 检查 2: 列了几个承重黑盒 ──
    # 取黑盒收口节之后的文本（找不到节就全文）
    idx = content.find("黑盒收口")
    tail = content[idx:idx + 8000] if idx >= 0 else content
    n_blackboxes = len(set(re.findall(r"N\d+", tail)))

    # ── 检查 3: 区间是否合理 ──
    intervals, intervals_ok = check_intervals(tail)
    if not intervals:
        # 兜底：全文找
        intervals, intervals_ok = check_intervals(content)

    # ── 检查 4: 最坏值翻转判断是否存在 ──
    flip_kw = ("翻转", "不翻转", "会翻转", "不稳健", "稳健")
    flip_zone = tail if idx >= 0 else content
    flip_hit = any(k in flip_zone for k in flip_kw)

    # ── 落盘 ──
    result = {
        "question": question,
        "prompt": prompt,
        "response": content,
        "blackbox_section_found": bb_found,
        "n_blackboxes": n_blackboxes,
        "intervals_reasonable": intervals_ok,
        "worst_case_flip_assessed": flip_hit,
        "truncated": truncated,
        "finish_reason": resp["finish_reason"],
        "usage": resp["usage"],
        "elapsed_s": resp["elapsed_s"],
        "intervals_found": intervals[:20],
        "checks": {
            "bb_section": bb_found,
            "n_blackboxes": n_blackboxes,
            "intervals": [f"[{i['lo']},{i['hi']}]{'ok' if i['good'] else 'BAD'}" for i in intervals[:20]],
            "flip_assessed": flip_hit,
            "truncated": truncated,
        },
    }
    with open(OUT, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    with open(f"{OUT.replace('.json','')}-raw-{MAX_TOKENS}.json", "w") as f:
        json.dump(resp, f, ensure_ascii=False, indent=1)

    # ── stdout 报告 ──
    _ids = sorted(set(re.findall(r"N\d+", tail)))
    print("\n===== 探针检查结果 =====")
    print(f"1) §黑盒收口 节存在: {bb_found}")
    print(f"2) 承重黑盒数量（节内引用的不同节点 id 数）: {n_blackboxes}")
    print(f"   节内引用的节点 id: {_ids[:30]}")
    print(f"3) 区间合理（有限闭区间, 低<高）: {intervals_ok}  共提取 {len(intervals)} 个区间")
    for i in intervals[:20]:
        mark = "ok" if i["good"] else "BAD"
        print(f"     [{i['lo']}, {i['hi']}] {mark}")
    print(f"4) 最坏值翻转判断存在: {flip_hit}")
    print(f"5) 输出截断 (finish_reason=length): {truncated}  finish_reason={resp['finish_reason']}")
    print(f"\n输出已保存: {OUT}")
    print(f"原始响应(含 reasoning/usage): {OUT.replace('.json','')}-raw-{MAX_TOKENS}.json")


if __name__ == "__main__":
    main()

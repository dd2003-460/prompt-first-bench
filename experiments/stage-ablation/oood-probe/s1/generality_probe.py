"""换题行为探针：通用 prompt 的语义级泄漏检测（词表的补盲层）。

词表(pollution_scan.py)只拦已知强域词；三类漏网它原理上拦不住：
  1. 新域词没收录  2. 同义改写绕开  3. 整段语义泄漏（无单词命中）
本探针换判据：不看 prompt 里写了什么，看 prompt **让 LLM 做什么**——
拿 P1H_INDEX 渲染一道非 T0 题（口红购买），喂本地 27b，
输出里命中 domain-lexicon-t0.txt 的词 = 通用 prompt 把 T0 域带进了别的题。

用法:
  python3 generality_probe.py            # 跑探针, 报告
  python3 generality_probe.py --strict   # 有泄漏则 exit 1 (r9 分层做完后翻)
退出码: 0=无泄漏/报告模式  1=泄漏(strict)  2=LLM 调用失败
"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

LEXICON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts", "domain-lexicon-t0.txt")
# 探针题: 个人决策域(口红), 与 T0(GPU 选型) 零重叠。
# 故意包含"性能/预算/长期"等通用词, 测的是域词汇是否被 prompt 拖出来。
PROBE_QUESTION = (
    "我要为一支 300 元以内的口红做购买决策。请分解这个问题：\n"
    "1. 影响最终满意度的各个因素（质地/显色/持久度/包装/品牌溢价/适用场合等）\n"
    "2. 每个因素在 300 元预算约束下的权衡关系\n"
    "3. 通勤每天用 + 日常百搭这两个约束如何改变各因素权重\n"
    "请给出至少 6 个子节点，每个节点说明它对最终决策的作用机制。"
)


def load_lexicon():
    terms = []
    for line in open(LEXICON, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#"):
            terms.append(line)
    return terms


def render_probe_prompt():
    import prompts
    return prompts.P1H_INDEX.format(
        question=PROBE_QUESTION,
        confirmed_block="（无已确认信息）",
        parents_block="（根节点）",
        start=1,
    )


def run_probe(prompt, timeout_s=120):
    from harness_backend import call_llm
    resp = call_llm(prompt, max_tokens=1500, temperature=0.0, timeout=timeout_s)
    # call_llm 返回 tuple (text, usage_dict)
    if isinstance(resp, tuple):
        return resp[0] or ""
    if isinstance(resp, dict):
        # MTP: reasoning 与 content 共享 max_tokens, 烧满时 content key 可能缺失
        return resp.get("content") or resp.get("text") or ""
    return str(resp)


def scan_leak(text, terms):
    hits = []
    for t in terms:
        if re.search(re.escape(t), text, re.IGNORECASE):
            hits.append(t)
    return hits


def main():
    strict = "--strict" in sys.argv
    terms = load_lexicon()
    prompt = render_probe_prompt()
    out = run_probe(prompt)
    if not out.strip():
        print("[PROBE] LLM 输出为空 — 调用失败, exit 2")
        return 2
    hits = scan_leak(out, terms)
    result = {
        "probe_question": PROBE_QUESTION[:40],
        "output_chars": len(out),
        "leak_hits": hits,
        "clean": not hits,
    }
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generality-probe-last.json")
    json.dump(result, open(out_path, "w"), ensure_ascii=False, indent=2)
    if hits:
        print(f"[PROBE] 泄漏 {len(hits)}/{len(terms)}: {hits}")
        print(f"[PROBE] 通用 prompt 在口红题上拖出了 T0 域词汇 — 词表盲区实锤")
        return 1 if strict else 0
    print(f"[PROBE] 干净: 口红题输出 {len(out)} 字符, 0/{len(terms)} 域词命中")
    return 0


if __name__ == "__main__":
    sys.exit(main())

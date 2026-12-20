"""KB 探针: 3 个 miss 节点的最后一英里测试。

设计: 取 v2 树里 miss 区域的父节点 claim, 让模型"继续分解该节点",
双条件 (无 KB / 注入 domain_kb.md) 各 2 次, 检查输出是否出现锚事实。

锚事实 (机械正则, 零 NLP):
- D_crit: 累积损伤/临界损伤/介电击穿/电迁移/热疲劳/裂纹/D_crit
- GEMV: GEMV/矩阵-向量/向量核/cuBLAS/不走 TC
- 热节流 (对照, v2 已命中 N-5.4): 降频/thermal throttling

判读: KB 条件命中锚事实而基线不中 = 知识获取问题 (KB 可救);
两条件都不中 = 分解角度/能力问题 (KB 救不了, 换方向)。
"""
import json, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "oood-probe", "s1"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))  # ablation_harness.py
from harness_backend import call_llm

PARENTS = {
    "dcrit": "数据中心GPU进入'磨损期'（>24个月）后，失效率遵循威布尔分布（Weibull β>1），起始斜率约为 λ_base 的 1.5 倍，主要驱动因素是长期高温运行与电气应力。",
    "gemv": "在Decode阶段，当Batch_Size=1时，每Token需读取的总数据量为13.5GB（INT4权重）+ 192KB（KV Cache），其算术强度极低，主要受限于HBM/VRAM带宽。",
}
ANCHORS = {
    "dcrit": re.compile(r'(累积损伤|临界损伤|D_crit|介电击穿|电迁移|热疲劳|焊点裂纹|材料退化|损伤累积|TDDB)', re.I),
    "gemv": re.compile(r'(GEMV|矩阵-?向量|向量核|cuBLAS|不走.{0,4}(TC|Tensor)|算术强度.{0,10}(骤降|极低))', re.I),
}
PROMPT = """你在分解一个 GPU 推理成本问题。下面是其中一个节点：

{parent}

请把这个节点继续分解成 3-5 个子事实（每个子事实一句话，尽量具体到物理机制或硬件事实层面，不要停留在统计描述）。
{kb_block}
输出 JSON: {{"nodes": [{{"claim": "..."}}]}}
"""
KB_BLOCK = "\n\n参考以下领域事实速查（可引用也可不用）：\n---\n{kb}\n---\n"

def run(cond, parent_key, seed_note):
    parent = PARENTS[parent_key]
    kb = ""
    if cond == "kb":
        kb = open(os.path.join(os.path.dirname(__file__), "..", "domain_kb.md")).read()
    prompt = PROMPT.format(parent=parent, kb_block=KB_BLOCK.format(kb=kb) if cond == "kb" else "")
    out, _ = call_llm(prompt, max_tokens=3000, temperature=0.7, top_p=0.95)
    return out or ""

def main():
    results = {}
    for pk in PARENTS:
        for cond in ("base", "kb"):
            for trial in (1, 2):
                key = f"{pk}-{cond}-{trial}"
                try:
                    out = run(cond, pk, key)
                except Exception as e:
                    out = f"ERROR: {type(e).__name__}: {e}"
                    print(f"  !! {key} exc: {out}", flush=True)
                m = ANCHORS[pk].search(out)
                results[key] = {"hit": bool(m), "match": m.group(0) if m else None, "out_len": len(out)}
                print(f"[{key}] anchor={'HIT '+str(m.group(0)) if m else 'miss'} len={len(out)}", flush=True)
    json.dump(results, open(os.path.join(os.path.dirname(__file__), "kb-probe-results.json"), "w"), ensure_ascii=False, indent=1)
    # 汇总
    for pk in PARENTS:
        b = sum(results[f"{pk}-base-{t}"]["hit"] for t in (1,2))
        k = sum(results[f"{pk}-kb-{t}"]["hit"] for t in (1,2))
        print(f"\n{pk}: base {b}/2  kb {k}/2")

if __name__ == "__main__":
    main()

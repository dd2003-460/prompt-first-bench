"""KB 泄露分离探针: 2x2 设计，分离"抄答案" vs "框架+机制"。

背景: domain_kb.md 是看着 gold 写的(答案级), 之前 2/2 命中分不清是抄答案还是机制有效。
本探针 4 条件对照:
- base:      无 KB
- framework: 框架级 KB (kb_framework.md, 只给方向不给答案)
- full:      答案级 KB (domain_kb.md)
- force:     答案级 KB + 强制消费指令

判读:
- base vs framework: 框架提示的独立价值
- framework vs full: 答案级信息的额外价值 (= 泄露成分)
- full vs force:     强制消费的独立价值
关键问题: framework 能否逼近 full?
  能  → 模型有参数化知识, KB 只需框架级 (可泛化, 无泄露)
  不能 → 模型缺具体答案, KB 必须答案级 (oracle 泄露无法避免, 只能当上限探针)
"""
import json, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "oood-probe", "s1"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from harness_backend import call_llm

HERE = os.path.dirname(os.path.abspath(__file__))
KB_FULL = open(os.path.join(HERE, "..", "domain_kb.md")).read()
KB_FRAMEWORK = open(os.path.join(HERE, "..", "kb_framework.md")).read()

PARENTS = {
    "dcrit": "数据中心GPU进入'磨损期'（>24个月）后，失效率遵循威布尔分布（Weibull β>1），起始斜率约为 λ_base 的 1.5 倍，主要驱动因素是长期高温运行与电气应力。",
    "gemv": "在Decode阶段，当Batch_Size=1时，每Token需读取的总数据量为13.5GB（INT4权重）+ 192KB（KV Cache），其算术强度极低，主要受限于HBM/VRAM带宽。",
}
# 精确锚点 (答案级事实, 不是子机制)
ANCHORS = {
    "dcrit": re.compile(r'(临界损伤|D_crit|D_\{?crit\}?|损伤.{0,6}(阈值|累积|达到|饱和)|累积损伤.{0,8}(模型|D\(|≥|大于))', re.I),
    "gemv": re.compile(r'(GEMV|矩阵-?向量|向量核|cuBLAS|CUDA 向量|不走.{0,4}(TC|Tensor))', re.I),
}
FORCE_INSTR = "\n\n【强制】生成每个子事实前，先逐条对照上方参考事实，凡与本节点相关的必须引用并展开，不允许只凭记忆生成。"

BASE_PROMPT = """你在分解一个 GPU 推理成本问题。下面是其中一个节点：

{parent}

请把这个节点继续分解成 3-5 个子事实（每个子事实一句话，尽量具体到物理机制或硬件事实层面，不要停留在统计描述）。
{kb_block}
输出 JSON: {{"nodes": [{{"claim": "..."}}]}}
"""

def make_prompt(cond, parent):
    if cond == "base":
        return BASE_PROMPT.format(parent=parent, kb_block="")
    if cond == "framework":
        return BASE_PROMPT.format(parent=parent,
            kb_block="\n\n参考以下领域框架提示（方向性，不含具体数值/公式）：\n---\n" + KB_FRAMEWORK + "\n---\n")
    if cond == "full":
        return BASE_PROMPT.format(parent=parent,
            kb_block="\n\n参考以下领域事实速查：\n---\n" + KB_FULL + "\n---\n")
    if cond == "force":
        return BASE_PROMPT.format(parent=parent,
            kb_block="\n\n参考以下领域事实速查：\n---\n" + KB_FULL + "\n---\n" + FORCE_INSTR)
    raise ValueError(cond)

def run(cond, pk):
    out, _ = call_llm(make_prompt(cond, PARENTS[pk]), max_tokens=3000, temperature=0.7, top_p=0.95)
    return out or ""

def main():
    conds = ["base", "framework", "full", "force"]
    results = {}
    for pk in PARENTS:
        for cond in conds:
            for tr in (1, 2):
                key = f"{pk}-{cond}-{tr}"
                try:
                    out = run(cond, pk)
                except Exception as e:
                    out = f"ERROR: {type(e).__name__}: {e}"
                    print(f"  !! {key} exc: {out}", flush=True)
                m = ANCHORS[pk].search(out)
                results[key] = {"hit": bool(m), "match": m.group(0) if m else None, "out_len": len(out)}
                print(f"[{key}] {'HIT '+str(m.group(0)) if m else 'miss'} len={len(out)}", flush=True)
    print("\n=== 汇总 (hit/2) ===")
    print(f"{'parent':8} " + " ".join(f"{c:>11}" for c in conds))
    for pk in PARENTS:
        row = []
        for cond in conds:
            h = sum(results[f"{pk}-{cond}-{t}"]["hit"] for t in (1, 2))
            row.append(f"{h}/2".rjust(11))
        print(f"{pk:8} " + " ".join(row))
    json.dump(results, open(os.path.join(HERE, "kb-leak-probe-results.json"), "w"), ensure_ascii=False, indent=1)
    print("\nsaved → kb-leak-probe-results.json")

if __name__ == "__main__":
    main()

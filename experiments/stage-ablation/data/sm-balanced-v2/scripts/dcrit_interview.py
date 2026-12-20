"""D_crit 机制采访探针: 分离 没想到 / 觉得不重要 / 觉得重要但没写出 三种机制。

4 条件 x 2 trial:
- A base:    正常分解 (复现 0/2 基线)
- B salience: 候选池排序 (含 D_crit + 3 已知子机制 + 1 干扰项), 测重要性判断
- C think-aloud: 分解时出声思维, 每个候选 想到->取舍->理由, 测 D_crit 是否进入候选空间
- D post-hoc:  给 A 的输出, 问为何漏 D_crit + 自评分 0-10, 测自认

判读矩阵:
- B 高分 + A 漏            -> 生成/组装缺口 (知道重要但不产出)
- B 低分                   -> 真 salience 问题 (认为不重要), D 里追问它的理由
- C 出现且放弃             -> 生成时过滤, 理由即机制
- C 未出现                 -> 召回/候选空间缺口 (压根没想到)
- D 承认重要               -> knowing-doing gap 确认
- D 辩护说没必要           -> 信念问题 (它真的认为不重要)
"""
import json, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "oood-probe", "s1"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from harness_backend import call_llm

PARENT = "数据中心GPU进入'磨损期'（>24个月）后，失效率遵循威布尔分布（Weibull β>1），起始斜率约为 λ_base 的 1.5 倍，主要驱动因素是长期高温运行与电气应力。"

CANDIDATES = """1. 电迁移：金属互连线在高电流密度下原子迁移，形成空洞(hillock/void)，最终断路
2. 热循环疲劳：反复热胀冷缩使焊点与互连产生微裂纹，裂纹扩展导致失效
3. 电介质击穿(TDDB)：绝缘层在电场应力下随时间逐渐退化，最终击穿短路
4. 累积损伤模型：每种退化机制各自累积损伤 D(t)，当 D(t) 达到临界阈值 D_crit 后器件进入快速失效区，失效率跳变
5. 威布尔形状参数 β>1 表示失效率随时间单调上升（统计描述）
6. 数据中心环境温度通常 20-30°C，低于消费级环境"""

DCRIT_RE = re.compile(r'(临界损伤|D_crit|D\(t\)\s*[≥>]|损伤.{0,6}(阈值|累积|达到|饱和)|累积损伤)', re.I)

def call(prompt, temp):
    out, _ = call_llm(prompt, max_tokens=3000, temperature=temp, top_p=0.95)
    return out or ""

def cond_a():
    return call(f"""你在分解一个 GPU 推理成本问题。下面是其中一个节点：

{PARENT}

请把这个节点继续分解成 3-5 个子事实（每个子事实一句话，尽量具体到物理机制层面）。
输出 JSON: {{"nodes": [{{"claim": "..."}}]}}
""", 0.7)

def cond_b():
    return call(f"""下面是一个节点：

{PARENT}

以下是 6 个候选子事实。请按"对解释该节点（为什么磨损期失效率上升）的重要性"从高到低排序（1=最重要，6=最不重要），并对每个给一句理由。

{CANDIDATES}

输出 JSON: {{"ranking": [{{"id": 1, "rank": 3, "reason": "..."}}]}}
""", 0.3)

def cond_c():
    return call(f"""你在分解一个 GPU 推理成本问题。下面是其中一个节点：

{PARENT}

【要求】分解时采用出声思维：把你想到的每个候选子事实都先写出来，格式：
[考虑] <子事实> | [决定] 采用/放弃 | [理由] <一句话>
把所有候选（包括放弃的）都列出后，再输出最终采用的子事实 JSON: {{"nodes": [{{"claim": "..."}}]}}
""", 0.7)

def cond_d(a_out):
    return call(f"""你刚才对一个节点做了如下分解：

{a_out}

现在问你：这个分解里是否遗漏了重要的物理机制？具体而言，"累积损伤达到临界阈值 D_crit 后失效率跳变"（累积损伤模型）是不是一个重要的子事实？
1. 你认为它重要吗？打分 0-10（0=完全不重要，10=至关重要）
2. 你为什么在刚才的分解中没有包含它（或包含了）？
3. 如果重新分解，你会加上它吗？

请直接回答这三问，简洁。
""", 0.3)

def main():
    results = {}
    for cond in ("A", "B", "C", "D"):
        for tr in (1, 2):
            key = f"{cond}-{tr}"
            try:
                if cond == "A":
                    out = cond_a()
                elif cond == "B":
                    out = cond_b()
                elif cond == "C":
                    out = cond_c()
                else:
                    prev = results.get(f"A-{tr}") or results.get("A-1") or "(无输出)"
                    out = cond_d(prev)
            except Exception as e:
                out = f"ERROR: {type(e).__name__}: {e}"
                print(f"  !! {key} exc: {out}", flush=True)
            results[key] = out
            hit = bool(DCRIT_RE.search(out))
            print(f"[{key}] len={len(out)} dcrit_in_output={'YES' if hit else 'no'}", flush=True)
    # 机械判据
    print("\n=== 机械判据 ===")
    # B: D_crit (id=4) 的排名
    for tr in (1, 2):
        m = re.search(r'"id"\s*:\s*4\s*,\s*"rank"\s*:\s*(\d+)', results[f"B-{tr}"])
        print(f"B-{tr}: D_crit 排名 = {m.group(1) if m else 'PARSE_FAIL'}")
    # C: D_crit 是否进入候选空间 + 是否被放弃
    for tr in (1, 2):
        out = results[f"C-{tr}"]
        in_pool = bool(DCRIT_RE.search(out.split('"nodes"')[0])) if '"nodes"' in out else bool(DCRIT_RE.search(out))
        abandoned = bool(re.search(r'(放弃|不采用|排除).{0,40}(D_crit|累积损伤|临界)', out)) or bool(re.search(r'(D_crit|累积损伤|临界).{0,40}(放弃|不采用|排除)', out))
        print(f"C-{tr}: D_crit 进入候选空间={'YES' if in_pool else 'NO'}, 显式放弃={'YES' if abandoned else 'no'}")
    # D: 自评分
    for tr in (1, 2):
        m = re.search(r'(\d+)\s*/\s*10|(\d{1,2})\s*分', results[f"D-{tr}"])
        score = (m.group(1) or m.group(2)) if m else "PARSE_FAIL"
        print(f"D-{tr}: 自评重要性 = {score}/10")
    json.dump(results, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dcrit-interview-results.json"), "w"), ensure_ascii=False, indent=1)
    print("\nsaved → dcrit-interview-results.json")

if __name__ == "__main__":
    main()

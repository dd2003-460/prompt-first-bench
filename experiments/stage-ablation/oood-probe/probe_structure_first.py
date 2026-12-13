"""结构优先探针 (2026-12-13): 单轮 LLM 调用, 引导 T0 题做纯结构分解。
D 指令: 任务做太大了——先结构, 公式出来后机械遍历参数即可。
探针目的: 看 27b 在"结构优先"prompt 引导下, 能否产出
  ① 无裸数值的公式树 (gold 风格: formula + vars, 参数挂叶子变量)
  ② 独立的参数表 (symbol -> 来源: 题面给定/先验/待检索)
用法: python probe_structure_first.py
输出: probe_structure_first-out.json + stdout 摘要
"""
import json, os, time, urllib.request

AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = f"{AB}/oood-probe/s1"
import sys
sys.path.insert(0, S1)
import config  # LLM_URL / LLM_MODEL

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()

PROMPT = """你是严谨的研究员。下面是待解问题。

【任务定义（关键）】本题只做**结构分解**，不做参数求解。
产出两样东西，严格分离：
1. 一棵公式树：每个节点是一个等式或不等式（量 = 表达式），公式里只允许出现
   符号变量（如 BW_card, price_card, p_success），**禁止出现具体硬件型号和
   具体数值**（"80GB""H100""700W"这类内容一律不许进树）。
   硬件候选只允许以一个集合变量 C = {候选硬件} 出现，比较在符号层做
   （argmin over c ∈ C）。
2. 一张参数表：树里用到的每个自由变量一行，给出：符号、物理含义、单位、
   来源（题面给定 / 先验估算 / 待检索）。参数表是后续机械遍历的对象，
   本阶段不填具体值（题面给定的除外）。

【结构要求】
- 根节点 = 最终目标量（每任务成本的符号表达式）
- 逐层因子分解，每层兄弟因子正交（无共享物理量、可独立变化）
- 叶子 = 自由变量（进参数表）或题面给定的常数
- 约束（如解码速度下限）作为符号不等式节点挂在相应分支
- 深度判据：一个领域专家看到该节点会不会说"还差一层"？会→继续拆
- 反参数展开：把同一公式套到 N 个硬件实例上不算深度（那是参数遍历，
  由机械层做，不进树）

【输出格式】只输出 JSON：
{{"tree": [{{"id": "N0", "parent": null, "formula": "c_pass = ...", "vars": [...], "note": "..."}}, ...],
 "params": [{{"symbol": "...", "meaning": "...", "unit": "...", "source": "given|prior|search"}}],
 "constraints": ["...符号不等式..."]}}

【问题】
{q}
"""

def call_llm(messages, max_tokens=8000, temperature=0.2):
    body = json.dumps({"model": config.LLM_MODEL, "messages": messages,
                       "max_tokens": max_tokens, "temperature": temperature,
                       "stream": False}).encode()
    req = urllib.request.Request(config.LLM_URL, data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=900) as r:
        data = json.loads(r.read())
    dt = time.time() - t0
    return data["choices"][0]["message"]["content"], dt

def extract_json(text):
    # 容错: 剥 markdown 围栏, 取第一个完整 JSON 对象
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1]
        if "```" in t:
            t = t.rsplit("```", 1)[0]
    try:
        return json.loads(t)
    except Exception:
        i, j = t.find("{"), t.rfind("}")
        return json.loads(t[i:j+1])

if __name__ == "__main__":
    out_fp = f"{S1}/../probe_structure_first-out.json"
    content, dt = call_llm([{"role": "user", "content": PROMPT.format(q=q)}])
    try:
        parsed = extract_json(content)
        ok = True
    except Exception as e:
        parsed, ok = {"parse_error": str(e)}, False
    n_tree = len(parsed.get("tree", [])) if ok else 0
    n_params = len(parsed.get("params", [])) if ok else 0
    # 泄漏检测: 树里是否出现具体硬件型号/数值
    import re
    leak = []
    if ok:
        blob = json.dumps(parsed.get("tree", []), ensure_ascii=False)
        for m in re.findall(r"H100|A100|H200|B200|L40S|MI250X|V100|4090|3090|\d+GB|\d+W\b", blob):
            leak.append(m)
    summary = {"wall_sec": round(dt, 1), "parsed": ok, "n_tree": n_tree,
               "n_params": n_params, "n_constraints": len(parsed.get("constraints", [])) if ok else 0,
               "leak_in_tree": sorted(set(leak))[:20], "n_leak": len(leak)}
    print(json.dumps(summary, ensure_ascii=False))
    json.dump({"summary": summary, "raw": content, "parsed": parsed},
              open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[saved] {out_fp}")

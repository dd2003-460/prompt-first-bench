#!/usr/bin/env python3
"""toy-decomp: 最小玩具模型 —— 定义→分解→想反例→gate(正交+反例完备)
无补丁、无状态机、无检索。单次 LLM 调用 = 一步。
用法: python3 toy_decomp.py [题面]
"""
import json, sys, urllib.request

API = "http://127.0.0.1:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
MAX_ROUNDS = 3  # 反例轮数上限（玩具够用）

def llm(system, user, max_tokens=4000, retries=2):
    # 27b MTP: reasoning 与 content 共享 max_tokens, 烧满时 content key 被省略(None)
    # → 加大预算 + None 防御重试
    for attempt in range(retries + 1):
        body = json.dumps({
            "model": MODEL,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "temperature": 0.3,
            "max_tokens": max_tokens + 2000 * attempt,
        }).encode()
        req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            d = json.loads(r.read())
        msg = d["choices"][0]["message"]
        c = msg.get("content")
        if c is None:
            print(f"    [retry {attempt+1}] content=None (reasoning 烧满), 加大 max_tokens")
            continue
        return c.strip()
    raise RuntimeError("content 持续为 None")

def parse_json(text):
    """容错解析: 剥 markdown 围栏 + 找第一个 { 到最后一个 }"""
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1]
        t = t.rsplit("```", 1)[0]
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j <= i:
        raise ValueError(f"no JSON in: {text[:200]}")
    return json.loads(t[i:j+1])

# ---------- 步骤 1: 找定义 ----------
SYS_DEF = "你是严谨的分析师。只输出 JSON，不要其他文字。"
P_DEF = """题目: {q}

任务: 给这道题的"目标量"下定义。
- 目标量: 这道题最终要回答的是什么(一个可比较的量)
- 定义: 一句话精确定义, 含单位或比较基准
- 输入: 计算/回答它需要哪些已知条件(列出)
输出 JSON: {{"target": "...", "definition": "...", "inputs": ["...", "..."]}}"""

# ---------- 步骤 2: 分解 ----------
P_DECOMP = """题目: {q}
目标量定义: {definition}
已知条件: {inputs}

任务: 把目标量分解成正交的子维度。
正交 = 两个子维度不共享底层物理量, 且可独立变化。
每个子维度给:
- name: 短名
- definition: 一句话定义(含单位)
- formula_or_method: 怎么算/怎么查(机械可执行的描述)
输出 JSON: {{"dims": [{{"name":"...","definition":"...","formula_or_method":"..."}}]}}
要求: 3-7 个, 两两正交, 合起来能重构目标量。"""

# ---------- 步骤 3: 想反例 ----------
P_COUNTER = """题目: {q}
目标量: {target}
当前分解:
{tree}

任务: 想反例。问自己:
1. 哪个真实场景下, 按这个分解算出来的答案会错? (遗漏了什么维度?)
2. 哪个子维度在某种条件下失效或需要修正?
3. 有没有被合并在一起但其实独立的因素?
每个反例给:
- counterexample: 具体场景(不是抽象描述)
- missing_dim: 它暴露了哪个缺失/需拆分的维度
- severity: high(答案方向会错) / low(精度受影响)
如果确实想不出新反例, 输出 {{"found": false}}
否则输出: {{"found": true, "counterexamples": [{{"counterexample":"...","missing_dim":"...","severity":"..."}}]}}
注意: 只报新反例, 不要重复已列出的维度。"""

# ---------- gate: 正交检查 (LLM 判, 机械格式) ----------
P_GATE = """以下是分解出的子维度:
{dims}

任务: 两两检查正交性。
正交判据: ① 不共享底层物理量 ② 可独立变化
对每一对, 判: ok / conflict(说明共享了什么)
输出 JSON: {{"pairs": [{{"a":"...","b":"...","verdict":"ok|conflict","reason":"..."}}], "all_ok": true/false}}"""

def main():
    q = sys.argv[1] if len(sys.argv) > 1 else "给 27B 模型做推理部署, 选一张 GPU 卡, 性价比最高的是哪张?"
    print(f"== 题面: {q}\n")

    # 1 定义
    print("[1] 找定义 ...")
    d = parse_json(llm(SYS_DEF, P_DEF.format(q=q)))
    print(f"    目标量: {d['target']}")
    print(f"    定义: {d['definition']}")
    print(f"    输入: {'; '.join(d['inputs'])}\n")

    # 2 分解
    print("[2] 分解 ...")
    dims = parse_json(llm(SYS_DEF, P_DECOMP.format(
        q=q, definition=d["definition"], inputs="; ".join(d["inputs"]))))["dims"]
    for x in dims:
        print(f"    - {x['name']}: {x['definition']}")

    # gate 正交
    print("\n[gate] 正交检查 ...")
    g = parse_json(llm(SYS_DEF, P_GATE.format(
        dims=json.dumps(dims, ensure_ascii=False, indent=1))))
    conflicts = [p for p in g["pairs"] if p["verdict"] == "conflict"]
    for p in conflicts:
        print(f"    CONFLICT: {p['a']} × {p['b']}: {p['reason']}")
    if not conflicts:
        print(f"    全过 ({len(g['pairs'])} 对)")

    # 3 反例循环
    tree = {"target": d["target"], "dims": dims}
    for rnd in range(1, MAX_ROUNDS + 1):
        print(f"\n[3.{rnd}] 想反例 (round {rnd}) ...")
        c = parse_json(llm(SYS_DEF, P_COUNTER.format(
            q=q, target=d["target"],
            tree=json.dumps(tree, ensure_ascii=False, indent=1))))
        if not c.get("found"):
            print("    无新反例 → 完备, 停")
            break
        for ce in c["counterexamples"]:
            mark = "!!" if ce.get("severity") == "high" else "  "
            print(f"    {mark} {ce['counterexample']}")
            print(f"       暴露维度: {ce['missing_dim']}")
            tree.setdefault("counterexamples", []).append(ce)
    else:
        print(f"\n    达到 {MAX_ROUNDS} 轮上限, 停(玩具截断)")

    out = {"question": q, "definition": d, "dims": dims,
           "gate": g, "counterexamples": tree.get("counterexamples", [])}
    path = "/Users/a1-6/Desktop/workspace/pfb/experiments/toy-decomp/out.json"
    with open(path, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n== 落盘 {path}")
    print(f"   dims={len(dims)} conflicts={len(conflicts)} counterexamples={len(tree.get('counterexamples', []))}")

if __name__ == "__main__":
    main()

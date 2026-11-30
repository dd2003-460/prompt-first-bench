"""R5c contradiction-triggered rework agent: 用预测-实测矛盾触发模型枚举诊断维度（后处理臂）。

输入: T0 基线 run JSON; 输出: augmented run JSON (arm='sm_t0_r5c')。
逻辑（任务书 R5c, 预注册于 G-think-mechanism/oood-general-probe/decomposition.md R5c 节）:
 1. 候选父节点 = level=='L3' 且 claim 含数值+单位（GB/s、GB、TB/s、tokens/s、
    token/s、% 之一, 单位前须有数字）的节点——有数值预测才能制造预测-实测矛盾。
    若无此类节点则退回全部 L3。
 2. 对每个候选父节点构造矛盾注入 prompt 调本地 vLLM（temperature=0, max_tokens=2000,
    每父节点最多 2 次调用, enable_thinking=False）枚举诊断维度；
    容错解析：剥 markdown fence 抓第一个完整 JSON 对象（同 r5a_rework_agent.py parse_json_obj）。
 3. 预算: 总新增节点 ≤15（超出截断）；新节点 level='L4',
    id = 父节点 id + '.' + 序号（跳过已用 id）, claim=维度 claim,
    source='r5c-agent', status='pending', edge_type='cartesian',
    parent_ids=[父节点 id], evidence=why_diagnostic
 4. 合并: 新节点 append 到 nodes, n_nodes 更新, arm='sm_t0_r5c', 其余顶层字段不变

注意: 该 vLLM 模型默认开启 thinking 模式——content=null、reasoning 吃掉全部
max_tokens，永远拿不到 JSON（2026-11-30 实测）。故 payload 必须带
enable_thinking=False。

用法: python3 r5c_rework_contradiction.py <baseline.json> <output.json>
"""
import sys, json, re, time, urllib.request

URL = "http://localhost:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
MAX_TOTAL_NEW = 15
MAX_CALLS_PER_PARENT = 2

# 数值+单位: 单位前须有数字（允许小数/千分位逗号）, 单位按特异性排序
NUM_UNIT_RE = re.compile(r"\d[\d,]*(?:\.\d+)?\s*(?:GB/s|TB/s|tokens/s|token/s|GB|%)")


def call_llm(prompt):
    payload = json.dumps({
        "model": MODEL, "temperature": 0, "max_tokens": 2000,
        "enable_thinking": False,  # 关 thinking 模式，否则 content=null
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(URL, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        data = json.loads(r.read())
    return data["choices"][0]["message"]["content"] or ""


def parse_json_obj(txt):
    """容错: 剥 markdown fence / 前后杂文, 抓第一个完整 JSON 对象（同 r5a）。"""
    m = re.search(r"\{.*\}", txt, re.S)
    return json.loads(m.group(0) if m else txt)


def select_candidates(nodes):
    """L3 且 claim 含数值+单位的节点; 无则退回全部 L3。保持节点原序。"""
    cands = [n for n in nodes if n["level"] == "L3" and NUM_UNIT_RE.search(n["claim"])]
    if not cands:
        cands = [n for n in nodes if n["level"] == "L3"]
    return cands


def numeric_part(claim):
    """claim 中第一个数值+单位片段, 作为'预测值'; 找不到则用 claim 本身。"""
    m = NUM_UNIT_RE.search(claim)
    return m.group(0) if m else claim


def build_prompt(claim, evidence):
    ev = evidence if evidence else claim
    pred = numeric_part(claim)
    return f"""这是 GPU LLM 推理成本分解树中的一个节点。该节点的预测值与实测值出现显著矛盾：预测值 = {pred}，但实测中该工作负载的实际有效吞吐/带宽只有预测的约 50%（即预测低估了实际损耗约一倍）。
作为硬件工程师，请枚举为诊断这个矛盾应该测量的独立维度（维度 = 可用 profiler 测量的物理/工程量，彼此正交，测完能定位损耗来源）。宁缺毋滥: 只列你确信有诊断价值的，最多 5 个。每个给一句话理由（为什么测它能区分损耗原因）。输出 JSON: {{"diagnostic_dimensions": [{{"claim": "...", "why_diagnostic": "..."}}]}}。若认为无需额外测量, 输出空数组。

【父节点 claim】
{claim}

【父节点 evidence】
{ev}"""


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    base_fp, out_fp = sys.argv[1], sys.argv[2]
    run = json.load(open(base_fp))
    nodes = run["nodes"]
    existing_ids = {n["id"] for n in nodes}
    cands = select_candidates(nodes)
    print(f"[r5c] baseline={base_fp} n_nodes={run['n_nodes']} "
          f"候选父节点={len(cands)} {[c['id'] for c in cands]}", flush=True)

    new_nodes = []
    for p in cands:
        if len(new_nodes) >= MAX_TOTAL_NEW:
            break
        pc = p["claim"]
        pe = p.get("evidence") or ""
        dims = None
        for attempt in range(1, MAX_CALLS_PER_PARENT + 1):
            try:
                txt = call_llm(build_prompt(pc, pe))
                obj = parse_json_obj(txt)
                dims = obj.get("diagnostic_dimensions", [])
                if not isinstance(dims, list):
                    dims = []
                break
            except Exception as e:
                print(f"  [r5c] {p['id']} 第{attempt}次调用失败: {e}", flush=True)
                time.sleep(3 * attempt)
        if dims is None:
            print(f"  [r5c] {p['id']} 跳过（{MAX_CALLS_PER_PARENT} 次调用均失败）", flush=True)
            continue
        n_before = sum(1 for nn in new_nodes if nn["parent_ids"][0] == p["id"])
        seq = 0
        for s in dims[:5]:
            if len(new_nodes) >= MAX_TOTAL_NEW:
                break
            claim = str(s.get("claim", "")).strip()
            if not claim:
                continue
            seq += 1
            while f"{p['id']}.{seq}" in existing_ids:
                seq += 1
            nid = f"{p['id']}.{seq}"
            existing_ids.add(nid)
            new_nodes.append({
                "id": nid, "claim": claim, "level": "L4", "source": "r5c-agent",
                "status": "pending", "edge_type": "cartesian",
                "parent_ids": [p["id"]], "evidence": str(s.get("why_diagnostic", "")),
            })
        n_after = sum(1 for nn in new_nodes if nn["parent_ids"][0] == p["id"])
        print(f"  [r5c] {p['id']}: LLM 返回 {len(dims)} 个诊断维度, 新增 {n_after - n_before}", flush=True)

    nodes.extend(new_nodes)
    run["nodes"] = nodes
    run["n_nodes"] = len(nodes)
    run["arm"] = "sm_t0_r5c"
    json.dump(run, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[r5c] 写出 {out_fp}: 新增 {len(new_nodes)} 节点 (总 {len(nodes)})", flush=True)
    for nn in new_nodes:
        print(f"  + {nn['id']} (parent {nn['parent_ids'][0]}): {nn['claim']}", flush=True)


if __name__ == "__main__":
    main()

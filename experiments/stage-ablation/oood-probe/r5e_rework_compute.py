"""R5e compute-side contradiction-triggered rework agent: 用算力侧预测-实测矛盾触发模型枚举诊断维度（后处理臂）。

输入: T0 基线 run JSON; 输出: augmented run JSON (arm='sm_t0_r5e')。
克隆自 r5c_rework_contradiction.py（带宽侧版）, 仅改两处:
 1. 候选父节点 = level ∈ {'L2','L3'} 且 claim 匹配算力侧数值特征
    (TFLOP|GFLOP|FLOPS|MFU|算力|计算能力, 大小写不敏感) 且 claim 含阿拉伯数字。
    若无此类节点则退回全部 L3。
 2. 矛盾注入 prompt 模板改为计算侧（TFLOPS/MFU 预测高估 ~50%）。
其余（LLM 调用配置 temperature=0/max_tokens=2000/enable_thinking=False,
每父节点最多 2 次调用, JSON 容错解析, 预算 ≤15, 合并逻辑）与 r5c 相同。

用法: python3 r5e_rework_compute.py <baseline.json> <output.json>
"""
import sys, json, re, time, urllib.request

URL = "http://localhost:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
MAX_TOTAL_NEW = 15
MAX_CALLS_PER_PARENT = 2

# 算力侧数值特征: 算力关键词 + 阿拉伯数字
COMPUTE_RE = re.compile(r"(TFLOP|GFLOP|FLOPS|MFU|算力|计算能力)", re.IGNORECASE)
DIGIT_RE = re.compile(r"\d")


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
    """L2/L3 且 claim 匹配算力侧特征且含阿拉伯数字; 无则退回全部 L3。保持节点原序。"""
    cands = [n for n in nodes
             if n["level"] in ("L2", "L3")
             and COMPUTE_RE.search(n["claim"]) and DIGIT_RE.search(n["claim"])]
    if not cands:
        cands = [n for n in nodes if n["level"] == "L3"]
    return cands


def build_prompt(claim, evidence):
    ev = evidence if evidence else claim
    return f"""这是 GPU LLM 推理成本分解树中的一个节点。该节点的预测值与实测值出现显著矛盾：预测的计算利用率（TFLOPS/MFU）比实测高约 50%（即预测高估了算力效率，实际矩阵乘效率远低于预期）。
作为硬件工程师，请枚举为诊断这个矛盾应该测量的独立维度（维度 = 可用 profiler 如 NCU 测量的物理/工程量，彼此正交，测完能定位效率损耗来源）。宁缺毋滥: 只列你确信有诊断价值的，最多 5 个。每个给一句话理由（为什么测它能区分效率损耗原因）。输出 JSON: {{"diagnostic_dimensions": [{{"claim": "...", "why_diagnostic": "..."}}]}}。若认为无需额外测量, 输出空数组。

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
    print(f"[r5e] baseline={base_fp} n_nodes={run['n_nodes']} "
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
                print(f"  [r5e] {p['id']} 第{attempt}次调用失败: {e}", flush=True)
                time.sleep(3 * attempt)
        if dims is None:
            print(f"  [r5e] {p['id']} 跳过（{MAX_CALLS_PER_PARENT} 次调用均失败）", flush=True)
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
                "id": nid, "claim": claim, "level": "L4", "source": "r5e-agent",
                "status": "pending", "edge_type": "cartesian",
                "parent_ids": [p["id"]], "evidence": str(s.get("why_diagnostic", "")),
            })
        n_after = sum(1 for nn in new_nodes if nn["parent_ids"][0] == p["id"])
        print(f"  [r5e] {p['id']}: LLM 返回 {len(dims)} 个诊断维度, 新增 {n_after - n_before}", flush=True)

    nodes.extend(new_nodes)
    run["nodes"] = nodes
    run["n_nodes"] = len(nodes)
    run["arm"] = "sm_t0_r5e"
    json.dump(run, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[r5e] 写出 {out_fp}: 新增 {len(new_nodes)} 节点 (总 {len(nodes)})", flush=True)
    for nn in new_nodes:
        print(f"  + {nn['id']} (parent {nn['parent_ids'][0]}): {nn['claim']}", flush=True)


if __name__ == "__main__":
    main()

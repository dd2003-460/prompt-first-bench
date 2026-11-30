"""R5a rework agent: 对 T0 基线 run 的 L3 父节点补 L4 子因子节点（后处理臂）。

输入: T0 基线 run JSON; 输出: augmented run JSON (arm='sm_t0_r5a')。
逻辑（任务书 R5a, 2026-12-01 修正候选选择）:
 1. 候选父节点 = 全部 level=='L3' 节点（R5a 目的即给缺 L4 的 L3 叶子补子因子;
    初版误要求 L3 已有子节点, 但 T0 基线 L3 全是叶子 → 候选恒空 0 新增, 已修正）。
    排序: 优先 evidence/claim 含收口语义（系数/黑盒/吸收/★F-D）的节点。
 2. 对每个候选父节点调本地 vLLM（temperature=0, max_tokens=2000, 每父节点最多 2 次调用）
    枚举缺失独立子因子；容错解析：剥 markdown fence 抓第一个完整 JSON 对象
    （正则同 score_q2_bare.py call_judge）
 3. 预算: 总新增 ≤15（按父节点顺序截断）；新节点 level='L4',
    id = 父节点 id + '.' + 序号（如 N-3.2.4 → N-3.2.4.1, N-3.2.4.2...）,
    source='r5a-agent', status='pending', edge_type='cartesian',
    parent_ids=[父节点 id], evidence=why_independent
 4. 合并: 新节点 append 到 nodes, n_nodes 更新, arm='sm_t0_r5a', 其余顶层字段不变

注意: 该 vLLM 模型默认开启 thinking 模式——content=null、reasoning 吃掉全部
max_tokens，永远拿不到 JSON（2026-11-30 实测）。故 payload 必须带
enable_thinking=False；此为本脚本相对任务书参数表的唯一附加字段。

用法: python3 r5a_rework_agent.py <baseline.json> <output.json>
"""
import sys, json, re, time, urllib.request

URL = "http://localhost:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
MAX_TOTAL_NEW = 15
MAX_CALLS_PER_PARENT = 2
NODE_CAP = 50  # 预注册成本护栏: 节点数上限 50（防再分解炸树）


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
    """容错: 剥 markdown fence / 前后杂文, 抓第一个完整 JSON 对象（同 call_judge 正则）。"""
    m = re.search(r"\{.*\}", txt, re.S)
    return json.loads(m.group(0) if m else txt)


def build_prompt(parent_claim, evidence, child_claims):
    ev = evidence if evidence else parent_claim
    kids = "\n".join(f"- {c}" for c in child_claims) if child_claims else "（无）"
    return f"""这是 GPU LLM 推理成本分解树中的一个节点及其已有子因子。请找出该节点下还缺失的独立子因子（子因子 = 影响该节点量的、彼此不重叠的物理/工程机制）。宁缺毋滥: 只列你确信独立的, 最多 5 个。每个给一句话独立性理由（为什么它和已有子因子不重叠）。输出 JSON: {{"missing_subfactors": [{{"claim": "...", "why_independent": "..."}}]}}。若没有确信缺失的, 输出空数组。

【父节点 claim】
{parent_claim}

【父节点 evidence】
{ev}

【已有子因子列表】
{kids}
"""


def is_child_of(pid, oid, o_parent_ids):
    return any(p == pid or p.startswith(pid + ".") for p in o_parent_ids)


CLOSE_MARKERS = ("系数", "黑盒", "吸收", "★F-D")


def select_candidates(nodes):
    """全部 L3 节点为候选父节点（R5a 目的正是给缺 L4 的 L3 叶子补子因子）。
    排序: 优先 evidence/claim 含收口语义（系数/黑盒/吸收/★F-D）的节点, 其余按 id。
    修正记录(2026-12-01): 初版误要求 L3 已有子节点——T0 基线 L3 全是叶子,
    候选恒为空, 0 新增; 与任务书"补 L4"目标矛盾, 已改为全 L3 候选。"""
    cands = [n for n in nodes if n["level"] == "L3"]
    def key(n):
        text = (n.get("evidence") or "") + n.get("claim", "")
        return (0 if any(m in text for m in CLOSE_MARKERS) else 1, n["id"])
    return sorted(cands, key=key)


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    base_fp, out_fp = sys.argv[1], sys.argv[2]
    run = json.load(open(base_fp))
    nodes = run["nodes"]
    existing_ids = {n["id"] for n in nodes}
    cands = select_candidates(nodes)
    print(f"[r5a] baseline={base_fp} n_nodes={run['n_nodes']} "
          f"候选父节点={len(cands)} {[c['id'] for c in cands]}", flush=True)

    new_nodes = []
    max_new = min(MAX_TOTAL_NEW, NODE_CAP - len(nodes))
    if max_new <= 0:
        print(f"[r5a] 已达节点上限 {NODE_CAP}, 跳过再分解", flush=True)
        nodes.extend(new_nodes)
        run["nodes"] = nodes
        run["n_nodes"] = len(nodes)
        run["arm"] = "sm_t0_r5a"
        json.dump(run, open(out_fp, "w"), ensure_ascii=False, indent=1)
        return
    for p in cands:
        if len(new_nodes) >= max_new:
            break
        pc = p["claim"]
        pe = p.get("evidence") or ""
        kids = [o["claim"] for o in nodes
                if o["id"] != p["id"] and is_child_of(p["id"], o["id"], o.get("parent_ids", []))]
        subs = None
        for attempt in range(1, MAX_CALLS_PER_PARENT + 1):
            try:
                txt = call_llm(build_prompt(pc, pe, kids))
                obj = parse_json_obj(txt)
                subs = obj.get("missing_subfactors", [])
                if not isinstance(subs, list):
                    subs = []
                break
            except Exception as e:
                print(f"  [r5a] {p['id']} 第{attempt}次调用失败: {e}", flush=True)
                time.sleep(3 * attempt)
        if subs is None:
            print(f"  [r5a] {p['id']} 跳过（{MAX_CALLS_PER_PARENT} 次调用均失败）", flush=True)
            continue
        n_before = sum(1 for nn in new_nodes if nn["parent_ids"][0] == p["id"])
        seq = 0
        for s in subs[:5]:
            if len(new_nodes) >= max_new:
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
                "id": nid, "claim": claim, "level": "L4", "source": "r5a-agent",
                "status": "pending", "edge_type": "cartesian",
                "parent_ids": [p["id"]], "evidence": str(s.get("why_independent", "")),
            })
        n_after = sum(1 for nn in new_nodes if nn["parent_ids"][0] == p["id"])
        print(f"  [r5a] {p['id']}: LLM 返回 {len(subs)} 个子因子, 新增 {n_after - n_before}", flush=True)

    nodes.extend(new_nodes)
    run["nodes"] = nodes
    run["n_nodes"] = len(nodes)
    run["arm"] = "sm_t0_r5a"
    json.dump(run, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[r5a] 写出 {out_fp}: 新增 {len(new_nodes)} 节点 (总 {len(nodes)})", flush=True)
    for nn in new_nodes:
        print(f"  + {nn['id']} (parent {nn['parent_ids'][0]}): {nn['claim']}", flush=True)


if __name__ == "__main__":
    main()

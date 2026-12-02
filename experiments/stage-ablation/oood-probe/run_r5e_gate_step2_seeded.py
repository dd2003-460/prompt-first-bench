"""R5e 固化门禁 步骤2（定版）: 同基线喂入的生产 _rework_contradiction vs 实验脚本 r5e_rework_compute.py。
卡步骤2 要求"从 sm-t0-bare-r1.json 基线出发跑生产路径"。生产 SM run() 会重生成整棵树
(非确定), 引入噪声。定版对照 = 把同一份基线树灌进生产 SM, 只触发 _rework_contradiction 臂,
与实验版 sm-t0-r5e-r1.json（同基线 + 实验臂）逐节点对照 → 隔离"臂实现一致性"。
产物: oood-probe/sm-t0-r5e-prod-seeded-r1.json + r5e-gate-step2-compare.json（覆盖, 含两种口径）
"""
import sys, os, json, re, time
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
OP = f"{AB}/oood-probe"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
os.chdir(AB)
import s5_state_machine as sm_mod
assert sm_mod.__file__ == os.path.join(AB, "s5_state_machine.py"), sm_mod.__file__
from s5_state_machine import DecompStateMachine, ObjectiveConfig, NodeRecord
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True

baseline = json.load(open(f"{OP}/sm-t0-bare-r1.json"))
exp = json.load(open(f"{OP}/sm-t0-r5e-r1.json"))

seeded_fp = f"{OP}/sm-t0-r5e-prod-seeded-r1.json"
if os.path.exists(seeded_fp):
    _prev = json.load(open(seeded_fp))
    if _prev.get("qid") == "oood-s4-t0-r5e-prod-seeded-r1" and _prev.get("n_r5e_nodes"):
        print("[step2-seeded] 复用已落盘 seeded JSON（不重跑臂）", flush=True)
        sm_nodes_loaded = _prev["nodes"]
        prod_r5e = [n for n in sm_nodes_loaded if n.get("source") == "r5e-agent"]
        _skip_arm = True
    else:
        _skip_arm = False
else:
    _skip_arm = False

if not _skip_arm:
    # 灌入基线, flag=True, 只跑臂
    cfg = ObjectiveConfig(max_nodes=40, max_depth=4, contradiction_rework=True)
    sm = DecompStateMachine(baseline["question"], qid="oood-s4-t0-r5e-prod-seeded-r1", cfg=cfg)
    for nd in baseline["nodes"]:
        sm.nodes.append(NodeRecord(id=nd["id"], claim=nd["claim"], level=nd["level"],
            source=nd["source"], status=nd["status"], edge_type=nd["edge_type"],
            parent_ids=nd["parent_ids"], evidence=nd.get("evidence", "")))
    sm._nid = max((int(str(n.id).lstrip("N")) for n in sm.nodes if str(n.id).lstrip("N").isdigit()), default=0)
    sm._rework_contradiction()   # 只触发臂（生产路径 _rework_contradiction）

    prod_r5e = [n for n in sm.nodes if n.source == "r5e-agent"]
    out_nodes = [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                  "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids,
                  "evidence": n.evidence} for n in sm.nodes]
    out = {"qid": "oood-s4-t0-r5e-prod-seeded-r1", "arm": "sm_t0_r5e_prod_seeded",
           "question": baseline["question"], "flag": True, "n_nodes": len(sm.nodes),
           "n_r5e_nodes": len(prod_r5e), "nodes": out_nodes,
           "note": "生产 _rework_contradiction 臂, 同基线 sm-t0-bare-r1.json 灌入, 隔离臂实现一致性"}
    json.dump(out, open(seeded_fp, "w"), ensure_ascii=False, indent=1)
    sm_nodes_loaded = out_nodes
    prod_r5e = [n for n in out_nodes if n.get("source") == "r5e-agent"]
else:
    sm_nodes_loaded = _prev["nodes"]
    prod_r5e = [n for n in sm_nodes_loaded if n.get("source") == "r5e-agent"]

# 统一为 dict 访问（两条路径下 prod_r5e 均为 dict）
exp_r5e = [n for n in exp["nodes"] if n.get("source") == "r5e-agent"]

# ---- 对照 ----
def norm(s): return re.sub(r"\s+", " ", str(s)).strip().lower()
prod_parents = sorted({n["parent_ids"][0] for n in prod_r5e if n.get("parent_ids")})
exp_parents = sorted({n["parent_ids"][0] for n in exp_r5e if n.get("parent_ids")})
prod_claims = {norm(n["claim"]) for n in prod_r5e}
exp_claims = {norm(n["claim"]) for n in exp_r5e}
inter = prod_claims & exp_claims
jaccard = len(inter) / len(prod_claims | exp_claims) if (prod_claims | exp_claims) else 0.0

CONCEPTS = {
    "sm_occupancy": ["sm occupancy", "sm active", "active warps", "occupancy", "活跃周期", "sm 占用", "占用率"],
    "tensor_util": ["tensor core", "tensor util", "tc pipe", "指令发射", "instruction issue", "tensor core instruction"],
    "l2_hit": ["l2 cache hit", "l2 hit", "l2 命中", "命中率", "hit rate", "l2 miss", "l2 residency"],
    "hbm_sol": ["hbm", "dram", "effective bandwidth", "bandwidth utilization", "带宽利用率", "memory throughput", "访存"],
    "launch_gap": ["kernel launch", "launch overhead", "launch gap", "launch latency", "launch 开销", "kernel 启动", "gap time"],
}
def concept_hits(claims):
    h = {}
    for cn, kws in CONCEPTS.items():
        m = [c for c in claims if any(k in c for k in kws)]
        h[cn] = {"hit": bool(m), "examples": m[:2]}
    return h
pc, ec = concept_hits(prod_claims), concept_hits(exp_claims)
np_, ne = sum(1 for v in pc.values() if v["hit"]), sum(1 for v in ec.values() if v["hit"])

# 前 40 与基线同构（灌入保证, 臂只追加）
prefix_same = (len([n for n in sm_nodes_loaded if n.get("source") != "r5e-agent"]) == len(baseline["nodes"]))
n_total = len(sm_nodes_loaded)

ev = {
    "step": "repro-gate-compare",
    "mode": "seeded-arm-only (同基线灌入, 隔离臂实现一致性)",
    "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "prod": {"file": "sm-t0-r5e-prod-seeded-r1.json", "n_nodes": n_total,
             "n_r5e": len(prod_r5e), "parents": prod_parents},
    "exp": {"file": "sm-t0-r5e-r1.json", "n_nodes": exp["n_nodes"],
            "n_r5e": len(exp_r5e), "parents": exp_parents},
    "prefix_matches_baseline": prefix_same,
    "parent_match": prod_parents == exp_parents,
    "claim_overlap": {"n_prod": len(prod_claims), "n_exp": len(exp_claims),
                      "n_intersect": len(inter), "jaccard": round(jaccard, 4),
                      "note": "LLM 跨天(temp0 仍有 MTP reasoning 方差) claim 字符串会有差异, 概念层判读为主"},
    "gold5_concepts": {"prod": pc, "exp": ec, "n_prod_hit": np_, "n_exp_hit": ne,
                       "note": "卡验收2 主判据=人工判读 5 概念全中(同族判官绝对值不可信)"},
    "prod_r5e_nodes": [{"id": n["id"], "parent": n["parent_ids"][0] if n.get("parent_ids") else None,
                        "claim": n["claim"]} for n in prod_r5e],
    # 卡验收2: 新增 L4 节点数 + 5 概念全中
    "pass": (len(prod_r5e) > 0 and np_ == 5 and prefix_same and prod_parents == exp_parents),
}
json.dump(ev, open(f"{OP}/r5e-gate-step2-compare.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: ev[k] for k in ["mode", "prod", "exp", "prefix_matches_baseline",
                                     "parent_match", "claim_overlap", "gold5_concepts", "pass"]},
                 ensure_ascii=False, indent=1)[:3500])
print(f"\n[step2-seeded] PASS={ev['pass']} → r5e-gate-step2-compare.json", flush=True)

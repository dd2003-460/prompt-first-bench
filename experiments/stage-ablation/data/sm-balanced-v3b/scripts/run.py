"""sm-balanced-v3b: v2 + KB+强制消费 (配额关, v3 回归修复) (S56/S57/S58 探针证据驱动).

与 sm-balanced-v2 同题面同预算, 差异 =
① l1_quota=0 (v3 实测配额被 gap_check ROOT 孤儿劫持: 43 个 source=search 的
   叶子级 L1 根吃掉 56% 展开预算; 真根口径重算证明 S56 'L1 饿死' 是误诊)
② use_domain_kb=True + kb_path=框架级 KB (无答案, 过 L2 换题门禁)
③ 强制消费指令 (与 KB 同块注入, 治 D_crit 生成空间缺口)
④ L1 骨架 seed = v2 的 4 个真根 (控制变量: v3 的可靠性链回归归因于 L1 采样
   方差——KB 只注入 _decompose_layer, L1 阶段不碰, v2/v3 骨架差异纯 temp=0.7
   采样。seed v2 骨架后唯一变量 = KB+强制消费, 干净隔离其净贡献)
"""
import itertools, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
EXP_ROOT = os.path.dirname(HERE)
MANIFEST = json.load(open(os.path.join(EXP_ROOT, "manifest.json")))

S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
import s5_state_machine, prompts, s5_pipeline
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
assert s5_pipeline.__file__.startswith(S1), f"WRONG pipeline: {s5_pipeline.__file__}"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

# 与 anti-r4 同题面 (从 anti run 产物取, 防漂移)
_QUESTION = json.load(open(f"{S1}/runs-s5-sm-t0-anti.json"))["question"]

# v3b 控制变量: L1 骨架 seed = v2 的 4 个真根 (source=given)。
# v3 回归归因: 可靠性链 (N-1.1 系) 掉 7 节点源于 L1 采样方差 (v2 骨架 N4
# '任务判定与重试动力学' 长出 55 个可靠性节点, v3 骨架 N5 '通过率修正' 只长
# 13 个)——KB 不注入 L1 阶段, 骨架差异与 KB 无关。seed v2 骨架隔离 KB 净贡献。
_V2_RESULT = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/data/sm-balanced-v2/result/t0-balv2-t0-r1.json"


def _seed_l1(sm):
    from s5_core import NodeRecord
    v2 = json.load(open(_V2_RESULT))
    roots = [n for n in v2["nodes"] if n.get("level") == "L1" and n.get("source") == "given"]
    for n in roots:
        sm.nodes.append(NodeRecord(id=n["id"], claim=n["claim"], level="L1",
                                   source="given"))
    sm._nid = max(int(n["id"][1:]) for n in roots)
    sm._l1_fresh_this_run = False  # seed 不算本次新拆, 防 L1 门禁误动作
    print(f"[seed] L1 骨架 = v2 的 {len(roots)} 个真根: "
          f"{[n['id'] for n in roots]}", flush=True)


def run_cell(arm: str, qid: str, rnd: int) -> dict:
    FIXED = MANIFEST["fixed"]
    cfg = ObjectiveConfig(
        max_nodes=FIXED["max_nodes"],
        max_depth=FIXED["max_depth"],
        use_balanced_frontier=FIXED["use_balanced_frontier"],
        balanced_frontier_k=FIXED["balanced_frontier_k"],
        use_gain_depth_gate=FIXED["use_gain_depth_gate"],
        l1_quota=FIXED.get("l1_quota", 0),
        use_domain_kb=FIXED.get("use_domain_kb", False),
        kb_path=FIXED.get("kb_path", ""),
    )
    print(f"[start] {arm} {qid} r{rnd} {time.strftime('%H:%M:%S')} "
          f"(balanced_frontier k={cfg.balanced_frontier_k} + gain_depth_gate)",
          flush=True)
    sm = DecompStateMachine(_QUESTION, qid=f"{arm}-{qid}-r{rnd}", cfg=cfg)
    _seed_l1(sm)
    t0 = time.time()
    res = sm.run(skip_l1=True)
    from collections import Counter
    nodes = [{"id": n.id, "claim": n.claim, "level": n.level,
              "source": n.source, "status": n.status,
              "edge_type": n.edge_type, "parent_ids": n.parent_ids,
              "formula": n.formula, "param_table": n.param_table,
              "reasoning": n.reasoning,
              # 2026-12-20: 投影补齐——旧版丢 evidence/retrieval_sources/
              # search_query/corrected_claim，导致"检索没用上"误判
              # （S57 修正: result 文件 10 字段 vs checkpoint 全字段）。
              "evidence": n.evidence,
              "retrieval_sources": n.retrieval_sources,
              "search_query": n.search_query,
              "corrected_claim": n.corrected_claim}
             for n in res.nodes]
    lv = dict(sorted(Counter(n["level"] for n in nodes).items()))
    print(f"[done] {arm} r{rnd}: {len(nodes)} nodes {lv}, "
          f"{round(time.time() - t0, 1)}s, state={res.final_state} "
          f"{time.strftime('%H:%M:%S')}", flush=True)
    return {"qid": f"{arm}-{qid}-r{rnd}", "arm": arm,
            "cfg": {k: getattr(cfg, k) for k in
                    ("max_nodes", "max_depth", "use_balanced_frontier",
                     "balanced_frontier_k", "use_gain_depth_gate")},
            "question": _QUESTION,
            "wall_sec": round(time.time() - t0, 1),
            "final_state": res.final_state, "n_nodes": len(nodes),
            "nodes": nodes,
            "objective": getattr(sm, "objective", None),
            "rounds_log": getattr(res, "rounds_log", [])[-30:]}


def main():
    v = MANIFEST["variables"]
    cells = list(itertools.product(*[v[k] for k in ("arm", "question", "round")]))
    print(f"[{MANIFEST['exp_id']}] grid = {len(cells)} 格: {cells}")
    MANIFEST["status"] = "running"
    json.dump(MANIFEST, open(os.path.join(EXP_ROOT, "manifest.json"), "w"),
              ensure_ascii=False, indent=2)
    for arm, qid, rnd in cells:
        out = os.path.join(EXP_ROOT, f"result/{arm}-{qid}-r{rnd}.json")
        if os.path.exists(out):
            print(f"  [skip] {arm}-{qid}-r{rnd} exists")
            continue
        data = run_cell(arm, qid, rnd)
        json.dump(data, open(out, "w"), ensure_ascii=False, indent=1)
        print(f"  done {arm}-{qid}-r{rnd} -> {out}", flush=True)


if __name__ == "__main__":
    main()

"""R5e 域门控 静态负/正测试（monkeypatch call_llm, 0 真实 LLM 调用）。
case1 负: 气旋题面（非算力域）→ 期望 0 LLM 调用 + 0 新节点。
case2 正: T0 题面 + sm-t0-bare-r1 节点 → 期望正常触发（fake LLM 返回固定 JSON,
          验证路径通 + 新 L4 节点构造正确）。
产物: oood-probe/r5e-gate-step4b-domain-gate.json
"""
import json, sys, os, time
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
for p in [AB, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts",
          "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts"]:
    sys.path.insert(0, p)
os.chdir(AB)
import s5_state_machine
assert s5_state_machine.__file__ == os.path.join(AB, "s5_state_machine.py"), \
    f"WRONG SM: {s5_state_machine.__file__}"
from s5_state_machine import DecompStateMachine, ObjectiveConfig, NodeRecord

FAKE_JSON = json.dumps({"diagnostic_dimensions": [
    {"claim": "fake-dim-1", "why_diagnostic": "why1"},
    {"claim": "fake-dim-2", "why_diagnostic": "why2"}]}, ensure_ascii=False)


def make_sm(question, nodes):
    sm = DecompStateMachine(question, qid="gpu",
                            cfg=ObjectiveConfig(max_nodes=40, max_depth=4,
                                                contradiction_rework=True))
    calls = {"n": 0}

    def fake_call_llm(prompt, **kw):
        calls["n"] += 1
        return FAKE_JSON, None

    s5_state_machine.call_llm = fake_call_llm  # 拦截计数, 不烧真实 LLM
    for nd in nodes:
        sm.nodes.append(NodeRecord(
            id=nd["id"], claim=nd["claim"], level=nd["level"],
            source=nd.get("source", "search"), status=nd.get("status", "pending"),
            edge_type=nd.get("edge_type", "cartesian"),
            parent_ids=nd.get("parent_ids", [])))
    return sm, calls


def run_case(question, nodes, label):
    sm, calls = make_sm(question, nodes)
    n_before = len(sm.nodes)
    sm._rework_contradiction()
    r5e = [n for n in sm.nodes if n.source == "r5e-agent"]
    return {"case": label, "llm_calls": calls["n"],
            "new_nodes": len(sm.nodes) - n_before, "n_r5e_nodes": len(r5e),
            "r5e_ids": [n.id for n in r5e][:10],
            "r5e_levels": sorted({n.level for n in r5e})}


cy = json.load(open(f"{AB}/oood-probe/sm-cyclone-flagon-r1.json"))
t0 = json.load(open(f"{AB}/oood-probe/sm-t0-bare-r1.json"))
c1 = run_case(cy["question"], cy["nodes"], "case1-cyclone-negative")
c2 = run_case(open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read(), t0["nodes"], "case2-t0-positive")

ok1 = c1["llm_calls"] == 0 and c1["new_nodes"] == 0
ok2 = (c2["llm_calls"] > 0 and c2["new_nodes"] > 0
       and c2["r5e_levels"] == ["L4"] and c2["n_r5e_nodes"] == c2["new_nodes"])
ev = {
    "step": "domain-gate-static-test",
    "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "method": "monkeypatch s5_state_machine.call_llm 计数 + 固定 JSON 返回, 0 真实 LLM 调用",
    "case1": c1, "case2": c2,
    "case1_pass": ok1, "case2_pass": ok2,
    "pass": ok1 and ok2,
    "note": ("case1 气旋题面被题面层域门控拦截(0 调用/0 节点); "
             "case2 T0 域正常触发(fake 返回 2 维度/父节点, 新增 L4 节点构造正确)。"),
}
assert ev["pass"], f"FAIL: {json.dumps(ev, ensure_ascii=False)}"
out_fp = f"{AB}/oood-probe/r5e-gate-step4b-domain-gate.json"
json.dump(ev, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(json.dumps(ev, ensure_ascii=False, indent=1))
print(f"\n[step4b] PASS={ev['pass']} (case1={ok1} case2={ok2}) → {out_fp}", flush=True)

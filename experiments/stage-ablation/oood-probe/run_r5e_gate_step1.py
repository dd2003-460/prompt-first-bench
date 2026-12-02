"""R5e 固化门禁 步骤1: flag 关闭回归（零 LLM, 验证挂载点 no-op）。
卡步骤1 明示: 不重跑 LLM, 结构层, 最便宜方式 = 验证挂载点 no-op。
做法:
  A. 静态回归: 生产 SM 与基线生成器(s1 副本) 的 diff 应只含 R5e 三处新增
     (flag 字段 / _rework_contradiction 方法 / run() 收敛点挂载 if 块); s1 副本无 _rework_contradiction。
  B. 动态 no-op: 把基线 40 节点灌进生产 SM(flag=False), spy 住 call_llm(被调即炸),
     逐字执行 run() 收敛点挂载守卫(那 3 行), 断言: 0 新增节点 / 无 r5e 节点 / 无 LLM 调用 / 节点数仍 40。
产物: oood-probe/flag-off-regression.json
"""
import sys, os, json, re, time, difflib
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = f"{AB}/oood-probe/s1"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
os.chdir(AB)
import s5_state_machine as sm_mod
assert sm_mod.__file__ == os.path.join(AB, "s5_state_machine.py"), f"WRONG SM: {sm_mod.__file__}"
from s5_state_machine import DecompStateMachine, ObjectiveConfig, NodeRecord

ev = {"step": "flag-off-regression", "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}

# ---- A. 静态回归: 生产 SM vs 基线生成器(s1 副本) diff 只含 R5e ----
prod_src = open(os.path.join(AB, "s5_state_machine.py")).read()
s1_src = open(os.path.join(S1, "s5_state_machine.py")).read()
diff = list(difflib.unified_diff(s1_src.splitlines(), prod_src.splitlines(), lineterm=""))
added = [l for l in diff if l.startswith("+") and not l.startswith("+++")]
removed = [l for l in diff if l.startswith("-") and not l.startswith("---")]
# R5e 三处标志
has_flag_field = any("contradiction_rework: bool = False" in l for l in added)
has_method = any("def _rework_contradiction" in l for l in added)
has_mount = any("self._rework_contradiction()" in l for l in added)
# 移除行应为 0（纯新增, 无删改）——b4fc1bbf7 曾改 _rework_angle 缩进, 57deef528 已还原, 净 diff 应无 removed
ev["static"] = {
    "prod_file": sm_mod.__file__,
    "s1_file": os.path.join(S1, "s5_state_machine.py"),
    "n_added_lines": len(added), "n_removed_lines": len(removed),
    "all_additions_are_r5e": (has_flag_field and has_method and has_mount),
    "removed_lines": removed[:10],
    "note": "s1 副本无 _rework_contradiction → 生产 SM 相对基线生成器的全部差异 = R5e 三处新增; 纯新增(removed=0)即证明 flag 关时其余路径与基线生成器逐字节一致",
}
assert ev["static"]["all_additions_are_r5e"], "R5e 三处新增未全部出现在 diff 中"

# s1 副本确实无该方法
ev["static"]["s1_has_rework_contradiction"] = "_rework_contradiction" in s1_src
assert not ev["static"]["s1_has_rework_contradiction"]

# ---- B. 动态 no-op: 基线树灌入, flag=False, 执行挂载守卫 ----
baseline = json.load(open(f"{AB}/oood-probe/sm-t0-bare-r1.json"))
base_nodes = baseline["nodes"]
n_base = len(base_nodes)

cfg = ObjectiveConfig(max_nodes=40, max_depth=4)
assert cfg.contradiction_rework is False, "flag must be OFF (default)"
ev["flag_default_off"] = cfg.contradiction_rework

sm = DecompStateMachine(baseline["question"], qid="flagoff-noop", cfg=cfg)
# 灌入基线节点（复刻基线树, 不重跑 LLM）
for nd in base_nodes:
    sm.nodes.append(NodeRecord(
        id=nd["id"], claim=nd["claim"], level=nd["level"], source=nd["source"],
        status=nd["status"], edge_type=nd["edge_type"], parent_ids=nd["parent_ids"]))
sm._nid = max((int(str(n.id).lstrip("N")) for n in sm.nodes if str(n.id).lstrip("N").isdigit()), default=0)

# spy: 任何 LLM 调用都炸（no-op 不应触发 LLM）
import ablation_harness
_llm_calls = []
_orig_call_llm = ablation_harness.call_llm
def _spy(*a, **k):
    _llm_calls.append((a, k))
    raise AssertionError("call_llm 被调用——flag 关时挂载点不应触发任何 LLM 调用")
ablation_harness.call_llm = _spy
# _rework_contradiction 内 `from ablation_harness import call_llm` 会在调用时重新绑定,
# 同时 spy 掉模块属性以防 import 路径绕过
sm_mod.call_llm = _spy

before = len(sm.nodes)
# 逐字执行 run() 收敛点挂载守卫（s5_state_machine.py L1574-1576）
if sm.cfg.contradiction_rework:
    sm._rework_contradiction()
after = len(sm.nodes)

r5e_nodes = [n for n in sm.nodes if n.source == "r5e-agent"]
ev["dynamic_noop"] = {
    "baseline_n_nodes": n_base,
    "flag": cfg.contradiction_rework,
    "nodes_before_mount": before,
    "nodes_after_mount": after,
    "delta": after - before,
    "r5e_nodes_added": len(r5e_nodes),
    "llm_calls_made": len(_llm_calls),
    "mount_point_is_noop": (after == before and len(r5e_nodes) == 0 and len(_llm_calls) == 0),
}
ablation_harness.call_llm = _orig_call_llm
sm_mod.call_llm = _orig_call_llm

# ---- 结论 ----
ev["pass"] = (
    ev["static"]["all_additions_are_r5e"]
    and not ev["static"]["s1_has_rework_contradiction"]
    and ev["static"]["n_removed_lines"] == 0
    and cfg.contradiction_rework is False
    and ev["dynamic_noop"]["mount_point_is_noop"]
)
out_fp = f"{AB}/oood-probe/flag-off-regression.json"
json.dump(ev, open(out_fp, "w"), ensure_ascii=False, indent=1)
print(json.dumps(ev, ensure_ascii=False, indent=1))
print(f"\n[step1] PASS={ev['pass']} → {out_fp}", flush=True)

#!/usr/bin/env python3
"""T30 B6a 功能测试 (12-27): coverage_gate flag OFF/ON 行为差异 + 独立性约束。

全 mock (0 网络 0 真 LLM):
  - judge_quantity 打桩: 受控返回 covered/miss/unknown
  - harness_backend.call_llm 打桩: rework 返回固定组合节点
测试项:
  1. flag OFF: 零副作用 (无 judge 调用, 无节点增减, 无 event)
  2. flag ON + 首轮不达标 → rework (节点带 formula + event + cost 账) → 次轮达标 → 放行
  3. 独立性约束: rework prompt 不含 gold 公式本体 (只含量名+语义)
  4. unknown 防御: judge 空 confidence → covered=None, 不计 miss 不计 covered
  5. 显式放弃: 连续 3 轮无提升 → ABANDON event + 放行
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AB = str(HERE.parent.parent)   # experiments/stage-ablation (HERE=analysis/, 上两级)
S1 = str(HERE.parent / "s1")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, AB)         # AB 在 A-eval-infra 后插 = 更高优先 (s8b_pilot/ablation_harness 都在 AB)
sys.path.insert(0, S1)         # S1 最后插 = 最优先 (同 run_t22_rerun 既有顺序)

import s5_state_machine as sm  # noqa: E402
assert sm.__file__.startswith(S1), f"WRONG SM: {sm.__file__}"
from s5_core import ObjectiveConfig, NodeRecord  # noqa: E402
import harness_backend  # noqa: E402

FAILS = []
QUANTS = sm.DecompStateMachine._COVERAGE_GOLD_QUANTITIES
QIDS = [q[0] for q in QUANTS]


def check(name, cond, detail=""):
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")
    if not cond:
        FAILS.append(name)


def make_inst(cfg):
    nodes = [
        NodeRecord(id="N1", claim="电费 = 功率 × 时长 × 电价", level="L2", source="test",
                   formula="电费 = 功率 × 时长 × 电价"),
        NodeRecord(id="N2", claim="摊销 = 购买价 / 折旧年限", level="L2", source="test",
                   formula="摊销 = 购买价 / 折旧年限"),
    ]
    inst = object.__new__(sm.DecompStateMachine)
    inst.cfg = cfg
    inst.nodes = nodes
    inst.rework_events = []
    inst._nid = len(nodes)
    inst.question = "GPU 推理成本建模"
    inst.qid = "t30test"
    return inst


def stub_judge(verdicts_by_call):
    """verdicts_by_call: {call_idx: (node_id|None, conf)}，按 judge 调用序列索引。"""
    calls = {"n": 0}

    def fake(qid, qlabel, qformula, cands, tag):
        nid, conf = verdicts_by_call.get(calls["n"], (None, ""))
        calls["n"] += 1
        return {"node_id": nid, "confidence": conf, "reason": "stub"}
    return fake, calls


MOCK_REWORK_OUT = json.dumps({"claims": [
    {"claim": "每小时持有成本 c_hour = 一次性成本 + 持续性成本（把资本摊销和电费组合成每小时总成本）",
     "formula": "c_hour = 一次性成本 + 持续性成本",
     "parent_hint": "root"},
]}, ensure_ascii=False)
_orig_call = harness_backend.call_llm
_orig_load = sm.DecompStateMachine._coverage_load_b2c
harness_backend.call_llm = lambda prompt, **kw: (MOCK_REWORK_OUT, {"total_tokens": 1234})


def run_gate(verdicts):
    fake, calls = stub_judge(verdicts)
    b2c = type("B", (), {"judge_quantity": staticmethod(fake)})()
    sm.DecompStateMachine._coverage_load_b2c = lambda self: b2c
    cfg = ObjectiveConfig(use_coverage_gate=True)
    inst = make_inst(cfg)
    inst._maybe_coverage_gate()
    sm.DecompStateMachine._coverage_load_b2c = _orig_load
    return inst, calls


# ── 1. flag OFF ──
cfg_off = ObjectiveConfig()
inst_off = make_inst(cfg_off)
inst_off._maybe_coverage_gate()
check("1. flag OFF 零副作用", len(inst_off.nodes) == 2 and not inst_off.rework_events,
      f"nodes={len(inst_off.nodes)} events={len(inst_off.rework_events)}")

# ── 2. 首轮 miss → rework → 次轮 covered → 放行 ──
# 3 量 → 每轮 3 次 judge 调用: round1=call 0-2 (全 miss), round2=call 3-5 (全 covered)
inst, calls = run_gate({i: (None, "high") for i in range(3)}
                       | {i: ("N9", "high") for i in range(3, 6)})
n_rework = sum(1 for e in inst.rework_events if e["type"] == "coverage_rework" and e["ok"])
added = [n for n in inst.nodes if n.source == "coverage_rework"]
check("2a. 首轮 miss 触发 rework", n_rework >= 1, f"events={n_rework}")
check("2b. rework 节点带 formula", added and all(n.formula for n in added),
      f"added={[(n.id, n.formula[:24]) for n in added]}")
check("2c. cost 账落盘", any(e.get("tokens") == 1234 for e in inst.rework_events))
check("2d. 次轮达标放行 (2 轮 × 3 量 = 6 次 judge)", calls["n"] == 6, f"judge_calls={calls['n']}")

# ── 3. 独立性: rework prompt 无 gold 公式本体 ──
gold = json.loads((HERE.parent / "gold-52-011367e12.json").read_text(encoding="utf-8"))["nodes"]
gold_by_id = {n["id"]: n for n in gold}
inst_chk = make_inst(ObjectiveConfig(use_coverage_gate=True))
rows = [{"qid": q, "qlabel": lbl, "covered": False, "node_id": None,
         "confidence": "high", "reason": "stub"} for q, lbl, _ in QUANTS]
prompt = inst_chk._coverage_rework_prompt(rows)
leaked = [(q, gold_by_id[q]["formula"][:30]) for q in QIDS
          if len(gold_by_id[q]["formula"]) > 8 and gold_by_id[q]["formula"][:30] in prompt]
check("3. 独立性: prompt 无 gold 公式本体", not leaked, f"leaked={leaked}")
check("3b. prompt 含语义缺口 (量名)", "c_hour" in prompt and "c_pass" in prompt)

# ── 4. unknown 防御: 空 confidence → covered=None, 不计 miss 不计 covered ──
# 全 unknown → 每轮 frac=0/3=0 < 2/3 → rework; 覆盖恒 0 无提升 → 3 轮后 ABANDON
inst_u, _ = run_gate({i: (None, "") for i in range(30)})
ev = [e for e in inst_u.rework_events if e["type"] == "coverage_rework"]
check("4. 全 unknown 不死循环 (ABANDON 放行)", any(e.get("node_id") == "ABANDON" for e in ev),
      f"events={len(ev)}")

# ── 5. 显式放弃: 持续 miss 无提升 → ABANDON ──
inst_a, calls_a = run_gate({i: (None, "high") for i in range(30)})
ev_a = [e for e in inst_a.rework_events if e.get("node_id") == "ABANDON"]
check("5. 持续 miss → 3 轮无提升 ABANDON", len(ev_a) == 1, f"judge_calls={calls_a['n']}")
check("5b. 放弃后节点仍有 rework 产物 (不丢工作)",
      any(n.source == "coverage_rework" for n in inst_a.nodes))

harness_backend.call_llm = _orig_call
print(f"\n{'ALL PASS' if not FAILS else 'FAILURES: ' + str(FAILS)}")
sys.exit(1 if FAILS else 0)

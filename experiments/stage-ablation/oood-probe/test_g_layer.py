"""g-layer 层门禁功能测试 (2026-12-13)。

不跑完整 SM (依赖重), 直接以 SimpleNamespace 作 self 绑定 mixin 方法,
mock call_llm 验证四条路径:
  T1 失败 → 回退候选 + 反馈入 _pending_returns + 返回被回退父
  T2 重试上限 → 第 3 次失败接受现状 (不回退, 不返回)
  T3 通过 → 无回退
  T4 fail-open → LLM 抛异常视为通过
  T5 L1 门禁 → 失败清树带反馈重拆 (mock _decompose_l1 计数)
"""
import sys, types
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = f"{AB}/oood-probe/s1"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)

import s5_mixins
from s5_mixins import DecomposeMixin
from s5_core import NodeRecord

# ---- mock LLM ----
CALLS = []
SCRIPT = []  # 每次 call_llm 返回的 (out, err)
def fake_call_llm(prompt, **kw):
    CALLS.append(prompt)
    out, err = SCRIPT.pop(0)
    if err:
        raise err
    return out, None
s5_mixins.call_llm = fake_call_llm

def mk(id_, claim, level="L2", parents=None):
    return NodeRecord(id=id_, claim=claim, level=level,
                      parent_ids=parents or [])

def mk_cfg():
    return types.SimpleNamespace(use_layer_gate=True)

def mk_self(nodes=None):
    s = types.SimpleNamespace(
        cfg=mk_cfg(), question="GPU 选型题", nodes=nodes or [],
        objective=None, _l1_fresh_this_run=True,
        _LAYER_GATE_MAX_REWORK=2,
    )
    return s

# 绑定 mixin 方法到 fake self (方法可能在任一 mixin 类上, 动态查找)
def _find_method(name):
    for cls in (s5_mixins.DecomposeMixin, s5_mixins.VerifyReworkMixin):
        if hasattr(cls, name):
            return getattr(cls, name)
    raise AttributeError(f"method {name} not found in mixins")

def bind(s):
    for name in ("_layer_gate_verdict", "_gate_l1_layer", "_maybe_gate_layer"):
        fn = _find_method(name)
        setattr(s, name, lambda *a, _f=fn, _s=s: _f(_s, *a))
    return s

FAIL_JSON = ('{"orthogonal": false, "complete": true, '
             '"issues": ["N2 与 N3 重叠: 都讲带宽"], "fix_hint": "合并 N2/N3"}')
OK_JSON = '{"orthogonal": true, "complete": true, "issues": [], "fix_hint": ""}'

# ---------- T1: 失败 → 回退 ----------
s = bind(mk_self())
kids = [mk("N10", "A 带宽", "L2", ["N1"]), mk("N11", "B 带宽", "L2", ["N1"]),
        mk("N12", "C 功耗", "L2", ["N1"])]
par = mk("N1", "父: 性能分解", "L1")
SCRIPT.append((FAIL_JSON, None))
reverted = s._maybe_gate_layer(kids, [par])
assert reverted == {"N1"}, f"T1 fail: reverted={reverted}"
assert kids == [], f"T1 fail: 失败父的全部子应回退, kids={kids}"
assert len(s._pending_returns) == 1 and "N1" in s._pending_returns[0]["node_id"], \
    f"T1 fail: returns={s._pending_returns}"
assert s._layer_gate_rework == {"N1": 1}
print("T1 OK: 失败回退 + 反馈 + 计数")

# ---------- T2: 重试上限 ----------
SCRIPT.append((FAIL_JSON, None))
kids_b = [mk("N13", "x", "L2", ["N1"]), mk("N14", "y", "L2", ["N1"]),
          mk("N15", "z", "L2", ["N1"])]
reverted2 = s._maybe_gate_layer(kids_b, [par])
assert s._layer_gate_rework["N1"] == 2
assert reverted2 == {"N1"}
SCRIPT.append((FAIL_JSON, None))
kids3 = [mk("N16", "x2", "L2", ["N1"]), mk("N17", "y2", "L2", ["N1"]),
         mk("N18", "z2", "L2", ["N1"])]
reverted3 = s._maybe_gate_layer(kids3, [par])
assert reverted3 == set(), f"T2 fail: 超限仍回退 {reverted3}"
assert [k.id for k in kids3] == ["N16", "N17", "N18"], "T2 fail: 超限不该回退候选"
print("T2 OK: 第 3 次失败接受现状 (降级)")

# ---------- T3: 通过 ----------
s3 = bind(mk_self())
kids3b = [mk("N20", "a", "L2", ["N1"]), mk("N21", "b", "L2", ["N1"])]
SCRIPT.append((OK_JSON, None))
r3 = s3._maybe_gate_layer(kids3b, [par])
assert r3 == set() and len(kids3b) == 2
print("T3 OK: 通过无回退")

# ---------- T4: fail-open ----------
s4 = bind(mk_self())
kids4 = [mk("N30", "a", "L2", ["N1"]), mk("N31", "b", "L2", ["N1"])]
SCRIPT.append((None, RuntimeError("LLM down")))
r4 = s4._maybe_gate_layer(kids4, [par])
assert r4 == set() and len(kids4) == 2
print("T4 OK: LLM 故障 fail-open")

# ---------- T5: L1 门禁 → 清树带反馈重拆 ----------
s5 = bind(mk_self(nodes=[mk("N1", "维度A", "L1"), mk("N2", "维度B", "L1")]))
s5._decompose_l1_calls = 0
def fake_l1(skip_if_seeded=False, feedback=""):
    s5._decompose_l1_calls += 1
    assert feedback, "T5 fail: 重拆未带反馈"
    s5.nodes = [mk("N1", "维度A(修)", "L1"), mk("N2", "维度B(修)", "L1")]
    s5._l1_fresh_this_run = True
s5._decompose_l1 = fake_l1
SCRIPT.append((FAIL_JSON, None))   # 首次判定失败
SCRIPT.append((OK_JSON, None))     # 重拆后通过
res = s5._gate_l1_layer()
assert res["attempts"] == 1 and s5._decompose_l1_calls == 1, f"T5 fail: {res}"
print("T5 OK: L1 失败 → 带反馈重拆 → 通过")

# ---------- T6: 开关关 → 完全不动作 ----------
s6 = bind(mk_self())
s6.cfg = types.SimpleNamespace(use_layer_gate=False)
kids6 = [mk("N40", "a", "L2", ["N1"]), mk("N41", "b", "L2", ["N1"])]
r6 = s6._maybe_gate_layer(kids6, [par])
_n_before = len(CALLS)
r6b = s6._maybe_gate_layer(kids6, [par])
assert r6 == set() and r6b == set() and len(CALLS) == _n_before, \
    "T6 fail: 开关关仍调 LLM"
print("T6 OK: 开关关零 LLM 调用 (默认行为不变)")

# ---------- T7: 单子节点跳过 ----------
s7 = bind(mk_self())
kids7 = [mk("N50", "only", "L2", ["N1"])]
r7 = s7._maybe_gate_layer(kids7, [par])
_n_before7 = len(CALLS)
r7b = s7._maybe_gate_layer(kids7, [par])
assert r7 == set() and r7b == set() and len(CALLS) == _n_before7, \
    "T7 fail: 单子节点不该调 LLM"
print("T7 OK: 单子节点跳过 (无正交性问题)")

"""T37 smoke: 树级组装逻辑单测（核心新逻辑）+ 默认关字节级一致守卫。

组装 (_assemble_parent/_child_value) 是纯函数：只读 NodeRecord 字段 + 类属性 regex，
不触 LLM。prompt gating 是极简 `if flag: prompt += FRAG`，由 runner 的 cfg guard assert
兜底（cfg 字段值正确），此处只验证默认关 + fragment 存在。
"""
import sys, os, re
S1 = os.path.dirname(os.path.abspath(__file__))          # .../oood-probe/s1
OOOD = os.path.dirname(S1)                                 # .../oood-probe
AB = os.path.dirname(OOOD)                                  # .../stage-ablation (ablation_harness 所在)
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
from s5_core import ObjectiveConfig, NodeRecord
from s5_state_machine import DecompStateMachine
from general_stages import STRUCTURE_FRAGMENT
from mech_closure import _result_scale

# ── 0. 默认关 = 字节级一致守卫（不跑完整 _decompose_layer, 只验证 gating 前提）──
cfg_default = ObjectiveConfig(max_nodes=20, max_depth=3)
assert getattr(cfg_default, "use_structure_gate", False) is False, "默认必须关"
assert STRUCTURE_FRAGMENT.strip() != "", "fragment 不能为空"
assert "op_relation" in STRUCTURE_FRAGMENT, "fragment 必须教 op_relation 字段"
print("[smoke-0] 默认 use_structure_gate=False / fragment 非空且含 op_relation ✓")

# ── 1. 组装正例: 父=2.68*80=214.4 ──
sm = DecompStateMachine("GPU 集群总显存", qid="smoke", cfg=cfg_default)
sm.cfg.use_structure_gate = True
P = NodeRecord(id="N1", claim="总显存 = 214.4 GB", level="L0")
S1 = NodeRecord(id="N2", claim="单卡显存 = 2.68 GB", level="L1",
                parent_ids=["N1"], op_relation="S1*S2")
S2 = NodeRecord(id="N3", claim="卡数 = 80", level="L1", parent_ids=["N1"])
asm, parts = sm._assemble_parent(P, [S1, S2])
assert asm is not None and abs(asm - 214.4) < 1e-6, f"组装值错: {asm}"
print(f"[smoke-1] 组装 {parts} → {asm:g} (期望 214.4) ✓")

# ── 2. 负对照: 父写值 2.68 (漏乘 80) → 判不一致 ──
P_bad = NodeRecord(id="N1b", claim="总显存 = 2.68 GB", level="L0")
mv = re.search(r"[=≈]\s*([\d,]+(?:\.\d+)?(?:e-?\d+)?)\s*([A-Za-z/]*)", P_bad.claim)
claimed = float(mv.group(1).replace(",", ""))
scale = _result_scale(mv.group(2), asm)
ratios = [asm / claimed] + ([asm / (claimed * scale)] if scale != 1.0 else [])
assert not any(0.5 <= r <= 2.0 for r in ratios), "漏乘 80 未被抓住!"
print(f"[smoke-2] 漏乘 80: 组装 {asm:g} vs 写值 {claimed:g}, 比值 {[round(r,2) for r in ratios]} → 判不一致 ✓")

# ── 3. 正例闭合: 父写值 214.4 → 判一致（不误伤）──
P_ok = NodeRecord(id="N1c", claim="总显存 = 214.4 GB", level="L0")
mv = re.search(r"[=≈]\s*([\d,]+(?:\.\d+)?(?:e-?\d+)?)\s*([A-Za-z/]*)", P_ok.claim)
claimed = float(mv.group(1).replace(",", ""))
scale = _result_scale(mv.group(2), asm)
ratios = [asm / claimed] + ([asm / (claimed * scale)] if scale != 1.0 else [])
assert any(0.5 <= r <= 2.0 for r in ratios), "正确闭合被误判不一致!"
print(f"[smoke-3] 正确闭合: 组装 {asm:g} vs 写值 {claimed:g}, 比值 {[round(r,2) for r in ratios]} → 判一致 ✓")

# ── 4. 无 op_relation → 跳过组装 (None) ──
S1_no = NodeRecord(id="N2x", claim="单卡显存 = 2.68 GB", level="L1", parent_ids=["N1"])
asm2, _ = sm._assemble_parent(P, [S1_no, S2])
assert asm2 is None, "无 op_relation 应返回 None"
print("[smoke-4] 无 op_relation → 跳过组装 (None) ✓")

# ── 5. 加法 + max 关系 ──
S_add1 = NodeRecord(id="N4", claim="A = 3", level="L1", parent_ids=["N1"], op_relation="S1+S2")
S_add2 = NodeRecord(id="N5", claim="B = 7", level="L1", parent_ids=["N1"])
asm3, _ = sm._assemble_parent(P, [S_add1, S_add2])
assert asm3 is not None and abs(asm3 - 10.0) < 1e-6, f"加法组装错: {asm3}"
S_max1 = NodeRecord(id="N6", claim="A = 3", level="L1", parent_ids=["N1"], op_relation="max(S1,S2)")
asm4, _ = sm._assemble_parent(P, [S_max1, S_add2])
assert asm4 is not None and abs(asm4 - 7.0) < 1e-6, f"max 组装错: {asm4}"
print(f"[smoke-5] 加法 → {asm3:g} (期望 10) / max → {asm4:g} (期望 7) ✓")

print("\nALL SMOKE PASS")

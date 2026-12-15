"""S4 T0 mech8-general 臂: 与 run_t0_mech8.py 唯一差异 = use_general_stages=True。
general 思考动作分阶段注入 (2026-12-11 D 指令, P5 5231c3316):
质疑(分解) / 清洗(核验) / 反思(综合) 三段片段追加进主线三阶段 prompt。
目的: 真正的"提升测试臂"——r5 及以前全是同配置重复 (use_general_stages 默认 False,
2026-12-12 D 质疑"质疑有没有带"后核 cfg 确认), r6 才第一次实际带上质疑/清洗/反思。
对照: r1(0.596 基线) / r4,r5(同配置稳定性) / r6(本臂, 提升度量)。
无泄漏断言与 mech8 臂完全一致 (同 P1H_INDEX 门禁集)。
arm='t0_mech8_gs'。输出 oood-probe/sm-t0-mech8-gs-r{REP}.json。
"""
import sys, os, json, time, threading, tempfile
S1 = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/s1"
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)
# 2026-12-12 D 批准: 通用模板删了门禁(d)「标称→有效机制链」(GPU 专属, 占 19%),
# 抽成 T0 overlay 恢复 T0 行为。必须在 import prompts 之前设 env——prompts 在
# import 时读 env 定 P1H_INDEX。T0 系 runner 默认挂 overlay; --no-overlay 或
# 显式设 PFB_PROMPT_P1H_OVERLAY 可关闭/自定义。
# 例外: 显式设了 PFB_PROMPT_P1H_INDEX(整模板替换, 如 r12 lite 实验)时不挂默认
# overlay——整模板替换=实验者自管模板内容, 强拼 overlay 会污染实验臂。
# 2026-12-12 gate 层解耦 (--gate-split): 瘦身分解模板 (p1h_index_gatesplit.md) +
# 独立 gate 层 (GateSplitMixin._maybe_gate_split)。分解 agent 少看 prompt: 拆掉的
# 负载 (定量形式/推理链/域机制链) 由逐节点/逐父独立 gate 兜住 (单 LLM 无全树上下文)。
# gate-split 模式: PFB_GATESPLIT_AXES_FILE 指向 T0 域轴文件 (g-mech 域包, 通用层零
# 域词汇); 默认 overlay 照挂 (P1H_INDEX 保持全量供断言, 分解 prompt 实际用瘦模板,
# overlay 不污染瘦模板——两者是不同常量)。
GATE_SPLIT = "--gate-split" in sys.argv
if GATE_SPLIT:
    os.environ["PFB_GATESPLIT_AXES_FILE"] = f"{S1}/prompts/gatesplit_axes_t0.md"
if (not os.environ.get("PFB_PROMPT_P1H_OVERLAY")
        and not os.environ.get("PFB_PROMPT_P1H_INDEX")
        and "--no-overlay" not in sys.argv):
    os.environ["PFB_PROMPT_P1H_OVERLAY"] = f"{S1}/prompts/p1h_index_t0_overlay.md"
import s5_state_machine, prompts, s5_pipeline
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
assert s5_pipeline.__file__.startswith(S1), f"WRONG pipeline: {s5_pipeline.__file__}"
# mech6 正面断言 (与 mech8 臂一致)
assert "【标称→有效机制链（总门禁）】" in s5_pipeline.P1H_INDEX, "mech6 master gate MISSING"
assert "轴1 访问模式" in s5_pipeline.P1H_INDEX, "axis1 MISSING"
assert "轴2 执行路径 dispatch" in s5_pipeline.P1H_INDEX, "axis2 MISSING"
assert "轴3 缓存驻留层级" in s5_pipeline.P1H_INDEX, "axis3 MISSING"
assert "轴4 竞争条件" in s5_pipeline.P1H_INDEX, "axis4 MISSING"
assert "可辩护的量化忽略判据" in s5_pipeline.P1H_INDEX, "mech6 (e) de-golded MISSING"
assert ("只有六条都不满足" in s5_pipeline.P1H_INDEX
        or "只有七条都不满足" in s5_pipeline.P1H_INDEX), "gate count MISSING (6/7)"
# mech6 泄漏负面断言 (与 mech8 臂一致)
for _bad in ["util=(AI/ridge)", "cuBLAS", "向量核", "参数流/中间结果流/状态缓存流",
             "矩阵乘类与逐元素类", "技术淘汰/代际更替", "符号可否翻转", "≥5%", "九条"]:
    assert _bad not in s5_pipeline.P1H_INDEX, f"LEAK REMAINS: {_bad}"
import research_hook
research_hook._WEBLLM_BROKEN["flag"] = True
from s5_state_machine import DecompStateMachine, ObjectiveConfig

q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()
assert "【前提审计】" not in q, "mech arm must not contain audit warning"

REPS = sys.argv[1:] or ["1"]
# 2026-12-12: 机械 hook 臂 (r7+): --hooks 打开 T26 公式门禁(存在性/形式) +
# 闭合等价门禁(公式算值≠写值, mech_closure 单源判据)。r6 不带 = 纯 general_stages
# 臂, 可复跑; r7 起带 hook = "general_stages + 机械谓词在环内"臂。
# 2026-12-12 T37: --structure 打开结构门禁(op_relation 标注 + 树级机械闭合 +
# 结构核验反馈回路)。与 --hooks 正交可叠加。
HOOKS = "--hooks" in REPS
STRUCTURE = "--structure" in REPS
LEAF_AUDIT = "--leaf-audit" in REPS
FACTOR_GATE = "--factor-gate" in REPS
# --max-nodes N: 覆盖硬顶（验证 gate(h) 需要更高预算让树自然收敛，不撞顶）。
# 成对删除旗标+值，防值被误当 rep（--rep 11 同源 bug）。
MAX_NODES = 160
_clean = []
_i = 0
while _i < len(REPS):
    _v = REPS[_i]
    if _v == "--max-nodes" and _i + 1 < len(REPS):
        MAX_NODES = int(REPS[_i + 1]); _i += 2; continue
    if _v == "--max-nodes":
        _i += 1; continue  # 值缺失: 丢弃旗标, 不让它漏进 REPS 当 rep 名
    if _v.startswith("--max-nodes="):
        MAX_NODES = int(_v.split("=", 1)[1]); _i += 1; continue
    _clean.append(_v); _i += 1
REPS = _clean
REPS = [r for r in REPS if r not in ("--hooks", "--structure", "--leaf-audit", "--gate-split", "--factor-gate")]
GATE_KW = {"use_formula_gate": HOOKS, "use_closure_gate": HOOKS,
           "use_structure_gate": STRUCTURE,
           "use_leaf_audit": LEAF_AUDIT,
           "use_gate_split": GATE_SPLIT,
           "use_factor_gate": FACTOR_GATE}
for REP in REPS:
    out_fp = f"{AB}/oood-probe/sm-t0-mech8-gs-r{REP}.json"
    if os.path.exists(out_fp):
        print(f"[skip] rep {REP} exists", flush=True)
        continue
    qid = f"oood-s4-t0-mech8-gs-sm-r{REP}"
    print(f"[start] rep {REP} {time.strftime('%H:%M:%S')} "
          f"(mech8 + use_general_stages=True + hooks={HOOKS})", flush=True)
    sm = DecompStateMachine(q, qid=qid, cfg=ObjectiveConfig(max_nodes=MAX_NODES, max_depth=6,
                                                             use_general_stages=True,
                                                             **GATE_KW))
    # 运行时守卫: cfg 必须真的带上了 general 阶段 (2026-12-12 教训: 汇报"新版"前必须核 cfg)
    assert getattr(sm.cfg, "use_general_stages", False) is True, "cfg NOT carrying use_general_stages"
    assert (getattr(sm.cfg, "use_formula_gate", False) is HOOKS
            and getattr(sm.cfg, "use_closure_gate", False) is HOOKS
            and getattr(sm.cfg, "use_structure_gate", False) is STRUCTURE
            and getattr(sm.cfg, "use_leaf_audit", False) is LEAF_AUDIT
            and getattr(sm.cfg, "use_gate_split", False) is GATE_SPLIT), "hooks/structure/leaf-audit/gate-split cfg mismatch"
    t0 = time.time()
    # 增量 checkpoint (2026-12-12 r12 教训: 原先只在 run 结束 dump 一次,
    # 中途 SIGTERM = 整轮白跑)。每 30s 原子快照 sm.nodes, 被杀最多丢 30s。
    ckpt_fp = f"{out_fp}.ckpt"
    _stop_ckpt = threading.Event()
    def _ckpt_loop():
        while not _stop_ckpt.wait(30):
            try:
                snap = [{"id": n.id, "claim": n.claim, "level": n.level,
                         "status": n.status, "edge_type": n.edge_type,
                         "parent_ids": n.parent_ids}
                        for n in sm.nodes]
                fd, tmp = tempfile.mkstemp(dir=os.path.dirname(ckpt_fp), suffix=".tmp")
                with os.fdopen(fd, "w") as f:
                    json.dump({"qid": qid, "n_nodes": len(snap), "nodes": snap,
                               "at": time.strftime("%H:%M:%S")}, f, ensure_ascii=False)
                os.replace(tmp, ckpt_fp)
            except Exception as e:
                print(f"[CKPT-WARN] {e}", flush=True)
    _t = threading.Thread(target=_ckpt_loop, daemon=True)
    _t.start()
    res = sm.run()
    _stop_ckpt.set(); _t.join(timeout=2)
    out = {"qid": qid, "arm": "t0_mech8_gs", "audit_source": None,
           "cfg": {"max_nodes": MAX_NODES, "max_depth": 6, "use_general_stages": True,
                   "use_formula_gate": HOOKS, "use_closure_gate": HOOKS,
                   "use_structure_gate": STRUCTURE, "use_leaf_audit": LEAF_AUDIT,
                   "use_gate_split": GATE_SPLIT,
                   "mech_patches": ["mech8-maxnodes160"]},
           "question": q,
           "wall_sec": round(time.time() - t0, 1),
           "final_state": res.final_state, "n_nodes": len(res.nodes),
           "nodes": [{"id": n.id, "claim": n.claim, "level": n.level, "source": n.source,
                      "status": n.status, "edge_type": n.edge_type, "parent_ids": n.parent_ids,
                      # r11 修 (2026-12-12): op_relation/formula 此前漏存——
                      # 标注 pass 写的值全丢在内存里, 事后分析看不到 (r10 实证 0/160 有该字段)。
                      "op_relation": getattr(n, "op_relation", ""),
                      "formula": getattr(n, "formula", ""),
                      # r15 修 (2026-12-12): gate 层产物 (reasoning/evidence/corrected_claim/
                      # rework_count/description) 此前全丢——gate 写的推理链只活在 checkpoint 树,
                      # 最终产物里全树 reasoning 为空, 事后无法核验 gate 到底修了什么。
                      "reasoning": getattr(n, "reasoning", ""),
                      "description": getattr(n, "description", ""),
                      "evidence": getattr(n, "evidence", ""),
                      "corrected_claim": getattr(n, "corrected_claim", ""),
                      "rework_count": getattr(n, "rework_count", 0)}
                     for n in res.nodes],
           "rework_events": res.rework_events,
           "rounds_log": res.rounds_log[-30:]}
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    try: os.remove(ckpt_fp)  # 正式产物已落, ckpt 使命结束
    except OSError: pass
    from collections import Counter
    lv = dict(sorted(Counter(n["level"] for n in out["nodes"]).items()))
    print(f"[done] rep {REP}: {out['n_nodes']} nodes {lv}, {out['wall_sec']}s, state={out['final_state']} {time.strftime('%H:%M:%S')}", flush=True)
print("[all-done]", flush=True)

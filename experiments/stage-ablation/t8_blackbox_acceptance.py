# -*- coding: utf-8 -*-
"""T8 验收脚本（任务卡验收 2/3/4）：黑盒收口固化 standalone 验证。

轻量——不跑全状态机：
- 验收 2: synthesize_answer 对 runs-s5-sm-l4-disambig.json 现有 nodes 单独跑一次。
  仅 merge 步走真实 27b（单次调用，~2min）；per-level 段用 mock 占位
  （acceptance 目标是验证 merge 拼黑盒段 + 4 字段检查 + 完备性函数，
  不是重新综合 300 节点）。27b 调用失败 → 报错退出，不假装成功。
- 验收 3: check_blackbox_completeness 纯 Python 验证（dict + NodeRecord 双兼容）。
- 验收 4: blackbox_closure=False 回滚验证（mock 捕获 merge prompt，确认不含黑盒段；
  不调 27b，零成本）。

用法: cd experiments/stage-ablation && python3 t8_blackbox_acceptance.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_D = '/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts'
_A = '/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts'
for _p in (_D, _A, HERE):
    sys.path.insert(0, _p)
os.chdir(HERE)
# SM_SYNTH_FULL=1: 关掉 per-level 段截断（L4 173 节点 24K chars，默认只保头 8000+尾 4000）
# ——E1 的 merge prompt 带全 300 节点，mock 需要完整节点段才能还原同等信息量。
# （per-level 走 mock 不耗 token；merge 走真实 27b，max_tokens=48000 与 FULL 语义一致。）
os.environ["SM_SYNTH_FULL"] = "1"

import s5_state_machine as sm
from s5_state_machine import NodeRecord, ObjectiveConfig, synthesize_answer
from blackbox_closure import check_blackbox_completeness, build_blackbox_prompt

RUNS = "runs-s5-sm-l4-disambig.json"
MERGE_MARK = "合并成一份完整最终答案"  # merge prompt 独有标志（per-level 段用"回答原问题中该层涉及的部分"）

captured = {"merge_prompts": []}


# E1 对齐: merge prompt 在原【问题】后、黑盒段前还有"原有要求——完整保留推导链+数值/公式"
# 段（blackbox-probe.py build_prompt L45-48）。acceptance 里给 merge prompt 补上同一段，
# 使 27b 看到的结构与 E1（14 承重黑盒）同构。只改 acceptance 捕获的 prompt，不动核心逻辑。
E1_ORIG_REQ = (
    "【原有要求——完整保留推导链+数值/公式】\n"
    "完整保留推导链+数值/公式（不要只给结论）：每个公式必须展示代入过程和具体数值，"
    "每个数值结论必须能追溯到它由哪些节点算出来。每条结论标来源节点 id，"
    "不要臆造节点中不存在的事实。如果不同节点之间存在矛盾（如同一参数在不同节点的取值），"
    "取多数一致的值并注明分歧。\n\n"
)


def mock_call_llm(prompt, max_tokens=8000, timeout=600, retries=2, seed=None,
                  temperature=0.7, top_p=0.95, enable_thinking=False, real_fn=None):
    """per-level 段 → mock（返回 prompt 里的真实节点段，保留节点上下文）；
    merge 步 → 记录 prompt + 走真实 27b。

    mock 说明：真实 per-level 综合会把节点 claim 压成引用节点 id 的散文。
    这里直接回传 prompt 中的【第 X 层事实】节点段，merge 步就能看到节点
    id/claim/status——与 E1 探针（全节点 claim 列表）同构，
    保证黑盒表能引用真实 N-id。acceptance 目标仍是单次真实 27b 调用。
    """
    if MERGE_MARK in prompt:
        # E1 对齐: 在黑盒段前插入原有要求段（若尚未包含）
        if "原有要求" not in prompt and "黑盒收口指令" in prompt:
            _i = prompt.find("【任务全景")
            prompt = prompt[:_i] + E1_ORIG_REQ + prompt[_i:] if _i >= 0 else prompt
        captured["merge_prompts"].append(prompt)
        if real_fn is None:
            # 回滚验证（零成本）：merge 步也走 mock，只捕获 prompt 断言不含黑盒段
            return ("（mock merge 占位，零成本回滚验证）", None)
        return real_fn(prompt, max_tokens=max_tokens, timeout=timeout, retries=retries,
                       temperature=temperature, top_p=top_p)
    # per-level: 抽取节点段回传（保节点上下文，去 evidence 噪声——
    # 真实 per-level 综合产物是引用节点 id 的散文，不含 evidence 原文；
    # mock 若带 80c×N 条 evidence 会稀释 merge prompt、挤薄黑盒表）
    _mk = "【第"
    _i = prompt.rfind(_mk)
    _seg = prompt[_i + len(_mk):] if _i >= 0 else prompt[-4000:]
    _lines = []
    for _ln in _seg.splitlines():
        _m = re.match(r"\s*(N\d+)\s*\(([^)]*)\):\s*(.*?)\s*\[status=(\w+)", _ln)
        if _m:
            _lines.append(f"{_m.group(1)} ({_m.group(2)}; status={_m.group(4)}): {_m.group(3)}")
    _dense = "\n".join(_lines) if _lines else _seg
    # 不截断（或大预算）：E1 的 merge prompt 带全 300 节点 claim，模型据此判承重；
    # mock 若截断 L4(173 节点) 会让模型看不到全部 degraded/pending 节点 → 黑盒表偏薄。
    _hdr = ("（第层综合：以下为该层已核验事实，综合时每条结论标来源节点 id，"
            "保留推导链+数值/公式）\n")
    return (_hdr + _dense[:20000], None)


def main():
    d = json.load(open(RUNS))
    question = d["question"]
    nodes = [NodeRecord(**n) for n in d["nodes"]]
    print(f"[T8] 载入 {len(nodes)} 节点 (qid={d.get('qid')})", flush=True)

    # ── 验收 4（先跑，零成本）: 回滚验证 blackbox_closure=False ──
    cfg_off = ObjectiveConfig(blackbox_closure=False)
    sm.call_llm = lambda *a, **kw: mock_call_llm(*a, **kw, real_fn=None)
    s_off = synthesize_answer(question, nodes, d.get("qid", "l4-disambig"), cfg=cfg_off)
    p_off = captured["merge_prompts"][-1]
    assert "黑盒收口指令" not in p_off, "回滚失败: blackbox_closure=False 时 merge prompt 仍含黑盒段"
    assert s_off["blackbox_section_found"] is False and s_off["blackbox_completeness"] is None
    assert "blackbox_section_found" in s_off and "n_blackboxes" in s_off \
        and "intervals_reasonable" in s_off and "worst_case_flip_assessed" in s_off
    print("[T8] 验收4 PASS: blackbox_closure=False → merge prompt 不含黑盒段, 4 字段默认值在位", flush=True)

    # ── 验收 2: 真实 merge（单次 27b 调用）──
    import ablation_harness
    sm.call_llm = lambda *a, **kw: mock_call_llm(*a, **kw, real_fn=ablation_harness.call_llm)
    cfg_on = ObjectiveConfig(blackbox_closure=True)
    s_on = synthesize_answer(question, nodes, d.get("qid", "l4-disambig"), cfg=cfg_on)
    # 先落盘 answer（断言失败也能检视黑盒表结构）
    with open("t8-blackbox-answer.txt", "w") as f:
        f.write(s_on.get("answer") or "")
    p_on = captured["merge_prompts"][-1]
    assert "黑盒收口指令" in p_on, "merge prompt 未拼黑盒段"
    assert "177 个 verified" in p_on and "82 个 degraded" in p_on and "41 个 pending" in p_on
    answer = s_on["answer"]
    assert answer and len(answer) > 1000, f"27b 返回异常短: {len(answer or '')} chars"
    assert s_on["blackbox_section_found"] is True, "黑盒节未找到"
    assert s_on["n_blackboxes"] >= 10, f"n_blackboxes={s_on['n_blackboxes']} < 10"
    assert s_on["intervals_reasonable"] is True, "区间不合理"
    print(f"[T8] 验收2 PASS: blackbox_section_found=True, n_blackboxes={s_on['n_blackboxes']}, "
          f"intervals_reasonable=True, flip_assessed={s_on['worst_case_flip_assessed']}, "
          f"answer={len(answer)}c", flush=True)

    # ── 验收 3: 完备性函数（纯 Python，dict + NodeRecord 双兼容）──
    r_obj = check_blackbox_completeness(nodes, answer)
    r_dic = check_blackbox_completeness(d["nodes"], answer)
    assert r_obj == r_dic, "NodeRecord vs dict 结果不一致"
    assert set(r_obj.keys()) == {"total_degraded", "referenced_by_verified",
                                 "in_blackbox_table", "missing"}
    assert isinstance(r_obj["missing"], list)
    assert s_on["blackbox_completeness"] == r_obj, "返回值 blackbox_completeness 与函数直调不一致"
    print(f"[T8] 验收3 PASS: total_degraded={r_obj['total_degraded']}, "
          f"referenced_by_verified={len(r_obj['referenced_by_verified'])}, "
          f"in_blackbox_table={len(r_obj['in_blackbox_table'])}, missing={r_obj['missing']}", flush=True)

    # 落盘验收回执
    with open("t8-blackbox-answer.txt", "w") as f:
        f.write(answer or "")
    receipt = {
        "task": "T8-blackbox-closure-stop",
        "acceptance": {
            "2_standalone_synth": {
                "blackbox_section_found": s_on["blackbox_section_found"],
                "n_blackboxes": s_on["n_blackboxes"],
                "intervals_reasonable": s_on["intervals_reasonable"],
                "worst_case_flip_assessed": s_on["worst_case_flip_assessed"],
                "answer_chars": len(answer),
            },
            "3_completeness": r_obj,
            "4_rollback": {"prompt_has_blackbox_segment": False, "fields_present": True},
        },
        "source_run": RUNS,
    }
    with open("t8-blackbox-closure-receipt.json", "w") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=1)
    print("[T8] 全部验收 PASS, 回执 → t8-blackbox-closure-receipt.json", flush=True)


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print(f"[T8] FAIL: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        # 27b 调用失败等 → 报错退出，不假装成功
        import traceback
        print(f"[T8] FATAL: {type(e).__name__}: {e}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)

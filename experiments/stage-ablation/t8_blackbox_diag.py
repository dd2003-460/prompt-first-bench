# -*- coding: utf-8 -*-
"""T8 诊断：merge 答案里黑盒表的 N-id 分布（单次 27b 调用，与 acceptance 同 prompt）。"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
_D = '/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts'
_A = '/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts'
for _p in (_D, _A, HERE):
    sys.path.insert(0, _p)
os.chdir(HERE)
import s5_state_machine as sm
from s5_state_machine import NodeRecord, ObjectiveConfig, synthesize_answer

RUNS = "runs-s5-sm-l4-disambig.json"
MERGE_MARK = "合并成一份完整最终答案"
cap = {"merge_prompts": []}

def mock_call_llm(prompt, max_tokens=8000, timeout=600, retries=2, seed=None,
                  temperature=0.7, top_p=0.95, enable_thinking=False, real_fn=None):
    if MERGE_MARK in prompt:
        cap["merge_prompts"].append(prompt)
        return real_fn(prompt, max_tokens=max_tokens, timeout=timeout, retries=retries,
                       temperature=temperature, top_p=top_p)
    _mk = "【第"
    _i = prompt.rfind(_mk)
    _seg = prompt[_i + len(_mk):] if _i >= 0 else prompt[-4000:]
    return (f"（第层综合 mock：以下节点事实已核验）\n{_seg[:12000]}", None)

d = json.load(open(RUNS))
nodes = [NodeRecord(**n) for n in d["nodes"]]
import ablation_harness
sm.call_llm = lambda *a, **kw: mock_call_llm(*a, **kw, real_fn=ablation_harness.call_llm)
s = synthesize_answer(d["question"], nodes, d.get("qid", "l4-disambig"), cfg=ObjectiveConfig(blackbox_closure=True))
answer = s["answer"]
open("t8-diag-answer.txt", "w").write(answer or "")

# 诊断：黑盒收口出现位置 + 各窗口 N-id 计数
positions = [m.start() for m in re.finditer("黑盒收口", answer)]
print("黑盒收口 出现位置:", positions, "总长:", len(answer))
for pos in positions:
    for win in (4000, 8000, 16000):
        ids = set(re.findall(r"N\d+", answer[pos:pos+win]))
        print(f"  pos={pos} win={win}: {len(ids)} ids")
# 全文计数
all_ids = set(re.findall(r"N\d+", answer))
print("全文 N-id 数:", len(all_ids))
# 表格行特征
tbl = [ln for ln in answer.splitlines() if re.search(r"N\d+", ln)]
print("含 N-id 的行数:", len(tbl))
for ln in tbl[:25]:
    print("   ", ln[:150])
print("acceptance fields:", {k: s[k] for k in ("blackbox_section_found","n_blackboxes","intervals_reasonable","worst_case_flip_assessed")})
print("completeness:", {k: (v if isinstance(v,int) else v[:12]) for k,v in s["blackbox_completeness"].items()})

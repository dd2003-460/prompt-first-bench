#!/usr/bin/env python3
# 验证 s1 synthesis.py 的 CODE 工具（2026-12-11 移植）。
# 最便宜路径：加载已有 T0 checkpoint 节点树 → 只跑 merge 步 + CODE 循环（不重跑节点树）。
# 用法: python3 verify_code_tool.py <checkpoint_dir> [qid]
import sys, os, json, glob, time
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = f"{AB}/oood-probe/s1"
CKPT = sys.argv[1]
QID = sys.argv[2] if len(sys.argv) > 2 else "t0-code-verify"

sys.path.insert(0, AB)
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts")
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/scripts")
sys.path.insert(0, S1)
os.chdir(AB)

import s5_state_machine
assert s5_state_machine.__file__.startswith(S1), f"WRONG SM: {s5_state_machine.__file__}"
import prompts
assert prompts.__file__.startswith(S1), f"WRONG prompts: {prompts.__file__}"
from synthesis import synthesize_answer
from s5_state_machine import NodeRecord

# 加载 checkpoint 节点树（嵌套目录：1/1.1/1.1.3/node.json）
files = glob.glob(f"{CKPT}/**/node.json", recursive=True)
def _key(p):
    rel = p[len(CKPT.rstrip('/'))+1:-len('/node.json')]
    import re as _re
    return tuple(int(x) for x in _re.findall(r'\d+', rel))
files = sorted(files, key=_key)
print(f"[verify] {len(files)} nodes from {CKPT}", flush=True)
nodes = []
for f in files:
    d = json.load(open(f))
    kw = {k: d[k] for k in d if k in NodeRecord.__dataclass_fields__}
    nodes.append(NodeRecord(**kw))
print(f"[verify] levels: {sorted(set(n.level for n in nodes))}", flush=True)

# 题面（T0）
q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()

t0 = time.time()
res = synthesize_answer(q, nodes, QID)
print(f"\n[verify] DONE in {time.time()-t0:.0f}s", flush=True)
print(f"[verify] code_runs: {res.get('code_runs')}", flush=True)
print(f"[verify] coverage: {res.get('coverage')}, depth: {res.get('depth')}", flush=True)
ans = res.get("answer") or ""
print(f"[verify] answer len: {len(ans)}c", flush=True)
print(f"[verify] answer has <<CODE>> residue: {'<<CODE' in ans}", flush=True)
print(f"[verify] answer has 执行结果 marker: {'[代码执行]' in ans}", flush=True)
out = f"/tmp/code-tool-verify-{QID}.json"
json.dump({"qid": QID, "ckpt": CKPT, "code_runs": res.get("code_runs"),
           "coverage": res.get("coverage"), "depth": res.get("depth"),
           "answer_len": len(ans), "wall_sec": round(time.time()-t0, 1),
           "answer": ans},  # 2026-12-11: 存全文——A3 锚点数值抽取需要
          open(out, "w"), ensure_ascii=False, indent=1)
print(f"[verify] saved {out}", flush=True)

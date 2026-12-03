"""T22 final step (run after rerun arm completes): judge L3b on the T22 arm + commit.
Usage: python3 t22_final_step.py
Idempotent: skips judge/commit if arm json missing or already committed.
"""
import sys, os, subprocess, time
OP = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe"
ARM = f"{OP}/sm-t0-r5e-conv-nobudget-T22.json"
LOG = f"{OP}/t22-rerun.log"
MECH_OUT = f"{OP}/mech-judge-T22-arm.json"

def sh(cmd):
    r = subprocess.run(cmd, shell=True, cwd="/Users/a1-6/Desktop/workspace/pfb")
    return r.returncode, (r.stdout or "") + (r.stderr or "")

# 1. rerun done?
if not os.path.exists(ARM):
    done = os.path.exists(LOG) and "[t22-all-done]" in open(LOG).read()
    if not done:
        print("NOT_DONE: arm json missing and no [t22-all-done] in log. "
              f"elapsed lines={sum(1 for _ in open(LOG)) if os.path.exists(LOG) else 0}")
        sys.exit(3)
    print("WARN: [t22-all-done] seen but arm json missing — rerun may have crashed.")
    print(open(LOG).read()[-2000:])
    sys.exit(3)

# 2. L3b judge
rc, out = sh(f"/usr/bin/python3 {OP}/mech_formula_judge.py {ARM} -o {MECH_OUT}")
print(out.strip())

# 3. parse L3b
import json
d = json.load(open(MECH_OUT))
l3b = d["summary"]["model_alignment_pass"]
npass = int(l3b.split("/")[0])
print(f"[t22-final] L3b = {l3b} (need >=3)")
anch = {k: v["status"] for k, v in d["L3_model_alignment"]["anchors"].items()}
print(f"[t22-final] anchors: {anch}")
# prefill:decode in synthesis node
synth = [n for n in json.load(open(ARM))["nodes"] if n.get("source") == "synthesis"]
print(f"[t22-final] synthesis nodes: {[n['id'] for n in synth]}")
for n in synth:
    if "prefill:decode" in n["claim"]:
        print(f"[t22-final] prefill:decode node: {n['claim'][:60]}")

# 4. commit arm + mech + update receipt
if npass >= 3:
    rc, out = sh(f"git add {ARM} {MECH_OUT} && "
                 f"git commit -q -m 'T22 全量重跑臂 + L3b={l3b} (端到端合成集成管线验证)' && "
                 f"git log --oneline -1")
    print(f"[t22-final] committed: {out.strip()}")
    print(f"[t22-final] DONE: L3b {l3b} >=3, arm committed.")
else:
    print(f"[t22-final] L3b {l3b} <3 — NOT committing arm; investigate.")
    sys.exit(4)

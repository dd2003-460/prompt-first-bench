"""侦察环节单测: 只跑 _recon_candidates() (模型出 query → research_hook 真检索),
不跑整轮 T0。验证: 真实检索结果里能否捞出 gold 候选 V100/3090。
用法: python3 recon_probe.py  (在 oood-probe/ 下, 需 vLLM 8787 + 网络)"""
import sys, os
sys.path.insert(0, ".")
sys.path.insert(0, "..")
sys.path.insert(0, "s1")
os.chdir(os.path.dirname(os.path.abspath(__file__)))

q = open("../../../bench/questions/q0-deploy-27b.txt").read().strip()
print("题面:", q[:120], "...")

from s5_state_machine import DecompStateMachine
sm = DecompStateMachine(question=q, qid="gpu")
block = sm._recon_candidates()
print("\n===== 侦察块 =====")
print(block or "(空)")
low = block.lower()
for cand in ["v100", "3090"]:
    print(f"  {cand} in 侦察块:", cand in low)

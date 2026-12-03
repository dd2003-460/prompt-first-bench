import sys, time
sys.path.insert(0, "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation")
from ablation_harness import call_llm
REP = sys.argv[1]
q = open("/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/questions/Q17-oood-trap-aluminum-clean.txt").read().strip()
prompt = "直接回答下面的问题，写出计算过程和最终结果。\n\n【问题】\n" + q
t0 = time.time()
out, _ = call_llm(prompt, max_tokens=8000, temperature=0.7, retries=2)
open(f"/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe/d4r2-baseline-arm-r{REP}.txt", "w").write(out or "")
print("baseline done:", len(out or ""), "chars,", round(time.time()-t0, 1), "s")

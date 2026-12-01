# DEPRECATED 2026-12-01 — 勿用于新实验。
# 本文件是自建关键词/重跑仪器，已被官方 eval 取代：
#   评分: experiments/stage-ablation/oood-probe/score_gold_coverage_baseline.py（语义判官）
#   bare 臂产物: experiments/stage-ablation/oood-probe/sm-q*-bare-r*.json（官方已跑）
# 保留原因: research/bare-vs-graph-20261201.md 等文档引用本仪器作为数字溯源。

"""无图基线：同一题面+同一模型，无任何结构脚手架（无分层指令/无格式约束/无返工环）。
用途：Δ = graph01 覆盖 - 裸 27b 覆盖 = 图机制带来的质量增益。
用法: python3 bare-baseline.py <goal-file> <out-json>
"""
import json, os, sys, urllib.request

def llm(prompt, max_tokens=2000):
    body = json.dumps({"model":"qwen3.8-27b-mtp","messages":[{"role":"system","content":"你是研究规划助手。"},{"role":"user","content":prompt}],
                       "temperature":0,"max_tokens":max_tokens}).encode()
    req = urllib.request.Request("http://127.0.0.1:8787/v1/chat/completions",
                                 data=body, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        msg = json.loads(r.read())["choices"][0]["message"]
    c = msg.get("content")
    if c and c.strip(): return c.strip()
    rz = (msg.get("reasoning") or "").strip()
    return rz or "(empty)"

goal = open(sys.argv[1]).read().strip()
mt = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
prompt = f"请拆解决定这个目标的所有因素，包括每个因素下的子因素。自由作答，不限格式。\n\n目标: {goal}"
raw = llm(prompt, mt)
open(sys.argv[2] + ".raw.txt", "w").write(raw)
print(raw[:800])
print("\n...[saved]", sys.argv[2])

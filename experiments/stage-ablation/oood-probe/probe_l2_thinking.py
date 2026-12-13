#!/usr/bin/env python3
"""抓 27b 在 L2 分解时的 thinking 链: 重放 r5 的 L2 批次 (5 个 L1 父),
enable_thinking=True, 把 reasoning_content 原文落盘供 D 审阅。
"""
import json, os, sys, time, urllib.request

AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
S1 = f"{AB}/oood-probe/s1"
sys.path.insert(0, AB)
sys.path.insert(0, S1)
os.chdir(AB)
os.environ["PFB_PROMPT_P1H_INDEX_GATESPLIT"] = f"{S1}/prompts/p1h_index_structfirst_slim.md"
import prompts

MURL, MMODEL = "http://127.0.0.1:8787/v1/chat/completions", "qwen3.8-27b-mtp"

q = open(f"{S1}/../q0-minq-struct.txt").read().strip()
d = json.load(open(f"{S1}/../probe-glayer-27b.json"))
l1 = [n for n in d["nodes"] if n["level"] == "L1"]
parents_block = "\n".join(f"{n['id']} [{n['level']}]: {n['claim']}" for n in l1)

prompt = prompts.P1H_INDEX_GATESPLIT.format(
    question=q, confirmed_block="（暂无）", parents_block=parents_block, start=len(d["nodes"]) + 1)
# r5 探针开了 use_general_stages → 分解 prompt 尾部追加 DECOMP_FRAGMENT (忠实重放)
from general_stages import DECOMP_FRAGMENT
prompt += DECOMP_FRAGMENT
# 多父批次指令 (与 s5_mixins._decompose_layer len(parents)>1 分支逐字一致)
prompt += (
    f"\n\n【重要】本批次有 {len(l1)} 个父节点：{', '.join(n['id'] for n in l1)}。"
    f"每个子节点必须加 `parent` 字段指定它属于哪个父节点（值必须是上述 id 之一）。"
    f"不要把所有子节点都挂在同一个父节点下。")

body = json.dumps({"model": MMODEL, "messages": [{"role": "user", "content": prompt}],
                   "temperature": 0.7, "top_p": 0.95, "max_tokens": 32000,
                   "enable_thinking": True}).encode()
req = urllib.request.Request(MURL, data=body, headers={"Content-Type": "application/json"})
t0 = time.time()
print(f"[probe-think] prompt_len={len(prompt)} thinking=ON, calling...", flush=True)
with urllib.request.urlopen(req, timeout=1800) as r:
    data = json.loads(r.read())
dt = time.time() - t0
msg = data["choices"][0]["message"]
think = msg.get("reasoning_content") or msg.get("reasoning") or ""
content = msg.get("content") or ""
print(f"[probe-think] done {dt:.0f}s thinking_chars={len(think)} content_chars={len(content)}", flush=True)
out = {"model": MMODEL, "wall_sec": round(dt, 1), "prompt_len": len(prompt),
       "parents": [n["id"] for n in l1],
       "thinking": think, "content": content}
with open(f"{S1}/../probe-l2-thinking.json", "w") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"[probe-think] saved → probe-l2-thinking.json", flush=True)

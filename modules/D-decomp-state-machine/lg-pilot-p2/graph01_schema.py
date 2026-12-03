"""
graph01 schema/常量/LLM 客户端 (原 graph01.py 14-45 行搬移, 逐行等价)。
"""
import json, os, urllib.request
from typing import TypedDict, List

MAX_REWORKS = 6
ZERO_PROGRESS_LIMIT = 2

class S(TypedDict, total=False):
    goal: str
    factors: List[dict]
    gaps: List[dict]
    reworks: int
    last_fill_delta: int
    zero_progress_count: int
    llm_stop: bool
    fail_items: List[str]
    challenges: List[dict]
    locked: List[dict]      # 未被质疑的一级因素, 定向rework时锁定原样保留
    rewrite_ids: List[str]  # 本轮需重写的一级因素id
    expected_ids: List[str] # 定向rework后被质疑id, ortho-check执法target-lost(消费后清)
    evidence: str           # 缺口检索证据 (gap_retrieve 累积填充, 回喂 decompose 的 ev_block)
    retrieved_gaps: List[str]  # 已检索过的 gap id (防死循环去重)
    ext_zero_gaps: List[str]   # external 缺口穷尽检索后仍零命中 (gate 据此 interrupt 外查)
    trace: List[str]

def llm(prompt, tag, max_tokens=2000, model=None):
    m = model or os.environ.get("MODEL") or "qwen3.8-27b-mtp"
    body = json.dumps({"model":m,"messages":[{"role":"system","content":"你是研究规划助手。严格按要求的格式输出，不要解释。"},{"role":"user","content":prompt}],"max_tokens":max_tokens,"temperature":0}).encode()
    req = urllib.request.Request("http://127.0.0.1:8787/v1/chat/completions",data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=300) as r:
        msg = json.loads(r.read())["choices"][0]["message"]
    c = msg.get("content")
    if c: return c.strip()
    rz = msg.get("reasoning") or ""
    tl = [ln.strip() for ln in rz.splitlines() if "\t" in ln]
    return "\n".join(tl[-8:]) if tl else rz.strip()[-300:]

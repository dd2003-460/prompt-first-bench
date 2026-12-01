"""LG 带环状态机最小探针: decompose->challenge->search->verify->gate, gate 可环回 challenge."""
import os
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver


class State(TypedDict, total=False):
    goal: str
    trace: List[str]
    reworks: int


def _llm(tag: str) -> str:
    import json
    import urllib.request
    body = json.dumps({
        "model": "qwen3.8-27b-mtp",
        "messages": [
            {"role": "system", "content": "你是研究分解助手。用不超过50个字回答。"},
            {"role": "user", "content": f"[{tag}] 把目标『{os.environ.get('GOAL', 'X')}』拆成3个子问题，逐行列出。"},
        ],
        "max_tokens": 500,
        "temperature": 0,
    }).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:8787/v1/chat/completions",
        data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"].strip()[:200]


def decompose(s: State) -> dict:
    out = _llm("decompose")
    return {"trace": s.get("trace", []) + [f"decompose:{out[:40]}"], "reworks": s.get("reworks", 0)}


def challenge(s: State) -> dict:
    out = _llm("challenge")
    return {"trace": s.get("trace", []) + [f"challenge:{out[:40]}"]}


def search(s: State) -> dict:
    out = _llm("search")
    return {"trace": s.get("trace", []) + [f"search:{out[:40]}"]}


def verify(s: State) -> dict:
    out = _llm("verify")
    return {"trace": s.get("trace", []) + [f"verify:{out[:40]}"]}


def gate(s: State) -> dict:
    # 强制首判失败开关: 仅当 env 置位 且 轨迹里没有 gate:FAIL 时判 FAIL（保证恰好一次）
    if os.environ.get("FORCE_FAIL_FIRST") == "1" and not any(t.startswith("gate:FAIL") for t in s.get("trace", [])):
        return {"trace": s.get("trace", []) + ["gate:FAIL"]}
    return {"trace": s.get("trace", []) + ["gate:PASS"]}


def route(s: State) -> str:
    if s.get("trace", [])[-1] == "gate:FAIL" and s.get("reworks", 0) < 2:
        return "challenge"
    return "end"


def build():
    g = StateGraph(dict)
    g.add_node("decompose", decompose)
    g.add_node("challenge", challenge)
    g.add_node("search", search)
    g.add_node("verify", verify)
    g.add_node("gate", gate)
    g.set_entry_point("decompose")
    g.add_edge("decompose", "challenge")
    g.add_edge("challenge", "search")
    g.add_edge("search", "verify")
    g.add_conditional_edges("verify", lambda s: "gate", {"gate": "gate"})
    g.add_conditional_edges("gate", route, {"challenge": "challenge", "end": END})
    return g

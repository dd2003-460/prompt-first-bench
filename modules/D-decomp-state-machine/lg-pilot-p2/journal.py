"""Execution Journal — 三职责分离之"审计日志"从 checkpoint 拆出。

LG checkpoint 同时承担 图定义/执行状态/审计日志 三职责 (2026-12-01 调研,
research/state-machine-survey.md)。本模块把审计日志拆成独立 append-only
JSONL 文件: checkpoint 损坏/丢失时执行时间线仍存活, 且可按 thread 回放。

职责边界: 只记"发生了什么"(node enter/exit), 不存 state 全量
(那是 checkpoint 的职责), 不参与路由 (那是图的职责)。
接入方式: LG 原生 callback (on_chain_start/end 带 langgraph_node metadata),
不改节点函数, 不 monkey-patch 编译后的图。
"""
import json, os, time
from langchain_core.callbacks import BaseCallbackHandler

class Journal:
    def __init__(self, path, thread_id):
        self.path = path
        self.thread_id = thread_id
        self._seq = 0
        if os.path.exists(path):
            with open(path) as f:
                self._seq = sum(1 for line in f if line.strip())

    def log(self, node, event, **kw):
        self._seq += 1
        rec = {"seq": self._seq, "thread": self.thread_id,
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "node": node, "event": event}
        rec.update(kw)
        with open(self.path, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

class JournalCallback(BaseCallbackHandler):
    """挂在 config['callbacks'] 上。

    注意: LG 的 on_chain_end metadata 不带 langgraph_node (实测, 2026-12-01),
    所以 exit 用 run_id→node 映射配对。enter 无 exit = 崩溃点定位信号。
    """
    def __init__(self, journal):
        super().__init__()
        self.j = journal
        self._run_nodes = {}
    def on_chain_start(self, serialized, inputs, run_id, **kwargs):
        node = (kwargs.get("metadata") or {}).get("langgraph_node")
        if node:
            self._run_nodes[run_id] = node
            self.j.log(node, "enter")
    def on_chain_end(self, outputs, run_id, **kwargs):
        node = self._run_nodes.pop(run_id, None)
        if node:
            self.j.log(node, "exit")

def count_lines(path):
    if not os.path.exists(path): return 0
    with open(path) as f: return sum(1 for l in f if l.strip())

def read_all(path):
    if not os.path.exists(path): return []
    with open(path) as f: return [json.loads(l) for l in f if l.strip()]

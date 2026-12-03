# origin: ai
"""确定性状态视图 (roadmap §3 第1层 + 第2层 bridge 降级)。
- update: 落 stage/node/gap_count/rework_count/trace(最近5条)/summary(模板拼, 不靠 LLM)
- event: 往 events 数组追加 {ts, kind, detail}; kind ∈ {gate_pass, gate_fail_rework, interrupt, done}
  (stage-gate bridge 降级: 不真调 stage_advance, 事件追加进同一 lg-status 文件供人/工具读)
原子写: tmp+rename; stdlib only; 尾部 --selftest。
"""
import json, os, sys, tempfile
from datetime import datetime

TRACE_KEEP = 5
EVENT_KINDS = ("gate_pass", "gate_fail_rework", "interrupt", "done", "phenom_pass")

def _now():
    return datetime.now().astimezone().isoformat()

def _blank(goal):
    return {"goal": goal, "stage": "", "node": "", "gap_count": None,
            "rework_count": None, "trace": [], "events": [],
            "summary": "", "updated_at": _now()}

class StatusWriter:
    def __init__(self, goal, path):
        self.goal, self.path = goal, path
        d = os.path.dirname(path)
        if d: os.makedirs(d, exist_ok=True)
        if not os.path.exists(path): self._write(_blank(goal))

    def _read(self):
        try:
            with open(self.path) as f: return json.load(f)
        except Exception:
            return _blank(self.goal)

    def _write(self, doc):
        doc["updated_at"] = _now()
        d = os.path.dirname(self.path) or "."
        fd, tmp = tempfile.mkstemp(prefix=".lg-status-", suffix=".tmp", dir=d)
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(doc, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except Exception:
            if os.path.exists(tmp): os.unlink(tmp)
            raise

    def update(self, stage, node, gap_count=None, rework_count=None,
               trace_line=None, summary=None):
        doc = self._read()
        doc["goal"], doc["stage"], doc["node"] = self.goal, stage, node
        if gap_count is not None: doc["gap_count"] = gap_count
        if rework_count is not None: doc["rework_count"] = rework_count
        if trace_line is not None:
            doc.setdefault("trace", []).append(trace_line)
            doc["trace"] = doc["trace"][-TRACE_KEEP:]
        doc["summary"] = summary or ("%s 进行中: %s" % (stage, node))
        self._write(doc)

    def event(self, kind, detail):
        if kind not in EVENT_KINDS: raise ValueError("bad event kind: %r" % kind)
        doc = self._read()
        doc.setdefault("events", []).append({"ts": _now(), "kind": kind, "detail": detail})
        self._write(doc)

def _selftest():
    tmp = tempfile.mkdtemp(prefix="lg-status-selftest-")
    p = os.path.join(tmp, "lg-status-test.json")
    w = StatusWriter("selftest-goal", p)
    for i in range(3):
        w.update("02.5", "gate", gap_count=3 - i, rework_count=i, trace_line="t%d" % i)
    w.event("gate_fail_rework", "items=['a']")
    w.event("interrupt", "single_source=['c2']")
    doc = json.load(open(p))
    for k in ("goal", "stage", "node", "gap_count", "rework_count",
              "trace", "events", "summary", "updated_at"):
        assert k in doc, "missing field %s" % k
    assert doc["goal"] == "selftest-goal" and doc["stage"] == "02.5" and doc["node"] == "gate"
    assert len(doc["trace"]) == 3 and len(doc["trace"]) <= TRACE_KEEP
    assert doc["rework_count"] == 2 and doc["gap_count"] == 1
    assert doc["summary"] == "02.5 进行中: gate"
    assert len(doc["events"]) == 2
    assert doc["events"][0]["kind"] == "gate_fail_rework"
    assert doc["events"][1]["kind"] == "interrupt"
    datetime.fromisoformat(doc["updated_at"])
    for e in doc["events"]:
        datetime.fromisoformat(e["ts"])
    assert not [f for f in os.listdir(tmp) if f.endswith(".tmp")], "leftover tmp file"
    print(json.dumps(doc, ensure_ascii=False, indent=1))
    print("SELFTEST PASS")

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(__doc__)

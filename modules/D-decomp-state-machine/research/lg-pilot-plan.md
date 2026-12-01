# origin: ai
# LG 带环状态机表达力探针 — 代码 + 任务书（2026-12-01, Lead 裁：可逆低成本，决定权在 Lead 不推回 D）

## 为什么做

1-loop 编排目前在我（Lead）脑子里的隐式状态，崩了/压缩了就断。D 2026-12-01 问
"LG 能继承完整状态机吗（质疑-信息搜集-校验）"。v19 判"不可用"是对那条**直线图**
的判决（state-machine-comparison.md），LG 的环表达力 + 崩溃续跑从未测过。
本探针 = 最小带环图 + sqlite checkpoint + 三项机器可查验收，零美元、<15min 本地算力。

## 派发前三问（Lead 自问自答）

1. 工具-域兼容：LangGraph 对带环状态机有原生定义（条件边+checkpointer）；
   langgraph 1.2.22 + langgraph-checkpoint-sqlite 3.1.3 本机已装（① pip list 实查）。✓
2. 地基一手事实：v19 失败根因=直线图无环+recursion limit，非 LG 表达力上限
   （② state-machine-comparison.md + qanda-ledger 2026-11-19）。
   SqliteSaver 导入路径 [待核验] → sub 先 import 测试。✓
3. 仪器效度：验收 A/B/C 机器可查（PASS/FAIL 行 + 轨迹 JSON），C（环转）是核心假设正面检验。✓

## 三项验收（预注册，跑前定死）

- **A 正常跑**：decompose→challenge→search→verify→gate 全链 END，decompose 恰好 1 次，reworks=0。
- **B 崩溃恢复**：跑到 ≥3 个 checkpoint 后 SIGKILL 子进程，同 thread_id 重启，
  从断点续跑完成，最终轨迹无节点重复（每节点恰好 1 次）。
- **C 环转（核心）**：FORCE_FAIL_FIRST=1 强制 gate 首判 FAIL，轨迹 challenge ≥2 次、
  reworks≥1，最终仍 END（环真的会转且能收敛）。

## 任务表

| 任务 | 依赖 | 读 | 写 | commits | 载体 |
|---|---|---|---|---|---|
| LP1 骨架+py_compile | — | ~100 | ~180 | 0 | 脚本-Lead（代码已写死，sub 落盘） |
| LP2 跑三项验收+落盘+commit | LP1 | ~30 | ~10 | 1 | sub-27b（本轮派发） |
| LP3 判决+登记 | LP2 | ~20 | ~15（本文件判决节） | 1 | 判断-Lead |

## 任务书（sub 唯一指令来源，逐字执行）

背景：LangGraph 带环状态机表达力探针。v19 直线图判"不可用"（无环），本探针测
环+崩溃续跑。下面两个文件的代码是 Lead 写死的，**逐字落盘，不要改写逻辑**
（唯一允许改动：SqliteSaver 导入路径，见步骤 2）。

环境事实：
- python3 = 本机 homebrew 3.14；langgraph 1.2.22 + langgraph-checkpoint-sqlite 3.1.3 已装
- 27b @ http://127.0.0.1:8787/v1，模型名 qwen3.8-27b-mtp，单飞（骨架已串行，勿并发）
- **禁止 pip install 任何东西**（骨架零第三方新依赖）

文件 1：`pfb/modules/D-decomp-state-machine/lg-pilot/graph.py`
```python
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
        "max_tokens": 150,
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
```

文件 2：`pfb/modules/D-decomp-state-machine/lg-pilot/pilot-run.py`
```python
"""driver: A 正常 / B 崩溃恢复 / C 环转。用法: python3 pilot-run.py [A|B|C]"""
import json
import os
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "ckpt.sqlite")
THREAD = "probe-" + sys.argv[1] if len(sys.argv) > 1 else "probe-A"
RESULT = os.path.join(HERE, f"result-{sys.argv[1] if len(sys.argv) > 1 else 'A'}.json")

CHILD = """
import json, os, sys
sys.path.insert(0, {here!r})
from graph import build
from langgraph.checkpoint.sqlite import SqliteSaver
ck = SqliteSaver.from_conn_string({db!r})
app = build().compile(checkpointer=ck)
cfg = {{"configurable": {{"thread_id": {thread!r}}}}}
final = app.invoke({{"goal": os.environ.get("GOAL", "X"), "trace": [], "reworks": 0}}, cfg)
with open({result!r}, "w") as f:
    json.dump(final, f, ensure_ascii=False)
print("DONE", file=sys.stderr)
"""


def run_child(timeout):
    code = CHILD.format(here=HERE, db=DB, thread=THREAD, result=RESULT)
    p = subprocess.Popen([sys.executable, "-c", code], stderr=subprocess.PIPE,
                         stdout=subprocess.DEVNULL, env=os.environ.copy())
    t0 = time.time()
    while time.time() - t0 < timeout:
        if p.poll() is not None:
            break
        time.sleep(0.5)
    return p


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "A"
    os.environ["GOAL"] = "把本地27B的autoresearch系统做成可发表benchmark"
    if tag == "A":
        p = run_child(600)
        ok = os.path.exists(RESULT)
        st = json.load(open(RESULT)) if ok else {}
        tr = st.get("trace", [])
        a_pass = ok and tr.count("decompose") == 1 and st.get("reworks", 0) == 0 and tr[-1] == "gate:PASS"
        print(f"A_PASS={a_pass} trace_len={len(tr)} reworks={st.get('reworks')}")
        print("TRACE:", " | ".join(tr))
    elif tag == "B":
        if os.path.exists(RESULT):
            os.remove(RESULT)
        p = run_child(15)          # 跑到中途(~2-3节点)
        if p.poll() is None:
            p.send_signal(signal.SIGKILL)
            p.wait()
        time.sleep(1)
        p2 = run_child(600)        # 同 thread_id 重启, 应从断点续跑
        ok = os.path.exists(RESULT)
        st = json.load(open(RESULT)) if ok else {}
        tr = st.get("trace", [])
        seen = {}
        for t in tr:
            seen[t.split(":")[0]] = seen.get(t.split(":")[0], 0) + 1
        dup = {k: v for k, v in seen.items() if v > 1}
        b_pass = ok and not dup and len(tr) >= 5 and tr[-1] == "gate:PASS"
        print(f"B_PASS={b_pass} trace_len={len(tr)} node_counts={seen}")
        print("TRACE:", " | ".join(tr))
    elif tag == "C":
        os.environ["FORCE_FAIL_FIRST"] = "1"
        p = run_child(900)
        ok = os.path.exists(RESULT)
        st = json.load(open(RESULT)) if ok else {}
        tr = st.get("trace", [])
        c_pass = ok and sum(1 for t in tr if t.startswith("challenge")) >= 2 \
            and any(t == "gate:FAIL" for t in tr) and tr[-1] == "gate:PASS"
        print(f"C_PASS={c_pass} challenges={sum(1 for t in tr if t.startswith('challenge'))} reworks={st.get('reworks')}")
        print("TRACE:", " | ".join(tr))


if __name__ == "__main__":
    main()
```

步骤：
1. 逐字落盘上面两个文件到 `pfb/modules/D-decomp-state-machine/lg-pilot/`
   （目录不存在则创建），`python3 -m py_compile graph.py pilot-run.py` 须过。
2. 先验证导入：`python3 -c "from langgraph.checkpoint.sqlite import SqliteSaver; print('OK')"`。
   若 ImportError：`python3 -c "import langgraph.checkpoint.sqlite as m; print(m.__file__)"`
   找不到就在 site-packages grep `SqliteSaver` 找正确模块名，只改两个文件里的 import 行。
3. 依次跑（串行，勿并发）：
   - `python3 pilot-run.py A`（<5min）
   - `python3 pilot-run.py B`（<5min，中间 SIGKILL 是设计行为）
   - `python3 pilot-run.py C`（<15min，环转多 3 个 LLM 调用）
   每个超时=报告，勿无限重试（最多各重跑 1 次）。
4. 若有 FAIL：读该行 TRACE 判断卡点，最多修 1 处明显 bug 后重跑该项 1 次；
   仍 FAIL 就停止如实报告，不硬凑。
5. 三个 result-*.json + 完整 stdout 汇总存 `pfb/modules/D-decomp-state-machine/lg-pilot/result-20261201.txt`
6. commit pfb 仓：**只 stage lg-pilot/ 目录**，消息
   "lg-pilot: 带环状态机+sqlite checkpoint 表达力探针 (A正常/B崩溃恢复/C环转)"

验收：result-20261201.txt 含 A_PASS/B_PASS/C_PASS 三行；C_PASS 必须 True（环转=核心假设）；
B_PASS True=可续跑成立。禁止：不动 lg-pilot/ 之外任何文件；不并发调 8787；不 pip install。

## 判决（LP3, 跑完填）

[待填]

#!/usr/bin/env python3
"""persona-advisor 唤醒脚本（军师心跳）。

设计（2026-11-29）：
- 心跳唤醒（cron 30min），但事件驱动发言：盘面指纹（ACTIVE.md + 各仓 HEAD）没变 → 跳过 API 调用。
  继承 D R10 判据：调度是心跳，发言是事件驱动，不为节拍器烧钱。
- 输入 = charter.md（人格）+ ACTIVE.md（盘面）+ 最近 commit（执行者动作）+ 上轮判断（连续性）。
  独立性原则：军师看盘面事实，不看执行者自述（reviewing-friend 实验验证的独立性来源）。
- 输出 = runs/advisor-<ts>.md，state.json 记指纹供下轮比对。
- 本地 API 127.0.0.1:8787（vLLM qwen3.8-27b-mtp），失败重试 2 次，仍败写 FAIL 留痕。

用法：python3 advisor_wake.py [--force]   # --force 无视指纹强制唤醒
"""
import hashlib
import json
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
RUNS = BASE / "runs"
STATE = BASE / "state.json"
EVENTS = BASE / "events.jsonl"   # advisor_tap.py 写入的事件流（agent 停下的工作结果）
FR_IN_PROMPT = 1200              # 每条事件 final_response 进 prompt 的截断
MAX_EVENTS_IN_PROMPT = 6         # 单轮最多注入几条事件
WS = Path("/Users/a1-6/Desktop/workspace")
CST = timezone(timedelta(hours=8))
API = "http://127.0.0.1:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"

REPOS = [
    ("pfb", WS / "pfb"),
    ("D1-persona-align", WS / "projects/AI-计算科学/D1-persona-align"),
]


def file_sha256_or_missing(path: Path) -> str:
    """指纹用文件 sha256；文件不存在记 missing（不崩）。"""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
        return "missing"


def gap_registry_open_count() -> str:
    """缺口台账当前 open 数（status ∈ open/partially_resolved/frontier）。"""
    f = WS / "pfb/modules/G-think-mechanism/rsi-pilot/gap-registry.yaml"
    try:
        import yaml
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        n = sum(1 for g in (data.get("gaps") or [])
                if g.get("status") in ("open", "partially_resolved", "frontier"))
        return str(n)
    except Exception:
        return "unknown"


def board_fingerprint():
    parts = []
    active = WS / "projects/ACTIVE.md"
    if active.exists():
        parts.append(hashlib.sha256(active.read_bytes()).hexdigest())
    for name, path in REPOS:
        try:
            head = subprocess.run(
                ["git", "-C", str(path), "rev-parse", "HEAD"],
                capture_output=True, text=True, timeout=10,
            ).stdout.strip()
            parts.append(f"{name}:{head}")
        except Exception:
            parts.append(f"{name}:unknown")
    # 闭环接线（2026-12-07）：缺口台账 + 记忆 lineage 进指纹，台账/lineage 变化也能事件驱动唤醒
    parts.append("gap-registry:" + file_sha256_or_missing(
        WS / "pfb/modules/G-think-mechanism/rsi-pilot/gap-registry.yaml"))
    parts.append("lineage:" + file_sha256_or_missing(
        WS / "pfb/tasks/closed-loop-agent/registry/lineage.jsonl"))
    return "|".join(parts)


def recent_commits():
    lines = []
    for name, path in REPOS:
        try:
            out = subprocess.run(
                ["git", "-C", str(path), "log", "--since=24 hours ago",
                 "--format=%h %ad %s", "--date=format:%m-%d %H:%M"],
                capture_output=True, text=True, timeout=10,
            ).stdout.strip()
            if out:
                lines.append(f"[{name}]")
                lines.extend(out.splitlines()[:30])
        except Exception:
            pass
    return "\n".join(lines) or "(24h 内无 commit)"


def prev_judgment():
    files = sorted(RUNS.glob("advisor-*.md")) if RUNS.exists() else []
    # 排除手动探针（advisor-manual-*.md）：探针是数据点不是正式判断，
    # 不能被下一轮真实唤醒当成"上轮判断"（2026-12-02 主人指令层探针）
    files = [f for f in files if f.name.startswith("advisor-manual-") is False]
    if not files:
        return "(首轮，无上轮判断)"
    return files[-1].read_text(encoding="utf-8")[:3000]


def unconsumed_events() -> list:
    """events.jsonl 中消费水位（state.last_event_ts）之后的事件。

    水位用 ts 比较（不用行数）：tap 的 200 条滚动截断会重置行数，ts 不受影响。
    同秒多事件的极端丢失可接受（tap 已去重相邻相同事件）。
    """
    if not EVENTS.exists():
        return []
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    water = st.get("last_event_ts", "")
    out = []
    for line in EVENTS.read_text(encoding="utf-8", errors="replace").strip().splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("ts", "") > water:
            out.append(ev)
    return out


def events_block(events: list) -> str:
    if not events:
        return "(无)"
    lines = []
    for ev in events[-MAX_EVENTS_IN_PROMPT:]:
        fr = " ".join((ev.get("final_response") or "").split())
        paths = ", ".join(ev.get("changed_paths", [])[:8]) or "(无)"
        lines.append(f"- [{ev.get('ts', '')}] 改动: {paths}\n  输出: {fr[:FR_IN_PROMPT]}")
    return "\n".join(lines)


def standing_directives() -> str:
    """主人指令层：D 的 standing directives（standing-directives.md 全文）。

    补输入缺口：事件流只有执行者动作，没有 D 的聊天指定——军师会把 D 亲自
    指定的线误判为执行者漂移（2026-12-02 实证：连续 5 轮对 v6 重判下【停】令）。
    本层只补"D 说了什么"，不改章程判据；文件缺失时 fail-open 跳过该段。
    """
    f = BASE / "standing-directives.md"
    if not f.exists():
        return "(standing-directives.md 缺失，本层跳过)"
    return f.read_text(encoding="utf-8")


def call_advisor(prompt: str) -> str:
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": 8192,
    }).encode()
    last_err = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(API, data=body,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=300) as r:
                data = json.loads(r.read())
            content = data["choices"][0]["message"].get("content")
            if not content or not content.strip():
                # thinking 模型偶发只吐 reasoning tokens、content 为 None（2026-11-29 实证）
                raise ValueError(f"empty content (finish_reason={data['choices'][0].get('finish_reason')})")
            return content
        except Exception as e:
            last_err = e
    raise RuntimeError(f"API failed after 3 attempts: {last_err}")


def main():
    force = "--force" in sys.argv
    fp = board_fingerprint()
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    events = unconsumed_events()
    if not force and state.get("fingerprint") == fp and not events:
        # watchdog 模式：盘面未变 且 无新事件 → 静默退出（空 stdout = 不投递）
        sys.exit(0)
    charter = (BASE / "charter.md").read_text(encoding="utf-8")
    sd = standing_directives()
    active = (WS / "projects/ACTIVE.md").read_text(encoding="utf-8")
    commits = recent_commits()
    prev = prev_judgment()
    evblock = events_block(events)
    ts = datetime.now(CST).strftime("%Y%m%d-%H%M%S")
    prompt = (
        f"# 军师唤醒（{ts} CST）\n\n"
        f"## 你的人格章程\n{charter}\n\n"
        f"## 【主人指令层 · D 近期 standing directives · 仲裁优先级最高】\n{sd}\n\n"
        f"## 盘面：ACTIVE.md（执行者维护的全局面板）\n{active}\n\n"
        f"## 执行者最近 24h 动作（commit 记录，事实非自述）\n{commits}\n\n"
        f"## 执行者自停事件流（每次 agent 停下的工作结果，事件驱动唤醒源）\n{evblock}\n\n"
        f"附：缺口台账（rsi-pilot/gap-registry.yaml）当前 open 数={gap_registry_open_count()}\n\n"
        f"## 你上一轮的判断（保持连续性；盘面未变的判断不重复）\n{prev}\n\n"
        f"按章程的输出契约输出本轮监督判断（四段，≤60 行）。"
    )
    try:
        judgment = call_advisor(prompt)
    except Exception as e:
        out = RUNS / f"advisor-{ts}.FAIL.md"
        RUNS.mkdir(exist_ok=True)
        out.write_text(f"# advisor wake FAILED {ts}\n\n{e}\n\n## prompt\n{prompt}\n")
        print(f"FAIL: {e}")
        sys.exit(1)
    RUNS.mkdir(exist_ok=True)
    out = RUNS / f"advisor-{ts}.md"
    out.write_text(f"# 军师判断 {ts} CST\n\n# origin: ai\nboard_fp: {fp}\nevents_consumed: {len(events)}\n\n{judgment}\n")
    STATE.write_text(json.dumps({
        "fingerprint": fp, "last_run": ts, "last_output": str(out),
        "last_event_ts": events[-1]["ts"] if events else state.get("last_event_ts", ""),
    }, ensure_ascii=False, indent=2))
    print(f"WROTE: {out}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""persona-advisor 事件 tap — 把每次 agent 停下的工作结果投递给军师。

挂 Hermes pre_verify hook（与 stop_hook.py 同一 seam，payload 含
final_response/changed_paths）。stdin 收 JSON，追加一条事件到
events.jsonl，立即退出。

设计约束（崩了别改）：
- fail-open：任何异常都 exit 0，绝不阻塞主 agent 的停止流程
- 微秒级：只读 stdin + 一次 append，不调用任何外部服务
- 去重：final_response 与上一条相同 → 跳过（stop_hook 续推会产生重复 stop）
- 滚动上限 200 条：防无限增长
"""
import json
import sys
import datetime
from pathlib import Path

EVENTS = Path(__file__).resolve().parent / "events.jsonl"
MAX_EVENTS = 200
FR_CAP = 4000      # final_response 截断（军师 prompt 里还会再截）
PATHS_CAP = 20


def _extract(payload: dict):
    """从三种 payload 形态提取 (final_response, changed_paths)：
    1. 顶层 final_response/changed_paths
    2. extra.final_response/extra.changed_paths（shell-hook stdin 形态，stop_hook docstring 确认）
    3. 兜底：conversation_history（顶层或 extra 内）最后一条 assistant 消息
    """
    fr = payload.get("final_response") or ""
    cp = payload.get("changed_paths") or []
    extra = payload.get("extra")
    if isinstance(extra, dict):
        if not fr:
            fr = extra.get("final_response") or ""
        if not cp:
            cp = extra.get("changed_paths") or []
    if not fr:
        hist = payload.get("conversation_history")
        if not isinstance(hist, list) and isinstance(extra, dict):
            hist = extra.get("conversation_history")
        if isinstance(hist, list):
            for msg in reversed(hist):
                if not isinstance(msg, dict) or msg.get("role") != "assistant":
                    continue
                content = msg.get("content") or ""
                if isinstance(content, list):
                    content = " ".join(
                        p.get("text", "") for p in content if isinstance(p, dict)
                    )
                content = str(content).strip()
                if content:
                    fr = content
                break
    return fr, cp


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(payload, dict):
        sys.exit(0)
    fr, cp = _extract(payload)
    if not fr and not cp:
        sys.exit(0)

    ev = {
        "ts": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "final_response": fr[:FR_CAP],
        "changed_paths": cp[:PATHS_CAP] if isinstance(cp, list) else [],
    }

    # 去重：与最后一条相同 → 跳过
    try:
        if EVENTS.exists():
            lines = EVENTS.read_text(encoding="utf-8").strip().splitlines()
            if lines:
                last = json.loads(lines[-1])
                if last.get("final_response") == ev["final_response"]:
                    sys.exit(0)
    except Exception:
        pass

    try:
        with EVENTS.open("a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        # 滚动上限
        lines = EVENTS.read_text(encoding="utf-8").strip().splitlines()
        if len(lines) > MAX_EVENTS:
            EVENTS.write_text("\n".join(lines[-MAX_EVENTS:]) + "\n", encoding="utf-8")
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()

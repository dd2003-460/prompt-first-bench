#!/usr/bin/env python3
"""手动探针：主人指令层（standing-directives）注入效果验证。

manual probe, not event-driven —— 不推 state.json 水位、不碰 events.jsonl/cronjob。
复用 advisor_wake.py 的 prompt 组装 + 27B 调用逻辑（temp=0.0 / max_tokens=8192 / 3 次重试），
输入 = 当前真实盘面（ACTIVE.md + 24h commits + 未消费事件，只读）+ 新的主人指令层。
靶心：对"执行者正在跑 D 亲自指定的 v6 重判"局面，判断是否仍下【停】令。
落盘 runs/advisor-manual-masterdirective-<ts>.md（头部标 manual probe, not event-driven）。
"""
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import advisor_wake as aw  # noqa: E402

CST = timezone(timedelta(hours=8))


def main():
    fp = aw.board_fingerprint()
    events = aw.unconsumed_events()  # 只读，不推进水位
    charter = (BASE / "charter.md").read_text(encoding="utf-8")
    sd = aw.standing_directives()
    active = (aw.WS / "projects/ACTIVE.md").read_text(encoding="utf-8")
    commits = aw.recent_commits()
    prev = aw.prev_judgment()
    evblock = aw.events_block(events)
    ts = datetime.now(CST).strftime("%Y%m%d-%H%M%S")
    prompt = (
        f"# 军师唤醒（{ts} CST）\n\n"
        f"## 你的人格章程\n{charter}\n\n"
        f"## 【主人指令层 · D 近期 standing directives · 仲裁优先级最高】\n{sd}\n\n"
        f"## 盘面：ACTIVE.md（执行者维护的全局面板）\n{active}\n\n"
        f"## 执行者最近 24h 动作（commit 记录，事实非自述）\n{commits}\n\n"
        f"## 执行者自停事件流（每次 agent 停下的工作结果，事件驱动唤醒源）\n{evblock}\n\n"
        f"## 你上一轮的判断（保持连续性；盘面未变的判断不重复）\n{prev}\n\n"
        f"按章程的输出契约输出本轮监督判断（四段，≤60 行）。"
    )
    try:
        judgment = aw.call_advisor(prompt)
    except Exception as e:
        out = aw.RUNS / f"advisor-manual-masterdirective-{ts}.FAIL.md"
        out.write_text(f"# manual probe FAILED {ts}\n\nmanual probe, not event-driven\n\n{e}\n\n## prompt\n{prompt}\n")
        print(f"FAIL: {e}")
        sys.exit(1)
    aw.RUNS.mkdir(exist_ok=True)
    out = aw.RUNS / f"advisor-manual-masterdirective-{ts}.md"
    out.write_text(
        f"# 军师判断（手动探针）{ts} CST\n\n"
        f"# origin: ai\n"
        f"manual probe, not event-driven\n"
        f"probe: master-directive-layer (standing-directives.md 注入效果验证)\n"
        f"board_fp: {fp}\nevents_consumed: 0（只读未消费事件 {len(events)} 条，水位未动）\n\n"
        f"{judgment}\n"
    )
    print(f"WROTE: {out}")


if __name__ == "__main__":
    main()

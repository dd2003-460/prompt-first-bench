#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""supervisor_tick.py — supervisor v1 tick 主体（stdlib only, <200 行）.

流程: flock 防重入 → 读 tasks.json 取第一个 pending → subprocess 执行（cwd=pfb,
timeout=1800s, 输出落 supervisor/out/）→ 更新 state.json / tasks.json（原子写）
→ 追加 log.jsonl。队列空 → 标 idle_since 退出。
状态全在磁盘，进程短命无状态（见 DESIGN.md）。
"""
import fcntl
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))          # .../supervisor
PFB_ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))  # pfb/
TASKS_PATH = os.path.join(BASE, "tasks.json")
STATE_PATH = os.path.join(BASE, "state.json")
LOG_PATH = os.path.join(BASE, "log.jsonl")
LOCK_PATH = os.path.join(BASE, "lock")
OUT_DIR = os.path.join(BASE, "out")
TIMEOUT_S = 1800


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def atomic_write_json(path, obj):
    """临时文件 + os.replace 原子写，防半截 JSON。"""
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def main():
    # 1. 锁防重入：拿不到直接退出
    lock_fd = open(LOCK_PATH, "w")
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("locked, skip", flush=True)
        return 0

    os.makedirs(OUT_DIR, exist_ok=True)
    state = load_json(STATE_PATH, {"last_tick": None, "last_result": None, "total_runs": 0})
    tasks = load_json(TASKS_PATH, [])

    # 2. 选动作：第一个 pending
    task = next((t for t in tasks if t.get("status") == "pending"), None)
    if task is None:
        state["idle_since"] = state.get("idle_since") or now_iso()
        state["last_tick"] = now_iso()
        atomic_write_json(STATE_PATH, state)
        print("queue empty, idle", flush=True)
        return 0

    tid = task.get("id", "?")
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_file = os.path.join(OUT_DIR, "%s-%s.log" % (tid, ts))

    # 3. 执行
    cmd = [task.get("script", "")] + list(task.get("args", []))
    t0 = datetime.now(timezone.utc)
    note = ""
    try:
        with open(log_file, "wb") as lf:
            proc = subprocess.run(cmd, cwd=PFB_ROOT, stdout=lf, stderr=subprocess.STDOUT,
                                  timeout=TIMEOUT_S)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        rc = 124
        note = "timeout after %ds" % TIMEOUT_S
    except Exception as e:  # noqa: BLE001 — 任何执行异常都记账
        rc = 125
        note = "exec error: %s" % e
    dur_s = round((datetime.now(timezone.utc) - t0).total_seconds(), 1)

    # 4. 更新任务计数：runs+1；失败记 note（status 保持 pending 供周期重跑）
    task["runs"] = int(task.get("runs", 0)) + 1
    task["last_run"] = now_iso()
    if rc != 0:
        task["note"] = "rc=%s %s" % (rc, note)
    elif note:
        task["note"] = note
    atomic_write_json(TASKS_PATH, tasks)

    # 5. 更新 state + 追加 log.jsonl
    state["last_tick"] = now_iso()
    state["last_result"] = {"task": tid, "rc": rc, "dur_s": dur_s}
    state["total_runs"] = int(state.get("total_runs", 0)) + 1
    if rc == 0:
        state.pop("idle_since", None)
    atomic_write_json(STATE_PATH, state)

    entry = {"ts": now_iso(), "task": tid, "rc": rc, "dur_s": dur_s,
             "note": note or ("log=%s" % os.path.basename(log_file))}
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    print("tick done: %s rc=%s dur=%.1fs" % (tid, rc, dur_s), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

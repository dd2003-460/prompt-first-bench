#!/usr/bin/env python3
# origin: ai
"""
dispatch_dedupe.py — T8 幂等键：派发前查重，防重复派发事故复发。

幂等键 = sha256(f'{run_id}|{task_id}|{action_id}')。
派发前对拟派发三元组算 hash，与统一台账（jsonl）比对：
  - 命中（台账已有同 hash）→ exit 1，打印命中行（重复派发，拒绝）
  - 未命中 → exit 0；加 --record 则把新三元组 append 进台账

台账格式（本脚本定义的统一台账格式，jsonl，每行一个 JSON 对象）：
  {"run_id": ..., "task_id": ..., "action_id": ..., "ts": ..., "source": ...}
  ts = ISO 8601 带时区；source = 派发来源（如 "lead" / "cron" / "manual"）。

现状说明（2026-12-03）：现有派发记录散落在各 goal 的 decomposition.md
任务表（commits 列）与 gap-log.json 中，尚无统一 jsonl 台账。本脚本定义
未来统一台账格式；迁移现有台账为后续步骤，不在本脚本范围。

用法：
  # 查重（只读，不改台账）
  python3 dispatch_dedupe.py --ledger dispatch-ledger.jsonl --check 'r1 T8 a1'

  # 查重并登记（未命中时 append 进台账）
  python3 dispatch_dedupe.py --ledger dispatch-ledger.jsonl --check 'r1 T8 a1' \
      --record [--source lead]

  # 自测（临时 jsonl，三断言：首次 check exit0 / 同三元组二次 exit1 / 不同 action_id exit0）
  python3 dispatch_dedupe.py --selftest
"""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REQUIRED_FIELDS = ("run_id", "task_id", "action_id")


def compute_hash(run_id: str, task_id: str, action_id: str) -> str:
    """幂等键：sha256(f'{run_id}|{task_id}|{action_id}')。"""
    return hashlib.sha256(f"{run_id}|{task_id}|{action_id}".encode("utf-8")).hexdigest()


def parse_check(spec: str):
    """解析 '<run_id> <task_id> <action_id>'（空格分隔，恰好三段）。"""
    parts = spec.split()
    if len(parts) != 3:
        raise ValueError(
            f"--check 需要恰好三段 '<run_id> <task_id> <action_id>'，实际 {len(parts)} 段: {spec!r}"
        )
    return tuple(parts)


def load_ledger(path: Path):
    """读 jsonl 台账 → list[dict]。文件不存在视为空台账；坏行报错。"""
    if not path.exists():
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"台账第 {lineno} 行不是合法 JSON: {e}") from e
            missing = [k for k in REQUIRED_FIELDS if k not in obj]
            if missing:
                raise ValueError(f"台账第 {lineno} 行缺字段 {missing}: {line}")
            rows.append(obj)
    return rows


def check(ledger_path: Path, run_id: str, task_id: str, action_id: str):
    """
    查重。返回 (exit_code, hit_row_or_None)。
    命中 → (1, 命中行 dict)；未命中 → (0, None)。
    """
    target = compute_hash(run_id, task_id, action_id)
    for row in load_ledger(ledger_path):
        if compute_hash(str(row["run_id"]), str(row["task_id"]), str(row["action_id"])) == target:
            return 1, row
    return 0, None


def record(ledger_path: Path, run_id: str, task_id: str, action_id: str, source: str) -> dict:
    """append 新三元组进台账，返回写入的行。"""
    row = {
        "run_id": run_id,
        "task_id": task_id,
        "action_id": action_id,
        "ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "source": source,
    }
    with open(ledger_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="T8 幂等键：派发前查重（防重复派发）")
    ap.add_argument("--ledger", help="jsonl 台账路径（每行 {run_id, task_id, action_id, ts, source}）")
    ap.add_argument("--check", help="拟派发三元组 '<run_id> <task_id> <action_id>'")
    ap.add_argument("--record", action="store_true", help="未命中时把新三元组 append 进台账")
    ap.add_argument("--source", default="manual", help="登记来源（默认 manual）")
    ap.add_argument("--selftest", action="store_true", help="自测（临时 jsonl，三断言）")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    if not args.ledger or not args.check:
        ap.error("需要 --ledger 和 --check（或 --selftest）")

    try:
        run_id, task_id, action_id = parse_check(args.check)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    ledger_path = Path(args.ledger)
    code, hit = check(ledger_path, run_id, task_id, action_id)

    if code == 1:
        print(f"DUPLICATE DISPATCH REJECTED: sha256={compute_hash(run_id, task_id, action_id)}")
        print(f"hit line: {json.dumps(hit, ensure_ascii=False)}")
        return 1

    print(f"OK: no duplicate for sha256={compute_hash(run_id, task_id, action_id)}")
    if args.record:
        row = record(ledger_path, run_id, task_id, action_id, args.source)
        print(f"recorded: {json.dumps(row, ensure_ascii=False)}")
    return 0


def selftest() -> int:
    """
    三断言（子进程跑真实 CLI，验证实际退出码）：
      1. 首次 check（--record）→ exit 0
      2. 同三元组二次 check → exit 1（重复派发拒绝）
      3. 不同 action_id check → exit 0
    全过打印 SELFTEST PASS。
    """
    script = Path(__file__).resolve()
    failures = []
    with tempfile.TemporaryDirectory(prefix="dispatch-dedupe-selftest-") as tmp:
        ledger = Path(tmp) / "ledger.jsonl"

        def run_cli(*cli_args) -> int:
            proc = subprocess.run(
                [sys.executable, str(script), *cli_args],
                capture_output=True, text=True,
            )
            print(f"$ {' '.join(cli_args)}")
            print(f"  exit={proc.returncode}")
            if proc.stdout.strip():
                print("  " + proc.stdout.strip().replace("\n", "\n  "))
            if proc.stderr.strip():
                print("  stderr: " + proc.stderr.strip().replace("\n", "\n  "))
            return proc.returncode

        # 断言 1：首次 check（--record）exit 0，且台账落了一行
        c1 = run_cli("--ledger", str(ledger), "--check", "r1 T8 a1", "--record", "--source", "selftest")
        if c1 != 0:
            failures.append(f"断言1 失败：首次 check 期望 exit 0，实际 {c1}")
        elif not ledger.exists() or len(ledger.read_text(encoding="utf-8").strip().splitlines()) != 1:
            failures.append("断言1 失败：--record 后台账应恰好 1 行")

        # 断言 2：同三元组二次 check exit 1
        c2 = run_cli("--ledger", str(ledger), "--check", "r1 T8 a1")
        if c2 != 1:
            failures.append(f"断言2 失败：同三元组二次 check 期望 exit 1，实际 {c2}")

        # 断言 3：不同 action_id check exit 0
        c3 = run_cli("--ledger", str(ledger), "--check", "r1 T8 a2")
        if c3 != 0:
            failures.append(f"断言3 失败：不同 action_id 期望 exit 0，实际 {c3}")

    if failures:
        for msg in failures:
            print(msg, file=sys.stderr)
        print("SELFTEST FAIL")
        return 1
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

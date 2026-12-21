#!/usr/bin/env python3
# origin: ai — result/ 统一产出模板 (2026-12-17, D 指令: 格式统一规范 + 固定模板脚本产出)
"""result_io.py — result/ 写盘唯一入口。

约定（新脚本必须走这里；lint.py 机械检查绕过者）:
  0. result/ 保持扁平: json 一律直接放 result/ 根; 子目录只许 logs/ (日志)。
     误放进子目录的 json 用 flatten_result_dir() 一键移回根。
  1. 所有写入 result/ 的 json 顶层必须含 metadata 头:
     at / judge / model / method / qid  (缺任一 → write_result 抛错)
  2. 原子写: tmp + os.replace, 不产生半截文件。
  3. 树状态渲染进 prompt 用 render_tree_window(): 分解与 judge 共用同一渲染,
     窗口大小显式参数, 禁止各脚本自己 f-string 拼树。

用法:
  from result_io import write_result, render_tree_window
  write_result("my-exp", payload, judge="qwen3.8-27b-mtp@8787 t=0",
               model="qwen3.8-27b-mtp@8787", method="atomic-rejudge", qid="t0")
"""
import json, os, tempfile, datetime, re
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "result"))
SCHEMA_PATH = os.path.join(RESULT_DIR, "schema.json")

REQUIRED_FIELDS = ("at", "judge", "model", "method", "qid")
OPTIONAL_FIELDS = ("repeat", "note", "purpose", "probe", "arm")


def _now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def validate_metadata(meta: dict) -> list:
    """返回缺失的必填字段列表（空 = 通过）。"""
    return [f for f in REQUIRED_FIELDS if f not in meta or meta[f] in (None, "")]


def write_result(name: str, payload: dict, *, judge: str, model: str,
                 method: str, qid: str, extra_meta: Optional[dict] = None,
                 result_dir: Optional[str] = None, indent: int = 2) -> str:
    """写 result/<name>.json。metadata 不全直接抛 ValueError, 不写盘。"""
    meta = dict(extra_meta or {})
    meta.update({"at": _now_iso(), "judge": judge, "model": model,
                 "method": method, "qid": qid})
    missing = validate_metadata(meta)
    if missing:
        raise ValueError(f"result_io: metadata 缺必填字段 {missing} — 拒绝写盘")
    out = dict(payload)
    # metadata 放顶层头部, 数据字段随后
    merged = {**meta, **{k: v for k, v in out.items() if k not in meta}}
    rd = result_dir or RESULT_DIR
    os.makedirs(rd, exist_ok=True)
    path = os.path.join(rd, f"{name}.json")
    fd, tmp = tempfile.mkstemp(dir=rd, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, indent=indent)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return path


# ── 扁平结构维护 (result/ 子目录只许 logs/) ────────────────────
SUBDIR_WHITELIST = ("logs",)


def flatten_result_dir(result_dir: Optional[str] = None, dry_run: bool = False) -> list:
    """把误放进子目录的 json 移回 result/ 根, 返回移动清单 [(src, dst), ...]。

    白名单子目录 (logs/) 不动; 文件名冲突时加 -<父目录名> 后缀保留, 不覆盖。
    dry_run=True 只列出不移动。
    """
    rd = result_dir or RESULT_DIR
    moved = []
    for d in sorted(os.listdir(rd)):
        sub = os.path.join(rd, d)
        if not os.path.isdir(sub) or d in SUBDIR_WHITELIST:
            continue
        for fn in sorted(os.listdir(sub)):
            if not fn.endswith(".json"):
                continue
            src = os.path.join(sub, fn)
            dst = os.path.join(rd, fn)
            if os.path.exists(dst):
                stem, ext = os.path.splitext(fn)
                dst = os.path.join(rd, f"{stem}-{d}{ext}")
            moved.append((src, dst))
            if not dry_run:
                os.replace(src, dst)
    # 清空后删掉残留的空子目录 (logs/ 除外)
    if not dry_run:
        for d in os.listdir(rd):
            sub = os.path.join(rd, d)
            if os.path.isdir(sub) and d not in SUBDIR_WHITELIST and not os.listdir(sub):
                os.rmdir(sub)
    return moved


# ── 树状态 → prompt 文本 的统一渲染（分解/judge 共用）──────────────
def render_tree_window(nodes, window: int = 40, fields=("id", "level", "claim"),
                       status_field="status"):
    """把节点列表渲染成 prompt 用的紧凑文本。

    nodes: list[dict] 或 list[NodeRecord]（有 .id/.level/.claim 属性均可）
    window: 只取最近 N 条（控制 prompt 长度 = 控制注意力污染面）
    返回多行文本; 空列表返回 "（暂无）"。
    """
    if not nodes:
        return "（暂无）"
    tail = nodes[-window:]
    lines = []
    for n in tail:
        if isinstance(n, dict):
            vals = [str(n.get(f, "")) for f in fields]
            st = n.get(status_field, "")
        else:
            vals = [str(getattr(n, f, "")) for f in fields]
            st = getattr(n, status_field, "")
        line = " | ".join(vals)
        if st:
            line += f" [{st}]"
        lines.append("- " + line)
    return "\n".join(lines)


if __name__ == "__main__":
    # 自检: 写一个临时文件再删
    p = write_result("_selftest", {"x": 1}, judge="j", model="m",
                     method="selftest", qid="t0",
                     result_dir=tempfile.mkdtemp())
    d = json.load(open(p))
    assert all(f in d for f in REQUIRED_FIELDS), d
    os.unlink(p)
    print("result_io self-test OK")

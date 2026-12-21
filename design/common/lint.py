#!/usr/bin/env python3
# origin: ai — 产物目录 metadata 机械检查 (2026-12-17, 声明驱动)
"""lint.py — 产物目录整洁性机械检查, 挂 project-tidy 每日体检。

声明驱动 (2026-12-17): 项目把本文件放在 design/common/lint.py 即接入契约;
pre-commit hook 从 staged 文件向上找本文件并运行。接入参数全在声明块:
  ARTIFACT_DIRS  扫哪些目录 (相对项目根; 新产物目录 = 加一行, hook 不用改)
  FLAT_ONLY      是否强制扁平 (小 result/ 目录 True; 嵌套实验目录 False)
  METADATA_MODE  strict   = 全部 json 检查 (新 5 字段, 存量至少 at, 基线只减不增)
                 new-only = 只查 INSTALL_DATE 之后新建的文件 (5 字段), 存量全豁免
                 (大实验仓用 new-only: 存量数万 json 无 metadata, 按 mtime 边界一刀切)

检查四项:
  1. 结构 (仅 FLAT_ONLY=True): 产物目录保持扁平 — 子目录只许 logs/ (日志);
     子目录里的 json = 违规。
  2. metadata: <产物目录>/**/*.json 顶层必填字段 at/judge/model/method/qid。
     - 新文件 (at >= INSTALL_DATE 且非回填, 或无 at 但 mtime 新): 5 个必填字段全要
     - 存量 (strict 模式): 至少要有 at
     - new-only 模式: 存量全豁免 (mtime < INSTALL_DATE, 不解析, 快)
  3. 绕过检查: design/**/*.py 里直接 json.dump 到产物目录而不走
     result_io.write_result 的代码。存量违规记录在 bypass-baseline.json
     (只减不增)。无 design/ 时此项 no-op (脚本分散的仓, 如 decomp/pfb)。
  4. 模块化: design 脚本 >300 行 = WARN 咨询级 (不 FAIL, 人工判职责)。

退出码: 0 = 全过, 1 = 有违规 (打印明细)。
"""
import json, os, re, sys, glob, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, "..", ".."))
DESIGN_DIR = os.path.join(BASE, "design")
BASELINE = os.path.join(HERE, "bypass-baseline.json")
META_BASELINE = os.path.join(HERE, "meta-baseline.json")
REQUIRED = ("at", "judge", "model", "method", "qid")

# ── 契约声明 (新仓/新目录接入改这里, hook 不用改) ─────────────
ARTIFACT_DIRS = ["experiments"]        # 要扫的产物目录 (相对项目根)
FLAT_ONLY = False                  # 扁平结构 (json 放根, 子目录只许 logs/); 嵌套实验目录设 False
METADATA_MODE = "new-only"          # strict = 全部 json 检查; new-only = 只查 INSTALL_DATE 后新文件
INSTALL_DATE = "2026-12-17"       # 存量/新文件边界 (mtime; new-only 模式豁免存量)
INSTALL_TS = datetime.datetime.fromisoformat(INSTALL_DATE + "T00:00:00").timestamp()

violations = []

# ── 1. metadata ─────────────────────────────────────────────
SUBDIR_WHITELIST = {"logs"}
meta_baseline = set()
if os.path.exists(META_BASELINE):
    meta_baseline = set(json.load(open(META_BASELINE)))
for adir in ARTIFACT_DIRS:
    A = os.path.join(BASE, adir)
    if not os.path.isdir(A):
        continue
    if FLAT_ONLY:
        # 产物目录保持扁平: json 一律直接放产物目录根; 子目录只许 logs/ (日志)。
        for d in sorted(glob.glob(os.path.join(A, "*"))):
            if os.path.isdir(d) and os.path.basename(d) not in SUBDIR_WHITELIST:
                violations.append(f"[structure] {adir}/{os.path.basename(d)}/: 白名单外新子目录 ({adir}/ 保持扁平, 日志进 logs/, 其余 json 直接放 {adir}/ 根)")
    for fp in sorted(glob.glob(os.path.join(A, "**", "*.json"), recursive=True)):
        rel = os.path.relpath(fp, A)
        if FLAT_ONLY and os.sep in rel:  # 子目录里的 json
            violations.append(f"[structure] {adir}/{rel}: json 放在子目录里, 必须扁平放 {adir}/ 根 (走 result_io.write_result)")
            continue
        name = os.path.basename(fp)
        if name in ("schema.json",):
            continue
        mtime_new = os.path.getmtime(fp) >= INSTALL_TS
        if METADATA_MODE == "new-only" and not mtime_new:
            continue  # 存量豁免 (不解析, 快)
        try:
            d = json.load(open(fp, encoding="utf-8"))
        except Exception as e:
            violations.append(f"[parse] {adir}/{name}: 不是合法 JSON ({type(e).__name__})")
            continue
        if not isinstance(d, dict):
            violations.append(f"[shape] {adir}/{name}: 顶层不是 dict (是 {type(d).__name__})")
            continue
        at = str(d.get("at", ""))
        backfilled = "backfill" in str(d.get("at_source", ""))
        # 无 at 时按 mtime 二次判别: 今天写的没 at = 新文件 (必须走 result_io, 不许回填);
        # 老文件没 at 才允许回填 (meta-legacy)。
        is_new = (at >= INSTALL_DATE and not backfilled) or (not at and mtime_new)
        if is_new:
            missing = [f for f in REQUIRED if not d.get(f)]
            if missing:
                # 存量文件 (result_io 引入前当天跑的) 在 meta-baseline 里, 只减不增 (strict 模式)
                if METADATA_MODE == "strict" and name in meta_baseline:
                    continue
                violations.append(f"[meta-new] {adir}/{name}: 新文件缺 {missing} (不在基线, 必须走 result_io, 不许回填)")
        elif METADATA_MODE == "strict" and not at:
            violations.append(f"[meta-legacy] {adir}/{name}: 缺 at (需回填)")

# ── 2. 绕过 result_io 的直接写盘 (基线: 只减不增) ───────────
EXEMPT = {"result_io.py", "lint.py"}
dump_pat = re.compile(r"json\.dump\s*\(")
target_pat = re.compile(r"RESULT|" + "|".join(re.escape(a) + r"/" for a in ARTIFACT_DIRS))
found_bypass = set()
for fp in glob.glob(os.path.join(DESIGN_DIR, "**", "*.py"), recursive=True):
    base = os.path.basename(fp)
    if base in EXEMPT:
        continue
    src = open(fp, encoding="utf-8", errors="replace").read()
    rel = os.path.relpath(fp, BASE)
    uses_writer = "write_result" in src
    for i, line in enumerate(src.split("\n"), 1):
        if dump_pat.search(line):
            ctx = "\n".join(src.split("\n")[max(0, i - 6):i + 2])
            if target_pat.search(ctx) and not uses_writer:
                found_bypass.add(f"{rel}:{i}")
                break

baseline = set()
if os.path.exists(BASELINE):
    baseline = set(json.load(open(BASELINE)))
new_bypass = found_bypass - baseline
if new_bypass:
    for b in sorted(new_bypass):
        violations.append(f"[bypass-NEW] {b}: 直接 json.dump 到产物目录, 未走 result_io (新违规, 必须修)")
# 基线里已不存在的 = 修掉了, 提示可从基线移除 (不 FAIL)
fixed_bypass = baseline - found_bypass
if fixed_bypass:
    print(f"INFO: {len(fixed_bypass)} 个存量绕过点已修复, 可从 baseline 移除:")
    for b in sorted(fixed_bypass):
        print(f"  (fixed) {b}")

# ── 3. 模块化: design 脚本行数 (2026-12-17) ──────────────────
# 规则 (D 12-03): >300 行且多职责必须拆。"多职责"机器判不了 → 行数只作
# WARN 咨询级 (不 FAIL, 不阻断 commit); 接近线时人工判职责再决定拆不拆。
MAX_LINES_WARN = 300
long_files = []
for fp in glob.glob(os.path.join(DESIGN_DIR, "**", "*.py"), recursive=True):
    if os.path.basename(fp) in EXEMPT:
        continue
    n = sum(1 for _ in open(fp, encoding="utf-8", errors="replace"))
    if n > MAX_LINES_WARN:
        long_files.append((os.path.relpath(fp, BASE), n))
if long_files:
    print(f"WARN: {len(long_files)} 个 design 脚本超 {MAX_LINES_WARN} 行 (模块化规则: 多职责须拆, 人工判):")
    for rel, n in sorted(long_files, key=lambda x: -x[1]):
        print(f"  (long) {rel}: {n} 行")

if violations:
    print(f"FAIL: {len(violations)} 处违规")
    for v in violations:
        print(f"  {v}")
    sys.exit(1)
print(f"OK: 产物目录 ({'/'.join(ARTIFACT_DIRS)}) metadata 全过; 绕过点 {len(found_bypass)} 个 (均在基线内, 只减不增)")
sys.exit(0)

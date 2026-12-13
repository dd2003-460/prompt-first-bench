#!/usr/bin/env python3
"""claim-gate.py · 数值断言来源标签机械门禁（S50 rework · 2026-12-14）

规则（pfb/loop/04-execution-verification.md §Claim 核验 Gate）：
研究文档（任务卡/报告/信号日志/RESULT-TREE）中每个数值断言必须在
±120 字符窗口内有来源标签，否则 exit 1 阻断 commit。

来源标签（任一）：
  [① ...]  本轮工具输出/刚读文件
  [② ...]  工作区历史文件
  [③ 待核验] / [③ ...]  纯推导/假设（允许，但必须显式标）
  待核验 / 待实测 / 待验证 / 凭记忆

豁免：
  - 代码块（``` fence 内）
  - 标题行（# 开头）
  - 表格分隔行（|---|）
  - 行尾有 <!-- gate:exempt: 理由 --> 的行（显式豁免，留痕）
  - "## 题面" 到下一个 "## " 之间的段落（D 给定约束）
  - 变量定义行（"- var：" / "设 x" 形式，无单位数字除外）

用法：
  python3 claim-gate.py FILE [FILE...]        # 有违规 exit 1
  python3 claim-gate.py --list FILE           # 只列出不阻断（审阅用）
"""
import re
import sys

# 数值断言模式：数字 + 单位/比值/百分比
NUM_ASSERT = re.compile(
    r"""
    (?<![\w.])                                   # 前面不是单词字符（避免 Gen3x16 之类）
    \d+(?:\.\d+)?                                 # 数字
    (?:
        \s*(?:tok(?:ens)?/s|GB/s|MB/s|TB/s|GB|MB|TB|KB|PB|ms|μs|us|ns|s\b)  # 单位
        | %                                        # 百分比
        | x\b                                      # 比值 18.7x
        | 倍                                        # 中文比值
        | \$|\¥                                     # 货币
        | PF|GF|TF                                  # 算力
    )
    """,
    re.VERBOSE,
)
TAG = re.compile(r"\[(?:①|②|③)[^\]]*\]|待核验|待实测|待验证|凭记忆")
EXEMPT_MARK = re.compile(r"<!--\s*gate:exempt[:：]?.*-->")
HEADING = re.compile(r"^\s*#")
TABLE_SEP = re.compile(r"^\s*\|?[\s:|-]+\|?\s*$")
VAR_DEF = re.compile(r"^\s*[-*]?\s*(?:设|let)\s|^[-*]\s*[A-Za-z_][\w]*(?:\s*（[^）]*）)?\s*[:：]")


def in_problem_section(lines, i):
    """i 是否在 '## 题面' 段内（到下一个 ## 为止）。"""
    for j in range(i, -1, -1):
        if lines[j].lstrip().startswith("## "):
            return "题面" in lines[j]
    return False


def check_file(path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    violations = []
    in_code = False
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code or HEADING.match(line) or TABLE_SEP.match(line):
            continue
        if EXEMPT_MARK.search(line):
            continue
        if in_problem_section(lines, i):
            continue
        if VAR_DEF.match(line) and not NUM_ASSERT.search(line):
            continue
        if not NUM_ASSERT.search(line):
            continue
        # ±120 字符窗口找来源标签
        start = max(0, i - 1)
        end = min(len(lines), i + 2)
        window = "".join(lines[start:end])
        if TAG.search(window):
            continue
        violations.append((i + 1, line.strip()[:100]))
    return violations


def main():
    args = [a for a in sys.argv[1:]]
    list_only = False
    if args and args[0] == "--list":
        list_only = True
        args = args[1:]
    if not args:
        print(__doc__)
        sys.exit(2)
    total = 0
    for path in args:
        v = check_file(path)
        if v:
            total += len(v)
            print(f"== {path}: {len(v)} 处数值断言缺来源标签 ==")
            for ln, text in v:
                print(f"  L{ln}: {text}")
    if total and not list_only:
        print(f"\n[GATE FAIL] {total} 处违规。修复：补 [①/②/③] 标签，或行尾加 <!-- gate:exempt: 理由 -->")
        sys.exit(1)
    if not list_only:
        print("[GATE PASS] 无未标注数值断言")
    sys.exit(0)


if __name__ == "__main__":
    main()

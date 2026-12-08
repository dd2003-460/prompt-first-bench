#!/usr/bin/env python3
"""md2tree: 将 V2 探针树 markdown 转为分解树 JSON（decomp-gate-counter 输入格式）。

源文件: knowledgebase/hardware/research/posterior-derivation-probe-20261208.md
输出 schema: {"name": str, "definition": str, "children": [node]}

转换规则（机械，无 LLM）:
  1. 标题行 ^#{1,6} 生成节点；层级 = '#' 个数（H1 为根）。
  2. name = 标题去掉前导编号（"§1 "/"1.1 "/"### " 等），保留中文正文。
  3. definition = 该标题后至下一个同级或更浅标题之间的正文行拼接：
     跳过表格行(| 开头)、围栏代码块(``` 内)、引用行(> 开头)、空行；
     各行以空格连接，截断至 400 字符；无正文则为 ""。
  4. children = 紧跟其后的更深一级标题依次挂接。
  5. 尾注 HTML 注释(<!-- -->)忽略。
用法: md2tree.py SRC.md OUT.json
"""
import json
import re
import sys

NUM = re.compile(r"^[\s]*(?:§?\d+(?:\.\d+)*)\.?\s+")


def clean(name):
    return NUM.sub("", name.strip()).strip() or name.strip()


def convert(md_text):
    lines = md_text.splitlines()
    root = None
    stack = []  # (depth, node)
    fence = False
    buf = {}    # id(node) -> prose lines
    for ln in lines:
        if ln.strip().startswith("```"):
            fence = not fence
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if m:
            depth, name = len(m.group(1)), clean(m.group(2))
            node = {"name": name, "definition": "", "children": []}
            while stack and stack[-1][0] >= depth:
                stack.pop()
            if stack:
                stack[-1][1]["children"].append(node)
            elif root is None:
                root = node
            else:  # 多余的浅层标题挂到根
                root["children"].append(node)
            stack.append((depth, node))
            buf[id(node)] = []
            continue
        if fence or not ln.strip() or ln.lstrip().startswith(("|", ">")):
            continue
        if "<!--" in ln:
            continue
        if stack:
            buf[id(stack[-1][1])].append(ln.strip())
    for node_id, prose in buf.items():
        for n in _all(root):
            if id(n) == node_id:
                n["definition"] = " ".join(prose)[:400]
                break
    return root


def _all(n):
    yield n
    for c in n.get("children", []):
        yield from _all(c)


def main():
    src, out = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8") as f:
        root = convert(f.read())
    if root is None:
        raise ValueError("no heading found in %s" % src)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(root, f, ensure_ascii=False, indent=2)
    n = sum(1 for _ in _all(root))
    print("converted %d nodes -> %s" % (n, out))


if __name__ == "__main__":
    main()

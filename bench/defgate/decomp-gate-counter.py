#!/usr/bin/env python3
"""decomp-gate-counter: 分解树定义闸门机械计数器（无 LLM）。

输入: 分解树 JSON，节点 schema = {"name": str, "definition": str, "children": [node]}
判据（机械三条）:
  1. missing_def    : 叶子节点 definition 为空（空白视同空）
  2. self_ref       : 任一节点 definition 包含节点自身 name（子串）
  3. anchor_broken  : 任一非空 definition 不含任一锚点词
                      锚点词 = 测量 | 实测 | 查表 | knowledgebase
                      （锚点 = 证据来源：实测/查表/知识库字段引用；全无=断锚点）
输出: JSON {counts:{missing_def,self_ref,anchor_broken},
             broken_anchor_points:[name,...], broken_anchor_point_count:int,
             per_node:[{name,is_leaf,definition_empty,flags}], flag_total:int, pass:bool}
用法:
  decomp-gate-counter.py TREE.json [-o RECEIPT.json]   # 单树判定
  decomp-gate-counter.py --selftest                    # 跑 tests/ 四树并写 tests/receipt.json
selftest 预期: control 0 误报(flag_total==0) + 三棵扰动树各自目标类别计数>=1。
退出码: 0=正常/selftest 通过; 1=selftest 失败或输入非法。
"""
import argparse
import json
import os
import sys

ANCHORS = ("测量", "实测", "查表", "knowledgebase")


def walk(node):
    yield node
    for c in node.get("children") or []:
        yield from walk(c)


def judge(tree):
    """遍历树，逐节点打 flags，返回回执 dict。"""
    per = []
    cnt = {"missing_def": 0, "self_ref": 0, "anchor_broken": 0}
    broken = []
    for n in walk(tree):
        name = (n.get("name") or "").strip()
        d = (n.get("definition") or "").strip()
        leaf = not (n.get("children") or [])
        flags = []
        if leaf and not d:
            flags.append("missing_def")
            cnt["missing_def"] += 1
        if d:
            if name and name in d:
                flags.append("self_ref")
                cnt["self_ref"] += 1
            if not any(a in d for a in ANCHORS):
                flags.append("anchor_broken")
                cnt["anchor_broken"] += 1
                broken.append(name)
        per.append({"name": name, "is_leaf": leaf,
                    "definition_empty": not d, "flags": flags})
    flag_total = sum(len(p["flags"]) for p in per)
    return {"counts": cnt,
            "broken_anchor_points": broken,
            "broken_anchor_point_count": len(broken),
            "per_node": per,
            "flag_total": flag_total,
            "pass": flag_total == 0}


def selftest():
    tdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests")
    # 文件名 -> 预期: int=flag_total 精确相等(str); str=该类别计数>=1
    cases = [("control.json", 0),
             ("perturb-missing-def.json", "missing_def"),
             ("perturb-selfref.json", "self_ref"),
             ("perturb-anchor.json", "anchor_broken")]
    receipts, ok = {}, True
    for fn, want in cases:
        path = os.path.join(tdir, fn)
        try:
            with open(path, encoding="utf-8") as f:
                tree = json.load(f)
        except Exception as e:
            receipts[fn] = {"error": repr(e)}
            ok = False
            continue
        r = judge(tree)
        r["tree"] = fn
        good = (r["flag_total"] == want) if isinstance(want, int) \
            else (r["counts"].get(want, 0) >= 1)
        r["expected"] = want
        r["caught"] = good
        receipts[fn] = r
        ok = ok and good
    out = os.path.join(tdir, "receipt.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(receipts, f, ensure_ascii=False, indent=2)
    print("selftest %s (receipt=%s)" % ("PASS" if ok else "FAIL", out))
    for fn, r in receipts.items():
        print("  %-28s flags=%s counts=%s caught=%s"
              % (fn, r.get("flag_total"), r.get("counts"), r.get("caught")))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tree", nargs="?", help="分解树 JSON 路径")
    ap.add_argument("-o", "--out", help="回执 JSON 输出路径")
    ap.add_argument("--selftest", action="store_true",
                    help="跑 tests/ 四树并写 tests/receipt.json")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not a.tree:
        ap.error("需要树 JSON 路径，或用 --selftest")
    with open(a.tree, encoding="utf-8") as f:
        tree = json.load(f)
    r = judge(tree)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(s + "\n")
    print(s)
    sys.exit(0)


if __name__ == "__main__":
    main()

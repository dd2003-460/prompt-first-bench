#!/usr/bin/env python3
"""value_prop_stale_scan.py — 值传播一致性扫描器 (v1, 2026-12-13)

缺口定义: 树内某值被求和修订 (A + B = T) 后, 旧值 A 仍在下游被消费
(stale consumer), 或声明节点自身结论未更新 (self-stale)。
与完备性两门 (例外条款/g-mech) 正交: 本扫描器只管树内数值一致性。

算法 (纯正则 + SI 前缀归一, 0 LLM, 零域词汇):
  1. 提取节点内数值 token → 归一到 (mantissa, 10^exp):
     "3.11 TFLOPs" = "3.11e12" = "3.11×10^12" (SI 前缀 k/M/G/T/P)
  2. 找求和修订式: 节点 formula 内 `A + B = T` 且 A+B≈T (5% 容差)
  3. 向上找声明节点 D: 最近的祖先, 其 claim/formula 含值 ≈ A
  4. 向下扫 A 的消费: id > 修订节点 且 formula/claim 含值 ≈ A → stale 候选
     confidence=high 当 D 的 claim 含聚合标记 (总/合计/total/sum/主要由/决定)
     —— 即 A 被声明为"总量"而非"分量"; 否则 low (合法并行使用风险)
  5. self-stale: D 自身结论仍停旧值 (仅 high confidence)

已知局限 (进回执): 只处理十进制/科学计数/SI 前缀; 二进制/十六进制未测。
"""
import json
import re
import sys

SI_EXP = {"k": 3, "M": 6, "G": 9, "T": 12, "P": 15}
# 数值 token: 前面不能是字母/数字 (排除 N315 这种节点 ID)。
# SI 前缀仅在后面跟单位字母时计数 (3.11 TFLOPs → 3.11e12), 避免吞掉 "3.11 T" 之类的歧义。
VTOK = (r"(\d+(?:\.\d+)?)"
        r"(?:[eE](\d+)|×10\^(\d+)|10\^(\d+)|\s*([kMGTP])(?=[A-Za-zµμ]))?")
NUM_RE = re.compile(r"(?<![A-Za-z0-9_])" + VTOK)
SUM_RE = re.compile(r"(?<![A-Za-z0-9_])" + VTOK + r"\s*[+＋]\s*" + VTOK + r"\s*=\s*" + VTOK)
AGG_MARKERS = re.compile(r"总|合计|总计|total|sum|主要由|决定", re.I)


def norm_val(mant, sci=None, si=None):
    """归一到浮点绝对值。sci 优先于 SI 前缀。VTOK 组: sci 可能是 3 个备选组之一。"""
    v = float(mant)
    if sci is not None:
        v *= 10 ** int(sci)
    elif si is not None:
        v *= 10 ** SI_EXP[si]
    return v


def vtok_val(groups, base=0):
    """从 VTOK 的 5 个组 (mant, e, ×10^, 10^, SI) 归一。base=组偏移。"""
    mant, e, x10, t10, si = groups[base:base + 5]
    return norm_val(mant, sci=e or x10 or t10, si=si)


def extract_values(text):
    """返回 [(value, span_start, span_end)]，跳过百分号后的 token。"""
    out = []
    for m in NUM_RE.finditer(text or ""):
        # 紧跟 % 的是比率不是量, 跳过
        tail = text[m.end():m.end() + 1]
        if tail == "%":
            continue
        out.append((vtok_val(m.groups()), m.start(), m.end()))
    return out


def find_sum_revisions(node):
    """节点 formula 内的 A+B=T 修订式。返回 [(A, B, T, m)]。"""
    revs = []
    for m in SUM_RE.finditer(node.get("formula") or ""):
        a, b, t = vtok_val(m.groups(), 0), vtok_val(m.groups(), 5), vtok_val(m.groups(), 10)
        if t > 0 and abs(a + b - t) <= 0.05 * t:
            revs.append((a, b, t, m))
    return revs


def vals_in(text, target, rel_tol=1e-6):
    return [v for v, _, _ in extract_values(text) if abs(v - target) <= rel_tol * target]


def scan_tree(tree):
    nodes = tree["nodes"] if isinstance(tree, dict) else tree
    by_id = {n["id"]: n for n in nodes}
    order = sorted(by_id, key=lambda i: int(i.lstrip("N")))
    hits, revisions = [], []

    for nid in order:
        node = by_id[nid]
        for a, b, t, m in find_sum_revisions(node):
            # 声明节点: 最近祖先含值 ≈ a (或 ≈ b, 取先命中的)
            decl = None
            anc = list(node.get("parent_ids") or [])
            for aid in sorted(anc, key=lambda i: -int(i.lstrip("N"))):
                an = by_id.get(aid)
                if not an:
                    continue
                txt = (an.get("claim") or "") + (an.get("formula") or "")
                if vals_in(txt, a) or vals_in(txt, b):
                    decl = an
                    break
            if decl is None:
                continue
            d_txt = decl.get("claim") or ""
            high = bool(AGG_MARKERS.search(d_txt))
            revisions.append({
                "revision_node": nid, "decl_node": decl["id"],
                "old": a, "new": t, "confidence": "high" if high else "low",
            })
            # self-stale: 声明节点结论停旧值 (仅 high)
            if high and vals_in(d_txt, a):
                hits.append({"node_id": decl["id"], "kind": "self_stale",
                             "confidence": "high", "old_val": a, "new_val": t,
                             "snippet": d_txt[:120]})
            # stale consumer: 修订节点之后的节点 formula/claim 用旧值
            for mid in order[order.index(nid) + 1:]:
                if mid in (nid, decl["id"]):
                    continue
                mn = by_id[mid]
                f_txt, c_txt = mn.get("formula") or "", mn.get("claim") or ""
                where = []
                if vals_in(f_txt, a):
                    where.append("formula")
                if vals_in(c_txt, a):
                    where.append("claim")
                if where:
                    hits.append({"node_id": mid, "kind": "stale_consumer",
                                 "confidence": "high" if high else "low",
                                 "old_val": a, "new_val": t, "where": where,
                                 "snippet": (f_txt or c_txt)[:120]})
    return {"revisions": revisions, "hits": hits}


NEG_CONTROLS = {
    "NC1_multi_notation": {
        "desc": "多写法连通: 声明 3.11 TFLOPs, 修订 3.11e12+0.44e12=3.55e12, 下游用 3.11 TFLOPs",
        "tree": {"nodes": [
            {"id": "N1", "claim": "总计算量为 3.11 TFLOPs，主要由线性层决定", "formula": "", "parent_ids": []},
            {"id": "N2", "claim": "修订总量", "formula": "Total = 3.11e12 + 0.44e12 = 3.55e12", "parent_ids": ["N1"]},
            {"id": "N3", "claim": "下游耗时", "formula": "T = 3.11 TFLOPs / 15.7 TFLOPS", "parent_ids": ["N2"]},
        ]},
        "expect": {"stale_consumer": ["N3"], "self_stale": ["N1"]},
    },
    "NC2_legit_parallel": {
        "desc": "合法并行: 声明节点说的是分量(无聚合标记), 下游用旧值算分量耗时 → low, 不计误伤",
        "tree": {"nodes": [
            {"id": "N1", "claim": "线性层 FLOPs 为 3.11 TFLOPs", "formula": "", "parent_ids": []},
            {"id": "N2", "claim": "求和", "formula": "Total = 3.11e12 + 0.44e12 = 3.55e12", "parent_ids": ["N1"]},
            {"id": "N3", "claim": "线性层耗时", "formula": "T_lin = 3.11e12 / 15.7e12", "parent_ids": ["N2"]},
        ]},
        "expect": {"stale_consumer_low_only": ["N3"], "self_stale": []},
    },
}


def run_controls():
    out = {}
    for name, nc in NEG_CONTROLS.items():
        r = scan_tree(nc["tree"])
        sc = [h["node_id"] for h in r["hits"] if h["kind"] == "stale_consumer"]
        ss = [h["node_id"] for h in r["hits"] if h["kind"] == "self_stale"]
        conf = {h["node_id"]: h["confidence"] for h in r["hits"] if h["kind"] == "stale_consumer"}
        if "stale_consumer" in nc["expect"]:
            ok = sc == nc["expect"]["stale_consumer"] and ss == nc["expect"]["self_stale"]
        else:
            ok = (sc == nc["expect"]["stale_consumer_low_only"]
                  and all(conf[i] == "low" for i in sc)
                  and ss == nc["expect"]["self_stale"])
        out[name] = {"pass": ok, "stale_consumer": sc, "self_stale": ss, "confidence": conf}
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    tree = json.load(open(sys.argv[1]))
    result = scan_tree(tree)
    result["controls"] = run_controls()
    result["limitations"] = "十进制/科学计数/SI 前缀归一; 二进制/十六进制未测; " \
                            "high/low 靠聚合标记启发式, 语义级判别需符号绑定(P4 α-rename)"
    out = sys.argv[2] if len(sys.argv) > 2 else None
    text = json.dumps(result, ensure_ascii=False, indent=1)
    if out:
        with open(out, "w") as f:
            f.write(text + "\n")
        print(f"wrote {out}")
    print(text)


if __name__ == "__main__":
    main()

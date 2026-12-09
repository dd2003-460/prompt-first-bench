#!/usr/bin/env python3
"""TASK-PB-11 通用深化引擎: 读 v1 tree.json -> 注入新子树(候选枚举+测量过程链) -> 断言既有节点零改动 -> 写 v2 tree.json + tree.md 镜像.

用法: python3 pb11_engine.py <domain> <data_module>
  data_module 需导出: HEADER(str) / NEW_NODES(list) / CHILD_ADDITIONS(dict) / BLACKBOX_ROWS(list) / STATIC_FOOTER(str)
可复跑: 检测到 v2 标记即拒绝重复注入 (幂等护栏)。
"""
import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PERSONAL = SCRIPT_DIR.parent
JUDGE = PERSONAL.parents[2] / "projects" / "decomp" / "bench" / "scripts" / "judge-structure.py"
VALUE_FIELDS = ("constant_of", "contradiction_status", "contradiction_observed_at", "pending_verify")


def load_data(module_name):
    spec = importlib.util.spec_from_file_location(module_name, SCRIPT_DIR / f"{module_name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(domain, module_name):
    data = load_data(module_name)
    gold_dir = PERSONAL / "gold" / domain
    p = gold_dir / "tree.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    if "PB-11 v2" in doc.get("$comment", ""):
        print(f"[skip] {domain} 已是 PB-11 v2, 幂等护栏, 不做重复注入")
        return
    orig_nodes = {n["id"]: n for n in doc["nodes"]}

    # --- 新节点结构校验: parent 已存在 / id 无碰撞 / definition(label) 非空非自指 ---
    ids = set(orig_nodes)
    for nn in data.NEW_NODES:
        nid = nn["id"]
        assert nid not in ids, f"{nid} id 碰撞 (既有或本批重复)"
        assert nn.get("parent") in ids, f"{nid} parent={nn.get('parent')} 不存在 (新节点须挂在既有节点下)"
        lbl = (nn.get("label") or "").strip()
        assert lbl and lbl.lower() not in ("todo", "tbd", "xxx"), f"{nid} label 为空或占位"
        assert lbl != nid and nid not in lbl, f"{nid} label 自指"
        ids.add(nid)

    # --- 既有节点零改动断言 (children 只允许追加, 不允许删/换序) ---
    new_parents = {nn["id"] for nn in data.NEW_NODES}
    for nid, kids in data.CHILD_ADDITIONS.items():
        if nid in new_parents:
            # 目标是本批新增节点: CHILD_ADDITIONS 为其 children 的权威定义
            tgt = next(nn for nn in data.NEW_NODES if nn["id"] == nid)
            tgt["children"] = list(kids)
            for k in kids:
                kn = next(nn for nn in data.NEW_NODES if nn["id"] == k)
                assert kn["parent"] == nid, f"{k} parent={kn['parent']} 与 CHILD_ADDITIONS[{nid}] 矛盾"
            continue
        assert nid in orig_nodes, f"child_additions 目标 {nid} 不存在 (非既有也非新增)"
        cur = list(orig_nodes[nid]["children"])
        for k in kids:
            assert k not in cur, f"{nid} 子节点 {k} 已存在, 追加会造成重复"
        orig_nodes[nid]["children"] = cur + kids

    # --- 新增节点全带值层三组字段 + note 非空 (observed_at 由引擎统一盖戳) ---
    ts = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")
    for nn in data.NEW_NODES:
        note = (nn.get("note") or "").strip()
        assert note, f"{nn['id']} note 为空 (新节点必须带独立可验证内容)"
        for f in ("constant_of", "contradiction_status", "pending_verify"):
            assert f in nn, f"{nn['id']} 缺值层字段 {f}"
        nn["contradiction_observed_at"] = ts

    doc["nodes"].extend(data.NEW_NODES)
    role_by_id = {nn["id"]: nn.pop("_pb11_role") for nn in data.NEW_NODES}
    doc["node_count"] = len(doc["nodes"])
    doc["$comment"] = (data.HEADER + f" · {len(doc['nodes'])} 节点 · PB-11 v2 深化版 (候选枚举+测量过程链, "
                   f"既有 {len(orig_nodes)} 节点零改动)").strip()

    # --- 落盘 + 零改动终检: 既有节点除 children(追加) 外全字段逐字不变 ---
    tmp = p.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    chk = json.loads(tmp.read_text(encoding="utf-8"))
    new_map = {n["id"]: n for n in chk["nodes"]}
    for oid, onode in orig_nodes.items():
        nn = new_map[oid]
        for k, v in onode.items():
            if k == "children":
                ov = [c for c in v if c not in data.CHILD_ADDITIONS.get(oid, [])]
                assert nn[k][: len(ov)] == ov, f"{oid} children 被删/换序: {nn[k]} vs {v}"
            else:
                assert nn[k] == v, f"{oid} 既有字段 {k} 被改动"
    assert len(chk["nodes"]) == len(orig_nodes) + len(data.NEW_NODES)
    tmp.unlink()
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] {domain} tree.json v2: {len(orig_nodes)} -> {len(doc['nodes'])} 节点 (+{len(data.NEW_NODES)})")

    gen_md(domain, doc, data, role_by_id, gold_dir / "tree.md")

    # --- selftest: 前后负对照对比落盘 ---
    receipt = gold_dir / "pb11-selftest-after.json"
    proc = subprocess.run([sys.executable, str(JUDGE), "--gold", str(p), "--selftest",
                           "--receipt", str(receipt)], capture_output=True, text=True)
    after = json.loads(receipt.read_text(encoding="utf-8"))
    before = {}
    bp = gold_dir / "pb11-selftest-before.json"
    if bp.exists():
        before = json.loads(bp.read_text(encoding="utf-8"))
    cmp_rec = {
        "domain": domain, "observed_at": after.get("observed_at"),
        "before": {
            "gold_self": before.get("positive_gold_self", {}).get("score"),
            "neg_failed": {k: v.get("failed") for k, v in before.get("negatives", {}).items()},
        } if before else None,
        "after": {
            "gold_self": after["positive_gold_self"]["score"],
            "neg_failed": {k: v.get("failed") for k, v in after["negatives"].items()},
        },
        "gold_self_unchanged_1.0": before.get("positive_gold_self", {}).get("score") == 1.0
                                   and after["positive_gold_self"]["score"] == 1.0,
        "negative_delta_vs_before": {
            k: (before.get("negatives", {}).get(k, {}).get("failed"),
                after["negatives"][k].get("failed"))
            for k in after["negatives"]
            if before.get("negatives", {}).get(k, {}).get("failed") != after["negatives"][k].get("failed")
        } or "none",
    }
    (gold_dir / "pb11-selftest-compare.json").write_text(
        json.dumps(cmp_rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    gs = after["positive_gold_self"]["score"]
    ndelta = cmp_rec["negative_delta_vs_before"]
    print(f"[selftest] gold_self={gs} (before={cmp_rec['before']['gold_self'] if before else '?'}) "
          f"negative delta vs before: {ndelta}")
    if gs != 1.0:
        raise SystemExit(f"[FAIL] {domain} gold_self != 1.0")


# ---------------- tree.md 镜像渲染 ----------------

def _interval(note):
    m = re.search(r"\[[^\[\]]+\]", note)
    return m.group(0) if m else ""


def gen_md(domain, doc, data, role_by_id, md_path):
    nodes = {n["id"]: n for n in doc["nodes"]}
    lines = []
    a = lines.append
    a("# 2026-12-09: PB-11 深化 v2 (候选枚举 + 测量过程链)")
    a(f"# origin: ai · 2026-12-09 · {domain} gold 树 · v2 深化版 · 节点数 {doc['node_count']} (json 机械数)")
    a("# 头部声明: 本版为 PB-11 过程级深化——既有 v1 节点零改动(id/label/note/字段全保留), 新增: 候选枚举分支(PB-9 候选表) + 各测量叶子展开为过程链(协议→采集→汇总→校准)")
    a("")
    a("```")
    for n in doc["nodes"]:
        par = n.get("parent")
        depth = 0
        cur = n
        while cur.get("parent"):
            cur = nodes[cur["parent"]]
            depth += 1
        ind = "   " * depth
        branch = "└─ " if depth == 0 else "├─ "
        val = ""
        if n.get("constant_of") and n["constant_of"] != "区间未定, 查询路径见 note":
            val = "  " + n["constant_of"]
        elif n.get("constant_of"):
            val = "  (值层: 区间未定, 查询路径见 note)"
        note_tail = "  " + n["note"] if n.get("note") else ""
        a(f"{ind}{branch} {n['id']}  {n['label']}  {n.get('formula') or ''}  {n['split_kind']}{val}{note_tail}".rstrip())
    a("```")
    a("")
    a("**图例**　`leaf S-a` 公开可查（区间为量级估计）｜`leaf B#` 黑盒（见表）｜`leaf A#` 假设（见表，带翻转条件）｜`enum` 候选枚举（PB-9 候选表）｜`proc:` 测量过程链节点（protocol 协议 / collect 采集 / aggregate 汇总 / calibrate 校准）")
    a("")
    a("## 候选枚举表（PB-9 候选表, 值全为估计）")
    a("| 节点 | 候选 | 关键规格（价格/能耗/保养/保值 或 单价/面积/总价/租金 或 面料/价格/场合/N_wear） |")
    a("|---|---|---|")
    for n in doc["nodes"]:
        if role_by_id.get(n["id"]) == "candidate":
            a(f"| {n['id']} | {n['label']} | {n['note']} |")
    a("")
    a("## 测量过程链表（v2 新增: 协议→采集→汇总→校准, 每节点可单独判对错）")
    a("| 节点 | 归属叶子 | 角色 | 做什么 / 怎么做 / 判对错标准 |")
    a("|---|---|---|---|")
    for n in doc["nodes"]:
        if role_by_id.get(n["id"]) == "process":
            a(f"| {n['id']} | {n['parent']} | {n['split_kind']} | {n['note']} |")
    a("")
    if getattr(data, "BLACKBOX_ROWS", None):
        a("## 黑盒表")
        a("| # | 参数 | 区间 | 为什么黑盒 | 测法 |")
        a("|---|---|---|---|---|")
        for r in data.BLACKBOX_ROWS:
            a("| " + " | ".join(map(str, r)) + " |")
        a("")
    a(data.STATIC_FOOTER.rstrip())
    a("")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[ok] {domain} tree.md v2 镜像 ({len(lines)} 行)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: pb11_engine.py <domain> <data_module>")
    main(sys.argv[1], sys.argv[2])

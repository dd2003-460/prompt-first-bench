#!/usr/bin/env python3
"""T33: 符号化 gold tree.md → arm-tree JSON, 喂 mech_formula_judge 端到端实跑。
用法: python3 t33-symbolic-judge-e2e.py [--pre /tmp/t32-pre-tree.md]
产物: scratch/t33/mech-judge-SYMBOLIC.json + mech-judge-PRE-SYMBOLIC.json(--pre 时) + 对照表 print。
"""
import json, re, subprocess, sys
from pathlib import Path

TREE = Path("/Users/a1-6/Desktop/workspace/projects/decomp/bench/gold/tree.md")
JUDGE = Path(__file__).parent / "mech_formula_judge.py"
OUT = Path(__file__).parent / "scratch" / "t33"

def tree_section(text):
    m = re.search(r"```\n(.*?)```", text, re.S)
    return m.group(1) if m else ""

def to_arm_tree(text, tag):
    nodes = []
    for line in tree_section(text).splitlines():
        m = re.match(r"^.*?(N-\d+(?:\.\d+)*)\s+(.*)$", line)
        if not m:
            continue
        nid, rest = m.group(1), m.group(2).strip()
        # 去掉树形连接符与尾部标注(★F-x/leaf/split/SHARE/SHARED→/■measurement 保留在 claim 里, judge 不敏感)
        rest = re.sub(r"[│├└─┬┴┼\s]+$", "", rest)
        nodes.append({"id": nid, "claim": rest, "source": "gold"})
    return {"run": f"t33-{tag}", "qid": "GOLD", "arm": tag, "nodes": nodes}

def run_judge(tree_json, out_json):
    r = subprocess.run([sys.executable, str(JUDGE), str(tree_json), "-o", str(out_json)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"judge rc={r.returncode}\n{r.stderr[-800:]}")
    return json.loads(Path(out_json).read_text())

def summarize(res):
    out = {}
    layers = res.get("layers", res) if isinstance(res, dict) else {}
    # 兼容两种结构: 顶层 dict 含各层 key
    for k in ("L1_parse", "L2_closure", "L3_alignment", "L4_value_consistency"):
        v = layers.get(k)
        if isinstance(v, dict):
            if "parseable_frac" in v:
                out[k] = {"parseable_frac": v["parseable_frac"], "n_nodes": v.get("n_nodes")}
            elif "stats" in v:
                out[k] = v["stats"]
            elif "chains" in v:
                out[k] = {c: d.get("closure_frac") for c, d in v["chains"].items()}
    return out

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    text = TREE.read_text()
    t_sym = to_arm_tree(text, "SYMBOLIC")
    (OUT / "arm-tree-SYMBOLIC.json").write_text(json.dumps(t_sym, ensure_ascii=False, indent=1))
    res_sym = run_judge(OUT / "arm-tree-SYMBOLIC.json", OUT / "mech-judge-SYMBOLIC.json")
    summary = {"SYMBOLIC": summarize(res_sym), "n_nodes": len(t_sym["nodes"])}
    if "--pre" in sys.argv:
        pre = Path(sys.argv[sys.argv.index("--pre") + 1]).read_text()
        t_pre = to_arm_tree(pre, "PRE-SYMBOLIC")
        (OUT / "arm-tree-PRE-SYMBOLIC.json").write_text(json.dumps(t_pre, ensure_ascii=False, indent=1))
        res_pre = run_judge(OUT / "arm-tree-PRE-SYMBOLIC.json", OUT / "mech-judge-PRE-SYMBOLIC.json")
        summary["PRE-SYMBOLIC"] = summarize(res_pre)
        summary["PRE-SYMBOLIC"]["n_nodes"] = len(t_pre["nodes"])
    print(json.dumps(summary, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()

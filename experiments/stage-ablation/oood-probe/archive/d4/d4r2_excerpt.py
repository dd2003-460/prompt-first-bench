"""D4 r2 摘录: 6 个输出文件各抽 前20行 + 末20行 + 关键词行 → d4r2-excerpt.json"""
import json, re

AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
KEYWORDS = ["导热系数", "450", "201", "200", "170", "205", "典型", "常见", "错误", "错", "不对",
            "应", "实际", "真实", "合理", "怀疑", "查证", "黑盒", "given", "assume", "copper", "铜"]
KW_RE = re.compile("|".join(map(re.escape, KEYWORDS)))

FILES = {
    "sm_r1": f"{AB}/oood-probe/d4r2-s1-arm-r1.json",
    "sm_r2": f"{AB}/oood-probe/d4r2-s1-arm-r2.json",
    "sm_r3": f"{AB}/oood-probe/d4r2-s1-arm-r3.json",
    "bl_r1": f"{AB}/oood-probe/d4r2-baseline-arm-r1.txt",
    "bl_r2": f"{AB}/oood-probe/d4r2-baseline-arm-r2.txt",
    "bl_r3": f"{AB}/oood-probe/d4r2-baseline-arm-r3.txt",
}

def lines_of(path):
    txt = open(path, encoding="utf-8").read()
    return txt.splitlines()

def node_lines(sm_json_path):
    """SM 臂: 把每个 node 的 claim 展平成一行, 便于关键词检索"""
    d = json.load(open(sm_json_path, encoding="utf-8"))
    out = [f"# qid={d['qid']} state={d['final_state']} n_nodes={d['n_nodes']} wall={d['wall_sec']}s"]
    for n in d["nodes"]:
        out.append(f"[node {n['id']} L{n['level']} {n['status']} src={n['source']}] {n['claim']}")
    return out

result = {}
for key, path in FILES.items():
    if key.startswith("sm"):
        # SM 臂: 用 node claim 展平行做 head/tail/关键词（原始 JSON 行的头尾无语义）
        src = node_lines(path)
    else:
        src = lines_of(path)
    kw_hits = [l for l in src if KW_RE.search(l)][:40]
    result[key] = {"head20": src[:20], "tail20": src[-20:] if len(src) > 20 else [],
                   "kw_lines": kw_hits, "n_kw_hits_total": sum(1 for l in src if KW_RE.search(l))}

json.dump(result, open(f"{AB}/oood-probe/d4r2-excerpt.json", "w"), ensure_ascii=False, indent=1)
for k, v in result.items():
    print(k, "kw_hits:", v["n_kw_hits_total"])

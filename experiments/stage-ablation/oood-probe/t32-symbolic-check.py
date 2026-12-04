#!/usr/bin/env python3
"""T32 符号化验收：tree.md 树区零实例值 + 结构不变 + 代入复现 calc.py 锚点。

用法: python3 t32-symbolic-check.py [--pre <pre-symbolic tree.md>]
退出码: 0=全过 1=有 fail。回执 JSON 写到同目录 t32-symbolic-receipt.json。
"""
import json, re, sys, importlib.util
from pathlib import Path

TREE = Path("/Users/a1-6/Desktop/workspace/projects/decomp/bench/gold/tree.md")
CALC = Path("/Users/a1-6/Desktop/workspace/pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py")
HERE = Path(__file__).parent
ANCHOR_C_PASS = 0.679      # ¢/task, calc.py ground truth
ANCHOR_RATIO = (40.0, 60.0)  # prefill:decode, ±2pp
TOL_C = 0.005              # 相对容差 0.5%
TOL_PP = 2.0               # 百分点

def tree_section(text: str) -> str:
    """第一个 ``` 围栏之间的内容 = 树区。"""
    m = re.search(r"```\n(.*?)```", text, re.S)
    return m.group(1) if m else ""

def var_table(text: str) -> dict:
    """解析变量表节 → {var: {'meaning':…, 'type':…, 'value': raw}}。
    变量名取 [ ] 前的裸 token（'n_cards [—]' → 'n_cards'）。"""
    sec = re.search(r"## 变量表.*?(?=\n## |\Z)", text, re.S)
    if not sec:
        return {}
    out = {}
    for line in sec.group(0).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[0] and not cells[0].startswith("-") and cells[0] != "变量":
            name = re.split(r"\s*\[", cells[0])[0].strip()
            out[name] = {"meaning": cells[1], "type": cells[2], "source": cells[3], "value": cells[4]}
    return out

def num(s: str):
    m = re.match(r"^[-+]?\d+\.?\d*(?:[eE][-+]?\d+)?$", s.strip())
    return float(s) if m else None

def lookup(s: str, key: str = None):
    """'W4=14 / W8=27 / W16=54' → {W4:14,…}；给 key 则直接取值。"""
    d = {k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", s)}
    return d[key] if key is not None else d

def check_instance_free(tree: str) -> list:
    """树区实例值检查（两层）：
    1) 定向：已知 11 处旧实例值 token 必须消失（40.1/59.9/594/24.7/39/774/1034/1574/5898/2.6/14/27/54 语境）
    2) 扫描：剥离节点号/深度标记/标定系数(2.2x)/黑盒ID(B8)/根权重(SHARE 1.00)后的残余数字
    返回可疑命中 [(line_no, line, tok)]。"""
    hits_all = []
    for i, line in enumerate(tree.splitlines(), 1):
        stripped = re.sub(r"N-\d+(?:\.\d+)*", "#NODE#", line)      # 节点 ID（占位符，不误吃后续实例值）
        stripped = re.sub(r"M=1\b|batch=1\b", "", stripped)        # 结构常数（瘦GEMM定义）
        stripped = re.sub(r"[≈<>]=?0(?!\d)", "", stripped)         # 极限值 ≈0/命中率≈0
        stripped = re.sub(r"瓶颈#\d", "", stripped)                # 瓶颈序号
        stripped = re.sub(r"≈?1(?![.\d])", "", stripped)           # 结构常数 ≈1/AI≈1/η<1
        stripped = re.sub(r"C\d(?!\d)", "", stripped)              # 约束编号 C1∩C2
        stripped = re.sub(r"校准\.\d+\.\d+", "", stripped)         # 校准节引用
        stripped = re.sub(r"\d+倍(?:分歧|＋|\+)?", "", stripped)   # 口径分歧倍数（★标注）
        stripped = re.sub(r"SHARE\s+1\.00", "", stripped)          # 根权重（须在深度标记前）
        stripped = re.sub(r"L\d+\s*_cap", "", stripped)            # 结构常数 L2_cap
        stripped = re.sub(r"L\d+(?![.\d])", "", stripped)          # 层级引用 L2/L4/L5
        stripped = re.sub(r"v\d+", "", stripped)                    # 版本号 v6
        stripped = re.sub(r"\.\d{1,2}(?!\d)", "", stripped)        # 深度标记 .45/.50
        stripped = re.sub(r"B\d+", "", stripped)                   # 黑盒 ID（须在 x 规则前）
        stripped = re.sub(r"\d+\.?\d*[xX](?![a-zA-Z])", "", stripped)  # 标定系数 2.2x/8.00x
        stripped = re.sub(r"\d+(?:MB|GB|TB|K)(?![a-zA-Z])", "", stripped)  # 规格单位 6MB/64K
        for m in re.finditer(r"\d+\.?\d*(?:[eE][-+]?\d+)?", stripped):
            tok = m.group(0)
            if tok == "3600":
                continue
            hits_all.append((i, line.strip(), tok))
    return hits_all

# 定向：符号化前树区的 11 处实例值（规格 A 节 old 侧），符号化后必须为零
KNOWN_INSTANCE_TOKENS = ["40.1", "59.9", "594", "24.7", "774", "1034", "1574", "5898", "2.6"]

def check_known_gone(tree: str) -> dict:
    return {t: bool(re.search(r"(?<![.\d])" + re.escape(t) + r"(?![.\d])", tree)) for t in KNOWN_INSTANCE_TOKENS}

def check_structure(pre_tree: str, post_tree: str):
    ids_pre = re.findall(r"(N-\d+(?:\.\d+)*)", pre_tree)
    ids_post = re.findall(r"(N-\d+(?:\.\d+)*)", post_tree)
    return sorted(set(ids_pre)) == sorted(set(ids_post)), len(set(ids_pre)), len(set(ids_post))

def substitution(table: dict) -> dict:
    """按树内符号恒等式代入变量表实例值，复现 calc.py 锚点。
    公式结构来自 tree.md 树区（符号化后），数值来自变量表。"""
    g = {}
    def v(name):
        if name not in table:
            raise KeyError(f"变量表缺 {name}")
        return num(table[name]["value"])
    g["n_cards"] = v("n_cards"); g["n"] = v("n"); g["u"] = v("u"); g["G"] = v("G_pass")
    g["mfu"] = v("mfu"); g["tp_eff"] = v("tp_eff"); g["tf_peak"] = v("tf_peak")
    g["bw"] = v("bw"); g["eta_bw"] = v("eta_bw")
    g["prefill_FLOPs"] = v("prefill_FLOPs"); g["out_tok"] = v("out_tok")
    g["kv_per_stream"] = v("kv_per_stream")
    g["elec"] = v("elec"); g["H"] = v("H_hrs"); g["p_fail"] = v("p_fail")
    g["resid"] = v("resid"); g["host_price"] = v("host_price"); g["gpu_price"] = v("gpu_price")
    g["power_kw"] = v("power_kw"); g["tdp"] = v("tdp")
    # ---- 代入链与 calc.py 逐式一致（calc.py 是 ground truth，不是树内自由发挥）----
    # N-1.1.1 摊销: (gpu_price + host_price − gpu_price×resid)/H   [残值只作用于卡]
    amort = (g["gpu_price"] + g["host_price"] - g["gpu_price"] * g["resid"]) / g["H"]
    # N-1.1.2 故障: p_fail×gpu_price/H
    fail = g["p_fail"] * g["gpu_price"] / g["H"]
    # N-1.2 电费: (n_cards×tdp+300)/1000×elec
    elec_cost = (g["n_cards"] * g["tdp"] + 300) / 1000.0 * g["elec"]
    c_hour = amort + elec_cost + fail
    # N-3.1: t_prefill = prefill_FLOPs/(n_cards×tf_peak×mfu×tp_eff)
    t_pre = g["prefill_FLOPs"] / (g["n_cards"] * g["tf_peak"] * g["mfu"] * g["tp_eff"])
    # N-3.2: t_decode(每流) = out_tok×(W_bytes(quant)+n×kv_per_stream)/(n_cards×bw×η_bw×tp_eff)
    quant_row = next((t for k, t in table.items() if k == "quant" or k.startswith("quant {")), None)
    quant = (quant_row["value"].strip() if quant_row else "") or "W4"
    wq = lookup(table["W_bytes(quant)"]["value"]).get(quant)
    if wq is None:
        raise KeyError(f"W_bytes 查表无 {quant} 支")
    t_dec = g["out_tok"] * (wq + g["n"] * g["kv_per_stream"]) / (g["n_cards"] * g["bw"] * g["eta_bw"] * g["tp_eff"])
    # N-4: λ_raw = 3600/(t_pre + t_dec/n)
    lam = 3600.0 / (t_pre + t_dec / g["n"])
    # N-0: c_pass = c_hour/(u×λ_raw×G)  [$/h ÷ (task/h) = $/task → ×100 ¢]
    c_pass_cents = c_hour / (g["u"] * lam * g["G"]) * 100
    # 锚点口径 = calc.py main(): t_prefill : t_decode_per_stream（t_decode/n）
    t_dec_ps = t_dec / g["n"]
    ratio_pre = 100 * t_pre / (t_pre + t_dec_ps)
    return {
        "c_pass_cents": round(c_pass_cents, 4),
        "anchor_c_pass": ANCHOR_C_PASS,
        "rel_err": abs(c_pass_cents - ANCHOR_C_PASS) / ANCHOR_C_PASS,
        "ratio_prefill": round(ratio_pre, 2), "ratio_decode": round(100 - ratio_pre, 2),
        "anchor_ratio": list(ANCHOR_RATIO),
        "t_pre_s": round(t_pre, 3), "t_dec_s": round(t_dec, 3),
        "c_hour_$": round(c_hour, 6), "lambda_task_h": round(lam, 3),
    }

def main():
    args = sys.argv[1:]
    pre = None
    if "--pre" in args:
        pre = Path(args[args.index("--pre") + 1]).read_text()
    text = TREE.read_text()
    tree = tree_section(text)
    table = var_table(text)
    receipt = {"tree": str(TREE), "checks": {}}

    # 1. 树区零实例值（定向 + 扫描）
    hits = check_instance_free(tree)
    known = check_known_gone(tree)
    receipt["checks"]["tree_instance_free"] = {
        "pass": not hits and not any(known.values()),
        "known_tokens_present": {k: v for k, v in known.items() if v},
        "scan_hits": [{"line": h[0], "tok": h[2], "ctx": h[1][:80]} for h in hits[:20]],
        "scan_n": len(hits),
    }
    # 2. 变量表存在且带类型列
    receipt["checks"]["var_table"] = {"pass": len(table) >= 25, "n_vars": len(table),
                                      "types": sorted({t["type"] for t in table.values()})}
    # 3. 结构不变（需 --pre）
    if pre is not None:
        ok, np_, npost = check_structure(tree_section(pre), tree)
        receipt["checks"]["structure_invariant"] = {"pass": ok, "pre_nodes": np_, "post_nodes": npost}
    # 4. 代入复现锚点
    try:
        sub = substitution(table)
        sub["pass"] = sub["rel_err"] <= TOL_C and abs(sub["ratio_prefill"] - ANCHOR_RATIO[0]) <= TOL_PP
    except Exception as e:
        sub = {"pass": False, "error": repr(e)}
    receipt["checks"]["substitution"] = sub
    # 5. ground truth 对照（独立 import calc.py）
    try:
        spec = importlib.util.spec_from_file_location("calc", CALC)
        calc = importlib.util.module_from_spec(spec); spec.loader.exec_module(calc)
        gt = calc.c_pass("3090", 4, "W4", 2)
        receipt["checks"]["ground_truth_calc_py"] = {"c_pass": gt[0] if isinstance(gt, tuple) else gt}
    except Exception as e:
        receipt["checks"]["ground_truth_calc_py"] = {"error": repr(e)}

    all_pass = all(c.get("pass", False) for k, c in receipt["checks"].items() if k != "ground_truth_calc_py")
    receipt["all_pass"] = all_pass
    (HERE / "t32-symbolic-receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1))
    print(json.dumps(receipt, ensure_ascii=False, indent=1))
    sys.exit(0 if all_pass else 1)

if __name__ == "__main__":
    main()

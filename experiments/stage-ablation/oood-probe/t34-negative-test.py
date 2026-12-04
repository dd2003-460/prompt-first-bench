#!/usr/bin/env python3
"""T34 仪器自检（负例测试）：证明语义层检查器能抓住错误，而不只是放行正确树。
正例（gold tree 全绿）已在 t34-semantic-check.py 验证；本脚本补负例灵敏度——
注入 3 类典型错误, 断言每类都被对应检查层抓住。全抓住 = 检查器效度成立。
用法: python3 t34-negative-test.py
产物: t34-negative-receipt.json
"""
import importlib.util, json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
GOLD = Path("/Users/a1-6/Desktop/workspace/projects/decomp/bench/gold/tree.md")
OUT = HERE / "t34-negative-receipt.json"

def load_t34():
    spec = importlib.util.spec_from_file_location("t34", HERE / "t34-semantic-check.py")
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def main():
    t34 = load_t34()
    text = GOLD.read_text()
    rows = t34.parse_var_table(text)
    r = {}

    # 负例1: 单位错配 — tf_peak 本是 [FLOPS] 含义"单卡峰值张量算力", 故意配错单位 [GB/s]
    tf = next(x for x in rows if x["name"] == "tf_peak")
    r["neg1_unit_mismatch"] = {
        "desc": f"tf_peak 含义'{tf['meaning']}' 故意配错单位 [GB/s]",
        "caught": not t34.check_unit(tf["meaning"], "GB/s"),  # 期望 check_unit=False → caught=True
    }
    r["neg1_control_correct"] = {
        "desc": "对照组: tf_peak 正确单位 [FLOPS] 应放行",
        "passes": t34.check_unit(tf["meaning"], "FLOPS"),
    }

    # 负例2: 凑点常数 — substitute 里硬编码一个配置专属常数 0.68
    mut_src = (
        "def substitute(v):\n"
        "    c_pass = c_hour / (v[\"u\"]*lam*v[\"G\"]) * 100.0 * 0.68\n"
        "    return c_pass"
    )
    lits = t34.scan_substitute_literals(mut_src)
    r["neg2_bruteforce_const"] = {
        "desc": "substitute 注入硬编码 0.68 (配置专属常数)",
        "caught": any(abs(a - 0.68) < 1e-9 for a, _ in lits),
        "lits_found": lits,
    }

    # 负例3: 节点缺失 — 从树区删掉 N-3.1 主节点定义行（精确匹配树连接符+ID+名称, 防残留）
    del_text = re.sub(r"[├└]─\s+N-3\.1\s+prefill.*", "", text, count=1)
    assert not re.search(r"[├└]─\s+N-3\.1(?!\.\d)", del_text), "负例删除不干净, N-3.1 定义行仍残留"
    tr_bad = [cname for cname, _, _ in t34.TRANSLATIONS
              if not t34.node_exists(cname.split(" ", 1)[0], del_text)]
    r["neg3_missing_node"] = {
        "desc": "删除 N-3.1 主节点行",
        "caught": any("N-3.1" in b for b in tr_bad),
        "bad": tr_bad,
    }

    r["ALL_SENSITIVE"] = (
        r["neg1_unit_mismatch"]["caught"]
        and r["neg1_control_correct"]["passes"]
        and r["neg2_bruteforce_const"]["caught"]
        and r["neg3_missing_node"]["caught"]
    )
    OUT.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["ALL_SENSITIVE"] else 1

if __name__ == "__main__":
    sys.exit(main())

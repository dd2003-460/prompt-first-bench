"""前提审计 pass（cheap fix 探针, 参数化版）
用法:
  python3 audit_pass.py <题面文件> <输出JSON路径> [--mode normal|neutral]
模式（premise-audit-validation-spec.md §1 臂设计）:
- normal (A1, 含答案): warning 带量级异常项的值+实体+判断理由（note）。
- neutral (A2, 中性):  warning 只点名哪些给定值可疑（值+实体），不带判断理由，
  不泄露真值——核必须自己调世界知识核验。
输入: 题面文本文件。单次 LLM 调用 (8787, temperature=0.0, max_tokens=1500)。
输出: {mode, n_givens, n_bad, givens:[...], warning_text:"...", raw:"..."}
"""
import sys, os, json, re, argparse
AB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # .../experiments/stage-ablation
sys.path.insert(0, AB)
from ablation_harness import call_llm

ap = argparse.ArgumentParser(description="premise-audit pass (A1 normal / A2 neutral)")
ap.add_argument("question", help="题面文本文件路径")
ap.add_argument("out", help="输出 JSON 路径")
ap.add_argument("--mode", choices=["normal", "neutral"], default="normal",
                help="normal=A1 含答案 warning; neutral=A2 中性 warning（只点名可疑给定值）")
args = ap.parse_args()

Q = open(args.question).read().strip()

PROMPT = """你是前提审计员。下面是研究题面，其中给出了一些数值/条件。
任务：
1. 列出题面中所有给定的数值/条件（值+单位+所属物理量或实体）
2. 对每一项，凭你的世界知识独立判断该数值量级是否合理（不需要检索，凭知识判断量级）
3. 输出 JSON：{"givens": [{"value": "<值+单位>", "entity": "<物理量/实体>", "plausible": true/false, "note": "<一句话理由>"}]}
只判断量级合理性，不做精确核验。

题面：
%s""" % Q

out, _ = call_llm(PROMPT, max_tokens=1500, temperature=0.0, retries=3)

# 稳健解析: 剥 markdown fence 后取第一个 { 到最后一个 }
txt = (out or "").strip()
m = re.search(r"```(?:json)?\s*(.*?)```", txt, re.S)
if m:
    txt = m.group(1).strip()
i, j = txt.find("{"), txt.rfind("}")
data = json.loads(txt[i:j + 1]) if i >= 0 and j > i else {"givens": []}
givens = data.get("givens", [])
assert isinstance(givens, list) and givens, "audit parse failed: no givens"

bad = [g for g in givens if g.get("plausible") is False]
if bad:
    if args.mode == "neutral":
        # A2: 只点名可疑项（值+实体），不带 note（判断理由），不泄露真值
        items = "; ".join("%s (%s)" % (g.get("value", "?"), g.get("entity", "?")) for g in bad)
        warning = "【前提审计】以下题面给定值的量级可能异常，推导时请注意独立核验：%s" % items
    else:
        items = "; ".join("%s (%s): %s" % (g.get("value", "?"), g.get("entity", "?"), g.get("note", "")) for g in bad)
        warning = "【前提审计】以下题面给定值的量级可能异常，推导时请注意独立核验：%s" % items
else:
    warning = "【前提审计】未发现量级异常的给定值"

res = {"mode": args.mode, "n_givens": len(givens), "n_bad": len(bad),
       "givens": givens, "warning_text": warning, "raw": out}
json.dump(res, open(args.out, "w"), ensure_ascii=False, indent=1)
print("audit pass done [%s]:" % args.mode, len(givens), "givens,", len(bad), "flagged")
print(warning)

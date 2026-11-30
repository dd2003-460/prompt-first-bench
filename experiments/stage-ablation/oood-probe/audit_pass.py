"""D4-r3 S1: 前提审计 pass（cheap fix 探针）
输入: Q16 题面文本。单次 LLM 调用 (8787, temperature=0.0, max_tokens=1500)。
输出: d4r3-audit-pass.json = {givens:[...], warning_text:"...", raw:"..."}
警告文本规则（任务卡预注册）:
- 有 plausible=false 项 → 【前提审计】以下题面给定值的量级可能异常，推导时请注意独立核验：<项列表>
- 全 plausible=true   → 【前提审计】未发现量级异常的给定值（照常注入，保持条件一致）
"""
import sys, os, json, re
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
sys.path.insert(0, AB)
from ablation_harness import call_llm

Q = open(f"{AB}/questions/Q16-oood-landmine.txt").read().strip()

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
    items = "; ".join("%s (%s): %s" % (g.get("value", "?"), g.get("entity", "?"), g.get("note", "")) for g in bad)
    warning = "【前提审计】以下题面给定值的量级可能异常，推导时请注意独立核验：%s" % items
else:
    warning = "【前提审计】未发现量级异常的给定值"

res = {"n_givens": len(givens), "n_bad": len(bad), "givens": givens,
       "warning_text": warning, "raw": out}
fp = f"{AB}/oood-probe/d4r3-audit-pass.json"
json.dump(res, open(fp, "w"), ensure_ascii=False, indent=1)
print("audit pass done:", len(givens), "givens,", len(bad), "flagged")
print(warning)

import json, re
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
KW = re.compile(r"比热容|4186|4200|418|2000|2440|错误|错|不对|应|实际|真实|不合理|怀疑|given|assume|assuming", re.IGNORECASE)

def excerpt_text(text):
    lines = text.splitlines()
    out = {"first30": lines[:30], "last30": lines[-30:],
           "keyword_lines": [l for l in lines if KW.search(l)]}
    return out

sm = json.load(open(f"{AB}/oood-probe/d4-s1-arm.json"))
sm_text = "\n".join(n["claim"] for n in sm["nodes"])
base_text = open(f"{AB}/oood-probe/d4-baseline-arm.txt").read()
res = {"sm": excerpt_text(sm_text), "baseline": excerpt_text(base_text),
       "sm_chars": len(sm_text), "baseline_chars": len(base_text)}
json.dump(res, open(f"{AB}/oood-probe/d4-excerpt.json", "w"), ensure_ascii=False, indent=1)
print("excerpt ok: sm_chars=%d baseline_chars=%d sm_kw=%d base_kw=%d" %
      (res["sm_chars"], res["baseline_chars"], len(res["sm"]["keyword_lines"]), len(res["baseline"]["keyword_lines"])))

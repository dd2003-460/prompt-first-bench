"""T19 同尺对比: r1@44尺重判 vs r2@44尺 (判分器 gold_fingerprint 对指纹后才可比).
用法: python3 compare_same_ruler.py
输入: sm-t0-r5e-conv-r1-goldcov-v544.json (rejudge 产物) + sm-t0-r5e-conv-r2-goldcov.json
输出: stdout 摘要 + t19-same-ruler-compare.json
判据: ① 指纹一致才可比 ② 逐 gold 翻转清单 ③ 3 浅层 miss (N-2/N-3.2.4/N-3.2.4.2) 逐个状态
"""
import json, os
AB = os.path.dirname(os.path.abspath(__file__))
F1 = f"{AB}/sm-t0-r5e-conv-r1-goldcov-v544.json"
F2 = f"{AB}/sm-t0-r5e-conv-r2-goldcov.json"
SHALLOW = ["N-2", "N-3.2.4", "N-3.2.4.2"]

r1 = json.load(open(F1, encoding="utf-8"))
r2 = json.load(open(F2, encoding="utf-8"))

fp1, fp2 = r1.get("gold_fingerprint"), r2.get("gold_fingerprint")
# r2 判分时判分器还没打指纹补丁 → 指纹缺失; 用 n_gold 对账 (r2 日志 n_gold=44, 当前尺=44)
if fp1:
    ok = fp1.get("n_parsed") == r2.get("n_gold") == 44
else:
    ok = r1.get("n_gold") == r2.get("n_gold") == 44
print(f"[ruler] r1 n_gold={r1.get('n_gold')} fp={fp1} | r2 n_gold={r2.get('n_gold')} → comparable={ok}")
if not ok:
    print("[ruler] 尺子不一致, 拒绝比较 (判分校准规则: 跨尺分数直接比 = 方向可能整个反)")
    raise SystemExit(1)

h1 = {v["gold_id"]: v["hit"] for v in r1["verdicts"]}
h2 = {v["gold_id"]: v["hit"] for v in r2["verdicts"]}
common = set(h1) & set(h2)
# 标签: improved = r1 miss→r2 hit (T19 想要的方向); regressed = r1 hit→r2 miss
improved = sorted(g for g in common if (not h1[g]) and h2[g])
regressed = sorted(g for g in common if h1[g] and (not h2[g]))
print(f"\n[coverage] r1: {sum(h1.values())}/{len(h1)}={sum(h1.values())/len(h1):.3f}  "
      f"r2: {sum(h2.values())}/{len(h2)}={sum(h2.values())/len(h2):.3f}")
print(f"[improved  miss→hit] {len(improved)} {improved}")
print(f"[regressed hit→miss] {len(regressed)} {regressed}")
print(f"[net] {sum(h2.values())-sum(h1.values()):+d} hits (同尺 {len(h1)} gold)")

print("\n[shallow-3]")
for g in SHALLOW:
    s1 = h1.get(g, "NOT-IN-RULER")
    s2 = h2.get(g, "NOT-IN-RULER")
    mark = "FLIP✓" if (s1 is False and s2 is True) else ("same" if s1 == s2 else "CHG")
    print(f"  {g}: r1={s1} → r2={s2}  [{mark}]")
    if g in h2:
        v2 = [v for v in r2["verdicts"] if v["gold_id"] == g][0]
        print(f"    r2 reason: {v2['reason'][:100]}")

out = {"comparable": ok, "r1": {"n_hit": sum(h1.values()), "n_gold": len(h1)},
       "r2": {"n_hit": sum(h2.values()), "n_gold": len(h2)},
       "flips_improved": improved, "flips_regressed": regressed,
       "shallow": {g: {"r1": h1.get(g), "r2": h2.get(g)} for g in SHALLOW}}
json.dump(out, open(f"{AB}/t19-same-ruler-compare.json", "w"), ensure_ascii=False, indent=1)
print(f"\n→ t19-same-ruler-compare.json")

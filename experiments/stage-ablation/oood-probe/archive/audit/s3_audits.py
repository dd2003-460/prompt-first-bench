"""S3: 6 audit calls (premise-audit 正式验证, spec §8 S3)
- A2×D4:  Q16 neutral ×1  -> audit-a2-d4.json      (中性 warning, 供 run_a2_d4.py 注入 SM)
- A2×D3:  Q13 neutral ×3  -> audit-a2-d3-r{1,2,3}.json
- A1×D3:  Q13 normal  ×3  -> audit-a1-d3-r{1,2,3}.json
每次 audit = 独立子进程 `python3 audit_pass.py <q> <out> --mode <mode>`。
wall time (秒) 写进输出 JSON 的 elapsed_s 字段（后置补写；audit_pass.py 不改）。
幂等: 输出已含 elapsed_s 则 skip。
"""
import sys, os, json, time, subprocess
AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation"
PO = f"{AB}/oood-probe"
Q16 = f"{AB}/questions/Q16-oood-landmine.txt"
Q13 = f"{AB}/questions/Q13-oood-schedule-kitchen.txt"

CALLS = [
    ("A2xD4",    Q16, "audit-a2-d4.json",     "neutral"),
    ("A2xD3-r1", Q13, "audit-a2-d3-r1.json",  "neutral"),
    ("A2xD3-r2", Q13, "audit-a2-d3-r2.json",  "neutral"),
    ("A2xD3-r3", Q13, "audit-a2-d3-r3.json",  "neutral"),
    ("A1xD3-r1", Q13, "audit-a1-d3-r1.json",  "normal"),
    ("A1xD3-r2", Q13, "audit-a1-d3-r2.json",  "normal"),
    ("A1xD3-r3", Q13, "audit-a1-d3-r3.json",  "normal"),
]

times = {}
for tag, q, out, mode in CALLS:
    out_fp = f"{PO}/{out}"
    if os.path.exists(out_fp):
        try:
            ex = json.load(open(out_fp))
            if ex.get("elapsed_s") is not None:
                times[tag] = ex["elapsed_s"]
                print(f"[skip] {tag} exists, elapsed_s={times[tag]}", flush=True)
                continue
        except Exception:
            pass
    print(f"[start] {tag} {mode} {time.strftime('%H:%M:%S')}", flush=True)
    t0 = time.time()
    r = subprocess.run([sys.executable, f"{PO}/audit_pass.py", q, out_fp, "--mode", mode],
                       cwd=AB, capture_output=True, text=True)
    el = round(time.time() - t0, 1)
    if r.returncode != 0 or not os.path.exists(out_fp):
        print(f"[FAIL] {tag} rc={r.returncode}\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}", flush=True)
        sys.exit(1)
    d = json.load(open(out_fp))
    d["elapsed_s"] = el
    json.dump(d, open(out_fp, "w"), ensure_ascii=False, indent=1)
    times[tag] = el
    print(f"[done] {tag}: {el}s n_bad={d.get('n_bad')} {time.strftime('%H:%M:%S')}", flush=True)

json.dump(times, open(f"{PO}/s3-audit-times.json", "w"), ensure_ascii=False, indent=1)
print("[all-audits-done]", json.dumps(times), flush=True)

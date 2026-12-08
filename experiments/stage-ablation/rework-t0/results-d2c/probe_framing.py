#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_framing.py — D2c framing 单变量对照探针（TASK-RBE-D2c）

3 条件（F0 基线 / F1 协议位置前移 / F2 强制措辞）× 2 次，单轮调用：
- 只发 prompt，不做多轮循环、不回填检索结果、不调 gpu_tool
- 温度 0.7，max_tokens 8192，模型 qwen3.8-27b-mtp @ http://127.0.0.1:8787/v1
- 机械判定：QUERY_RE（逐字复制自 ../rework_probe_retrieval.py 第 40 行）
  统计首轮回复：QUERY 总数 / family 查询数 / 是否 ≥5 个 family（完整族枚举）
  触发定义 = QUERY 总数 ≥ 1
- 每次调用的完整请求+响应落盘 outputs/F{cond}-r{n}.json
用法:
  python3 probe_framing.py --only F0-r1        # 单跑（通路验证）
  python3 probe_framing.py                     # 全跑 6 次（已存在则跳过）
  python3 probe_framing.py --force             # 忽略已存在，重跑
"""
import argparse, json, os, re, time, urllib.request

BASE = "http://127.0.0.1:8787/v1"
MODEL = "qwen3.8-27b-mtp"
TEMPERATURE = 0.7
MAX_TOKENS = 8192
TIMEOUT_S = 7200

HERE = os.path.dirname(os.path.abspath(__file__))
COND_ORDER = ["F0", "F1", "F2"]
RUNS = 2

# 逐字复制自 rework_probe_retrieval.py（2026-12-09, b1395434e 时代版本）
QUERY_RE = re.compile(r"<<\s*QUERY\s+(family|model)\s*=\s*[\"'“”‘’]([^\"'“”‘’]+)[\"'“”‘’]\s*>>", re.I)


def chat_once(prompt_text, attempt_note=""):
    """单次 chat completion，返回 (content, finish, usage, wall_s)。失败抛异常。"""
    body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": prompt_text}],
                       "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS}).encode()
    req = urllib.request.Request(BASE + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        d = json.loads(r.read())
    wall = time.time() - t0
    ch = d["choices"][0]
    return ch["message"]["content"] or "", ch.get("finish_reason"), d.get("usage", {}), wall


def judge(content):
    """机械判定：QUERY 总数 / family 数 / 是否完整族枚举（≥5 family）。"""
    qs = QUERY_RE.findall(content)
    fams = [a for k, a in qs if k.lower() == "family"]
    total = len(qs)
    return {
        "query_total": total,
        "family_count": len(fams),
        "family_args": fams,
        "complete_family_enum": len(fams) >= 5,
        "triggered": total >= 1,
    }


def run_one(cond, run_i, force=False):
    tag = f"{cond}-r{run_i}"
    out_path = os.path.join(HERE, "outputs", f"{tag}.json")
    if os.path.exists(out_path) and not force:
        print(f"[skip] {tag} exists", flush=True)
        return json.load(open(out_path))
    prompt = open(os.path.join(HERE, "prompts", f"{cond}.txt"), encoding="utf-8").read()
    last_err = None
    for attempt in (1, 2):  # 任务卡：重试 1 次
        try:
            content, finish, usage, wall = chat_once(prompt)
            j = judge(content)
            rec = {
                "condition": cond, "run": run_i, "model": MODEL, "base": BASE,
                "params": {"temperature": TEMPERATURE, "max_tokens": MAX_TOKENS},
                "request": {"messages": [{"role": "user", "content": prompt}]},
                "response": {"content": content, "finish_reason": finish,
                             "usage": usage, "wall_s": round(wall, 1)},
                "mechanical_judgment": j,
                "attempt": attempt, "ts": time.strftime("%F %T"),
                "status": "OK",
            }
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            print(f"[ok] {tag}: wall={wall:.0f}s finish={finish} "
                  f"queries={j['query_total']} families={j['family_count']} "
                  f"enum={j['complete_family_enum']}", flush=True)
            return rec
        except Exception as e:  # noqa: BLE001
            last_err = repr(e)
            print(f"[retry] {tag} attempt {attempt} failed: {last_err}", flush=True)
            time.sleep(5)
    rec = {"condition": cond, "run": run_i, "status": "FAILED",
           "error": last_err, "ts": time.strftime("%F %T")}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    print(f"[FAILED] {tag}: {last_err}", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None, help="只跑指定 tag，如 F0-r1")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.only:
        m = re.fullmatch(r"(F[012])-r(\d)", a.only)
        assert m, f"bad tag {a.only}"
        targets = [(m.group(1), int(m.group(2)))]
    else:
        targets = [(c, i) for c in COND_ORDER for i in range(1, RUNS + 1)]
    for cond, run_i in targets:
        run_one(cond, run_i, force=a.force)


if __name__ == "__main__":
    main()

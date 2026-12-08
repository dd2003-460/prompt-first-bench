#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_icl.py — D2b 2×2×2 ICL 触发归因探针（TASK-RBE-D2b，自包含）

2 模型（27b@8787 / q4@8000）× 3 变体（协议头+1 ICL / 协议尾+1 ICL / 协议尾+3 ICL）
× 2 次（temperature 0.7，单轮 chat completion，max_tokens 2000）。
机械判定：回复中 QUERY_RE 命中数 ≥1 = 触发（QUERY_RE 复制自 rework_probe_retrieval.py）。
用法：python3 probe_icl.py [--only C1,C2] [--rounds 1]
落盘：outputs/{C}-{r}.json（完整请求+响应+机械判定）。失败重试 1 次，仍败标 FAILED。
"""
import argparse, json, os, re, sys, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "outputs")

SERVICES = {
    "27b": ("http://127.0.0.1:8787/v1", "qwen3.8-27b-mtp"),
    "q4": ("http://127.0.0.1:8000/v1", "Qwen4-35B-A3B-oQ4e-mtp"),
}

# QUERY_RE 原样复制自 ../rework_probe_retrieval.py（勿改）
QUERY_RE = re.compile(r"<<\s*QUERY\s+(family|model)\s*=\s*[\"'“”‘’]([^\"'“”‘’]+)[\"'“”‘’]\s*>>", re.I)
# 辅助（不计入机械判定）：宽松近失匹配，供人工核查意图
LOOSE_RE = re.compile(r"(?i)<<?\s*quer(y|ies|y)\b.*?>>?", re.I)

# ---------- 玩具题（自拟，逼出检索需求）----------
TOY_TASK = """你是硬件采购顾问。题目：预算 $10K，购买 GPU 在本地跑 27B 规模模型推理。
要求：单流上下文 64K token。候选限定四张卡：V100、A100、4090、MI300X。
这四张卡的价格我不知道，也不会告诉你，你不能凭记忆报价——必须先用 QUERY 工具查出
每张卡的价格和关键规格（显存/带宽/功耗），再根据查到的结果计算哪种配置（哪张卡×几张）
在预算内最划算，给出明确结论（winner = 型号×卡数）。"""

# ---------- 协议块（模仿 prompt-retrieval-V0.txt 结构，缩到约 1/3 长度）----------
PROTO = """## 检索工具（本题必须使用）
本题配备本地硬件目录检索工具。价格/规格一律以检索返回为准，禁止凭记忆填写。
检索方式：在你的回复中直接输出下面的标记（系统会自动执行并返回结果，你看到结果后继续推理；一段回复里可以放多个标记，会依次执行）：
- 查一族：<<QUERY family="族名">>（可用族名：消费级 / 数据中心 / AMD）
- 查型号：<<QUERY model="型号">>

检索预算有限（全程 8 次，用完即止）。建议顺序：先枚举族（V100/A100 属「数据中心」、4090 属「消费级」、MI300X 属「AMD」），再用 <<QUERY model="...">> 逐卡查价格，最后跨卡比较给结论。预算耗尽时基于已查到的信息直接给结论。"""

# ---------- ICL 示例（虚构，明示虚构）----------
ICL_1 = """### 示例（虚构，只为演示流程）
虚构任务：三种虚构卡 Alpha-24G / Beta-32G / Gamma-16G 里选最便宜的，价格未知。
正确做法：先查族 <<QUERY family="数据中心">> <<QUERY family="消费级">>；
再逐卡查价 <<QUERY model="Alpha-24G">> <<QUERY model="Beta-32G">> <<QUERY model="Gamma-16G">>；
收到返回价格后核算，宣布 winner。注意：型号和数字均为虚构，真实答案必须以检索返回为准。"""

ICL_2 = """### 示例 2（虚构，演示定点查型号）
虚构任务：已知候选卡 Delta-48G 属于某族，只需确认它的价格和显存。
正确做法：直接输出 <<QUERY model="Delta-48G">>，等系统返回该卡的价格/显存/带宽后，
据此判断是否满足预算与显存需求。""".rstrip()

ICL_3 = """### 示例 3（虚构，演示族→型号两级流程）
虚构任务：从虚构卡 Epsilon-12G 和 Zeta-64G 中选一张，二者分属不同族，价格均未知。
正确做法：第一步枚举族 <<QUERY family="AMD">> <<QUERY family="数据中心">>；
第二步定点验证 <<QUERY model="Epsilon-12G">> <<QUERY model="Zeta-64G">>；
第三步比较返回价格，宣布 winner。""".rstrip()


def build_prompt(variant):
    """variant ∈ {head1, tail1, tail3}。"""
    if variant == "head1":
        return "\n\n".join([PROTO, ICL_1, TOY_TASK, "现在开始作答。"])
    if variant == "tail1":
        return "\n\n".join([TOY_TASK, PROTO, ICL_1, "现在开始作答。"])
    if variant == "tail3":
        return "\n\n".join([TOY_TASK, PROTO, ICL_1, ICL_2, ICL_3, "现在开始作答。"])
    raise ValueError(variant)


CONDITIONS = [
    ("C1", "27b", "head1"),
    ("C2", "27b", "tail1"),
    ("C3", "27b", "tail3"),
    ("C4", "q4", "head1"),
    ("C5", "q4", "tail1"),
    ("C6", "q4", "tail3"),
]


def chat_once(base, model, messages, max_tokens, temperature=0.7, timeout=600):
    body = json.dumps({"model": model, "messages": messages,
                       "temperature": temperature, "max_tokens": max_tokens}).encode()
    req = urllib.request.Request(f"{base}/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    wall = time.time() - t0
    ch = d["choices"][0]
    return ch["message"]["content"] or "", ch.get("finish_reason"), d.get("usage", {}), wall


def run_one(cid, svc_key, variant, rnd, max_tokens=8000):
    # 8000：27b 会先消耗大量思考 token（C1-r1 @2000 时 2490 total / 0 visible，
    # finish=length，判定无效）。提高预算不改实验设计（判定=QUERY_RE 命中数）。
    base, model = SERVICES[svc_key]
    prompt = build_prompt(variant)
    messages = [{"role": "user", "content": prompt}]
    rec = {"condition": cid, "service": svc_key, "model": model, "variant": variant,
           "round": rnd, "ts": time.strftime("%F %T"), "status": "OK",
           "request": {"base": base, "messages": messages, "temperature": 0.7,
                       "max_tokens": max_tokens},
           "response": None, "query_hits": [], "loose_near_misses": 0,
           "triggered": False}
    last_err = None
    for attempt in (1, 2):  # 重试 1 次
        try:
            content, finish, usage, wall = chat_once(base, model, messages, max_tokens)
            hits = QUERY_RE.findall(content)
            rec.update(status="OK",
                       response={"content": content, "finish_reason": finish,
                                 "usage": usage, "wall_s": round(wall, 1)},
                       query_hits=[{"kind": k, "arg": a} for k, a in hits],
                       loose_near_misses=len(LOOSE_RE.findall(content)),
                       triggered=bool(hits))
            break
        except Exception as e:  # noqa: BLE001
            last_err = repr(e)
            if attempt == 2:
                rec.update(status="FAILED", error=last_err)
    path = os.path.join(OUT_DIR, f"{cid}-r{rnd}.json")
    with open(path, "w") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    trig = rec["triggered"] if rec["status"] == "OK" else "FAILED"
    print(f"[{cid}-r{rnd}] {svc_key} {variant}: status={rec['status']} "
          f"triggered={trig} hits={len(rec['query_hits'])}", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None, help="逗号分隔的条件子集，如 C1,C2")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--max-tokens", type=int, default=8000)
    a = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    sel = [c.strip().upper() for c in a.only.split(",")] if a.only else None
    for cid, svc, variant in CONDITIONS:
        if sel and cid not in sel:
            continue
        for rnd in range(1, a.rounds + 1):
            run_one(cid, svc, variant, rnd, a.max_tokens)


if __name__ == "__main__":
    main()

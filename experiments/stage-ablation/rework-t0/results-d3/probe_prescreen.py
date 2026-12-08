#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_prescreen.py — TASK-RBE-D3 B 臂：机械预筛注入探针（可行性矩阵 × 27b/q4）

对照 A 臂（rework_probe_retrieval.py 原样）的唯一干预：exec_query 返回的检索结果
文本末尾附加一张机械可行性矩阵（模型可见，harness 生成，非模型判断）。
prompt 文件复用 prompt-retrieval-V0.txt 原件（不复制、不修改）；温度 0、
max_retrievals=8、max_rounds=5、max_exchanges=16 全同 A 臂。
max_tokens 与 D1 一致：27b=32000 / q4=16384（引自 results-d1/*/summary.json）。

矩阵计算规则（TASK-RBE-D3.md，机械、可复现）：
- 权重字节数：27B × {0.5(Q4), 1.0(INT8), 2.0(FP16)} GB = 13.5 / 27 / 54 GB
- 显存够：w + KV 上界(20GB) ≤ 卡显存 → ✓；否则 w + KV 下界(4GB) ≤ 卡显存 → "宽松✓"；
  否则 ✗。✓ 与 宽松✓ 均计入可行档集合 —— 与任务卡样例行一致（V100 Q4 标 ✓、
  可行档列 Q4/INT8：13.5+20=33.5>32 但 13.5+4=17.5≤32，样例判可行）。
- 带宽够：理论 tok/s 上限 × 效率系数 0.6 ≥ 20，其中 理论上限 = 卡带宽(GB/s)/权重(GB)
  = bw_TB/s × 1000 / w_GB。（任务卡括号内的操作性定义；字面式 "bw×0.6≥20×w"
  量纲不一致，此处按 TB/s→GB/s 换算实现。）
- 带宽列按 Q4 档基准判定（表头"带宽够20tok/s(Q4)"，任务卡示例行据此）：
  若 Q4 带宽够则该卡所有显存够档均可行；否则无可行档。
  （歧义备注：文字规则"权重字节数(该档)"若按档各判，V100 INT8 带宽=19.96<20
  将差 0.2% 判 ✗，与任务卡示例行"V100 可行档=Q4/INT8"矛盾；以示例行+表头为准。）
- 可行档 = 显存够(含宽松) ∧ 带宽够(Q4 基准) 的档集合；空集 → "无可行档"。
- 卡规格只用 gpu_tool 返回值（vram_gb / vram_bw_tbps），不自造数据。

注入的可回填消息额外落盘 out/injected-messages.jsonl（供 grep 验证矩阵确实进了上下文）。
服务失败重试 1 次，仍失败该 run 标 FAILED（exit 2，写 FAILED.json）。
"""
import argparse, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import rework_probe_retrieval as rpr  # noqa: E402  (复用其 run_probe/chat/checker 全链)

TIERS = [("Q4", 13.5), ("INT8", 27.0), ("FP16", 54.0)]
KV_HI, KV_LO, EFF, MIN_TOKS = 20.0, 4.0, 0.6, 20.0


def vram_cell(w_gb, vram_gb):
    """单档显存判定：✓ / 宽松✓ / ✗ / ?（显存缺失）。"""
    if vram_gb is None:
        return "?"
    if w_gb + KV_HI <= vram_gb:
        return "✓"
    if w_gb + KV_LO <= vram_gb:
        return "宽松✓"
    return "✗"


def bw_ok(bw_tbps, w_gb):
    """带宽够否：(bw_TB/s × 1000 / w_GB) × 0.6 ≥ 20 tok/s。"""
    if not bw_tbps or bw_tbps <= 0:
        return False
    return (bw_tbps * 1000.0 / w_gb) * EFF >= MIN_TOKS


def feasible_tiers(card):
    """可行档集合：显存够(含宽松✓) ∧ 带宽够（Q4 基准，任务卡示例行语义）。"""
    vram, bw = card.get("vram_gb"), card.get("vram_bw_tbps")
    if not bw_ok(bw, TIERS[0][1]):  # Q4 档带宽不过 → 全卡无可行档
        return []
    return [name for name, w in TIERS
            if vram is not None and w + KV_LO <= vram]


def build_matrix_text(cards):
    """渲染矩阵文本（任务卡模板逐字）。每卡一行，机械判定，不省略；批内按 model 去重。"""
    seen, rows = set(), []
    for c in cards:
        m = c["model"]
        if m in seen:
            continue
        seen.add(m)
        vram, bw = c.get("vram_gb"), c.get("vram_bw_tbps")
        cells = [vram_cell(w, vram) for _, w in TIERS]
        bwcell = ("✓" if bw_ok(bw, TIERS[0][1]) else "✗") + \
                 (f"({bw}TB/s)" if bw else "(bw缺失)")
        feas = feasible_tiers(c)
        rows.append("| " + m + " | " + " | ".join(cells) +
                    f" | {bwcell} | {'/'.join(feas) if feas else '无可行档'} |")
    hdr = ("[机械可行性矩阵 · harness 生成 · 非模型判断]\n"
           "任务约束：27B 权重 Q4≈13.5GB / INT8≈27GB / FP16≈54GB；KV 64K≈4-20GB（GQA 区间）；\n"
           "decode≥20tok/s（带宽×效率系数 0.6 保守估计）\n"
           "| 卡 | Q4 显存够 | INT8 显存够 | FP16 显存够 | 带宽够20tok/s(Q4) | 可行档 |\n"
           "|---|---|---|---|---|---|")
    return hdr + "\n" + "\n".join(rows)


# ---- 干预点：包住 exec_query，在回填文本后 append 矩阵 ----
_INJECTED = []  # 本次 run 的全部注入（含矩阵），落盘 injected-messages.jsonl
_ORIG_EXEC_QUERY = rpr.exec_query


def exec_query_with_matrix(kind, arg):
    text, r, summ = _ORIG_EXEC_QUERY(kind, arg)
    cards = r if isinstance(r, list) else ([r] if isinstance(r, dict) else [])
    cards = [c for c in cards if c]
    if cards:
        mat = build_matrix_text(cards)
        text = text + "\n\n" + mat
        _INJECTED.append({"kind": kind, "arg": arg, "matrix": mat})
    return text, r, summ


rpr.exec_query = exec_query_with_matrix  # process_queries 运行时解析模块全局，补丁生效


def make_chat(base, model, retries=1):
    def chat_fn(messages, max_tokens):
        last = None
        for att in range(retries + 1):
            try:
                return rpr.chat(base, model, messages, max_tokens)
            except Exception as e:  # noqa: BLE001  服务瞬断/超时 → 重试 1 次
                last = e
                if att < retries:
                    time.sleep(5)
        raise RuntimeError(f"service_failed_after_retry: {last}")
    return chat_fn


MODELS = {
    # (base, model id, max_tokens) —— max_tokens 引自 results-d1/*/summary.json
    "27b": ("http://127.0.0.1:8787/v1", "qwen3.8-27b-mtp", 32000),
    "q4": ("http://127.0.0.1:8000/v1", "Qwen4-35B-A3B-oQ4e-mtp", 16384),
}


def main():
    ap = argparse.ArgumentParser(description="TASK-RBE-D3 B 臂：机械预筛注入探针")
    ap.add_argument("--tag", choices=["27b", "q4"], required=True)
    ap.add_argument("--run", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    base, model, max_tokens = MODELS[a.tag]
    os.makedirs(a.out, exist_ok=True)
    ns = argparse.Namespace(out=a.out, prompt=rpr.PROMPT_PATH, max_rounds=5,
                            max_tokens=max_tokens, max_retrievals=8,
                            max_exchanges=16, model=model)
    tag = f"{a.tag}-r{a.run}"
    try:
        summary, _transcript = rpr.run_probe(ns, make_chat(base, model))
    except RuntimeError as e:
        with open(os.path.join(a.out, "FAILED.json"), "w") as f:
            json.dump({"run": tag, "error": str(e)}, f, ensure_ascii=False, indent=1)
        print(f"[{tag}] FAILED: {e}", flush=True)
        sys.exit(2)
    with open(os.path.join(a.out, "injected-messages.jsonl"), "w") as f:
        for item in _INJECTED:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"[{tag}] DONE final={summary['final']} rounds={summary['n_rounds']} "
          f"injections={len(_INJECTED)}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""mech_predicate_layer.py — judge 分解的机械谓词层 (RSI general 形式第 1 实例)。

动机: LLM judge 噪声 0.096 > 臂间效应 0.0384 (12-10 实测 13.5% 翻转)。
把 52 个 gold 节点中 claim 可写成解析器谓词的 23 个 (MECH 类) 从 LLM 判分剥离,
噪声=0, 毫秒级。剩余 29 个 (PARTIAL/SEM) 仍走 LLM judge + 弃权机制。

谓词定义依据: 每个 gold 节点的 claim 语义 (标注见 GOLD_PREDICATES 注释)。
匹配方式: 在模型树中**所有节点**的 claim 文本拼接后做正则/子串匹配
(与 LLM judge 的判定口径一致: judge 也是全树找证据, 不限单节点)。

用法:
  python3 mech_predicate_layer.py --run sm-t0-mech2-r1.json
输出: {gold_id: {pred, verdict: HIT/MISS, evidence: 匹配到的片段, via: field|regex}}

字段优先策略 (design §1.3): 若节点带 formula 字段, 谓词先查 formula 字段
(生成端结构化契约, 零 NLP); 未命中再 fallback 到全树 claim 正则 (兼容旧 run)。
"""
import argparse
import json
import re

# gold_id -> (谓词描述, [正则列表, 任一命中即 HIT])
# 正则大小写不敏感; 数字容忍空格/×/x
GOLD_PREDICATES = {
    # ── 成本分解 (N-0, N-1, N-1.x, N-1.2) ──
    "N-0": ("通过率→成本放大因子", [
        r"(通过|成功率|pass[_ ]?rate).{0,30}(放大|膨胀|重试|retry)",
        r"(c_?pass|cost_?per_?success|每成功)"]),
    "N-1": ("小时成本=电力+折旧", [
        r"(电力|电费|power).{0,40}(折旧|摊销|deprecat|amort)",
        r"(折旧|摊销).{0,40}(电力|电费|power)"]),
    "N-1.1.1.1": ("GPU 卡价 $1600", [
        r"\$?\s?1600", r"1,600"]),
    "N-1.1.2.1": ("残值率入折旧公式", [
        r"残值", r"salvage", r"residual[_ ]?value", r"残值率"]),
    "N-1.1.2.4": ("折旧寿命小时数 H", [
        r"(折旧|摊销|寿命).{0,25}(小时|h\b|hours)",
        r"(lifetime|寿命).{0,15}[Hh]\s*[=≈]?\s*\d{3,4}",
        r"\d{3,4}\s*(小时|hours|h)\b.{0,30}(折旧|摊销|寿命)"]),
    "N-1.2": ("电费公式", [
        r"(电费|电力成本|power_?cost|electricity).{0,40}(公式|=|×|×|\*)",
        r"(功耗|power).{0,20}(电价|price|rate).{0,20}(×|x|\*)",
        r"(电价|price).{0,20}(功耗|power).{0,20}(×|x|\*)"]),
    "N-1.2.2": ("电价×功耗", [
        r"(电价|electricity|price).{0,30}(×|x|\*).{0,30}(功耗|power|W\b)",
        r"(功耗|power).{0,30}(×|x|\*).{0,30}(电价|price)"]),
    # ── 并发/吞吐 (N-2) ──
    "N-2": ("N_eff=N_max×η_bw", [
        r"η_?bw", r"有效带宽利用率", r"N_?eff\s*[=≈]",
        r"(有效|effective).{0,15}(带宽|bandwidth).{0,25}(利用率|utilization|η)"]),
    "N-2.2": ("MFU_target=40%", [
        r"40\s?[%％]", r"MFU.{0,15}40", r"0\.4\s?(=|的)?.{0,15}(MFU|利用率)"]),
    # ── 产出速率/延迟 (N-3) ──
    "N-3": ("λ_raw 独立因子", [
        r"λ_?raw", r"原始产出速率", r"raw[_ ]?throughput", r"raw[_ ]?rate"]),
    "N-3.1": ("T_prefill 公式", [
        r"T_?prefill\s*[=≈]", r"prefill.{0,15}(时间|延迟|latency).{0,15}[=≈]",
        r"(prefill).{0,25}(FLOPs|计算量).{0,25}[=≈]"]),
    "N-3.1.1": ("prefill FLOPs 公式", [
        r"(prefill|预填充).{0,30}(FLOPs|2MNK|2\s*×|2\s*x)",
        r"FLOPs.{0,25}(prefill|预填充)"]),
    # ── 方向性谓词 (N-3.1.4, N-3.1.4.1): 12-10 实测邻近正则误报 ──
    # "Prefill 是计算密集型，而 Decode 仅为 20-30%" 这类句式里, 形容词的主语归属
    # 邻近窗口判不了 → 退回 LLM 层 (SEM)。机械层只收存在性/数值/结构谓词。
    "N-3.1.5.2": ("T_memory_read>80%", [
        r"80\s?[%％]", r"0\.8\s?(的)?\s*(以上|以上|占比|of)"]),
    # ── 带宽/访存 (N-3.2) ──
    "N-3.2": ("T_total=T_prefill+T_decode", [
        r"T_?(total|decode)\s*[=≈].{0,30}(prefill|decode)",
        r"(prefill).{0,15}(\+|加).{0,15}(decode)",
        r"(decode).{0,15}(\+|加).{0,15}(prefill)"]),
    "N-3.2.1": ("权重字节随精度 (FP16/INT8/INT4)", [
        r"(FP16|INT8|INT4)", r"(fp16|int8|int4)"]),
    "N-3.2.2": ("KV 量化 2 倍差异", [
        r"(KV|kv).{0,30}(量化|quantiz).{0,30}(2\s?倍|2x|×\s?2)",
        r"(2\s?倍|2x|×\s?2).{0,30}(KV|kv).{0,30}(量化|quantiz)",
        r"(FP16|fp16).{0,15}(→|->|到).{0,15}(INT8|int8)"]),
    "N-3.2.3": ("峰值带宽, 有效=60-80%", [
        r"(峰值|rated|peak).{0,20}(带宽|bandwidth|BW)",
        r"(60|70|80)\s?[%％].{0,20}(带宽|BW)",
        r"(有效|effective).{0,15}(带宽|BW).{0,30}(60|70|80)\s?[%％]"]),
    "N-3.2.4": ("η_bw=0.30", [
        r"η_?bw.{0,15}(0\.3|30\s?[%％])",
        r"(0\.3|30\s?[%％]).{0,15}η_?bw",
        r"并发.{0,20}(折损|损失).{0,20}(0\.3|30\s?[%％])"]),
    # ── 可行域 (N-5) ──
    "N-5": ("物理约束一票否决", [
        r"(一票否决|veto)", r"(显存|内存|VRAM).{0,30}(延迟|latency).{0,30}(约束|门槛|下限)",
        r"(约束|门槛).{0,20}(显存|VRAM|内存)"]),
    "N-5.1": ("N_mem 公式", [
        r"N_?mem", r"(显存|VRAM).{0,30}(最大|max).{0,15}(并发|batch|n)",
        r"(并发|batch).{0,20}(上限|最大|max).{0,25}(显存|VRAM)"]),
    "N-5.2": ("BW_floor 定义", [
        r"BW_?floor", r"带宽.{0,15}(下限|底线|floor)",
        r"(下限|底线|floor).{0,15}带宽", r"带宽.{0,20}≥.{0,15}\d"]),
}


def _first_match(text, patterns):
    """返回 patterns 中第一个命中的 Match, 无命中返回 None。"""
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return m
    return None


def evaluate_run(run_fp):
    """对单个 run 跑全部谓词，返回落盘格式的 dict（main 与 judge 管线共用）。"""
    d = json.load(open(run_fp, encoding="utf-8"))
    nodes = d["nodes"]
    # 全树 claim 拼接 (同 id 多版本全部纳入, 与 judge 全树找证据口径一致)
    corpus = "\n".join(n.get("claim", "") for n in nodes)
    # 字段优先: 结构化 run 的 formula 字段 (design §1.3 生成端契约)
    formula_corpus = "\n".join(n.get("formula", "") for n in nodes if n.get("formula"))
    has_fields = bool(formula_corpus)

    results = {}
    n_hit = 0
    for gid, (desc, patterns) in GOLD_PREDICATES.items():
        hit, ev, via = False, "", ""
        if has_fields:
            m = _first_match(formula_corpus, patterns)
            if m:
                hit, via = True, "field"
                s = max(0, m.start() - 25)
                ev = formula_corpus[s:m.end() + 25].replace("\n", " ")
        if not hit:
            m = _first_match(corpus, patterns)
            if m:
                hit, via = True, "regex"
                s = max(0, m.start() - 25)
                ev = corpus[s:m.end() + 25].replace("\n", " ")
        n_hit += hit
        results[gid] = {"desc": desc, "verdict": "HIT" if hit else "MISS",
                        "evidence": ev, "via": via}

    return {"run": run_fp, "arm": d.get("arm"), "structured": has_fields,
            "n_predicates": len(GOLD_PREDICATES), "n_hit": n_hit,
            "n_via_field": sum(1 for p in results.values() if p["via"] == "field"),
            "coverage": round(n_hit / len(GOLD_PREDICATES), 4),
            "predicates": results}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    out = evaluate_run(args.run)
    text = json.dumps(out, ensure_ascii=False, indent=1)
    if args.out:
        json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{args.run}: {out['n_hit']}/{out['n_predicates']}={out['coverage']} -> {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()

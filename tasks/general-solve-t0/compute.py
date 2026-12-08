#!/usr/bin/env python3
"""TASK-GENSOLVE-01 计算脚本 v2 (第二轮修订, 按咨询 A1+A2 指出的全部问题修正).

所有硬件数字只取自 catalog 字段; 模型侧参数与场景常数集中在 PARAMS,
每个都带来源标注 (目录字段 / 公开公式 / 声明假设)。

v2 相对 v1 的修正 (对应 consult.md A1/A2):
  R1 量纲: 成本公式补 /3600 (秒 -> 小时), v1 的 $7.23 是 3600 倍放大
  R2 并发摊销: 满并发 n_max 流同墙钟完成 -> 单任务成本 /n_max (v1 漏除)
  R3 批处理带宽模型: 每步字节 = 权重1份 + n*KV/流 (权重被 n 摊薄, 非带宽/n 均分)
  R4 KV 字节按精度档: FP16 档 KV=2B/元素, INT8/INT4 档 KV=1B (v1 全档用 INT8)
  R5 27B 结构修正: 46 层/16 KV 头/128 维 (v1 误用 80 层 70B 级)
  R6 显存判据随 n_max 扩容: 权重 + 共享前缀KV(1份) + n_max*每流KV + 工作区
  R7 Prefill 补 Attention FLOPs 项 (QK^T+PV, 因果掩码 1/2 因子)
  R8 INT4 档按 W4A16 口径: 权重 0.5B/param, 算力走 FP16 档 (int8_tops/2),
     不再要求 nvfp4_tops (W4A16 反量化后走 FP16 Tensor Core, 公开工程口径)
  R9 p 按精度档分化 (差异化假设, 标注为假设): p={FP16:0.8, INT8:0.8, INT4:0.6}
  R10 缺数据 (price_usd/int8_tops=null) 标 "缺数据未参评" 而非 "不可行"
  R11 折旧 3 年 (A2: 5 年对高价卡系统性低估 40%; 3 年=工业常见淘汰周期)
  R12 重试口径: prefill 计 1 次 (重试时新输入已入缓存命中), decode 计 1/p 次
      (A1 漏洞 2.2; 若重试重算 prefill 则成本再 +~20-30%, 见 final-answer 敏感性)
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/gpu-catalog"

# ---------------- 模型侧参数 (27B, 声明假设, 非目录字段) ----------------
PARAMS = {
    "params_b": 27e9,                 # 27B 参数 (题面)
    "ctx_tokens": 64000,              # 64K 上下文 (题面)
    "ratio_hit_new_out": (90, 9, 1),  # 题面比例
    # 口径: 57600 命中(驻留, 共享前缀) / 5760 新输入(prefill) / 640 输出(decode)
    "tok_hit": 57600, "tok_new": 5760, "tok_out": 640,
    # KV 结构 (27B 典型: 46 层, 16 KV 头, 128 维; A2 指正 v1 误用 80 层)
    # n_heads=query 头数 (Gemma-2-27B 级 32 头; v5 Q3 审计 #3: attention FLOPs 需 query 头数)
    "n_layers": 46, "n_kv_heads": 16, "n_heads": 32, "head_dim": 128,
    # 场景常数
    "price_kwh_usd": 0.15,            # 电价, 敏感性 0.10/0.30
    "util_life_years": 3,             # 折旧年限 (R11: 3 年, 敏感性 5 年)
    "util_frac": 1.0,                 # 24/7 利用率
    "min_tok_s": 20.0,                # 硬约束 (题面)
    # v6 (arena 审计 #2): 带宽效率系数 (100% 峰值 HBM 不可达; 读写混合+控制器开销,
    # 工程口径 0.85-0.9; 敏感性 0.85/0.95)
    "eta_bw": 0.9,
    # R9: p 按精度档分化 (差异化假设, 标注为假设; 敏感性: 全档同 p / p 翻转阈值)
    # 取值依据: FP16 无损 -> 0.8 (题面基准); INT8 轻度量化 -> 0.8; INT4 重度量化 -> 0.6 (假设, 非数据)
    "pass_rate": {"FP16": 0.8, "INT8": 0.8, "INT4": 0.6},
    "workspace_gb": 2.0,              # 激活/工作区余量 (声明假设)
}

# R4: KV 缓存字节/元素 按精度档 (FP16 档 KV=FP16, INT8/INT4 档 KV=INT8, 常见部署)
KV_BYTES = {"FP16": 2, "INT8": 1, "INT4": 1}
# 权重字节/参数
BYTES_PER_PARAM = {"FP16": 2.0, "INT8": 1.0, "INT4": 0.5}

def kv_bytes_per_token(quant, P=PARAMS):
    """每 token KV 字节 = 2(K+V) * n_layers * n_kv_heads * head_dim * kv_bytes (R4/R5)."""
    return 2 * P["n_layers"] * P["n_kv_heads"] * P["head_dim"] * KV_BYTES[quant]

def prefill_flops(P=PARAMS):
    """R7: prefill 总 FLOPs = Linear/FFN(2P*tok_new) + Attention(QK^T+PV, 因果 1/2).
    attn = 4 * L * d * tok_new * (tok_hit + tok_new/2)  (公开 attention FLOPs 公式)."""
    lin = 2 * P["params_b"] * P["tok_new"]
    # v5 (Q3 审计 #3): attention FLOPs = 4*L*n_heads*d*tok_new*(tok_hit+tok_new/2)
    # v2 漏 n_heads 乘子 (QK^T/PV 按 query 总维 n_heads*head_dim 计), 低估 32x
    attn = 4 * P["n_layers"] * P["n_heads"] * P["head_dim"] * P["tok_new"] * (P["tok_hit"] + P["tok_new"] / 2)
    return lin + attn

def load_cards():
    cards = []
    for f in ("catalog-nvidia.json", "catalog-amd-apple.json"):
        with open(os.path.join(CAT, f), encoding="utf-8") as fh:
            cards += json.load(fh)["cards"]
    return cards

def tops_for(card, quant):
    """该卡该档的算力 TOPS (目录字段); 无字段返回 None.
    R8: INT4 档按 W4A16 口径走 FP16 算力 (int8_tops/2), 不要求 nvfp4_tops.
    v6 (arena 审计 #3): 撤销 B200 nvfp4_tops 例外 —— 题面 INT4=W4A16 (激活 16bit),
    NVFP4 张量核要求 FP4 激活, W4A16 反量化后只能走 FP16 速率;
    原例外恰好给最优候选 B200 INT4 的 prefill 开了 4x 口子."""
    if quant == "FP16":
        # 目录无 fp16 字段; int8:fp16 = 2:1 (Ampere 起公开规格关系) -> fp16 = int8/2
        i8 = card.get("int8_tops")
        return (i8 / 2.0) if i8 is not None else None
    if quant == "INT8":
        return card.get("int8_tops")
    if quant == "INT4":
        i8 = card.get("int8_tops")
        return (i8 / 2.0) if i8 is not None else None
    raise ValueError(quant)

def tops_basis(quant):
    return {"FP16": "int8_tops/2", "INT8": "int8_tops",
            "INT4": "int8_tops/2 (W4A16 口径, v6 撤销 nvfp4 例外)"}[quant]

def evaluate(card, quant, P=PARAMS):
    """返回 (feasible, info). info 含推导链数字."""
    b = {}
    price = card.get("price_usd")
    tdp = card.get("tdp_w")
    bw = card.get("vram_bw_tbps")
    vram = card.get("vram_gb")
    tops = tops_for(card, quant)

    # R10: 缺数据 -> "缺数据未参评" (不是物理不可行)
    if price is None:
        return False, {"status": "缺数据未参评",
                       "reason": "price_usd=null (目录无公开价) -> 成本不可计算, 缺数据未参评 (非物理不可行)"}
    if bw is None or vram is None:
        return False, {"status": "缺数据未参评", "reason": "带宽/显存字段缺失 -> 缺数据未参评"}
    if tops is None:
        return False, {"status": "缺数据未参评",
                       "reason": f"目录无 {quant} 算力字段 (int8_tops=null, notes 仅[待核验]假设, 按 general 原则不采用) -> 缺数据未参评"}

    bps = BYTES_PER_PARAM[quant]
    kvb = kv_bytes_per_token(quant, P)
    weight_gb = P["params_b"] * bps / 1e9
    kv_prefix_gb = P["tok_hit"] * kvb / 1e9          # 共享前缀 KV (1 份, R3/R6)
    kv_stream_gb = (P["tok_new"] + P["tok_out"]) * kvb / 1e9  # 每流 新输入+输出 KV
    p = P["pass_rate"][quant]                        # R9

    bw_bytes = bw * 1e12
    # v6 (arena 审计 #2): 有效带宽 = eta_bw × 峰值 (100% 峰值 HBM 不可达, 读写混合+控制器开销)
    bw_eff = P["eta_bw"] * bw_bytes
    w_bytes = P["params_b"] * bps
    kv_stream_bytes = (P["tok_new"] + P["tok_out"]) * kvb
    # v5 (Q3 审计 #4): 共享前缀 KV 每 decode 步从显存读 1 次 (n 条流共享同一前缀,
    # 但 attention 每步必须读全前缀 K/V) -> 每步字节 = W + P + n*KV_stream
    kv_prefix_bytes = P["tok_hit"] * kvb

    # R3/R6: 批处理带宽模型 + 显存随 n 扩容.
    # 每步字节 = W + P + n*KV_stream (权重/前缀各 1 份被 n 摊薄); 单流 tok/s = BW / bpt(n)
    # v5 (Q3 审计 #5): 速度约束 BW/(W+P+n*KV)>=min_tok_s 的正确代数反解
    # n_speed = floor((BW/min_tok_s - W - P)/KV_s) (v2 的 BW/(W+m*KV) 是错误变形,
    # 对小带宽卡方向偏松: 会放行违反 min_tok_s 约束的并发)
    n_speed = int(max(0, (bw_eff // P["min_tok_s"] - w_bytes - kv_prefix_bytes) // kv_stream_bytes))
    n_vram = int((vram * 1e9 - w_bytes - P["tok_hit"] * kvb - P["workspace_gb"] * 1e9)
                 // kv_stream_bytes)
    n_max = max(0, min(n_speed, n_vram))
    if n_max < 1:
        # 区分: 速度不满足 (物理不可行) vs 仅显存不满足 (n=1 速度够但显存不够)
        tok_s_1 = bw_eff / (w_bytes + kv_prefix_bytes + kv_stream_bytes)  # v6: 有效带宽+含前缀
        if tok_s_1 >= P["min_tok_s"]:
            need = (w_bytes + P["tok_hit"] * kvb + kv_stream_bytes + P["workspace_gb"] * 1e9) / 1e9
            return False, {"status": "不可行",
                           "reason": f"显存不足(n=1): 需 {need:.1f}GB (权重{weight_gb:.1f}+前缀KV{kv_prefix_gb:.2f}+1流KV{kv_stream_gb:.2f}+工作区{P['workspace_gb']}) > {vram}GB",
                           "vram_need_gb": round(need, 2), "weight_gb": round(weight_gb, 2),
                           "kv_prefix_gb": round(kv_prefix_gb, 3), "kv_stream_gb": round(kv_stream_gb, 3),
                           "n_speed": n_speed, "n_vram": n_vram}
        return False, {"status": "不可行",
                       "reason": f"速度不足: 单流 {tok_s_1:.1f} tok/s < {P['min_tok_s']} tok/s (memory-bound 上界)",
                       "tok_s_single": round(tok_s_1, 2), "n_speed": n_speed, "n_vram": n_vram}

    tok_s = bw_eff / (w_bytes + kv_prefix_bytes + n_max * kv_stream_bytes)  # v6: 有效带宽+每步读全前缀
    vram_need_gb = (w_bytes + P["tok_hit"] * kvb + n_max * kv_stream_bytes
                    + P["workspace_gb"] * 1e9) / 1e9

    # R7: prefill 时长 (Linear + Attention FLOPs)
    t_prefill_s = prefill_flops(P) / (tops * 1e12)
    # R12: 重试口径: prefill 计 1 次 (重试时新输入已缓存命中); decode 计 1/p 次
    t_decode_s = P["tok_out"] / tok_s / p
    t_attempt = t_prefill_s + t_decode_s

    # R1/R2: 成本 (每成功任务) = 墙钟时长 * 小时持有成本 / n_max / 3600
    life_h = P["util_life_years"] * 8760 * P["util_frac"]
    dep_per_h = price / life_h
    e_per_h = (tdp if tdp is not None else 0.0) / 1000.0 * P["price_kwh_usd"]
    # v6 (arena 审计 #1): prefill 是 per-task 的 (每条流有自己的 5760 新 token,
    # 共享前缀 57600 已缓存只算 1 次) -> prefill 不按 n_max 摊薄;
    # 只有 batched decode 按 n_max 摊薄. 原式 (t_prefill+t_decode)/n_max 把
    # "只发生 1 次的 prefill" 错摊给 n_max 个任务, 低估 ~1.8-1.9x.
    # 正确: 每任务 GPU 时间 = t_prefill + t_decode/n_max.
    R_per_h = dep_per_h + e_per_h
    cost_task = (t_prefill_s + t_decode_s / n_max) * R_per_h / 3600.0
    return True, {
        "feasible": True, "status": "可行", "n_max": n_max,
        "tok_s_single": round(tok_s, 2),
        "weight_gb": round(weight_gb, 2),
        "kv_prefix_gb": round(kv_prefix_gb, 3), "kv_stream_gb": round(kv_stream_gb, 3),
        "vram_need_gb": round(vram_need_gb, 2),
        "t_prefill_s": round(t_prefill_s, 3), "t_decode_s": round(t_decode_s, 3),
        "t_attempt_s": round(t_attempt, 3),
        "cost_per_task_usd": round(cost_task, 8),
        "dep_per_h": round(dep_per_h, 6), "e_per_h": round(e_per_h, 6),
        "p": p, "tops_used": tops, "tops_basis": tops_basis(quant), "bps": bps,
        "derivation": (f"weight={P['params_b']/1e9:.0f}B x {bps}B={weight_gb:.1f}GB; "
                       f"KV={kvb}B/tok x (46层/16KV头/32q头/128维); 前缀KV={kv_prefix_gb:.2f}GB(1份共享, 每步读); "
                       f"每流KV={kv_stream_gb:.2f}GB(5760+640); "
                       f"n_speed=floor((BW/20-W-P)/KV_s)={n_speed}, n_vram={n_vram} -> n_max={n_max}; "
                       f"vram_need={vram_need_gb:.1f}<={vram}; "
                       f"tok_s=BW/(W+P+n*KV_s)={tok_s:.1f}; "
                       f"t_prefill={(prefill_flops(P))/1e12:.2f}TFLOP(Linear+Attn,32q头)/{tops:.1f}e12={t_prefill_s:.3f}s; "
                       f"t_decode=640/{tok_s:.1f}/{p}={t_decode_s:.2f}s (1/p 重试口径); "
                       f"cost=(t_att x (price/{life_h:.0f}h + tdp/1000 x {P['price_kwh_usd']}))/n_max/3600"),
    }

def main():
    cards = load_cards()
    rows = []
    for card in cards:
        for quant in ("FP16", "INT8", "INT4"):
            ok, info = evaluate(card, quant)
            row = {"card": card["model"], "vendor": card["vendor"], "quant": quant,
                   "feasible": ok, "status": info.get("status", "不可行"),
                   "price_usd": card.get("price_usd")}
            if ok:
                row.update({k: info[k] for k in ("n_max", "tok_s_single", "weight_gb",
                                                 "kv_prefix_gb", "kv_stream_gb", "vram_need_gb",
                                                 "t_prefill_s", "t_decode_s", "t_attempt_s",
                                                 "cost_per_task_usd", "dep_per_h", "e_per_h",
                                                 "p", "tops_used", "tops_basis", "bps", "derivation")})
            else:
                row["reason"] = info["reason"]
                for k in ("vram_need_gb", "weight_gb", "kv_prefix_gb", "kv_stream_gb",
                          "tok_s_single", "n_speed", "n_vram"):
                    if k in info:
                        row[k] = info[k]
            rows.append(row)
    assert len(rows) == 48, len(rows)
    feas = [r for r in rows if r["feasible"]]
    feas.sort(key=lambda r: r["cost_per_task_usd"])
    out = {
        "meta": {
            "unit": "USD per successful task (含失败重做: prefill 计 1 次, decode 计 1/p 次; p 按精度档分化, 差异化假设)",
            "revision": "v2 (2026-12-09, 按咨询 A1+A2 修订: /3600 量纲, /n_max 并发摊销, 批处理带宽模型, KV 按精度档, 46层结构, 显存随 n_max, Prefill 补 Attention, INT4=W4A16, p(prec), 缺数据未参评, 折旧 3 年)",
            "params": PARAMS,
            "kv_bytes_per_token": {q: kv_bytes_per_token(q) for q in ("FP16", "INT8", "INT4")},
            "prefill_flops": prefill_flops(),
            "n_rows": len(rows), "n_feasible": len(feas),
            "top5": [(r["card"], r["quant"], r["cost_per_task_usd"], r["n_max"]) for r in feas[:5]],
        },
        "rows": rows,
    }
    with open(os.path.join(HERE, "out", "candidates.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"rows={len(rows)} feasible={len(feas)}")
    for r in feas:
        print(f"  {r['cost_per_task_usd']:.6f} $/task  {r['card']:30s} {r['quant']:5s} n_max={r['n_max']:3d} tok_s={r['tok_s_single']} p={r['p']}")
    infeas = [r for r in rows if not r["feasible"]]
    print(f"infeasible={len(infeas)}")
    for r in infeas:
        print(f"  X [{r['status']}] {r['card']:30s} {r['quant']:5s} {r['reason'][:75]}")

if __name__ == "__main__":
    main()

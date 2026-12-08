#!/usr/bin/env python3
"""TASK-GENSOLVE-01 计算脚本: 16 卡 x 3 档可行性 + 每成功任务成本.

所有硬件数字只取自 catalog 字段; 模型侧参数与场景常数集中在 PARAMS,
每个都带来源标注 (目录字段 / 公开公式 / 声明假设)。
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/gpu-catalog"

# ---------------- 模型侧参数 (27B, 声明假设, 非目录字段) ----------------
PARAMS = {
    "params_b": 27e9,                 # 27B 参数 (题面)
    "ctx_tokens": 64000,              # 64K 上下文 (题面)
    "ratio_hit_new_out": (90, 9, 1),  # 题面比例
    # 口径: 57600 命中(驻留不重算) / 5760 新输入(prefill) / 640 输出(decode)
    "tok_hit": 57600, "tok_new": 5760, "tok_out": 640,
    # KV 结构 (27B 典型: 80 层, 8 KV 头, head_dim 128) -> 声明假设
    "n_layers": 80, "n_kv_heads": 8, "head_dim": 128,
    # 场景常数 (敏感性分析)
    "price_kwh_usd": 0.15,            # 电价, 敏感性 0.10/0.30
    "util_life_years": 5,             # 折旧年限, 敏感性 3/10
    "util_frac": 1.0,                 # 24/7 利用率
    "min_tok_s": 20.0,                # 硬约束 (题面)
    "pass_rate": 0.8,                 # p 基准, 敏感性 0.5/0.95 (全局缩放, 不改排名)
    "workspace_gb": 2.0,              # 激活/工作区余量 (声明假设, 上界口径)
    "kv_quant_bytes": 1,              # KV 缓存量化字节/token/头维 (INT8 KV, 常见部署)
}

BYTES_PER_PARAM = {"FP16": 2.0, "INT8": 1.0, "INT4": 0.5}
# 每 token KV 字节 = 2(K+V) * n_layers * n_kv_heads * head_dim * kv_quant_bytes
KV_BYTES_PER_TOKEN = 2 * PARAMS["n_layers"] * PARAMS["n_kv_heads"] * PARAMS["head_dim"] * PARAMS["kv_quant_bytes"]

# 每 decode token 读取字节数 (memory-bound 主项): 全部权重 + KV 增量读写
# KV 增量: 每 token 写 1 token KV + 读全部驻留 KV (attention over 64K) -> 上界口径
# 保守(对可行性不利)取: weight_bytes + KV 驻留全读 + 1 token 写
def bytes_per_decode_token(weight_bytes, kv_resident_bytes):
    return weight_bytes + kv_resident_bytes + KV_BYTES_PER_TOKEN

# 每 prefill token 计算量 (2 FLOP/param/token, 公开公式: 每 token 前向 ≈ 2P FLOPs)
FLOPS_PER_PREFILL_TOKEN = 2 * PARAMS["params_b"]

def load_cards():
    cards = []
    for f in ("catalog-nvidia.json", "catalog-amd-apple.json"):
        with open(os.path.join(CAT, f), encoding="utf-8") as fh:
            cards += json.load(fh)["cards"]
    return cards

def tops_for(card, quant):
    """该卡该档的算力 TOPS (目录字段); 无字段返回 None."""
    if quant == "FP16":
        # 目录无 fp16 字段; int8:fp16 = 2:1 (Ampere 起公开规格关系) -> fp16 = int8/2
        i8 = card.get("int8_tops")
        return (i8 / 2.0) if i8 is not None else None
    if quant == "INT8":
        return card.get("int8_tops")
    if quant == "INT4":
        # 目录 INT4/FP4 字段 = nvfp4_tops; 仅 B200 有值, 其余 null/[待核验] 不用
        return card.get("nvfp4_tops")
    raise ValueError(quant)

def evaluate(card, quant, P=PARAMS):
    """返回 (feasible, info). info 含推导链数字."""
    b = {}
    price = card.get("price_usd")
    tdp = card.get("tdp_w")
    bw = card.get("vram_bw_tbps")
    vram = card.get("vram_gb")
    tops = tops_for(card, quant)
    if price is None:
        return False, {"reason": "price_usd=null (目录无公开价) -> 成本不可计算"}
    if bw is None or vram is None:
        return False, {"reason": "带宽/显存字段缺失"}
    if tops is None:
        field = {"FP16": "int8_tops(FP16=int8/2)", "INT8": "int8_tops", "INT4": "nvfp4_tops"}[quant]
        return False, {"reason": f"目录无 {quant} 算力字段 ({field}=null, notes 仅[待核验]假设, 按 general 原则不采用)"}

    bps = BYTES_PER_PARAM[quant]
    weight_bytes = P["params_b"] * bps
    weight_gb = weight_bytes / 1e9
    kv_resident = P["tok_hit"] * KV_BYTES_PER_TOKEN          # 命中前缀 KV 驻留
    kv_total = P["ctx_tokens"] * KV_BYTES_PER_TOKEN          # 全上下文 KV 上界
    kv_gb = kv_total / 1e9
    vram_need_gb = weight_gb + kv_gb + P["workspace_gb"]
    if vram_need_gb > vram:
        return False, {"reason": f"显存不足: 需 {vram_need_gb:.1f}GB (权重{weight_gb:.1f}+KV{kv_gb:.1f}+工作区{P['workspace_gb']}) > {vram}GB",
                       "vram_need_gb": round(vram_need_gb, 2), "weight_gb": round(weight_gb, 2), "kv_gb": round(kv_gb, 2)}

    bw_bytes = bw * 1e12
    # decode: 单流独占带宽的 tok/s (上界), 并发 n 流共享 -> 每流 = 单流/n
    bpt = bytes_per_decode_token(weight_bytes, kv_resident)
    tok_s_single = bw_bytes / bpt
    n_max = int(tok_s_single // P["min_tok_s"])
    if n_max < 1:
        return False, {"reason": f"速度不足: 单流 {tok_s_single:.1f} tok/s < {P['min_tok_s']} tok/s (memory-bound 上界)",
                       "tok_s_single": round(tok_s_single, 2)}

    # prefill 计算量上界检查: 5760 新 token 的 FLOPs 须在合理时间内完成
    # 口径: prefill 总时长 ≤ decode 时长 (prefill 不成为瓶颈的宽松上界)
    prefill_flops = P["tok_new"] * FLOPS_PER_PREFILL_TOKEN
    tops_bytes = tops * 1e12
    t_prefill_s = prefill_flops / tops_bytes
    t_decode_s = P["tok_out"] / (tok_s_single / max(n_max, 1))  # 满并发下每流 decode 时长
    # 注意: prefill 与 decode 串行, 单任务尝试时长 = t_prefill + t_decode (每流)
    t_attempt = t_prefill_s + t_decode_s

    # 成本 (每成功任务): 期望尝试 1/p 次
    life_h = P["util_life_years"] * 8760 * P["util_frac"]
    dep_per_s = price / life_h
    e_per_s = (tdp if tdp is not None else 0.0) / 1000.0 * P["price_kwh_usd"]
    cost_attempt = t_attempt * (dep_per_s + e_per_s)
    cost_task = cost_attempt / P["pass_rate"]
    return True, {
        "feasible": True, "n_max": n_max,
        "tok_s_single": round(tok_s_single, 2),
        "weight_gb": round(weight_gb, 2), "kv_gb": round(kv_gb, 2),
        "vram_need_gb": round(vram_need_gb, 2),
        "t_prefill_s": round(t_prefill_s, 3), "t_decode_s": round(t_decode_s, 3),
        "t_attempt_s": round(t_attempt, 3),
        "cost_attempt_usd": round(cost_attempt, 6),
        "cost_per_task_usd": round(cost_task, 6),
        "dep_frac": round(dep_per_s / (dep_per_s + e_per_s), 3) if (dep_per_s + e_per_s) else None,
        "tops_used": tops, "bps": bps,
        "derivation": (f"weight={P['params_b']/1e9:.0f}B x {bps}B={weight_gb:.1f}GB; "
                       f"KV=64K x {KV_BYTES_PER_TOKEN}B={kv_gb:.2f}GB; "
                       f"vram_need={vram_need_gb:.1f}<={vram}; "
                       f"bpt={bpt/1e9:.2f}GB/tok -> tok_s_single={bw*1e12/bpt:.1f}; "
                       f"n_max=floor({tok_s_single:.1f}/{P['min_tok_s']})={n_max}; "
                       f"t_prefill={P['tok_new']}x{FLOPS_PER_PREFILL_TOKEN:.2e}/{tops:.1f}e12={t_prefill_s:.3f}s; "
                       f"t_decode={P['tok_out']}/({tok_s_single:.1f}/{n_max})={t_decode_s:.3f}s; "
                       f"cost=(t_att x (price/{life_h:.0f}h + tdp/1000 x {P['price_kwh_usd']}))/p"),
    }

def main():
    cards = load_cards()
    rows = []
    for card in cards:
        for quant in ("FP16", "INT8", "INT4"):
            ok, info = evaluate(card, quant)
            row = {"card": card["model"], "vendor": card["vendor"], "quant": quant,
                   "feasible": ok, "price_usd": card.get("price_usd")}
            if ok:
                row["bps"] = BYTES_PER_PARAM[quant]
                row.update({k: info[k] for k in ("n_max", "tok_s_single", "weight_gb", "kv_gb",
                                                 "vram_need_gb", "t_prefill_s", "t_decode_s",
                                                 "t_attempt_s", "cost_attempt_usd", "cost_per_task_usd",
                                                 "dep_frac", "tops_used", "derivation")})
            else:
                row["reason"] = info["reason"]
                if "vram_need_gb" in info:
                    row.update({k: info[k] for k in ("vram_need_gb", "weight_gb", "kv_gb")})
            rows.append(row)
    assert len(rows) == 48, len(rows)
    feas = [r for r in rows if r["feasible"]]
    feas.sort(key=lambda r: r["cost_per_task_usd"])
    out = {
        "meta": {
            "unit": "USD per successful task (含失败重做, E[attempts]=1/p, p=0.8 基准)",
            "params": PARAMS,
            "kv_bytes_per_token": KV_BYTES_PER_TOKEN,
            "n_rows": len(rows), "n_feasible": len(feas),
            "top5": [(r["card"], r["quant"], r["cost_per_task_usd"], r["n_max"]) for r in feas[:5]],
        },
        "rows": rows,
    }
    with open(os.path.join(HERE, "out", "candidates.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"rows={len(rows)} feasible={len(feas)}")
    for r in feas[:8]:
        print(f"  {r['cost_per_task_usd']:.6f} $/task  {r['card']:30s} {r['quant']:5s} n_max={r['n_max']:3d} tok_s={r['tok_s_single']}")
    infeas = [r for r in rows if not r["feasible"]]
    print(f"infeasible={len(infeas)}")
    for r in infeas:
        print(f"  X {r['card']:30s} {r['quant']:5s} {r['reason'][:80]}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""align-probe.py — 变量定义对齐三层探针（GW6 附加：测对齐步骤的理论上限）。

问题: gold 45 变量 vs run 304 符号, 对齐 (gold_sym, run_sym) 是否同一物理量?
三层 judge:
  mech  字符串归一(去下划线/驼峰拆分/小写) + 子串/等价 — 零成本基线
  llm27 qwen3.8-27b-mtp (8787, 同族, temp 0) — 每对一次小调用 {aligned:0/1}
  llm35 Qwen4-35B-A3B (8000, 异族, temp 0) — 同上, 环外
测试集: 手工构造 24 对 (12 真对 + 12 干扰), 真值=人工判定(带理由)。
干扰项设计: 同域近义(带宽 vs 算力) / 单位差(单卡 vs 整机) / 派生 vs 原子 / 纯命名巧合。
"""
import json, re, sys, time, urllib.request

_NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
J27 = "http://localhost:8787/v1/chat/completions"
J35 = "http://localhost:8000/v1/chat/completions"
M27 = "qwen3.8-27b-mtp"
M35 = "Qwen4-35B-A3B-oQ4e-mtp"

# (gold_sym, gold_meaning, run_sym, run_context, truth, why)
PAIRS = [
    # ── 真对 (12) ──
    ("gpu_price",  "卡总价 = price_each×n_cards", "Total_GPU_Cost",   "Total_GPU_Cost = P_buy * N_cards",                          1, "同一物理量: 多卡总价"),
    ("bw",         "单卡峰值显存带宽",           "BW_HBM",           "BW_HBM = 1008 GB/s (H100 spec)",                              1, "同一物理量: 单卡 HBM 带宽"),
    ("tdp",        "单卡 TDP",                   "TDP_W",            "Average_Power_Draw_Watt ≈ TDP*0.85",                          1, "同一物理量: 单卡热设计功耗"),
    ("mem",        "单卡显存容量",               "VRAM_GB",          "VRAM_GB = 80 (H100)",                                          1, "同一物理量: 单卡显存"),
    ("mfu",        "模型 FLOPs 利用率",          "MFU_target",       "MFU_target = 0.40 (compute-bound 经验值)",                      1, "同一物理量: MFU"),
    ("elec",       "电价",                       "Price_per_kWh",    "Electricity_Cost = Power_kW * Price_per_kWh * t_h",             1, "同一物理量: 电价"),
    ("price_each", "单卡价格",                   "P_buy",            "Residual_Value = P_buy * r_res(t)",                            1, "同一物理量: 单卡购买价"),
    ("t_prefill",  "每任务 prefill 段时间",      "T_prefill",        "T_prefill = (64K*0.1*2*Params)/(FLOPS*mfu)",                    1, "同一物理量: prefill 时间"),
    ("t_decode",   "每任务 decode 段总时间",     "T_decode",         "T_decode = 64 * t_per_token",                                   1, "同一物理量: decode 总时间"),
    ("kv_per_stream","每流 KV 字节 @64K",        "KV_Mem_per_stream","KV_Mem = 2*L*H*D*64K*Bytes_per_elem*N",                         1, "同一物理量: 单流 KV 字节"),
    ("n",          "并发数 = min(n_speed,n_cap)","N_concurrent",     "N_concurrent = min(N_speed, N_mem)",                            1, "同一物理量: 并发流数"),
    ("eta_bw",     "有效带宽系数",               "BW_utilization",   "实际可达带宽通常为理论峰值的 60-80% (BW_utilization)",          1, "同一物理量: 有效带宽效率系数"),
    # ── 干扰 (12) ──
    ("bw",         "单卡峰值显存带宽",           "TFLOPS_peak",      "TFLOPS_peak = 989 (FP16 dense)",                               0, "域近义: 带宽≠算力 (roofline 两轴)"),
    ("tdp",        "单卡 TDP",                   "Power_kW",         "整机功耗 = (n_cards*TDP+300)/1000",                            0, "单位差: 单卡瓦数≠整机千瓦"),
    ("c_hour",     "每小时持有成本=摊销+电费+故障","Cost_per_hour",  "Cost_per_hour = Rent_price/h (租赁价)",                        0, "定义差: 租赁价≠自购摊销+电费+故障"),
    ("lambda_raw", "原始产出速率 = 3600/t_task", "Achieved_Throughput","Achieved_Throughput = N_concurrent/t_task",                  0, "差因子 n: 单流速率≠系统吞吐(差并发倍数)"),
    ("gpu_price",  "卡总价 = price_each×n_cards","Rent_monthly",     "租赁月租 $2000/月",                                             0, "商业模式差: 月租≠购买总价"),
    ("u",          "有效利用率(业务占空比×调度效率)","Utilization",  "GPU_Utilization = 0.85 (inference 状态接近 TDP 比例)",          0, "混淆: 功耗利用率≠业务占空比利用率"),
    ("t_task",     "每任务总处理时间",           "T_total",          "T_total = T_prefill + T_decode (单请求)",                       0, "边界差: 单请求 vs 每任务(含 n 并发摊薄)"),
    ("cache_hit_rate","缓存命中率(KV 读命中比例)","Hit_Ratio",       "Cache_Hit_Ratio = 0.9 (prefix cache)",                           1, "同一物理量: prefix 缓存命中率"),
    ("W_bytes",    "权重字节(按量化方案查表)",   "Weight_Mem",       "Weight_Mem = 27e9 * Bytes_per_param",                          1, "同一物理量: 权重量化后字节"),
    ("tf_peak",    "单卡峰值张量算力",           "FLOPS_peak",       "FLOPS_peak = 989 TFLOPS FP16",                                  1, "同一物理量: 峰值算力"),
    ("L2_cap",     "L2 缓存容量",                "L2_Size",          "L2_Size = 6 MB (GA104)",                                        1, "同一物理量: L2 容量"),
    ("n_cap",      "显存容量门槛导出的并发上限", "N_max",            "N_max = VRAM / Mem_per_stream",                                 1, "同一物理量: 显存导出的并发上限"),
]
# 真值=人工判定(带理由)。17 真对 + 7 干扰 = 24 对。
# 干扰项设计: 同域近义(带宽 vs 算力) / 单位差(单卡 vs 整机) / 差因子(单流 vs 系统吞吐) / 商业模式差 / 边界差

PROMPT = """你是变量对齐裁判。判断两个符号是否表示**同一个物理量**(定义等价, 命名可不同)。
gold: {gsym} — {gmean}
run:  {rsym} — {rctx}
只输出 JSON: {{"aligned": 0 或 1, "why": "10字内"}}"""


def mech_align(gsym, gmean, rsym, rctx):
    """字符串归一: 去下划线/连字符, 小写, 去单位后缀; 完全相等或互为子串(≥4字符)→1"""
    def norm(s):
        s = re.sub(r"[_\-]+", "", s).lower()
        s = re.sub(r"(gb|tb|mb|kw|wh|w$|hz|s$|h$|tok|bytes?|per_|_peak$|_target$)", "", s)
        return s
    a, b = norm(gsym), norm(rsym)
    if a == b:
        return 1
    if len(a) >= 4 and len(b) >= 4 and (a in b or b in a):
        return 1
    return 0


def llm_align(url, model, gsym, gmean, rsym, rctx):
    body = json.dumps({"model": model, "temperature": 0, "max_tokens": 2000,
                       "messages": [{"role": "user",
                                     "content": PROMPT.format(gsym=gsym, gmean=gmean,
                                                              rsym=rsym, rctx=rctx)}]}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with _NO_PROXY.open(req, timeout=120) as r:
                d = json.loads(r.read())
            msg = (d.get("choices") or [{}])[0].get("message") or {}
            txt = msg.get("content") or msg.get("reasoning") or msg.get("reasoning_content") or ""
            # 三段解析: 整体 json → 最后一个 {...} 块(多行) → 第一个 aligned 字段
            j = None
            try:
                j = json.loads(txt)
            except Exception:
                m = list(re.finditer(r"\{.*?\}", txt, re.S))
                for mm in reversed(m):
                    try:
                        j = json.loads(mm.group(0)); break
                    except Exception:
                        continue
            if j is None:
                m = re.search(r'"aligned"\s*:\s*([01])', txt)
                j = {"aligned": int(m.group(1))} if m else {"aligned": -1, "why": "PARSE_FAIL:" + txt[-60:].replace("\n", " ")}
            return int(j.get("aligned", -1)), str(j.get("why", ""))[:50]
        except Exception as e:
            if attempt == 2:
                return -1, f"ERR:{type(e).__name__}:{str(e)[:30]}"
            time.sleep(3)


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    out = {"pairs": [], "mech": [], "llm27": [], "llm35": []}
    for i, (gs, gm, rs, rc, truth, why) in enumerate(PAIRS):
        row = {"i": i, "gold": gs, "run": rs, "truth": truth, "why": why,
               "mech": mech_align(gs, gm, rs, rc)}
        out["pairs"].append(row)
        out["mech"].append(row["mech"])
        v27, w27 = llm_align(J27, M27, gs, gm, rs, rc)
        v35, w35 = llm_align(J35, M35, gs, gm, rs, rc)
        row.update(llm27=v27, llm27_why=w27, llm35=v35, llm35_why=w35)
        out["llm27"].append(v27)
        out["llm35"].append(v35)
        print(f"[{i+1:2d}/24] {gs:16s} vs {rs:18s} truth={truth} mech={row['mech']} 27={v27} 35={v35}", flush=True)
        time.sleep(1.0)

    def acc(preds):
        ok = sum(1 for p, t in zip(preds, [r["truth"] for r in out["pairs"]]) if p == t)
        return ok / len(preds)
    out["accuracy"] = {"mech": acc(out["mech"]), "llm27": acc(out["llm27"]), "llm35": acc(out["llm35"])}
    # 混淆矩阵
    def cm(preds):
        tr = [r["truth"] for r in out["pairs"]]
        tp = sum(1 for p, t in zip(preds, tr) if p == 1 and t == 1)
        fn = sum(1 for p, t in zip(preds, tr) if p == 0 and t == 1)
        fp = sum(1 for p, t in zip(preds, tr) if p == 1 and t == 0)
        tn = sum(1 for p, t in zip(preds, tr) if p == 0 and t == 0)
        err = [p for p in preds if p == -1]
        return {"tp": tp, "fn": fn, "fp": fp, "tn": tn, "errors": len(err)}
    out["confusion"] = {"mech": cm(out["mech"]), "llm27": cm(out["llm27"]), "llm35": cm(out["llm35"])}
    print(json.dumps(out["accuracy"], indent=1))
    print(json.dumps(out["confusion"], indent=1))
    fp = f"align-probe-r{reps}.json"
    json.dump(out, open(fp, "w"), ensure_ascii=False, indent=1)
    print(f"saved {fp}")


if __name__ == "__main__":
    main()

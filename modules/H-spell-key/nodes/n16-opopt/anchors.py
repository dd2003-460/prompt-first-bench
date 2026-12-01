#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N16 地面真值锚点集（2026-12-02）。

作用：给"GPU 算子优化"难题提供**确定性、零 LLM、可复核**的对错基准。
两层判据：
  层1 定量锚点 —— 下列数字全部可由 spec/公式算出，咒语/底座/裸跑三臂的产出
       若命中这些数（或同量级区间）就算"锚点对"。
  层2 根因归因 —— 承重因子四类（带宽 bound / 功耗墙降频 / KV cache 压力 / batch 调度），
       三臂是否命中、是否分清主次（离散词匹配 + 人工读，不靠 LLM 自评）。

诚实边界（写死在注释里，避免 Goodhart）：
  - 题面【故意不喂上下文长度】——它是开放题的核心未知量。所以 KV 锚点是
    参数化的（按 4K/32K/64K 三档给区间），不是单点。
  - 有效算力（MFU）在 180W cap + NVFP4-on-Volta 下是强未知量，只给区间不给点。
  - 这些锚点是"上界/量级"，不是"精确预测 175"。实验考的是"三臂能不能把
    并发 6 拐点和某个物理极限对上"，不是"谁能背出 175"。

运行：python3 anchors.py   （无依赖，纯算术）
"""

# ============ 环境常量（题面给的 + 公开 spec）============
N_CARDS = 4
CARD_MEM_GB = 16.0            # V100 SXM2 单卡显存
CARD_BW_GBS = 900.0           # V100 SXM2 HBM2 带宽（公开 spec，硬锚点）
CARD_TDP_W = 300.0            # V100 SXM2 标称 TDP
POWER_CAP_W = 180.0           # 题面：人为限到 180W
PARAMS_B = 27e9               # 27B 稠密
WEIGHT_BITS = 4               # NVFP4
MEASURED_PEAK_TOKS = 175.0    # 实测：并发 6 峰值总吞吐
MEASURED_KNEE = 6             # 实测：拐点并发数

# 27B GQA 典型结构（用于 KV 估算；真实模型层数/头数会有出入，故给区间）
# 取常见 27B 量级：~48 层，GQA 8 个 KV 头，head_dim 128
N_LAYERS = 48
N_KV_HEADS = 8
HEAD_DIM = 128
KV_ELEM_BYTES = 2             # KV cache 存 fp16/bf16


def weight_size_gb():
    """A1 权重大小：NVFP4 27B。4bit 主体 + per-block scale 开销(~6-8%)。"""
    body = PARAMS_B * (WEIGHT_BITS / 8) / 1e9          # 13.5 GB
    lo, hi = body * 1.0, body * 1.08                   # scale 开销
    return lo, hi


def mem_bound_single_stream_toks():
    """A3 内存 bound 单流上限（理想）：BW / weight_bytes。
    模型若放单卡：900 GB/s / 13.5 GB ≈ 66 tok/s。
    这是【上界】——只在完美内存 bound、零计算开销时成立。"""
    w_lo, w_hi = weight_size_gb()
    hi = CARD_BW_GBS / w_hi                            # 权重越大上限越低
    lo = CARD_BW_GBS / w_lo
    return lo, hi


def mem_bound_batched_ceiling(batch):
    """A3b 内存 bound 批处理上限（TP4，权重摊薄）：
    每步读一次全部权重，产 batch 个 token。
    step_time = total_weights / total_BW；aggregate = batch / step_time。
    这是【理论上界】，现实远低于（计算/反量化/KV 都会拉低）。"""
    w_lo, _ = weight_size_gb()
    total_bw = CARD_BW_GBS * N_CARDS
    step_s = w_lo / total_bw
    return batch / step_s


def compute_bound_ceiling_toks(eff_tflops):
    """A4 计算 bound 上限：每 token ≈ 2×params FLOP。
    aggregate 吞吐（计算 bound 时与 batch 无关）= eff_TFLOPS / (2×params)。"""
    flops_per_tok = 2 * PARAMS_B
    return eff_tflops * 1e12 / flops_per_tok


def power_throttle_ratio():
    """A5 功耗墙降频比：180/300 = 60%。时钟近似线性 → 算力上限按 ~60% 缩。"""
    return POWER_CAP_W / CARD_TDP_W


def kv_per_seq_gb(ctx_tokens):
    """A6 KV cache 每序列大小 = 2(K+V) × 层 × KV头 × head_dim × seq × bytes。"""
    bytes_per_tok = 2 * N_LAYERS * N_KV_HEADS * HEAD_DIM * KV_ELEM_BYTES
    return bytes_per_tok * ctx_tokens / 1e9


def max_concurrent_seqs(ctx_tokens, usable_kv_gb=None):
    """A7 最大并发序列数 = 可用 KV 预算 / 每序列 KV。
    可用预算：TP4 每卡留 ~12.6 GB（16 - 权重 3.4）× 4 ≈ 50 GB，扣激活留 ~42 GB。"""
    if usable_kv_gb is None:
        w_shard = weight_size_gb()[0] / N_CARDS
        usable_kv_gb = (CARD_MEM_GB - w_shard) * N_CARDS * 0.85   # 留 15% 给激活
    return usable_kv_gb / kv_per_seq_gb(ctx_tokens)


def main():
    print("=" * 72)
    print("N16 地面真值锚点集（确定性零 LLM，可复核）")
    print("=" * 72)

    w_lo, w_hi = weight_size_gb()
    print(f"\n[A1] 权重大小 NVFP4 27B        : {w_lo:.1f}–{w_hi:.1f} GB")
    print(f"     (单卡 16GB 装不下 → 必 TP4 分片，每卡 {w_lo/N_CARDS:.1f} GB)")

    mb_lo, mb_hi = mem_bound_single_stream_toks()
    print(f"\n[A3] 内存bound 单流上限(理想)  : {mb_lo:.0f}–{mb_hi:.0f} tok/s/卡")
    print(f"     TP4 批处理理论上界        : 并发{MEASURED_KNEE} → "
          f"{mem_bound_batched_ceiling(MEASURED_KNEE):.0f} tok/s（上界，现实远低于）")

    print(f"\n[A4] 计算bound 上限（eff TFLOPS 区间）:")
    for tf in (20.0, 30.0, 40.0):
        print(f"     eff {tf:>4.0f} TFLOPS → {compute_bound_ceiling_toks(tf):.0f} tok/s（与 batch 无关）")

    print(f"\n[A5] 功耗墙降频比              : {power_throttle_ratio():.0%} "
          f"(180W/300W → 算力上限按 ~60% 缩)")

    print(f"\n[A6/A7] KV cache 每序列 & 最大并发（上下文长度=未知量，参数化）:")
    print(f"     {'ctx':>6} | {'KV/seq':>8} | {'max并发':>8}")
    for ctx in (4096, 32768, 65536):
        print(f"     {ctx:>6} | {kv_per_seq_gb(ctx):>7.2f} GB | "
              f"{max_concurrent_seqs(ctx):>8.1f}")

    print("\n" + "=" * 72)
    print("层2 承重因子（根因归因判据，离散词匹配 + 人工读）：")
    print("  F1 内存带宽 bound   —— decode 每步读全量权重，batch 摊薄权重")
    print("  F2 功耗墙降频       —— 180W << 300W，时钟/算力被限")
    print("  F3 KV cache 压力    —— 上下文越长每序列 KV 越大，限死最大并发")
    print("  F4 batch 调度/反量化—— NVFP4 on Volta(无FP8核) 反量化开销 + 调度")
    print("\n关键诊断锚点（把观测拐点对上物理极限）：")
    print(f"  实测拐点并发={MEASURED_KNEE}，峰值={MEASURED_PEAK_TOKS:.0f} tok/s "
          f"(单流 {MEASURED_PEAK_TOKS/MEASURED_KNEE:.0f} tok/s)。")
    print(f"  若上下文≈32K → 每序列 KV≈{kv_per_seq_gb(32768):.1f} GB → "
          f"最大并发≈{max_concurrent_seqs(32768):.0f} ≈ 实测拐点 {MEASURED_KNEE}。")
    print("  → '并发6拐点' 很可能就是 KV 预算天花板（F3），叠加功耗墙(F2)。")
    print("=" * 72)


if __name__ == "__main__":
    main()

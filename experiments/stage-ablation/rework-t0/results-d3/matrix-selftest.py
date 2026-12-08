#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""matrix-selftest.py — TASK-RBE-D3 矩阵计算单元测试（≥3 case）。

case1: V100 SXM2 32GB (bw 0.898TB/s) → Q4 可行 / FP16 不可行
case2: A100 SXM4 80GB (bw 2.04TB/s) → FP16 可行
case3: RTX 3090 24GB (bw 0.9362TB/s) → Q4 可行 / FP16 不可行
辅助: vram_cell 边界（V100 Q4=宽松✓、A100 FP16=✓、V100 FP16=✗）+ 带宽公式数值锚定。
卡规格取自 gpu_tool 目录值（与本目录 ../gpu_tool.py 自测一致）。
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe_prescreen as pp  # noqa: E402

CASES = {
    "V100 SXM2 32GB": {"model": "NVIDIA Tesla V100 SXM2 32 GB", "vram_gb": 32, "vram_bw_tbps": 0.898},
    "A100 SXM4 80GB": {"model": "NVIDIA A100 SXM4 80 GB", "vram_gb": 80, "vram_bw_tbps": 2.04},
    "RTX 3090 24GB": {"model": "NVIDIA GeForce RTX 3090", "vram_gb": 24, "vram_bw_tbps": 0.9362},
}

errs = []
# case1: V100 Q4 可行 / FP16 不可行；可行档集合与任务卡示例行一致 = [Q4, INT8]
t1 = pp.feasible_tiers(CASES["V100 SXM2 32GB"])
if "Q4" not in t1:
    errs.append(f"case1 V100 Q4 应可行, feasible={t1}")
if "FP16" in t1:
    errs.append(f"case1 V100 FP16 应不可行, feasible={t1}")
if t1 != ["Q4", "INT8"]:
    errs.append(f"case1 V100 可行档应与任务卡示例行一致 [Q4,INT8], got {t1}")
# case2: A100 FP16 可行
t2 = pp.feasible_tiers(CASES["A100 SXM4 80GB"])
if "FP16" not in t2:
    errs.append(f"case2 A100 FP16 应可行, feasible={t2}")
if t2 != ["Q4", "INT8", "FP16"]:
    errs.append(f"case2 A100 可行档应 [Q4,INT8,FP16], got {t2}")
# case3: 24GB 卡 Q4 可行 / FP16 不可行
t3 = pp.feasible_tiers(CASES["RTX 3090 24GB"])
if "Q4" not in t3:
    errs.append(f"case3 3090 Q4 应可行, feasible={t3}")
if "FP16" in t3:
    errs.append(f"case3 3090 FP16 应不可行, feasible={t3}")
# 辅助断言：单元格语义 + 带宽公式数值锚定
if pp.vram_cell(13.5, 32) != "宽松✓":
    errs.append(f"vram_cell(13.5,32) 应为 宽松✓ (13.5+20>32, 13.5+4≤32), got {pp.vram_cell(13.5,32)!r}")
if pp.vram_cell(54.0, 80) != "✓":
    errs.append(f"vram_cell(54,80) 应为 ✓ (54+20≤80), got {pp.vram_cell(54.0,80)!r}")
if pp.vram_cell(54.0, 32) != "✗":
    errs.append(f"vram_cell(54,32) 应为 ✗ (54+4>32), got {pp.vram_cell(54.0,32)!r}")
# 带宽公式数值锚定：V100 Q4 理论上界 = 898GB/s / 13.5GB ≈ 66.5 tok/s ×0.6 ≈ 39.9 ≥ 20
theory_q4_v100 = (0.898 * 1000.0 / 13.5) * pp.EFF
if not (39.0 <= theory_q4_v100 <= 41.0):
    errs.append(f"带宽公式数值锚定失败: V100 Q4 理论上界×0.6 = {theory_q4_v100:.2f} (期望≈39.9)")
if not pp.bw_ok(0.898, 13.5):
    errs.append("bw_ok(V100,Q4) 应为 True")
if pp.bw_ok(0.898, 54.0):
    errs.append("bw_ok(V100,FP16) 应为 False (≈9.97<20)")

mat = pp.build_matrix_text(list(CASES.values()))
if "机械可行性矩阵" not in mat or "V100" not in mat:
    errs.append(f"build_matrix_text 输出异常:\n{mat}")

if errs:
    print("MATRIX SELFTEST FAIL:")
    for e in errs:
        print("  -", e)
    print("--- 矩阵预览 ---")
    print(mat)
    sys.exit(1)
print("MATRIX SELFTEST PASS: 3/3 case (V100 Q4可行/FP16不可行; A100 FP16可行; 3090 Q4可行/FP16不可行) "
      "+ 单元格语义 + 带宽公式数值锚定")
print("--- 矩阵预览（3 卡样例批） ---")
print(mat)

# T35-G 回执: mech_formula_judge.py L4 值传播解析短板修复

日期 2026-12-05 · 纯离线 · 改动仅限 L4 解析/求值路径 · py_compile 过

## 改动 diff 摘要（4 个 hunk）
1. `_l4_chain_eval_seg` (~L1052): e 记法展开改为括号整体 `(\1*10^(\2))`
   ——旧展开 `\1*10^\2` 破坏 / 绑定（`X/1e9`→`X/1*10^9`=X*1e9，偏大 1e18-1e19 倍）；
   新式覆盖小数尾数(3.11e14)与带符号指数(4e-7)。
2. `_l4_clean` (~L658): 数字-字母插 * 规则加守卫 `(?!\d)`
   ——旧规则把 `1e12` 拆成 `1 * e12` → undefined var e → 变量路径 actual=None
   （N43 假 unverifiable 实证）。
3. `L4_CHAIN_EXTRA_UNITS` (~L583): 移除 'e'（e 不是单位词；旧表 GD 正则把
   `27e9` 的 e 当单位剥掉 → 残片 e9 unresolved var → 10 个原 pass 退化）。
4. `_l4_extract_eqs` (~L942): 尾部条件注解整组切除（括号前纯字面量+平衡+
   含 =/≈ 才切）——N73 `1.0 (PassRate=100%)` 的括注不再被 split 成第二段值。

## 9 fail 逐节点复判（独立重算验证）
- N73: fail→**checkpoint 消失**(单段等式, 非 fail 保留)。`Retry_Factor=1.0 (PassRate=100%)`
  是模型真歧义：1.0 与 100% 语义不一致（因子 vs 概率），括注切除后无独立声明值可比。
- N78: fail→**保持 fail（真 fail）**: 2*40*8*128*64000*2/1e9=10.48576, 模型声明 1.0737, 差 10×。
- N142: 同 N78（同式重复节点）, 保持 fail（真 fail, 10×）。
- N143: fail→**保持 fail（真 fail）**: …*1/1e9=5.24288, 声明 0.5369, 差 10×。
- N114: fail→**保持 fail（真 fail）**: 7.2*64000*2*27e9/1e12=24883.2, 声明 24.88, 差 1000×
  （模型算的是 GFLOPS 却标 TFLOPS）。
- N115: 同上 49766.4 vs 49.77, 保持 fail（真 fail, 1000×）。
- N116: 同上 99532.8 vs 99.53, 保持 fail（真 fail, 1000×）。
- N122: fail→**pass**: 3.11e14/82.5e12=3.7697, 模型声明 3.77, 模型正确, 原 fail 纯解析假象。
- N123: fail→**pass**: 3.11e14/312e12=0.9968, 声明 0.997, 模型正确, 原 fail 纯解析假象。

## 回归翻转清单
- T35 原 21 pass: **零丢失**（逐节点核对）。新增 pass: N122/N123。
- T35 新翻转: N43 unverifiable→fail（真 fail: 7.2*64000*2*27e9/1e12=24883.2
  vs 全局共识 24.88, 差 1000×, 同 N114 口径, 原假 unverifiable 是 e 记法连带后果）。
- T27 回归（对照 HEAD 基线重跑, 非陈旧文件）: L1/L2/L3a/L3b/L3c **逐字段 identical**;
  L4 46/5/70 @121cps 与基线完全一致, 零翻转; L5 64/0/1 一致。无 PASS→FAIL 翻转。
- L5 副作用（T35, 护栏外仅记录）: 维度 31→34, 新增 FLOPs_prefill_eff/Prefill_FLOPs
  ——e 记法可解析后数值绑定浮现, 真实量非残片（T27 无变化）。

## unverifiable 前后对比
- T35: 46 → 45（N73 括注切除后成单段等式, 不再计入 checkpoint; 76→75 cps）。
- T27: 70 → 70（不变）。

## 落盘
mech-judge-T35-fixed.json · mech-judge-T27-regression.json · 本文件

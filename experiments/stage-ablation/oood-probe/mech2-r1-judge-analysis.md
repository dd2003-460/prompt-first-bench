# origin: ai
# mech2-r1 judge 分析（RSI Phase 0 探针闭合 · 第 1 步：机械判分出分数）
# 判分口径声明（scoring-calib 规则）：
# - judge = qwen3.8-27b-mtp @8787, rubric-v6（含 12-02 追加定量锚条款）, temp=0, per-node 独立判
# - 三臂同日同 judge 版本同 gold（52 节点, gold_fingerprint 见各 pernode json）→ 臂间比较合法
# - 同族 judge（27b 判 27b 输出）→ 分数仅相对有效
# - 各臂单 rep → delta 未过显著性检验（k·σ 需 reps 标定 σ），本表是 RSI 的 R1 数据点，不是裁决

## 总分（coverage = hit/52）

| 臂 | 分数 | 备注 |
|---|---|---|
| deep-r1 | 35/52 = 0.6731 | 基线（deep prompt 臂） |
| mech-r1 | 35/52 = 0.6731 | 补丁 (d) 单条 |
| mech2-r1 | 37/52 = 0.7115 | 补丁 (d)+(e)+(f) |

**mech2 vs mech：net +2（+0.0384），6 修复 / 4 回归。单 rep，未过显著性检验。**

## 翻转明细（mech → mech2）

修复（+6）：N-1, N-1.1.2.2, N-1.1.2.3, N-2.2, N-3.1.5.2, N-3.2.9.3
回归（-4）：N-3, N-3.1.4.1, N-3.1.4.2, N-3.2.8.3
⚠️ 回归里 N-3.1.4.1 是**方向矛盾**（模型判 Decode memory-bound，gold 主张 compute-bound）——比 miss 严重，04.5 反方复核应重点看这条。

## Cell 级 miss 分布（= 第一份真实 IG 估计，按 top-2 子树聚合）

| Cell | Hit/Total | Miss | Miss 节点 |
|---|---|---|---|
| N-3.2 | 10/18 | 8 | N-3.2.5, N-3.2.6, N-3.2.6.1, N-3.2.6.2, N-3.2.7, N-3.2.8, N-3.2.8.1, N-3.2.8.3 |
| N-3.1 | 7/11 | 4 | N-3.1.4.1, N-3.1.4.2, N-3.1.5, N-3.1.6 |
| N-1.1 | 8/9 | 1 | N-1.1 |
| N-2.1 | 0/1 | 1 | N-2.1 |
| N-3(root) | 0/1 | 1 | λ_raw 独立因子 |
| 其余（N-1.2/N-2.2/N-5.x/根节点） | 全 hit | 0 | — |

**IG 排序（下一轮 propose 应去的 cell）**：N-3.2（8 miss，访问模式微观机制链：gather stride 读 / L2 失效 / GEMV 退化 / roofline 恒等式）> N-3.1（4 miss，其中含 1 个方向矛盾）> 其余。

## 对 mech2 补丁 (d)(e)(f) 的裁决（R1 数据）

- 目标簇（deep-r1 的 N-3.2.4~3.2.8.x 九节点簇）**部分命中**：N-3.2.4（η_bw 并发折损）修好了（hit N101），N-3.2.9.x 全 hit；
- **未修好**：gather 访问模式（3.2.6.x 三连 miss）、L2 命中率≈0 失效机制（3.2.7）、GEMM→GEMV 退化（3.2.8/3.2.8.1）——补丁 (d) 的"标称值强制展开"对 η_bw 有效，对访问模式粒度的机制链无效（机制链需要的是"访问模式→粒度失配→折损因子"的二级展开，不是一级展开）。
- 结论（供 merge-gate 输入）：delta=+0.0384 单 rep 不足以裁决合入；但 cell 级信号清晰——N-3.2 仍是最高 IG cell，且给出了补丁失效的具体原因（一级展开不够）。这正是 RSI 循环要的：delta 写回后验 + 失效归因进下一轮 propose。

## 产物
- pernode-v6-mech2-r1.json（52 判定全文 + reason）
- judge-mech2-r1.log（632.6s 跑完，0 判分错误）

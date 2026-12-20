# balanced-v2 gold 覆盖对比（三臂，同 judge 同 gold 同口径）

- judge: qwen3.8-27b-mtp (temp=0, per-node-independent)，脚本 `oood-probe/ruler/score_per_node_judge.py` 自 v1 判分后零改动（git log 空）
- gold: `pfb/bench/gold/tree.md`，sha256_16=021405bc0800a9f8，56 节点
- 口径: 150 节点/块切块，每块独立判 56 gold，跨块 union（任一块命中即命中）。v1=6 块、v2=6 块、anti-r4=5 块
- 判分时间: 2026-12-20 20:35-21:20 CST（6 worker 并行，~47min）
- 注: judge 与生成模型同族（qwen3.8-27b-mtp 自评），绝对值仅相对有效（scoring-calib 规则 4）

## 结果

| 臂 | 节点数 | gold 命中 | 可靠性 N-1.1.2.2.x | L1 均衡 |
|---|---|---|---|---|
| anti-r4 (12-19) | 744 | 46/56 = 0.821 | 3/4 | 基线（未测） |
| balanced-v1 (12-20 AM) | 842 | 44/56 = 0.786 | 1/4 | ✓ 五主分支 130-200 均衡 |
| **balanced-v2 (12-20 PM)** | 827 | **53/56 = 0.946** | **3/4** | ✗ N1=401/N4=361 独大，60 个 L1 根各 1-2 节点 |

## v2 未命中 3 节点

1. **N-1.1.2.2.3** 材料临界损伤 D_crit 标定机制 —— 可靠性链最后一环，6 块全 miss（"模型聚焦硬件性能与成本，无 D_crit 覆盖"）
2. **N-3.2.8** batch=1 时 GEMM 退化 GEMV + cuBLAS 向量核利用率 —— 6 块全 miss
3. **N-3.2.8.1** M=1 时 cuBLAS 路由至向量核而非 TC 的硬件事实 —— 6 块全 miss

## 验收判据（v1 报告登记）

- ① 可靠性 ≥3/4: **✓**（N-1.1.2.2/.1/.2 命中，.3 未中）
- ② L1 均衡不破: **✗**（机制见 S56: `max(L1亏缺,L2亏缺)` 中富分支 L2 亏缺 17.0 与穷分支 L1 亏缺 16.5-17.0 打平，但富分支候选 400+ vs 穷分支 1-2，top-k 同分竞争穷分支被淹没）

**结论: 主判据大幅通过（44→53，+9 节点），护栏判据挂**。v2 证明 L2 亏缺修法对可靠性链有效（20→67 相关节点，1/4→3/4），代价是 L1 均衡被 L2 局部贪心吃掉。v3 需在 L2 修法之上加 L1 保底（配额制/归一化/最小覆盖，三选一，见 objfunc-signal-log S56）。

## 判分异常记录

- chunk 某块 N-1.1.2 出现 1 次 JUDGE_ERROR（no JSON in verdict），该 gold 在其他块命中，不影响 union 结果
- v2 run 终态 state=incomplete（111 节点 pending 未验，final-verify-drain 剩 111），不影响已判覆盖

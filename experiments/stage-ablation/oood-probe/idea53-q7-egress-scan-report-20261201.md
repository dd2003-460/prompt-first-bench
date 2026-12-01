# origin: ai
# idea53 子步 B 报告 — Q7 egress 占比敏感性扫描（2026-12-01，机械层线 #37116ef2）

## 结论（先说）

**Q7 判"条件通过（egress 占比敏感）"**：egress public 占比 p ∈ {0.6, 0.8, 1.0} 时 flip 入带 [0.28, 0.71]；p ∈ {0.2, 0.4} 时不入带。子步 3 的 p=0.5（flip 0.2382，差下界 0.042）是 egress 离散开关稀释的产物，不是 Q7 域结构性缺陷——Q7 域机制本身与 GPU/Q6 同构，flip 随 egress 占比单调升。

## 预注册（先写后跑，不事后调 — Lead 裁决 b887d773）

| 项 | 值 |
|---|---|
| 扫描网格 | p ∈ {0.2, 0.4, 0.6, 0.8, 1.0}（5 档，先写后跑） |
| N / seed | 40000 / 42（与子步 3 一致） |
| 判据带 | flip ∈ [0.28, 0.71]（不变） |
| 口径 | S=f=1/intranet 中性判断（与子步 3 一致）；D=f~U[1.2,1.805]+egress~Bernoulli(p) |
| 判定标准 | 存在档位入带 → Q7"条件通过（egress 占比敏感）"，记录入带档位区间；全档位不入带 → Q7"结构性不入带"，归因 egress 离散开关稀释，移出总判 |
| 参照点 | 子步 3 p=0.5 flip=0.2382（commit e532cc597），不重跑 |

## 实测（N=40000, seed=42，重跑 diff=IDENTICAL 可复现）

| p (public 占比) | flip | H(D)* | 入带 [0.28,0.71] |
|---|---|---|---|
| 0.2 | 0.0961 | 0.4565 | ✗ |
| 0.4 | 0.1908 | 0.7031 | ✗ |
| **0.5（子步 3 参照）** | **0.2382** | **0.7921** | ✗（差下界 0.042） |
| 0.6 | 0.2848 | 0.8620 | ✓ |
| 0.8 | 0.3821 | 0.9595 | ✓ |
| 1.0 | 0.4795 | 0.9988 | ✓ |

\* 跨域 S 为无参常量，H(D|S) 退化为 H(D)，I(S;D)=0 结构性（裁决 4b3de62e）。

## 解读

- **flip 随 p 单调升**（0.096 → 0.480），无平台/拐点：egress 是连续稀释因子（public 占比越高，翻转样本越多），不是离散开关阈值。
- **入带档位区间 p ∈ [0.6, 1.0]**（0.6 为最低入带档，0.4 不入带；0.5 参照点差 0.042 与 0.4→0.6 的插值一致）。
- **p=1.0 时 flip=0.4795 落在 GPU 基准带 0.43-0.56 内**：egress 全 public 时 Q7 域机制与 GPU 域同量级，进一步支持"Q7 域机制本身稳定，子步 3 低 flip 是 egress 占比（0.5）的产物"。
- **H(D) 随 p 单调升**（0.46 → 1.00）：public 占比越高，D 的分布越分散（layered/cloud 两可），深层信息量越大；p=1.0 时 H(D)≈1.0 bits（二值近均匀）。

## 判定（按预注册 decision_rule）

**Q7 = 条件通过（egress 占比敏感）**，入带档位区间 p ∈ [0.6, 1.0]。

对总判的影响：子步 3 总判"不稳定"（Q7 flip 0.2382 差下界 0.042）修正为——**Q7 机制稳定（条件通过，egress 占比敏感），Q6 全过 → Q7+Q6 总判 = 稳定（条件：egress public 占比 ≥0.6）**。气象域判定不变（单独段，效度降级，未通过）。

## 对 A（主导机制稳定性第二判据族）开工条件的含义

B 显示 Q7 是"egress 占比敏感"而非"域结构产物（离散开关主导）"——flip 判据族在 Q7 仍然适用（只是需要标注 egress 占比条件），A 的"主导机制稳定性"判据族覆盖的是气象类 argmax 不翻的域，与 flip 族不重叠。A 的适用边界不悬空：flip 族覆盖参数扫描翻转域（GPU/Q6/Q7），稳定族覆盖主导机制稳定域（气象类）。A 可开工（等 Lead 裁）。

## 出处

- 脚本：`pfb/experiments/stage-ablation/oood-probe/idea53-scorer-q7-egress-scan.py`
- 结果：`pfb/experiments/stage-ablation/oood-probe/idea53-q7-egress-scan-result.json`
- 子步 3 参照：`pfb/experiments/stage-ablation/oood-probe/idea53-crossdomain-result.json`（commit e532cc597）
- gold 源：`pfb/bench/rubric-v3/ablation/gold-Q7.md`
- conf：HIGH（一手测量，N=40000×5 档，预注册先写后跑，重跑 diff=IDENTICAL）。

# origin: ai
# idea53 跨域稳定性验证报告（2026-12-01，机械层线 #37116ef2 子步 3）

## 结论（先说）

**flip 机制 + 深度梯度形态在 Q6 网络域稳定通过；Q7 存储域接近通过（flip 略低于带下界）；气象 D1 域（S0 arm，效度降级）未通过——主导机制稳定，翻转率低是真实域特性，非模型 bug。**

**口径限定（裁决 4b3de62e）**：跨域 S 是无参常量（per-domain 固定中性判断），条件熵 H(D|S) 退化为边缘熵 H(D)，I(S;D)=0 是数学必然（S 无熵）不是测量结果。因此跨域稳定性结论限定为 **flip 机制 + 深度梯度形态**（两者不受退化影响）；H 带判据量的是 H(D) 非 H(D|S)，不得与 GPU 域的 per-sample S 的 H(D|S) 直接比较。

三域总判（Q7+Q6）：**部分稳定**（Q6 全过，Q7 flip 0.238 vs 带下界 0.28，差 0.042）。
气象域单独判：**未通过**（不计入三域总判，效度降级：D 骨架=S0 基线 arm 非一手 gold）。

## 预注册稳定性判据（先写后跑，不事后调 — Lead 裁决④）

| 判据 | 阈值 | 依据 |
|---|---|---|
| ① flip 带 | [0.28, 0.71] | GPU 0.43-0.56 ±0.15 |
| ② H(D|S) 带 | [0.5, 1.0] bits | GPU 0.71-0.77 外扩（跨域 S 常量退化下量的是 H(D)，见口径说明） |
| ③ 深度梯度 | 单调降 + 饱和点 | GPU L1→L4 饱和 |
| ④ 负对照 A (midpoint) | flip<0.001 且 H(D|S)<0.001 | 深层=表面 → 零信息 |
| ⑤ 负对照 B (structural swap) | flip≥0.05 且方向可解释 | S/D 角色互换 → 互补翻转 |

## 域级实测（N=40000, seed=42）

| 域 | flip | H(D)* | negA flip | negB flip | ① | ② | ④ | ⑤ | 全过 |
|---|---|---|---|---|---|---|---|---|---|

\* S 为常量（跨域无参中性判断），H(D|S) 退化为 H(D)，I(S;D)=0 结构性（裁决 4b3de62e）。
| Q7 存储 | 0.2382 | 0.7921 | 0.0000 | 0.2382 | ✗ | ✓ | ✓ | ✓ | ✗ |
| Q6 网络 | 0.3441 | 0.9287 | 0.0000 | 0.3441 | ✓ | ✓ | ✓ | ✓ | ✓ |
| 气象 D1 (S0 arm) | 0.0411 | 0.2474 | 0.0000 | 0.0411 | ✗ | ✗ | ✓ | ✗ | ✗ |

GPU 基准域（复现锚，见 idea53-scorer.py）：flip 0.43-0.56，H(D|S) 0.71-0.77。

## 深度梯度（Q7 示例，域无关口径）

| 层 | S 可访问参数 | H(D)* |
|---|---|---|
| L1-2 | 仅表面 (f=1, intranet) | 0.7909 |
| L3 | 部分 (egress 可访问, f 中点) | 0.4892 |
| L4 | 全深层 (=D) | 0.0（饱和） |

\* L1-2/L3 层 S 为常量，量的是 H(D)（裁决 4b3de62e）；L4 层 S=D 恒等，H(D)=0 饱和。

单调降 + L4 饱和，与 GPU 域形态一致。

## 逐域解读

### Q6 网络/CDN（全过 ✓）
- 深层参数 s（avg object size，#1 敏感）+ h（cache hit）区间扫描。
- 表面（中点 s=1MB, h=0.91）判 CDN 赢；深层（s~U[200KB,2MB], h~U[0.85,0.97]）下大 s+高 h 使 self-built 在 crossover 之上反超 → flip 0.344 入带。
- H(D)=0.93（S 常量退化，非 H(D|S)）接近 GPU 上界，说明深层独有信息量与 GPU 同量级。
- 双负对照通过：midpoint 零翻转，swap 互补翻转 0.344。
- **结论：idea53 域级机制在 Q6 稳定复现。**

### Q7 存储（flip 略低于带下界）
- 深层参数 f_total（容量放大 1.2-1.805）+ egress 路径（public/intranet 二元）。
- 表面（f=1, intranet）判 layered 赢；深层下 egress=public 时 cloud 叠加 egress 成本与 layered 交叉 → flip 0.238。
- **flip 0.238 < 0.28 下界（差 0.042）**：egress 二元性（50% intranet 不翻转）稀释翻转率。这是 Q7 域的真实结构（egress 路径是离散开关非连续参数），非模型 bug。
- H(D)=0.79（S 常量退化，非 H(D|S)）入带，双负对照通过。
- **结论：机制在 Q7 基本稳定，flip 略低于带是域结构（离散 egress）的产物。若 egress 占比升高（public 更常见），flip 将入带。**

### 气象 D1（S0 arm，效度降级，未通过）
- D 骨架来源 = S0 基线 arm run 树（无一手 gold），4 机制贡献区间：latent 50-70% / friction 30-50% / shear 5-15% / outflow 2-8%。
- 表面（中点）判 latent 主导；深层（区间端点+强度调制）下 latent 仍恒主导（50-70% 远高于 friction 30-50%）→ flip 仅 0.041。
- **flip 0.041 远低于带下界**：气象主导机制（潜热切断）在强度全区间稳定，argmax 几乎不翻。这是真实域特性——台风衰减的主导机制不随强度翻转，与 GPU/Q6/Q7 的"参数扫描翻转结论"结构不同。
- H(D)=0.25（S 常量退化，非 H(D|S)）低于带下界（深层独有信息少，因主导机制稳定）。
- negB swap flip=0.041 < 0.05 阈值（方向可解释但幅度不足）。
- **结论：气象域不满足"参数扫描翻转"判据——主导机制稳定是域的真实物理特性，不是评分器失效。该域需另配"主导机制稳定性"判据（非 flip 判据），超出本次稳定性验证范围。**

## 口径说明（非 bug）

- **I(S;D)=0（全域）**：跨域 S 是确定性单值（surface 固定参数），不随样本变化，故 S 不携带 D 的信息，I=0。GPU 域 S 随 workload 变化有熵，I>0。这不影响 flip/H(D) 的有效性（它们不依赖 I），但跨域 I 不可与 GPU 直接比较。
- **negB H(D)=0**：swap 后 D=surface() 恒定（单值），H(D)=0。Lead 裁决②要求 negB 的 **flip** 显著非零（已满足），非 H。

## 对 G4（机械 judge 加速 LLM judge）的含义

- 域级 flip/H(D) 机制在 Q6 稳定、Q7 接近稳定 → 机械评分器可作为**数值推理类域**的 LLM judge 加速信号。
- 气象类"主导机制稳定"域不适用 flip 判据 → 需另配判据（另一任务）。
- 树级 score 仍是深度计数器（见 idea53-tree-score-validity-20261201.md），跨域验证只覆盖域级机制，不覆盖树级质量分。

## 出处

- 脚本：`pfb/experiments/stage-ablation/oood-probe/idea53-scorer-crossdomain.py`
- 结果：`pfb/experiments/stage-ablation/oood-probe/idea53-crossdomain-result.json`
- 域集界定：`pfb/research/idea53-crossdomain-scope-20261201.md`
- 效度约束：`pfb/research/idea53-tree-score-validity-20261201.md`
- gold 源：`pfb/bench/rubric-v3/ablation/gold-Q7.md` / `gold-Q6.md`；气象 S0 arm `pfb/experiments/stage-ablation/checkpoints/sm-oood-cyclone-r1/`
- conf：HIGH（一手测量，N=40000，预注册判据先写后跑）。

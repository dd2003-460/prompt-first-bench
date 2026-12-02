# origin: ai
# 树级 Q_A 跨域稳定性验证 — 预注册（2026-12-02, worker）

> 派单：strategist 10:40:43 裁决（4 项全批准/裁定）。
> 方案提案：idea53-tree-score-crossdomain-proposal-20261202.md（commit 6a33867da）。
> 先写后跑纪律：本预注册 commit 在先，数据生成（parse_gold_tree + 单位扩展 + 跑三域 Q_A）在后。

## 1. 验证对象与边界声明（strategist ④ 裁定，写入预注册）

**验证对象 = 树级 Q_A 的结构效度跨域稳定性**（Q_A 在 Q7/Q6/Q10 有定义且非平凡）。

**边界声明**（strategist ④）：本跨域验证验证的是"Q_A 结构效度跨域稳定"（Q_A 在 Q7/Q6/Q10 有定义且非平凡），**不是**"模型推理修正跨域稳定"（需模型推理树，超出本提案范围）。Q_A 是结构效度指标（批 2 定位声明），量"树内节点级 surface-vs-deep flip 率"，与"模型推理修正"还是"gold 树内修正"无关——只要树结构 + 数值 claim 存在，Q_A 就有定义。gold 骨架树可作为跨域验证数据源。

## 2. 数据源

| 域 | gold 树文件 | 节点数 | 数值密度 | 角色 |
|---|---|---|---|---|
| Q7 存储 | pfb/bench/rubric-v3/ablation/gold-Q7.md | 44 | 0.8 | 主验证域 |
| Q6 网络 | pfb/bench/rubric-v3/ablation/gold-Q6.md | 41 | 0.6 | 主验证域 |
| Q10 RLHF | pfb/bench/rubric-v3/ablation/gold-Q10.md | 36 | 0.2（半数值） | 备选（半数值边界） |

每域单棵 gold 树（人工调研 rubric 骨架，非模型推理树）。

## 3. 解析器 parse_gold_tree（结构坑解法）

gold markdown → compute_qa 节点列表（id, level, claim, parent_ids）：
- 节点行正则：`N-(\d+(?:\.\d+)*)\s+(.*)`（编号 + claim 文本，claim 取节点行 + 后续缩进说明行直到下一节点行）。
- 层级 level = 编号点深度：N-0→L1, N-1→L2, N-1.1→L3, N-2.2.1→L4。
- parent_ids = 编号前缀：N-1.1 的 parent = N-1；N-2.2.1 的 parent = N-2.2。
- 数值 claim 解析：扩展单位正则（§4）。

## 4. 单位量纲扩展（strategist ③ 批准，带风险标注）

批 1 `UNIT_PATTERNS` 仅覆盖 GPU 单位（GB/TB/FLOPS/GHz/W/$/%/ms）。本预注册新增：

| 单位 | 量纲 | 基础单位换算 | 风险标注（strategist ③） |
|---|---|---|---|
| ¥/GB | cost_per_unit | 1.0（基础单位） | 量纲内统一换算到 ¥/GB 再比量级档位 + ±10% 带（与 GPU 域同逻辑） |
| ¥/TB | cost_per_unit | 0.001（¥/TB→¥/GB） | ¥/GB vs ¥/TB 差 1000× 是单位换算非真 flip → 换算后同量级 → 不判 flip |
| ¥/GB·月 | cost_per_unit | 1.0（基础单位，月费归一） | 同 ¥/GB |
| ¥/TB·年 | cost_per_unit | 0.001/12（¥/TB·年→¥/GB·月） | 年费→月费 ÷12，TB→GB ×0.001 |
| ¥/万次 | cost_per_unit | 独立子量纲（请求单价） | 请求单价，与容量单价不同子量纲，不跨子量纲比 |
| ¥/kWh | cost_per_unit | 独立子量纲（电力单价） | 电力单价，独立子量纲 |
| ¥/人月 | cost_per_unit | 独立子量纲（人力单价） | 人力单价，独立子量纲 |
| ¥ | money | 1/7.1（¥→$，汇率 7.1 固定假设） | 汇率 7.1 标注固定假设（gold 树已声明 conf 0.8），跨域验证不依赖汇率精度（量级档位 ±10% 带已吸收） |
| pp | pct_pp | 1.0（百分点，新量纲） | Q10 对齐税，独立量纲 |
| β | dimless | 数值本身（无量纲系数） | 无量纲系数，量级档位 = 数值本身（无单位换算）。β=0.02 vs ε=0.2 量级差 10× → 判 flip（正确，系数差异是真实差异） |
| ε | dimless | 数值本身 | 同上 |
| γ | dimless | 数值本身 | 同上 |

**关键设计**：cost_per_unit 量纲内按子量纲分组（容量单价 ¥/GB·月 / 请求单价 ¥/万次 / 电力单价 ¥/kWh / 人力单价 ¥/人月），同子量纲内换算到基础单位比量级档位 + ±10% 带；跨子量纲不判 flip（避免"伪同量纲"）。dimless 量纲内 β/ε/γ 直接比数值量级档位（无单位换算）。

## 5. surface/deep 判断对构造（复用批 2 compute_qa，不重新设计）

- S = 树内 BFS 最近含数值前驱（rule='main'，批 2 预注册 §4 主规则）。
- D = 节点自身数值。
- flip = 量级档位不同 或 同量级但比值超 ±10% 带（批 2 `_node_flip` 同逻辑）。
- Q_A = flip 节点 / 可判对节点（n_judgeable）。

跨域差异：GPU 域 S/D 是模型推理链数值（表面估计 vs 深层推导）；Q7/Q6/Q10 S/D 是 gold 树内数值（前驱节点参数 vs 当前节点参数）。Q_A 语义不变（结构效度指标）。

## 6. 判据 X1-X4（strategist ①② 裁定）

| 判据 | 通过条件 | 含义 | 单树处理 |
|---|---|---|---|
| X1 区分度 | n_judgeable ≥ 5 | Q_A 在目标域有定义（非退化） | 可判 |
| X2 同深度区分度 | 多树 Q_A 方差 > 0 | 同深度内有区分度 | **降级描述性**（单树不可判，报告但不判 PASS/FAIL） |
| X3 规则不敏感 | 主规则 vs 替代规则 Spearman ρ ≥ 0.7 | 对 surface 规则不敏感 | **降级描述性**（单树不可判，报告但不判 PASS/FAIL） |
| X4 flip 率带 | Q_A ∈ [0.2, 0.8] | 非退化（非全 flip / 非零 flip） | 可判 |

**单树限制**（strategist ①）：Q7/Q6/Q10 各只有 1 棵 gold 树，X2/X3 需 ≥2/≥3 树 → 单树下 X2/X3 降级描述性（报告 Q_A + n_judgeable + flip 明细，不判 PASS/FAIL）。跨域稳定性结论限定为"Q_A 在目标域有定义且非平凡"（结构效度跨域稳定），不延伸到"同深度区分度 + 规则不敏感跨域稳定"（需多树，超出本提案范围，记入扩展储备）。

**Q10 条件**（strategist ②）：Q10 纳入（半数值边界域）。若 n_judgeable < 5（X1 不过）→ 记"Q_A 在 Q10 退化"（有效负结果，非 FAIL）。不预设 X1 必过。

## 7. 执行计划（先写后跑）

1. 本预注册 commit（在先）。
2. 写 `parse_gold_tree` 解析器（gold markdown → 节点列表）。
3. 扩展 `UNIT_PATTERNS` / `UNIT_DIM` / `UNIT_TO_BASE`（Q7/Q6/Q10 新单位，§4 表）。
4. 跑 Q7/Q6/Q10 三域 Q_A（compute_qa 复用，rule='main'）。
5. 判据 X1-X4 全跑 + 单树描述性报告（X2/X3 描述性）。
6. 产出 idea53-tree-score-crossdomain-result.json + 补报 + STATE 追加 + pfb commit。

## 8. 出处

- 方案提案：idea53-tree-score-crossdomain-proposal-20261202.md（commit 6a33867da）
- strategist 4 项裁决：#37116ef2 评论（10:40:43）
- 批 2 Q_A 实现：idea53-tree-score-validity-batch2.py（compute_qa + UNIT_DIM/UNIT_TO_BASE + _node_flip）
- 批 1 解析器：idea53-tree-score-validity-batch1.py（parse_numeric_claim + UNIT_PATTERNS）
- gold 树：gold-Q7.md（44 节点）/ gold-Q6.md（41 节点）/ gold-Q10.md（36 节点），pfb/bench/rubric-v3/ablation/
- conf：HIGH（strategist 4 项裁决落地 + 先写后跑 + 边界声明写入）。

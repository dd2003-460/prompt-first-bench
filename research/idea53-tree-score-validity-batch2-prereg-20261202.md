# origin: ai
# 树级 score 效度补强 — 批 2 预注册判据（2026-12-02, worker）

> 派单来源：#37116ef2 Lead 验收批 1（9112f0dd，一手核验通过）+ 批 2 数据源口径裁定（5ab85248）。
> 本文件为批 2 预注册判据，commit 在先、数据生成在后（先写后跑）。
> 批 1 已验收（9112f0dd：分母 73 条 0 mismatch、GO 69/70 唯一树 98.6%、C1 PASS、先写后跑成立）。

## 1. 批 2 范围

批 1 已交付：解析器（A4 锚点全过）+ 每树可判对节点分母（GO）+ C 稳定性（C1 PASS）。
批 2 交付：
- **Q_A 实现**（节点级 surface-vs-deep 下推 → 树级 flip 率，按预注册 §4 规则全文）
- **A1-A5 判据全跑**（A1 区分度 / A2 一致性 / A3 打乱负对照 / A4 解析器锚点复用 / A5 规则敏感性负对照）
- **逐节点聚合 judge 双分**（A2 侧，goldcov coverage 字段 + node 级多读数均值）
- **B 辅助轴**（节点内容信息量 Q_B + B1 sanity）
- 产出结果文件 + 补报评论 + STATE 追加 + pfb commit

## 2. 数据源口径（Lead 5ab85248 裁定，写死）

1. **t53b formula 组数据源 = `runs_sm_matched/`**（K1 恢复记账正式口径，commit 848996a30）。
   `runs/` 的 gpu_formula_r06/r09/r10 是 driver bug 期间未记账散数据，**批 2 不采用**。
   实现：load_trees() 的 t53b glob `runs*/gpu_*.json` 会同时扫入 `runs/` 与 `runs_sm_matched/`，
   批 2 脚本**显式排除 `runs/` 下这三个同名文件**（或等价过滤），避免 73 条 = 70 唯一树的双扫问题复现到批 2。
   排除后 t53b 组 = rep-scan 15 + t53b 10（runs_sm_matched，去 _judge）+ stage-ablation 40 = 65 条唯一树。
   （批 1 的 73 条含 runs/ 与 runs_sm_matched/ 各扫一遍 r06/r09/r10 共 3 对重复；批 2 去重后唯一树数下降。）
2. **③stage-ablation 组去重键 = tree id（run 名）**。批 1 实测 40 个 tree id 唯一 → 当前无需去重。
   判定逻辑写死：若同 tree id 出现多记录，按 tree id 保留一条，**取 n_nodes 最大者**（防同树多 run 副本压低方差/虚增 n）。
3. **A2 同树双分样本**：73 机械树无匹配 gold（t53b 是硬件选卡题，gold-snapshot 仅 inference-infra/model-selection，结构不同）→
   A2 改用 **oood-probe 的 23 个 sm-*-r*.json run**（q2/q3/t0/q17/a2-d4，均有 goldcov judge 分 + 完整节点结构 id/claim/level/parent_ids）。
   取 Q_A 分母 ≥5 的 run 进入 A2 样本（实测 20/23 达标，3 个分母 <5 排除：a2-d4-r1=1 / a2-d4-r3=0 / q2-closure-r2=4）→ n=20 ≥ 10。

## 3. Q_A 构造（预注册 §4 规则全文，含 A5 替代规则）

对树内每个**数值叶子**（claim 含可解析硬件量、且存在可构造 surface 估计的节点）：
- **S** = 该节点**最近一个含数值的前驱节点**的 claim 值（无 rate 修正的粗值）。
  前驱 = 沿 parent_ids（DAG 多父）BFS 可达祖先；"最近" = BFS 跳数最小。
- **D** = 该节点 claim 值（含精确参数/公式的修正值）。
- **节点 flip** = 1{S 的量级档位 ≠ D}（量级档位 = 数量级或 ±10% 带；S、D 取同单位可换算对齐的数值）。
- **Q_A(tree)** = 树内 flip 节点数 / 可判对节点数（分母=0 时 Q_A=0 并标记 insufficient）。

**边界 case（预注册 §4 + Lead 17:43 新增）**：
- 前驱链无含数值节点 → 不可判对，不进分母。
- 多个等距前驱（同跳数）→ 取深度最浅者（level 最小）；仍并列 → id 字典序最小（确定性 tie-break）。
- 前驱数值**单位不可换算对齐**（S 与 D 单位不同且无确定换算）→ 不可判对，不进分母。

**单位换算表（写死，仅同量纲可换算）**：
- 容量：GB↔TB↔MB（1000 进制）；
- 带宽：GB/s↔TB/s；
- 吞吐：tokens/s↔tok/s；
- 算力：FLOPS↔TFLOPS↔PFLOPS（1000 进制）；
- 频率：GHz↔MHz；
- 功率：W；货币：$；百分比：%；时间：ms↔us。
- 跨量纲（如 GB 与 GB/s、$ 与 W）→ 不可换算 → 不可判对。

## 4. 预注册判据（批 2 全跑）

| 判据 | 通过条件 | 负对照/基线 |
|---|---|---|
| A1 区分度 | 同 max_depth 组内 Q_A 方差 > 0 的树占比 ≥ 50%（去重后唯一树） | 深度计数器基线：同深度方差 = 0（现状） |
| A2 一致性 | Q_A 与 LLM judge 树级质量分 Spearman ρ ≥ 0.4（同树双分，n ≥ 10 树） | 随机分基线 ρ ≈ 0 |
| A3 负对照-打乱 | **v1（数值打乱）已判设计缺陷，保留为记录。v2（结构打乱）：打乱 parent_ids（结构重配），保留节点 claim 数值不变。预期：结构破坏后 S-D 前驱关系失效 → flip 率应显著下降（Δ ≥ 0.3，配对）。** | — |
| A4 解析器锚点 | 复用批 1 3 锚点单测（全过） | 任一锚点错 → 解析器不可信，全批作废 |
| A5 规则敏感性 | 换**替代 surface 规则**重算 Q_A'，与主规则 Spearman ρ ≥ 0.7 → 规则不敏感 | ρ < 0.7 → 记"规则敏感"，Q_A 降级为"该规则下 flip 率"，不 claim 机制 |
| B1 辅助轴 sanity | **方向假设错误，实测负相关（ρ=-0.3405），B 轴降级为描述性统计（报告用，不参与判据）。** | — |

**A5 替代 surface 规则（预注册固定）**：
"最近含数值且**层级差 ≤1** 的前驱"（父链向上最近含可解析硬件量、且 level 差 ≤1 的节点；无则不可判对）。
用替代规则重算 Q_A'，与主规则 Q_A 做同树 Spearman ρ：ρ ≥ 0.7 → 规则不敏感（Q_A 可 claim 机制）；
ρ < 0.7 → 规则敏感，Q_A 降级，不 claim 机制。

## 5. A2 judge 侧口径（预注册 §5 逐节点聚合，17:43 修订）

- **树级 judge 分 = goldcov `coverage` 字段**（per-node covered 集合主 + 4 布尔 landmarks 辅助），**不新造整树分**，不额外跑"整树一分"新 judge 调用。
- **A2 样本 = 20 个 sm-*-r*.json run**（Q_A 分母 ≥5，见 §2.3），每个 run 已有 goldcov 文件（judge=qwen3.8-27b-mtp temp=0）。
- **域匹配约束（Lead 批 2 裁决新增）**：sm run 的 L1 claim 域 = gold 树域。a2-d4 族（4 run）+ q17 族（3 run）的 L1 claim 属物理/热传导域，非 inference-infra 域 → judge coverage=0（gold 不匹配，正确行为）。剔除后 n=11 ≥ 10，满足判据。
- **node 级多读数均值（≥2 次重判取均值/多数）**：对 20 个 run 各跑 **2 次重判**（score_gold_coverage.py 重跑，temp=0），
  取两次 coverage 均值作为该 run 的 judge 树级分（landmark 层单次即可，noisefloor 已证 landmark flip 稳）。
  即每个 run 共 2 次 judge 调用（含原 goldcov 则 3 次读数，取后两次重判均值）。
- **ρ 边缘带 [0.25, 0.4)**：若 ρ 落此带，按 noisefloor 双峰结构分层报告（稳定臂/模糊臂），不静默放宽判据。
- **同族判官注记**：judge 与被评模型同族（qwen3.8-27b-mtp），A2 置信度封顶"中"。

## 6. B 辅助轴（节点内容信息量）

Q_B(tree) = 树内节点 claim 的信息含量加权：可解析数值个数 + 公式数 + 引用参数数 + 修正引用数（权重预注册：数值 1.0 / 公式 1.5 / 参数 0.5 / 修正 0.5）。
Q_B 作为 A 的辅助轴（A 主判分 + B 做 sanity/覆盖度报告），不单独作为 Q。
B1 sanity：Q_B 与 Q_A 同树 Spearman ρ ∈ [0.3, 0.9]。
**Lead 批 2 裁决（2026-12-02）**：B1 方向假设错误（预注册假设正相关，实测 ρ=-0.3405 负相关）。机制可解释（信息量高 → 前驱链短 → S≈D → flip 少）。B 轴降级为描述性统计（报告用，不参与判据）。

## 7. 执行顺序

1. 本预注册 commit（先写后跑）
2. 批 2 脚本实现（Q_A + A1-A5 + B 辅助轴 + A2 judge 双分驱动）
3. A2 judge 双分：20 run × 2 重判 = 40 次 judge 调用（temp=0，max_tokens=8000，串行，约 20s/次 → ~15 min）
4. 跑 A1-A5 + B1，出结果文件
5. 补报评论 + STATE 追加 + pfb commit

**执行纪律**：判据 commit 在先、数据生成在后；任何判据不过 → 记录机制解释，不静默改判据。
**随机种子**：A3 打乱用 seed=42（确定性可复现）。

## 出处

- 批 1 预注册：idea53-tree-score-validity-prereg-20261202.md（commit c9ec4fb21）
- 批 1 脚本+结果：idea53-tree-score-validity-batch1.py / -result.json（commit 4b92fa414）
- Lead 验收批 1：#37116ef2 评论 9112f0dd
- Lead 批 2 数据源口径：#37116ef2 评论 5ab85248
- A2 judge 口径：score_gold_coverage.py（goldcov coverage 字段，judge=qwen3.8-27b-mtp temp=0）
- noisefloor 分层：idea53-judge-noisefloor-result-20261201.md（node 层 J 0.60-0.96 双峰，landmark 层稳）
- conf：HIGH（一手数据复核 + Lead 验收 + 数据源口径裁定）。

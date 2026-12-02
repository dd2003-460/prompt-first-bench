# origin: ai
# 树级 Q_A 跨域稳定性验证 — 方案提案（2026-12-02, worker）

> 派单来源：STATE.md 18:38（结案报告修订 e1f484f05 验收通过 + 下一子步=跨域稳定性验证）。
> 动机②硬门槛"稳定"=跨域验证（CHARTER §任务准入判据 v4）。
> 本提案为**方案提案**（非预注册）：目标域选择 + surface/deep 判断对构造方法 + 判据草案。
> 提案落盘 → Lead 裁 → 预注册 commit（先写后跑）→ 执行。

## 1. 验证对象与口径区分

**验证对象 = 树级 Q_A 的跨域稳定性**（动机②硬门槛"稳定"）。

与子步 3 跨域验证（`idea53-scorer-crossdomain.py`，commit 在先）的口径区分：

| 维度 | 子步 3（域级 flip 机制） | 本提案（树级 Q_A 跨域） |
|---|---|---|
| 对象 | 域级 flip 率 / H(D) / 深度梯度 | 树级 Q_A（节点级 surface-vs-deep flip 率） |
| S 构造 | 无参常量（per-domain 固定中性判断） | 树内 BFS 最近含数值前驱（结构驱动） |
| 数据 | 域级参数扫描（N=40000 采样） | 目标域树（gold markdown 解析成节点列表） |
| H(D\|S) | 退化为 H(D)（S 无熵，I(S;D)=0 结构性） | 不涉及（Q_A 是 flip 率，非熵） |
| 已跑 | Q7/Q6/气象 三域 | 未跑（本提案） |

**核心 claim**：Q_A 作为结构效度指标（树内节点级 surface-vs-deep flip 率），其"同深度区分度 + 规则不敏感"性质（批 2 A1/A5 已验证于 GPU 域）在 GPU 域之外是否稳定。

## 2. 结构坑（Lead 已标注，本提案解法）

**坑**：Q_A 是树级指标，跨域验证需目标域的**树**（带 parent_ids 结构 + 数值 claim）。GPU 域有闭式 surface/deep 结构（t53b/stage-ablation 树 JSON），但 Q7/Q6/气象 gold 是 **rubric 骨架 markdown**（无树 JSON）。

**解法**：写 gold markdown → 节点列表解析器（`parse_gold_tree`），把 gold-Q7.md / gold-Q6.md / gold-Q10.md 的树结构解析成 compute_qa 需要的节点格式（id=N-x.y, level, claim, parent_ids）。

解析规则（基于三棵 gold 树共同结构）：
- 节点行正则：`N-(\d+(?:\.\d+)*)\s+(.*)`（编号 + claim 文本）
- 层级 level = 编号点深度（N-0→L1, N-1→L2, N-1.1→L3, N-2.2.1→L4）
- parent_ids = 编号前缀（N-1.1 的 parent = N-1；N-2.2.1 的 parent = N-2.2）
- 数值 claim 复用批 1 `parse_numeric_claim`（单位正则 + 数值提取）

**单位换算扩展**（关键）：批 2 `UNIT_DIM` / `UNIT_TO_BASE` 仅覆盖 GPU 域单位（GB/TB/FLOPS/GHz/W/$/%/ms 等）。Q7/Q6/Q10 引入新单位：
- Q7/Q6：¥（人民币，与 $ 同 money 量纲，需汇率 7.1 换算）、¥/GB·月、¥/TB·年、¥/1000 req、¥/GB、¥/kWh、¥/人月
- Q10：pp（百分点，新量纲 pct_pp）、β/ε/γ（无量纲系数，归 pct 或新量纲 dimless）

**单位量纲分组扩展**（提案，待 Lead 裁）：
- money：$、¥（汇率 7.1 换算到 $ 基础单位）
- capacity：GB、TB、MB、bytes（已有）
- bandwidth：GB/s、TB/s（已有）
- cost_per_unit：¥/GB、¥/TB、¥/GB·月、¥/1000 req、¥/kWh、¥/人月（**新量纲**，单价类，同量纲内可换算）
- pct：已有
- pct_pp：pp（百分点，Q10 对齐税，新量纲）
- dimless：β/ε/γ/f_ec/f_meta（无量纲系数，新量纲）

**风险**：单位量纲扩展可能引入"伪同量纲"（如 ¥/GB 与 ¥/TB 同 cost_per_unit 量纲但差 1000×，量级档位不同 → 判 flip，但实际是单位换算非真 flip）。**解法**：cost_per_unit 量纲内统一换算到基础单位（¥/GB），再比量级档位 + ±10% 带（与 GPU 域同逻辑）。

## 3. 目标域选择

| 域 | gold 树 | 节点数 | 单位密度 | 跨域集判定 | 本提案纳入 |
|---|---|---|---|---|---|
| Q1 GPU | gold-tree.md + t53b/stage 树 JSON | 73 树 | 0.2（闭式） | 基准域（已验证） | 基准（对照） |
| Q7 存储 | gold-Q7.md | 44 | 0.8 | ✅ 纳入 | ✅ 主验证域 |
| Q6 网络 | gold-Q6.md | 41 | 0.6 | ✅ 纳入 | ✅ 主验证域 |
| Q10 RLHF | gold-Q10.md | 36 | 0.2（半数值） | ⚠️ 备选 | ✅ 备选（半数值边界） |
| 气象 D1 | 无 gold 树（S0 arm 骨架） | — | 衰减率 kt/hr | ✅ 纳入（子步 3） | ❌ 本提案不纳入（无 gold 树，子步 3 域级已覆盖） |
| Q8/Q9 | — | — | 0.0（定性） | ❌ 永久排除 | ❌ |

**选择理由**：
- Q7/Q6 数值密度高（0.8/0.6），gold 树结构清晰，是 Q_A 跨域验证的主验证域。
- Q10 半数值（0.2），作为"数值密度边界"备选域——验证 Q_A 在低数值密度下是否退化（n_judgeable 是否足够）。
- 气象 D1 无 gold 树（子步 3 用 S0 arm 骨架域级扫描），本提案不纳入（Q_A 需树结构，气象无树）。
- Q8/Q9 定性域永久排除（无数值可量）。

## 4. surface/deep 判断对构造方法

**复用批 2 Q_A 实现**（`compute_qa(nodes, rule)`），不重新设计：
- S = 树内 BFS 最近含数值前驱（rule='main'，预注册 §4 主规则）
- D = 节点自身数值
- flip = 量级档位不同 或 同量级但比值超 ±10% 带
- Q_A = flip 节点 / 可判对节点

**跨域差异**：
- GPU 域：树来自 t53b/stage-ablation run（模型生成的推理树，节点 claim 含数值推导链）
- Q7/Q6/Q10：树来自 gold markdown（人工调研的 rubric 骨架，节点 claim 含数值参数/单价/系数）

**判断对构造差异**：
- GPU 域 S/D 都是模型推理链上的数值（表面估计 vs 深层推导），flip 反映"模型推理是否修正了表面估计"
- Q7/Q6/Q10 S/D 都是 gold 树内的数值（前驱节点参数 vs 当前节点参数），flip 反映"gold 树内数值是否跨节点修正"（如 N-1.1 f_ec=1.375 → N-0 c_TBY 含 1.805 系数，量级档位变化）

**关键问题（待 Lead 裁）**：Q7/Q6/Q10 的 gold 树是**人工调研骨架**（非模型推理树），其 S/D flip 反映的是"gold 树内数值修正"而非"模型推理修正"。这与 GPU 域 Q_A 的语义（模型推理修正）是否可比？
- 若可比 → Q_A 跨域验证成立（结构效度指标，与域无关）
- 若不可比 → Q_A 跨域验证需换"模型推理树"数据源（Q7/Q6/Q10 需跑模型生成推理树，非 gold 骨架）

**本提案立场**：Q_A 是**结构效度指标**（批 2 定位声明），量的是"树内节点级 surface-vs-deep flip 率"，与"模型推理修正"还是"gold 树内修正"无关——只要树结构 + 数值 claim 存在，Q_A 就有定义。故 gold 骨架树可作为跨域验证数据源（验证 Q_A 的结构效度跨域稳定，非验证"模型推理修正"跨域稳定）。

## 5. 判据草案（待 Lead 裁，预注册时定稿）

跨域验证判据（Q_A 在目标域是否"稳定"）：

| 判据 | 通过条件 | 含义 |
|---|---|---|
| X1 区分度 | 目标域 n_judgeable ≥ 5（Q_A 分母足够） | Q_A 在目标域有定义（非退化） |
| X2 同深度区分度 | 目标域内多树 Q_A 方差 > 0（若有 ≥2 树） | Q_A 在目标域同深度内有区分度（复用 A1 口径） |
| X3 规则不敏感 | 主规则 vs 替代规则 Spearman ρ ≥ 0.7（若有 ≥3 树） | Q_A 在目标域对 surface 规则不敏感（复用 A5 口径） |
| X4 flip 率带 | 目标域 Q_A ∈ [0.2, 0.8]（非退化：非全 flip / 非零 flip） | Q_A 在目标域非平凡（有 flip 也有不 flip） |

**单树限制**：Q7/Q6/Q10 各只有 1 棵 gold 树（非多树），X2/X3 需 ≥2/≥3 树 → **单树下 X2/X3 不可判**。
**解法**：
- 方案 a：X2/X3 降级为"单树描述性"（只报告 Q_A + n_judgeable + flip 明细，不判 PASS/FAIL）
- 方案 b：对 gold 树做"节点打乱"负对照（复用 A3 口径，但 A3 已判设计缺陷 → 不可行）
- 方案 c：跑模型生成 Q7/Q6/Q10 推理树（多树），但需 bench 构造（超出本提案范围）

**本提案立场**：单树下 X1 + X4 可判（Q_A 有定义 + 非平凡），X2/X3 降级描述性（报告但不判）。跨域稳定性结论限定为"Q_A 在目标域有定义且非平凡"（结构效度跨域稳定），不延伸到"同深度区分度 + 规则不敏感跨域稳定"（需多树，超出本提案范围）。

**待 Lead 裁**：
1. 单树下 X2/X3 降级描述性是否可接受？还是需跑模型推理树（多树）？
2. Q10 半数值域是否纳入（n_judgeable 可能 <5，X1 可能不过）？
3. 单位量纲扩展（cost_per_unit / pct_pp / dimless）是否批准？
4. gold 骨架树 vs 模型推理树的语义可比性（§4 关键问题）如何裁定？

## 6. 执行计划（Lead 裁后）

1. 预注册 commit（判据 X1-X4 + 单位量纲扩展 + 目标域集 + 先写后跑）
2. 写 `parse_gold_tree` 解析器（gold markdown → 节点列表）
3. 扩展 `UNIT_DIM` / `UNIT_TO_BASE`（Q7/Q6/Q10 新单位）
4. 跑 Q7/Q6/Q10 三域 Q_A（compute_qa 复用）
5. 判据 X1-X4 全跑 + 单树描述性报告
6. 补报 + STATE 追加 + pfb commit

## 7. 出处

- 派单：STATE.md 18:38（结案报告修订 e1f484f05 验收通过 + 下一子步=跨域稳定性验证）
- 动机②硬门槛：CHARTER §任务准入判据 v4（"稳定"=跨域验证）
- 子步 3 跨域（域级 flip 机制）：idea53-scorer-crossdomain.py + idea53-crossdomain-result.json
- 跨域域集界定：idea53-crossdomain-scope-20261201.md（Q7/Q6/气象 纳入，Q8/Q9 排除，Q10 备选）
- 批 2 Q_A 实现：idea53-tree-score-validity-batch2.py（compute_qa + UNIT_DIM/UNIT_TO_BASE）
- gold 树：gold-Q7.md（44 节点）/ gold-Q6.md（41 节点）/ gold-Q10.md（36 节点），均在 pfb/bench/rubric-v3/ablation/
- conf：MEDIUM（方案提案，判据草案待 Lead 裁，单位量纲扩展需验证）。

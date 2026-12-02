# origin: ai
# GPU 域 Q_A 域内深度/极限探测 — 预注册（2026-12-02, worker）

> 派单：strategist 方向裁决（A 收口 + C 域内深挖，B 缓）。
> 前置：A 定位声明已落盘（commit 90f1102ae）。Q_A = GPU 推理链树专用结构效度指标。
> 先写后跑纪律：本预注册 commit 在先，执行在后。

## 1. 验证对象与边界声明

**验证对象 = Q_A 在有效域（GPU 推理链树）内的分布形态 + 节点级 flip 机制 + Q_A 与树结构参数的关系**。

**边界声明**：本探测限于 GPU 推理链树（Q_A 有效域），不跨域。不重新验证 Q_A 的结构效度（批 2 A1/A4/A5 已 PASS），而是深挖有效域内的分布特征和 flip 机制。

## 2. 数据源

| 组 | 唯一树数 | 说明 |
|---|---|---|
| ①rep-scan(L1-L4) | 15 | 不同 run 的 GPU 推理链树 |
| ②t53b(L1-L4) | 15 | t53b formula 组（含 1 棵退化树 n_nodes=5） |
| ③stage-ablation GPU域 | 1 | 40 run 去重后 1 棵唯一树 |
| **合计** | **31** | 30 棵有效树 + 1 棵退化树（n_nodes=5, Q_A=0.0） |

数据源：idea53-tree-score-validity-batch2-result.json（tree_scores 数组，70 条含 40 重复 → 去重后 31 唯一树）。

## 3. 探测维度（3 项）

### 3.1 Q_A 分布形态

- 30 棵有效树的 Q_A 分布：mean / median / stdev / min / max / IQR
- 按组分布：①rep-scan vs ②t53b vs ③stage-ablation（组间差异）
- 退化树（n_nodes=5, Q_A=0.0）单独标注（n_judgeable 不足，非有效数据点）
- 分布形态描述：偏度 / 峰度（描述性，不判 PASS/FAIL）

### 3.2 节点级 flip 机制深挖

- flip 节点的数值特征：S 量级档位 vs D 量级档位的分布（哪些档位对 flip 率高）
- flip 节点的树位置特征：flip 节点在树中的 level 分布（浅层 vs 深层 flip 率差异）
- flip 节点的组间差异：①rep-scan vs ②t53b 的 flip 机制是否有结构性差异
- 需重新跑 compute_qa 提取逐节点 flip 明细（batch2 结果 JSON 仅有树级汇总，无逐节点数据）

### 3.3 Q_A 与树结构参数的关系

- Q_A vs n_nodes（节点数）：Spearman ρ + 散点描述
- Q_A vs max_depth（树深度）：按 depth 分组 Q_A 均值（depth=3 vs depth=4）
- Q_A vs n_judgeable（可判对节点数）：Spearman ρ
- 控制变量：按组分别计算（避免组间混淆）

## 4. 判据（描述性为主，1 项可判）

| 判据 | 通过条件 | 含义 | 可判性 |
|---|---|---|---|
| D1 分布非退化 | Q_A stdev > 0 且 min < 0.5 < max | Q_A 在有效域内有区分度（非常数） | 可判 |
| D2 组间差异 | ①rep-scan vs ②t53b Q_A 均值差 > 0.05 | 不同来源的 GPU 树 Q_A 有差异 | 描述性（n=15/15，不判显著性） |
| D3 flip 机制非随机 | flip 节点 level 分布与全节点 level 分布 Spearman ρ ≠ 0（|ρ|>0.3） | flip 有结构性（非均匀分布） | 描述性（单组 n 小，不判显著性） |
| D4 Q_A-结构参数关系 | Q_A vs n_nodes Spearman ρ 或 Q_A vs max_depth 组间差 | Q_A 与树结构有可描述的关系 | 描述性 |

**D1 为唯一可判判据**（PASS/FAIL）。D2-D4 为描述性（报告数字 + 机制解释，不判 PASS/FAIL）。

## 5. 执行计划（先写后跑）

1. 本预注册 commit（在先）。
2. 写 `idea53-tree-score-gpu-deepdive.py`：
   - 加载 batch2 结果 JSON（tree_scores）
   - 去重（group ③ 40→1）
   - D1：Q_A 分布形态（mean/median/stdev/min/max/IQR + 按组）
   - D2：组间 Q_A 均值差
   - D3：重新跑 compute_qa 提取逐节点 flip 明细（level 分布 + 量级档位对）
   - D4：Q_A vs n_nodes / max_depth / n_judgeable（Spearman ρ + 按组）
3. 跑 31 唯一树（30 有效 + 1 退化标注）。
4. 产出 idea53-tree-score-gpu-deepdive-result.json + 补报 + STATE 追加 + pfb commit。

## 6. 出处

- Q_A 定位声明：idea53-tree-score-positioning-20261202.md（commit 90f1102ae）
- 批 2 结果：idea53-tree-score-validity-batch2-result.json（commit 3b8ea48b6）
- 批 2 预注册：idea53-tree-score-validity-batch2-prereg-20261202.md
- 方向裁决：strategist（A 收口 + C 域内深挖，B 缓）
- conf：HIGH（A 已收口，C 为纯机械层深挖，不依赖跨域）。

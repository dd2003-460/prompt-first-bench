# origin: ai
# idea53 机械评分器效度发现：树级分数 = 深度计数器（2026-12-01，Lead 一手测量）

## 发现（一手数据：idea53-scorer-trees-result.json，T5000 域 73 棵树）

1. **树级 score 只取 3 个值**：depth 1 → 0.0（1 棵）/ depth 3 → -0.5478（9 棵）/ depth 4 → 1.0（63 棵）。
   同一 max_depth 的所有树 score 完全相同——**同深度内零区分度**。
2. 这是设计使然（idea53-scorer.py L165 docstring："树得分 = 该树可达深度 × 域 H(D|S)"），
   量的是"树暴露多少深层信息"，**不是树的质量**。
3. **数据无交集**：机械分打过的 70 棵唯一树 ∩ LLM judge 打过的 16 个 run = 0。
   没有任何一棵树同时拥有两种分数。

## 含义（对 G4"机械 judge 加速 LLM judge"用途）

- "机械分与 LLM judge 一致性"当前**不可测**：没有可相关的树级质量信号，也没有同树双分数据。
- 硬件级 H(D|S)/flip（理论核心）不受影响——那是域级量，已复现（flip 0.43-0.56，H 0.71-0.77）。
- 要让 G4 成立，需要先定义**树级质量量**（候选：该树数值叶子在 rate 扰动下的翻转比例，
  即把硬件级 flip 机制下推到单树），然后才能做一致性测量。

## 论文一致性核对（2026-12-01 同日）

paper.md §4.5 的 "tree generalization" = 判断的层级结构（branch vs segment 两级瓶颈，
2×2 列联表 × 4 平台），claim 的全是硬件级量，**不 claim 树级质量分**。
→ 深度计数器局限只伤 `--trees` 应用层，**论文 claim 完整无损**。

## 对跨域验证任务的约束（发给 worker）

- 跨域稳定性验证的对象 = **硬件级 H(D|S) 机制**（surface/deep 信息结构、饱和点、负控制归零），
  **不是树级 score**（它是深度计数器，跨域"稳定"是平凡的，测了无信息量）。

## 出处

- 一手测量 2026-12-01 Lead 会话：读 idea53-scorer-trees-result.json 逐树核 score/residual，
  按 max_depth 分组验证恒定；交集检查 = 机械树集合 vs *goldcov*.json 的 run 字段。
- conf：HIGH（一手数据，非推断）。

# origin: ai
# gradient-descent 单元 · design（补写 2026-12-08，抽自 D35 survey §7）

## 对象
D35：真实世界迭代优化（Route A，实测梯度/rollout）vs 解析先验+泛函梯度下降
（Route B，人写先验+模型内推演）在 prompt 分解优化上的取舍。
survey 判决（§7.1）：不是二选一，而是**三段式结合**——B 定函数空间、A 估梯度、控制器管非平稳。

## 控制变量（§7.2 四段+两回路架构）
| 段 | 内容 | 角色 |
|---|---|---|
| P0 | 人写先验：定 θ 维度与单调方向假设、定 J 的项结构（S_α/Div/…） | Route B 地基 |
| P1 | 短程"模型内"推演，支路长度 k ≤ 2 轮重分解 | B 的受控使用 |
| P2/P3 | 真实 bench 单因子探测 + 控制器（非平稳三档分类 §6 管切换） | Route A |
| 回路 | ε_prior 闸门（§7.4）：先验错配度 <1 → k 可到 2；≥1 → 退化纯 A（k=0） | 控制器 |

## 操作化
- **ε_prior 可计算定义（本仓库独有优势）**：
  `ε_prior = mean |ΔĴ_replay(θ) − ΔJ_measured(θ)| / std(ΔJ_measured)`
  ——日志已有每节点 retrieval_sources/contribution/edge_type，日志即模型，不需要 dynamics model。
- 非平稳三档分类（§6）：本仓库可直接用的切换判据。
- 防 Goodhart 形式化边界（§4）：能形式化的部分 + 三条不可形式化 + 正交多样性项折中。
- 与现有 S5 设计差异对标（§7.5，`experiments/stage-ablation/`）。

## 素材缺口
- S4 实验设计（§9 给 TASK-E17 的执行项）未执行，无实验数据；design 只登记 survey 给的架构，不编数值。

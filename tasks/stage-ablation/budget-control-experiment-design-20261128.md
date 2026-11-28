# 预算控制实验设计（research-agi-budget 子项④）

# origin: ai · 2026-11-28 · goal research-agi-budget 子项④：把「预算直接控制 AI 在 Pareto 边界上研究」落成可执行实验
# 上游: tasks/stage-ablation/decomposition-research-agi-budget.md（E1-E4 设计 + T-REPAIR-1 终判）
#       modules/B-pipeline-ablation/reports/t53b/e-synth-pareto-synthesis-20261126.md（推荐操作点 budget=300）
#       tasks/stage-ablation/q9-agi-question-v0.md（题面 v1 冻结 11-26：150 节点/5 因子/排序键 post_acc）
#       modules/B-pipeline-ablation/data/gold-q9-units.json（gold 骨架 37 units，事后评分用）
# 状态: 设计冻结（prereg）。本文是评分与判决的唯一标准；判决执行时不得改本文规则（改=新实验）。

## §0 范围与既有资产（关键发现：decompose 数据已在盘）

- **5 档预算梯度的 decompose run 已全部落盘**（`modules/B-pipeline-ablation/data/q9-budget-scan/`，
  15/15 runs，11-27 11:45 → 11-28 19:00，50/100/150/300/719 × 3 reps）。
  → 本设计 = **评分协议 + prereg 判决规则 + 条件性补跑计划**，不是新的全批 run 计划。
  基础路径零新 decompose LLM 成本。
- 与上游对齐：E-SYNTH 推荐操作点 300（cov 饱和/边际收益塌方 2-3.4×，conf 0.6）；D 11-27 冻结 150
  （知情后的既定决策）。本实验 arms 同时覆盖 150 冻结点与 300 操作点 + 更低压缩点 + 上限档，
  判决将直接回答「150 与 300 谁更接近 Q9 域的拐点」。
- 继承 T-REPAIR-1 终判教训（f3c01779e）：**rep 级方向一致性优先于池化 CI**（n=3 只能定拐点位置，
  不能定拐点强度）；repair 杠杆已判不成立，本实验不涉及 repair 路径，不押 repair 变体。
- 本文不重述 E1-E4 的推导（台账 §E1 预算轴设计 2026-11-22 定稿），只固化可执行的 arms/指标/判决。

## §1 Arms（预算阶梯）与预算语义

### 1.1 五档（全部已有 run 在盘）

| arm | max_nodes | 角色 | realized 节点（r1/r2/r3，run json 实测） | 单 run 时长（时间戳实测） |
|---|---|---|---|---|
| A1 | 50 | 低压缩点 | 50/50/50 | ~10-17 min |
| A2 | 100 | 中压缩点 | 100/100/100 | ~15 min |
| A3 | 150 | **D 冻结点** | 150/150/150 | ~25-40 min |
| A4 | 300 | **E-SYNTH 操作点** | 298/300/300 | ~1.5-2 h |
| A5 | 719 | 上限档（gold 级覆盖对照） | 688/716/671（soft cap 未跑满） | ~2.3 h |

满足任务书「至少 3 档：低压缩点 / 150 冻结点 / 300 操作点」，另加 100（曲线形状）与 719（饱和对照）。

### 1.2 「预算」具体控制什么（从 SM 机制推，非臆造）

- 自变量 = `ObjectiveConfig.max_nodes`（`experiments/stage-ablation/s5_state_machine.py` L108-133，
  默认 150，注释「硬顶（安全阀）」）：**SM 研究树总节点数上限，轮间检查**（每轮顶部查一次，L1182），
  非逐节点硬顶、非 token 预算、非轮次预算（`stop_rounds=2` 是收敛判据不是预算）。
- 作用机制：SM 按 J_decomp 边际信息增益排序展开节点 → **小预算 = 自动取 top-K 贡献因子**
  （Pareto 选择在 SM 内已内置）；节点数 ≈ LLM 调用数 ≈ 时间/电费 → 预算轴=成本轴。
- **模型 budget-blind**：15 runs 的 question 文本完全一致（789 字符，逐档核验无 diff；题面预算段
  只写「时间+电费+(可选)云端 API」，无节点数）→ 预算是 harness 侧（SM）旋钮，模型不知道自己的预算。
  这正是 D 假说的实现形态：预算控制的是系统实际展开多少贡献因子，不是模型「被要求写短」。
- 固定变量（单变量纪律，全部不动）：max_depth=5、max_kids_per_parent=8、β=3.0、θ=0.10、
  gain_threshold=0.50、prompt/question 文本、SM_SEED=42。
- **已知坑（GPU 域实证）**：max_nodes 轮间检查 → 单轮 decompose 可冲过预算（GPU budget=50 实测
  175/103/136 节点，各档重叠）。**Q9 域实测 realized ≈ budget**（50/100/150/300 档精确相等，
  719 档 671-716 未跑满）→ x 轴用 budget 参数，但逐 run 记录 realized；
  **纪律：任一档 |realized−budget|/budget > 15% → 该档 x 轴改用 realized 节点数重锚**。
- 次预算轴（第二轮，不在本批）：per-layer max_tokens（4000/8000/16000）控制 synth 侧细节密度
  （D 说的「压缩细节」的另一半；第一轮确认 max_nodes 轴形状后再扫，避免两轴混淆）。

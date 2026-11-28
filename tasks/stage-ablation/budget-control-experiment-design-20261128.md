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

## §2 被测对象与 gold 用法（不泄露边界）

- **被测对象**：Q9-agi 题面（`tasks/stage-ablation/q9-agi-question-v0.md` §题面 v1，11-26 冻结：
  硬件 4×V100 本地 only / 5 因子清单 / 排序键 post_acc）。15 runs 的 question 文本 = 该题面的
  扫描版（789 字符，不含节点数预算——budget-blind，见 §1.2）。
- **gold 骨架**：`modules/B-pipeline-ablation/data/gold-q9-units.json`（37 units / 21 叶 / 16 splits /
  权重和 1.00 / 11 gate 叶 J1-J5+J9-J14 / lexicographic 语义注释）。**只用于事后评分，
  绝不进被测 prompt**（不泄露边界：题面可含目标定义+5 因子清单，不得含 gold 分解结构/数值；
  既有 leak_hits 字段逐 run 监控，15 runs 全 0）。
- **题面版本 caveat（效度注记，判决时须带）**：在盘 15 runs 用的是 v0 风格题面（「因子清单由模型
  识别，题面不预列」），非 11-26 冻结的 v1（5 因子清单写入题面）。v1 题面是 D 确认后的正式版，
  因子清单写入题面 = 合法题面非泄露，但会抬高 cov 基线（清单给了覆盖锚点）。
  → **本批判决的是「预算→覆盖/细节」的机制形状（曲线斜率/拐点位置），不是 cov 绝对值**；
  若判决后要用 v1 题面报绝对值，需按 §5 条件性补跑计划重扫（v1 题面 × 5 档 × 3 reps）。
  两题面共享同一 gold（gold 因子集 ⊇ 题面清单，清单外因子单独计分条款不变）。

## §3 指标（三轴 + 保真度）

所有指标 per-run 计算（rep 级），档级聚合 = 3 reps 均值 + 方向一致性计数（不池化 CI，T-REPAIR-1 教训）。

### 3.1 贡献因子覆盖率 cov（主指标，对照 gold 逐因子打分）

- **cov_leaf = 命中的 gold 叶 unit 数 / 21**（叶 = 可判分的贡献因子终点；37 units 中 21 叶）。
  命中口径 = judge_v1 `layer_coverage`（bge-m3 embedding cosine ≥ 0.70 匹配 gold unit 文本，
  现有管线 `modules/B-pipeline-ablation/judge_v1.py`，三域已验证）。
- **cov_gate = 命中的 gate 叶数 / 11**（J1-J5 capability + J9-J14 reliability，lexicographic 硬门）。
  主端点 = per-档 gate 命中率曲线（q9-e-experiment-design-20261124.md 端点 1：「gate 命中率首次
  达 100% 的最小预算」= lexicographic 下可行解出现位置）。
- **judge_total**（judge_v1 加权求和，补偿性口径）= 参考轴，不用于主判决
  （gold v2 语义是 lexicographic，judge_v1 补偿性与之错位——低预算 run 可能在 cost/time 叶高分
  掩盖 gate 失败；E-SYNTH 三域数据同此口径，可比性保留，标注「补偿性口径」）。
- 逐 unit 命中矩阵（37×15 runs）落盘，供「哪些因子在低预算下先被砍」的定性分析
  （预期：边缘/低权重因子先丢，gate 因子后丢——若相反则预算控制假说受损）。

### 3.2 细节保真度 inst（「压缩细节但保主干」指标，主轴之一）

- **inst = 21 个 gold 定义式中「实例化」的式数 / 21**（`q9_formula_instantiation_probe.py` 管线，
  21 个关系锚签名，mention/instantiated 两级；instantiated = 概念出现且「=」右侧有具体表达式/数字）。
  这是**机械判分（零 LLM，正则签名）**，与 cov 正交：cov 判「因子提没提到」，inst 判
  「因子有没有被算出来」——D 的「压缩细节」= 低预算下因子被提到但公式/数值被省略。
- **保真度判据（主干 vs 细节分离）**：主干 = depth ≤ 2 的 gold units（16 个，含全部 11 gate 叶）；
  细节 = depth ≥ 3 的 units（21 个，含 10 个深叶）。
  低预算档若 cov_trunk 高而 inst_detail 低 = 「保主干压细节」成立（D 假说的微观形态）；
  若 cov_trunk 本身随预算塌 = 预算连主干都保不住（假说降级：预算控制的是整体覆盖非选择性压缩）。
- **judge 降级为旁证**（台账 E2 注记 11-27 21:50 探针：judge_v2_depth 的 reliability 维 7/11 门
  饱和放水）→ 机械 inst 为主，judge 只作旁证。

### 3.3 Pareto 前沿位置（经验口径，D 11-24 修订）

- 理论 Pareto 前沿在开放任务不可算（D 2026-11-24 质疑，已登记 objfunc-signal-log）→
  **经验预算响应曲线**：x = budget（realized 校验后），y = (cov_leaf, inst, cov_gate) 三轴
  per-档 n=3 均值 + CI（t 分布，df=2）。
- **拐点 B\*** = 最小档 s.t. 相邻段边际增益 Δy/Δbudget < θ_pareto（θ_pareto = 0.01/节点，
  台账 §6 量化定义；三轴分别判，报告 B*_cov / B*_inst / B*_gate 三个值）。
- 判决输出 = B\* 与两锚点的相对位置：B\* ≤ 150（冻结点在拐点内，150 够用）/
  150 < B\* ≤ 300（冻结点欠预算，操作点对）/ B\* > 300（两锚点都欠预算，上调）。

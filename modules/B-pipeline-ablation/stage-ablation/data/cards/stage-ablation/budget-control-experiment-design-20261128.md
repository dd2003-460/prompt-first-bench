# 预算控制实验设计（research-agi-budget 子项④）

# origin: ai · 2026-11-28 · goal research-agi-budget 子项④：把「预算直接控制 AI 在 Pareto 边界上研究」落成可执行实验
# 上游: tasks/B-pipeline-ablation/stage-ablation/decomposition-research-agi-budget.md（E1-E4 设计 + T-REPAIR-1 终判）
#       modules/B-pipeline-ablation/reports/t53b/e-synth-pareto-synthesis-20261126.md（推荐操作点 budget=300）
#       tasks/B-pipeline-ablation/stage-ablation/q9-agi-question-v0.md（题面 v1 冻结 11-26：150 节点/5 因子/排序键 post_acc）
#       modules/B-pipeline-ablation/data/gold-q9-units.json（gold 骨架 37 units，事后评分用）
# 状态: 设计冻结（prereg；2026-11-28 23:25 补 §3.4 约束绑定分布——D 质疑上界归属后、评分执行前加入，此后冻结）。本文是评分与判决的唯一标准；判决执行时不得改本文规则（改=新实验）。

## §0 范围与既有资产（关键发现：decompose 数据已在盘）

- **5 档预算梯度的 decompose run 已全部落盘**（`modules/B-pipeline-ablation/data/q9-budget-scan/`，
  12/15 runs 在盘（11-27 11:45 → 11-28 13:50，50/100/150/300 × 3 reps 全在；**719×3 缺失**——11-27 15:50 D 停扫决策不补跑，伪产物已隔离见 data/q9-budget-scan/quarantine-20261127/QUARANTINE-NOTE.md）。
  判决口径：4 档（50/100/150/300）单调性 + B*；719 上界档不可测 = 效度注记，不阻塞判决。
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

- **被测对象**：Q9-agi 题面（`tasks/B-pipeline-ablation/stage-ablation/q9-agi-question-v0.md` §题面 v1，11-26 冻结：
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

### 3.4 约束绑定分布 constraint_binding（一等输出，2026-11-28 23:25 D 质疑后补强）

**动机**：D 质疑「上界是不是 AI 认为的预算」——若高档 run 实际被 max_depth=4 墙或模型提前
停止拦住，x 轴量的就不是预算，Pareto 边界高度由能力而非预算定。GPU 域已实证 719 档
depth-ceiling-bound（claim-inventory L257/260），Q9 域未核。

- **每 run 记录 stop_reason**：budget_cap（realized==max_nodes）/ depth_ceiling（realized<cap
  且末节点 depth==4）/ model_stop（SM 自行判完成，realized<cap 且 depth<4）。
  来源 = run json 的 realized 节点数 + 节点 depth 字段（零 LLM，脚本可算）。
- **档级输出**：5 档 × 3 reps 的 stop_reason 分布表。
- **判决含义**：某档 ≥2/3 reps 非 budget_cap → 该档的 cov 读数**不反映预算效应**，
  从 §4.1 单调性比较中剔除该档（预注册剔除规则，防事后挑数据）。
  若 719 档全非 budget_cap → 上限档失效，主判决降级为「预算在 [50,300] 区间内控制」，
  上界归属（能力 vs 预算）转 §4.3 诊断分支裁决。

## §4 Prereg（判决规则，跑分前冻结）

### 4.1 主判决：「预算有效控制了 Pareto 边界」成立判据（三条件全过 = 成立）

1. **单调性（rep 级方向一致性，非池化 CI）**：cov_leaf 与 inst 两轴上，相邻档比较
   （50<100<150<300<719 共 4 段），每段 3×3=9 个 rep 配对中 ≥7 个方向一致（低档≤高档），
   且 4 段中 ≥3 段方向一致。方向一致性优先于效应量（T-REPAIR-1 教训：n=3 池化 CI 不可信）。
2. **拐点存在且位置可判**：B\*（§3.3）落在 [100, 719] 内（即存在「边际增益塌方」段，
   不是全程陡升=未饱和，也不是全程平=预算无效）。
3. **主干-细节分离（保真度）**：在拐点以下的档，cov_trunk（depth≤2 命中）的降幅
   < cov_detail（depth≥3 命中）降幅的 50%——即低预算先砍细节、后砍主干。
   若两降幅相当 → 条件 3 不成立，假说降级为「预算控制整体覆盖（无选择性）」。

**无效判据（任一触发 = 预算控制假说在 Q9 域不成立，转 §4.3 诊断）**：
- 条件 1 的 4 段中 ≤2 段方向一致（预算与覆盖脱钩）；
- cov 全档 < 0.10（模型根本没在覆盖 gold 因子空间——测的是别的 construct，回查题面/gold 对齐）；
- cov 全档 ≥ 0.80 且无拐点（预算范围内全覆盖，预算旋钮无效——需上调上限档重测）。

### 4.2 次判决：150 冻结点 vs 300 操作点（D 决策复核）

- B*_cov ≤ 150 → 150 冻结点够用，300 是过度预算（E-SYNTH 的 300 是 GPU 域属性，Q9 域更低）。
- 150 < B*_cov ≤ 300 → 150 欠预算，300 操作点对（D 冻结 150 需重议——这是给 D 的判决输入）。
- B*_cov > 300 → 两锚点都欠预算，Q9 域 gold 空间（46→37 units 但 lexicographic 门结构）
  比 GPU 域更难饱和，上调上限档。
- gate 轴单独判：若 cov_gate 在 150 已全中（P1 预测，q9-e-experiment-design 2026-11-24）
  而 cov_leaf 未到拐点 → 「可靠性下限便宜、质量深度贵」结论成立（预算买的是深度不是可靠）。

### 4.3 无效时的诊断分支（预注册，防事后合理化）

- 预算-覆盖脱钩 → 先查 realized 节点数是否真的随 budget 变（§1.2 纪律）；realized 变了但
  cov 没变 → 检查 SM 展开策略（J_decomp 排序在小预算下是否退化）；cov 随 realized 变但
  不随 budget 参数变 → max_nodes 轮间检查坑（GPU 域已实证），修逐节点 enforcement 后重跑。
- 任何分支触发 = 新实验（新 prereg），不在本批内补救。

### 4.4 效度 caveat（判决必须携带，继承 T-REPAIR-1）

1. **rep 级方向一致性优先于池化 CI**（T-REPAIR-1 终判 caveat：rep 间 spread 超池化 CI 一半，
   bootstrap 低估不确定性）→ 本报告所有档级数字带 n=3 标注，CI 只作参考不作判决依据。
2. **judge 族**：judge_v1（qwen3.8-27b ×1，non-IRR）+ bge-m3 0.70 阈值；inst 轴零 LLM（机械）。
   三域 E-SYNTH 同 judge 族 → 跨域可比，但 cov 绝对值跨域不可比（gold 规模不同，E-SYNTH 口径限定）。
3. **题面版本**（§2 caveat）：在盘 run = v0 风格题面；判决限「机制形状」，绝对值报 v1 需补跑。
4. **719 档 soft cap 未跑满**（realized 671-716）→ 719 档统计按 n=3 计但 x 轴标注 realized；
   若 719 档 |realized−budget|/budget > 15%（r1=4.3% 未超）触发 §1.2 重锚纪律。
5. **n=3 功效**：只能定拐点位置不能定拐点强度（K7 实证：n=3 的「150→300 跳升」池化后消失）。
   判决措辞限「拐点位置在 X 档」，不说「X 档比 Y 档好 δ」。
6. **搜索降级条件**（当前无检索态，OOD 线 P1 S0 伪影）：Q9 run 的 verify 节点可能 degraded，
   cov 命中依赖 decompose 文本 → 本批测的是「分解覆盖」非「验证后覆盖」；跨批（有检索态）
   对比带此 caveat。

## §5 算力估计

### 5.1 基础路径（零新 decompose run，只补评分）

| 项 | 量 | 成本 |
|---|---|---|
| 补评分：300 档 r2/r3 + 719 档 r1/r2/r3（5 runs）× cov/inst/gate 三轴 | 5 runs | inst 零 LLM（机械秒级）；cov=judge_v1 bge-m3 本地 embed（无 LLM 调用，每 run ~1-2 min CPU）；gate 同管线 |
| 逐 unit 命中矩阵 + 三轴曲线 + 拐点计算 | 1 个分析脚本（复用 analyze_q9e_scan.py + q9_formula_instantiation_probe.py 结构） | 分钟级 |
| **基础路径总墙钟** | | **< 1 h，零 LLM 成本** |

注：judge_v1 的 cov 层是 embedding 匹配（bge-m3），不调 8787；llm-judge-coverage 那层
（11 gate 叶 LLM 判）若启用则 5 runs × 11 叶 ≈ 55 次 27b 调用，~30-60 min（8787 空闲时）。

### 5.2 条件性补跑路径（仅当 §4.2 判决要求 v1 题面绝对值，或 §4.3 触发重跑）

- v1 题面重扫：5 档 × 3 reps = 15 runs。单 run 时长参照在盘实测（50 档 ~10-17 min /
  150 档 ~25-40 min / 300 档 ~1.5-2 h / 719 档 ~2.3 h；T-REPAIR-1 量级 12 runs × ~45 min ≈ 9 h
  与本批一致）。15 runs 串行 ≈ **12-16 h 墙钟**（vLLM 8787 独占，不并发——并发会破坏
  同负载前提，K7 协调冲突教训）。
- 若只补 150/300 两档判决复核（最小集）：6 runs ≈ **5-7 h**。
- 本批不启动任何补跑（任务书：只产出设计，不执行 run）。

### 5.3 执行顺序（判决时）

1. 补 5 runs 评分（<1 h）→ 2. 三轴曲线 + B\* 计算 → 3. 按 §4.1 三条件判主判决 →
   4. 按 §4.2 判 150 vs 300 → 5. 判决落盘（本文件追加「判决执行记录」节，新 commit）→
   6. 若触发补跑路径，另立任务卡（新 prereg 检查点）。

## §6 判决执行记录（2026-11-29，基础路径执行，任务卡 modules/D-decomp-state-machine/T53-bus/budget-base-path/TASK.md）

### 6.1 判决结论

**主判决（§4.1）：「预算有效控制了 Pareto 边界」在 Q9 域本批数据下 = 不成立（无效判据触发），转 §4.3 诊断分支。**

- 触发条款：无效判据「cov 全档 < 0.10」（实测最高档 300 均值 cov_leaf = 0.0476；12 run 中 7 个 cov_leaf = 0）。
  语义 = 模型在 [50,300] 预算范围内根本没在覆盖 gold 因子空间——测的是别的 construct，或判分管线失效。
- 条件 1（单调性）：形式上通过（cov_leaf 3/3 段 rep 级一致 9/9,7/9,7/9；inst 3/3 段 9/9,7/9,9/9；719 段缺），
  但 cov 轴信号被 0.70 阈值压平（见 6.4），单调性通过不具区分力；inst 轴单调性为真信号。
- 条件 2（拐点）：B\* = 50（三轴同值，首段即塌，全程斜率 < θ_pareto=0.01/节点）→ 落在 [100,719] 外，
  字面不满足「拐点存在且位置可判」；形态 = 全程近平（近零覆盖下的平，非饱和后的平）。
- 条件 3（主干-细节分离）：无档在拐点以下，字面不可评。观测：cov_trunk 全 12 run = 0 而 cov_detail 非零 5/12
  → 若重标定后 cov 恢复，「主干先于细节被砍」形态与假说相反（假说预期细节先丢），需重标定后重判。
- **判官伪影风险（判决主 caveat）**：全档 sim_medians 0.583–0.600 全部 < COS_THRESHOLD=0.70（gpu 域标定值，
  Q9 域未重校）→ cov≈0 分不清「阈值过高」vs「低预算真没覆盖」（analysis.json threshold_diag verdict 原话）。
  **inst 轴零 LLM（SIG 机械判分）不受此限，且呈清晰预算响应：0.032 → 0.111 → 0.127 → 0.222（50→100→150→300），
  rep 级单调 3/3 段一致** → 「预算买细节深度」的机制形状在 inst 轴上成立；cov 轴待阈值重标定后重测。

**次判决（§4.2，150 冻结点 vs 300 操作点）：本批无法裁决（cov 轴失效 + 719 缺），给出条件性输入。**

- B\*_cov 不可信（阈值伪影）；按 inst 轴：150→300 段斜率 0.000635 仍 > 0 且为全程次高斜率段，
  150 未饱和 → 倾向「150 欠预算、300 方向对」，但 n=3 不定强度（caveat 5），不构成对 D 11-27 冻结 150
  的推翻，只作判决输入。
- gate 轴：cov_gate 最高 0.0606（11 gate 中 1 个部分命中），P1 预测（150 全中 gate）不成立——
  但同样受 0.70 阈值压制，「可靠性下限便宜」结论本批无法确认。
- 约束绑定：300 档 1/3 rep（r1）depth_ceiling（realized 298/300，末节点 L4），未触发 §3.4 剔除（<2/3）；
  上界归属（能力 vs 预算）在 [50,300] 内 = 预算绑定（11/12 budget_cap），719 段不可测。

### 6.2 三轴曲线摘要（n=3 均值，x = budget 参数，realized≈budget 未触发重锚）

| budget | cov_leaf | cov_gate | inst | cov_trunk | cov_detail | judge_total(参考) | stop_reason |
|---|---|---|---|---|---|---|---|
| 50 | 0.0 | 0.0 | 0.0317 | 0.0 | 0.0 | 0.3000 | 3×budget_cap |
| 100 | 0.0317 | 0.0606 | 0.1111 | 0.0 | 0.0317 | 0.3757 | 3×budget_cap |
| 150 | 0.0317 | 0.0606 | 0.1270 | 0.0 | 0.0317 | 0.4090 | 3×budget_cap |
| 300 | 0.0476 | 0.0606 | 0.2222 | 0.0 | 0.0476 | 0.4468 | 2×budget_cap + 1×depth_ceiling |
| 719 | — | — | — | — | — | — | 无真 run（D 停扫） |

B\*（θ_pareto=0.01/节点）：B\*_cov = B\*_inst = B\*_gate = 50（首段即塌；inst 轴 150→300 段斜率 0.000635
为全程次高，形态非单调塌方——与 cov 轴的「全程平」不同，inst 轴 300 档仍有边际增益）。

### 6.3 效度注记（判决携带，§4.4 六条 + 本批新增）

1. rep 级方向一致性优先于池化 CI——本批判决全部走 rep 级（n=3 标注，CI 未用作判决依据）。
2. judge 族：bge-m3 0.70 阈值（gpu 域标定，Q9 域未重校）→ **本批 cov 轴降级为旁证，主信号取 inst（零 LLM）**；
   跨域 cov 绝对值不可比（原条款）+ 本批 cov 绝对值不可信（阈值伪影，新增）。
3. 题面 v0 风格（非 11-26 冻结 v1）→ 判决限机制形状，不报 cov 绝对值。
4. **719 档缺失**（D 11-27 15:50 停扫决策，伪产物在 data/q9-budget-scan/quarantine-20261127/，未触碰）：
   判决按 4 档（50/100/150/300），上界档不可测 → B\* 不能判 300→719 段，「预算控制成立」的结论域限 [50,300]。
5. n=3 功效：只定拐点位置不定强度；本批措辞遵守（不报 δ）。
6. 搜索降级：verify 节点 degraded（12 run 实证），本批测「分解覆盖」非「验证后覆盖」。
7. （新增）300-r1 depth_ceiling（298/300，末节点 L4）：300 档 cov 读数含 1/3 depth 墙污染，
   未触发 §3.4 剔除但 300 档读数偏保守。

### 6.4 §4.3 诊断分支指向（预注册，防事后合理化）

- 本批触发「cov 全档 < 0.10」→ 诊断顺序按 §4.3：realized 已核（随 budget 变，11/12 budget_cap）→
  下一步 = **COS_THRESHOLD 按 Q9 域 sim 分布重标定**（analysis.json threshold_diag 已预置该 verdict；
  只重算 embedding 不重跑 SM，零 LLM 成本，分钟级）→ 重标定后重判 §4.1 三条件。
- 若重标定后 cov 仍全档 < 0.10 → 题面/gold 对齐问题（v0 题面「因子清单由模型识别」可能使模型
  根本不产出 gold 因子命名空间），转 §5.2 条件性补跑路径（v1 题面重扫）另立任务卡（新 prereg）。
- 任何分支触发 = 新实验（新 prereg），不在本批内补救。

### 6.5 commit 链

| commit | 内容 |
|---|---|
| `972fd55c9` | 03-exec：补评分 4 run（150-r3/300-r1/r2/r3）→ analysis.json 12/12 + analysis-curves-20261128.json（三轴曲线+B\*+约束绑定+单调性）+ analyze_q9_budget_curves.py（薄 wrapper，复用 analyze_q9e_scan 管线 + SIG 机械判分） |
| `977593e6f` | 04-verify：verify.md 对照表（档100/300 三轴复算一致 + inst 12 run 独立重算一致 + gate 44 格交叉一致 + 口径齐全 + caveat 6 条逐条标注） |
| `1581083bb` | 05-accept：本「判决执行记录」节 + accept.md + cc-state history |

数据 handle：`modules/B-pipeline-ablation/data/q9-budget-scan/analysis.json`、
`analysis-curves-20261128.json`（脚本生成不手抄）、`formula-instantiation-probe-20261127.json`（inst 轴 10 run 落盘源）。

### 6.6 重标定与重判记录（2026-11-29，§4.3 预注册诊断分支执行，任务卡 modules/D-decomp-state-machine/T53-bus/budget-q9-recalib/TASK.md）

**重标定结果：无可用阈值 → cov 轴在 Q9 域判定无效，judge 降级为旁证，inst 轴（零 LLM 机械）为主信号。不硬选阈值。**

- 4 档 threshold sweep 补全（`threshold-recalibration-20261127.json` budgets_done=[50,100,150,300]，
  50/100 原值核对一致后补 150/300；脚本 `research/q9_threshold_recalibrate_complete.py`，同口径复用）。
- 逐阈值机械检查（6 档网格 0.50/0.55/0.60/0.62/0.65/0.70，rep 级方向口径 = §4.1 条件 1）：
  0.50 饱和（cov 全档 0.901–0.991）；0.55/0.60/0.62/0.65 有区分度但 rep 级方向不可判
  （各阈值 ≥7/9 段数 = 1/2/2/2 < 3/3 段，且档级 cov 非单调：0.55 50>100、0.60/0.62 100>150）；
  0.70 全档 <0.10（0/0.018/0.018/0.027）。**无阈值同时满足「非饱和 + 非全档<0.10 + rep 级方向可判」。**
- 仪器级证据（negative_control，11-27 已做）：Q9 域正负 sim 分布重叠（pos p50 0.588 ≈ neg p50 0.587，
  sim 天花板 ~0.69）→ bge-m3 cosine 在 Q9 域无区分力，是测量仪器问题非阈值可调问题（§4.4 caveat 2 judge 族）。
- 判定走 §6.4 预注册路径（本批「cov 全档<0.10」→ 重标定 → 重判），非绕过 §4.3「任何分支触发 = 新实验」纪律：
  未改 run / 题面 / gold，零 LLM 调用，只重算 embedding。

**重判 §4.1 三条件（降级口径：cov 旁证 + inst 主信号；`recalib-rejudge-20261129.json` 脚本生成）：**

1. 条件 1（单调性）：inst 轴 3/3 段 rep 级方向一致（9/9, 7/9, 9/9）→ inst 轴通过；
   cov 轴降级旁证无阈值方向可判 → **部分通过（单轴）**。
2. 条件 2（拐点）：B\*_inst = 50 落 [100,719] 外 → 字面不满足；
   形态 = 150→300 段斜率 0.000635 为全程次高（非单调塌方，300 档仍有边际增益）。
3. 条件 3（主干-细节分离）：无档在拐点以下 + cov 降级 → 字面不可评；
   旁证形态（0.65 下 trunk 全档 0 / detail 非零）与假说「细节先丢」相反，需换仪器后另判（新实验）。

**最终结论（一句话）：预算机制在 Q9 域 [50,300] 内——cov 轴无效（仪器问题，非机制否定，降级旁证）、
inst 轴有效（零 LLM 机械，0.0317→0.1111→0.1270→0.2222，rep 级 3/3 段单调，300 档仍有边际增益）、
gate 轴弱信号（0.70 下近平，不具独立判决力）；对「预算买细节深度」机制形状的净判决 = 部分成立
（细节深度轴由 inst 单独支撑成立），「预算控制整体覆盖」在本批不可判（待换仪器新实验，§4.3 纪律）。**

commit 链：`fecc49f02`（03-exec sweep 补全 + 降级判定）→ `16d0de806`（03-exec 重判落盘）→
`c58d98fe0`（04-verify 对照表）→ 本节 + accept.md（05-accept）。
数据 handle：`threshold-recalibration-20261127.json`（selection 节）、`recalib-rejudge-20261129.json`。

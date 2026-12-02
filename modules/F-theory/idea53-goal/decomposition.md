# TASK-IDEA53 分解树 v2（1-loop 01 · goal: idea53-cross-gradient）

> 2026-11-24 v2 · **D 纠正转向**：信息增益 = 纯理论计算（硬件 spec + 工作负载假设 → 闭式条件互信息），
> 不是对 27b 推理树文本的经验统计。v1 的 judge 标注路线（27b 标 27b，循环性嫌疑）全部作废。
> 本文件 = 分解树 + 正交性核对 + 缺口 + 任务表。
> 预注册锚：GOAL.md §0.5 转向 commit（理论计算设计，早于 idea53-theory.json 产出）。

## 1. 分解树（S1-S5 正交子项）

| 子项 | 一句话问题 | 落地答案 | conf |
|---|---|---|---|
| S1 因子树+输入 | 树长什么样、输入是什么？ | 瓶颈因子分解树 L1 资源类型（带宽/算力/容量/标量）→ L2 精度混合（FP4/FP16 占比）→ L3 微架构组件（CUDA 核/发射/标量单元/带宽）→ L4 具体机制（issue rate/decode width/标量累积）。输入=GPU spec 表（5090/T5000/4090/A100/RTX Spark，pfb/modules/D-decomp-state-machine/research/gpu-hardware-candidates-20261124.md）+ 工作负载假设（FP16 占比/标量占比） | 0.8 |
| S2 信息增益计算 | 每节点增益怎么算？ | 瓶颈判断 B（瓶颈类型+占比）的分布，已知节点 k 对应参数 vs 未知，H 之差 = I(B; node_k \| 前序节点)。闭式，纯数学，不跑实验 | 0.9 |
| S3 对照臂 | 怎么排除平凡解释？ | ①参数置换（spec 数字随机打乱，增益应→0）②占位硬件（无差异 spec，增益应→0）③层内类型对照（同层判断型 vs 枚举型节点增益比较） | 0.8 |
| S4 生死线判定 | claim 成不成立？ | 深层（L3/L4 微架构级）每节点信息增益 > 浅层（L1/L2 枚举级），跨 ≥3 硬件一致 → 成立；不成立 → 负结果记录 | 0.9（判据已预注册） |
| S5 投稿策略 | 发哪、概率多少？ | arena 第五轮回执 @ 7dae6431a（双轨 NeurIPS'27 E&D + ICML'27 workshop） | done |

## 2. 正交性核对

- S1→S2 单向依赖（树+spec 是计算的输入），S3 依赖 S2（对照臂算同一组增益），S4 依赖 S2+S3，S5 独立并行（已 done）
- 两两输入/输出无重叠：S1 出树+spec、S2 出增益值、S3 出对照臂、S4 出判定、S5 出 venue
- 时间轴：S1→S2→S3→S4 串行；S5 已完成

## 3. 缺口标注

- S1：工作负载假设（FP16 占比/标量占比）取值依据需标注（D 给的例子：T5000 70/30 和 50/50；5090 标量 40%）[待核验：是否足够覆盖]
- S2：B（瓶颈判断）的取值空间定义需固定（瓶颈类型 × 占比区间），否则 H 算不出 [待核验]
- S4：held-out 硬件（RTX Spark？A100？）预注册，防 HARKing
- 旧路线遗留：27b 推理树数据（rep-scan/t53b/stage-ablation）降级为可选 held-out 验证源，不进主 claim

## 4. 任务表（机器可查验收 + 耗时）

| 步骤 | 执行 | 验收（机器可查） | 耗时 | 状态 |
|---|---|---|---|---|
| T1 因子树+spec+负载假设 | Lead 写脚本 | idea53-theory-flip.py：surface/deep 判断 + 4 硬件 spec + workload 先验 | ~20min | ✅ done |
| T2 信息增益计算 | Lead 跑脚本 | idea53-theory-flip.json：每硬件 flip+shift + **复现 D 三例**（全 match=True） | ~30min | ✅ done |
| T3 对照臂 | 同上 | 同上文件 control_flat：rate 全等→修正=0.0000（解转发平凡性） | ~10min | ✅ done |
| T4 生死线判定 | Lead | 主 claim 成立（浅层 43-56% 判错+flat=0）；次级单调假设部分（A100>5090）→ idea53-theory-flip.md | ~5min | ✅ done |
| T5 venue 决策 | arena 第五轮 | result.md 追加4 @ 7dae6431a | ~30min | ✅ done |
| T6 短文大纲/负结果 | 按 T4 分支 | outline.md（claim=surface-vs-deep 修正量+flat 对照+三例复现+3 对照臂+防御段） | ~1h | ✅ done @ ed2afce5e |
| T7 预注册合规检查 | Lead | GOAL.md §0.5 commit(eb1b0598c 17:39) < 数据产出(718394ece 18:06)，git log 可查 | ~2min | ✅ done |
| T8 形式 MI 补强 | Lead 写脚本 | idea53-theory-mi.json：H(D\|S)=0.71-0.77 bits 深层独有信息，flat 对照=0.0（形式化解转发平凡性） | ~30min | ✅ done @ 85a6b6c65 |

**T1-T8 全完成**。核心交付：surface-vs-deep 修正量（flip/shift）+ 严格 MI（H(D|S)）+ 负对照归零 + D 三例复现 + 短文大纲 + 预注册合规。

## 5. v2 升级：电阻瓶颈树（D 2026-11-24 方法论纠正，预注册）

**动机**：v1 是扁平一层（4 组件直接 sum，瓶颈=argmax），"deep" 只是参数层面（真实 rate vs rate=1），不是结构层面。claim 讲"深层节点的贡献"，模型必须有结构深度。v2 = 两三层电阻瓶颈树。

**树结构（3 层，预注册固定）**：
- L0 根：wall-clock T
- L1：3 个 phase，**串联**（T = Σ T_p，类比串联电阻）
  - P_compute（张量计算阶段）、P_memory（访存阶段）、P_scalar（标量/控制阶段）
- L2：phase 内资源，**并联**（T_p = max_j t_j，类比并联限流）
  - P_compute: {fp4, fp16}；P_memory: {bw}；P_scalar: {scalar}
- 叶子：t_j = f_j / rate_j（f_j = 该资源工作量，rate_j = 硬件速率）
- 瓶颈 = argmax 叶子（wall-clock 占比最大者）

**浅层 vs 深层**：浅层 rate_j ≡ 1（假设等速）；深层 rate_j = 真实 spec（复用 v1 spec 表 4 卡）。

**度量（与 v1 同口径可比）**：flip_rate（浅层瓶颈≠深层瓶颈比例）、time_shift（|deep_share − shallow_share| 均值）、H(D|S)（严格 MI，D=深层瓶颈，S=浅层瓶颈）。

**对照臂（预注册）**：
1. flat：rate 全相等 → 修正必须 = 0（模型正确性）
2. 参数置换：rate 向量随机置换 → 修正跟随 rate 内容，不跟随结构标签
3. **v1 扁平对照（结构必要性检验，奥卡姆）**：v1 = 单层全串联（T=Σt，瓶颈=argmax）；v2 = 两层串并联混合（compute 相内 max）。对比两者修正量：显著不同 → 树结构必要（claim 升级）；基本相同 → v1 够用（保留 v1，v2 作 robustness）

**生死线（预注册，数据产出前固定）**：
- 深层叶子修正显著 > 0：flip > 0.3 且 shift > 0.1（v1 实测 0.43-0.56 / 0.17-0.23，阈值取 v1 下沿一半）
- 跨 ≥3 硬件一致
- flat = 0
- v1/v2 对比出结论（必要 or 冗余，两者都接受，不许 cherry-pick）

**输入**：硬件 spec 复用 v1（4090/A100/5090/T5000）；workload 先验：phase 份额 f_p ~ Dirichlet(α=1)（均匀），phase 内资源份额 ~ Dirichlet(α=1)。N=40000 闭式采样。

> **状态对账（2026-11-24）**：树推广实际经 2×2 支/段路线实现（commits `9f482c999` 模型 + `f80c58337` 并进 paper §4.5，四格列联表+段级精确复现1D+flat归零）；本节的 3 层 phase×resource 预注册是更深的下一步设计、非当前 paper 所用。

| 步骤 | 执行 | 验收（机器可查） | 状态 |
|---|---|---|---|
| T9 v2 树模型实现 | subagent | idea53-tree-v2.py：3 层树 + 串联 sum/并联 max + 4 硬件 + flat + 置换 + v1 对照，全闭式 | ✅ 经 2×2 路线完成（QQ 会话，9f482c999） |
| T10 v2 结果+生死线 | subagent 跑 + Lead 复核 | idea53-tree-v2.json：flip/shift/H(D|S) per 硬件 + flat=0 + v1/v2 对比表；生死线判定写入 idea53-tree-v2.md | ✅ 经 2×2 路线完成（QQ 会话，f80c58337 并进 paper §4.5） |
| T11 paper 升级决策 | Lead | 若 v2 成立且结构必要 → paper.md 方法节升级（v1 降为特例对照臂）；若 v2≈v1 → paper 不动，v2 进 robustness 附录 | ✅ 本措辞修复即 T11 的 paper 升级动作（mild-vs-extreme 分组口径，2026-11-24） |

## 6. 与 #10 的关系

- #53 成立 → 反哺 #10 analysis 章节（因子树信息增益 = #10 的"瓶颈定位模块"）
- #53 不成立 → 负结果进 #10 limitation
- 两 goal 不互斥

## 7. 推广调研（2026-11-25 D 指令：新中文版更形式化/general，查信息/公式/物理早有相关设想吗）

> 触发：D 在 manuscript-scoped/ 下做了新中文版 paper-zh-additive-tree.md（P1-P3 命题式），
> 提出 4 个推广方向，要求先查"信息/公式/物理方面是不是早就有相关设想"。
> 数学骨架（调研锚点）：加性树 log t_i = log f_i - α·log rate_i（对数空间加法）→ 对角弹性
> ∂log t_i/∂log rate_k = -α·1[i=k] → P1 翻转闭式 Φ(-m/(ασ√2)) + P3 级数
> I₂=½(αβσ)²(1-EΣp²)（Fisher 形式）+ P2 三口径分离（翻转率/信息量/修正）。

### 分解树（正交子项）
- G1 拓扑推广：树之外的结构（DAG/网络/串并联混合/超图）上"节点打分"有没有现成理论
  - 缺口：非加性（网络有交叉项）时对角弹性破坏 → 闭式还活着吗？新稿自己承认这是边界
  - 候选线索 [待核验]：电路理论（Kirchhoff/有效电阻）、tensor network、可靠性理论（series-parallel network reliability）
- G2 公式推广：更复杂结构的解析公式从哪来
  - 缺口：max（瓶颈）+ sum（串联）混合 = max-plus 代数？softmax(β·log t) = 配分函数？
  - 候选线索 [待核验]：tropical geometry、统计力学（Z=Σexp(-βE), β→∞=ground state）、Jaynes 最大熵
- G3 拓扑↔公式对应：两端互推哪端快
  - 缺口：有没有"图结构 ↔ 代数结构"的成熟对应（谱图理论：有效电阻↔commute time↔Laplacian 伪逆是已知的）
  - 候选线索 [待核验]：spectral graph theory、RG 重整化（层级粗粒化）、MDL/Kolmogorov
- G4 物理应用→加速 judge（有效预言）：闭式判据能否预言"哪些判断会在扰动下翻转"，
  只让边界案例过 LLM judge，其余机械预言
  - 缺口：与主线 research-agi-budget（预算控制）+ 机械 judge 支线（变量代入）的接口
  - 候选线索 [待核验]：微扰论/线性响应（Fisher 信息=静态磁化率）、绝热定理
- G5 撞车分层判定（collision-research 方法论）：
  - 宽主题层（扰动论/信息增益）= 老 [预期]
  - 理论层（加性树上翻转闭式+级数信息增益）= ? [待核验]
  - 经验交集层（GPU 瓶颈分解树评分+精确零负控制+预注册）= ? [待核验]
  - 概念级验证：找 1-2 篇概念最近的论文读全文 grep 特征词（additive tree / flip probability / Fisher / partition function + bottleneck）

### 任务表
| 任务 | 内容 | 执行者 | 状态 | 验收 |
|---|---|---|---|---|
| G1-G5 调研 | 四象限搜索+概念级验证+分层 verdict | sub | 派发中 | pfb/research/idea53-generalization-survey-20261125.md |
| G4 接口设计 | judge 加速与主线接口（依赖 G1-G3 结论） | Lead | 待调研 | 接口草案落盘 |

### 留空（不编）
- 各候选线索是否真有对应理论/论文 = [待核验]，全部交给 G1-G5
- 新稿 P1/P3 闭式在文献中是否已有 = [待核验]（G5 理论层）

### G2 范围扩展（D 2026-11-25 修正）
D 直觉："他们没涉及更复杂的乘性结构？也没有涉及更现代的例如场论啊或者更多的结构"
- G2a 乘性结构：product-form（排队论 Jackson 网络）/ 级联延迟扰动 / 乘法噪声翻转 [待核验]
- G2b 场论/RG：Wilson RG 层级粗粒化 vs 树逐层条件化 / lattice field theory / tensor network [待核验]
- G5 理论层 verdict 拆三层：加性/乘性/场论 分开判
- 已 steer 进在途调研 sub (deleg_5cd014f9)

### G6 候选方向（未立项，D 2026-11-25 提问"如果能成为理论的标准指导性 SOP，AI 可不可以代替大部分理论劳动"）
条件链（Lead 判断，待调研回来对齐）：
1. 理论写成机械可验形式（变量代入/Lean 支线，在跑）
2. 结构空间可枚举+可评分（idea53 评分基础 = 拼图 1）
3. 假设→验证循环自动（ARIS 状态机+批判 = 拼图 2，C1-C4 已验证机制层）
三拼图独立推进但指向同一汇合点。D 的"乘性/场论"直觉 = 结构空间比加性树大得多 → 评分基础的适用范围决定替代范围。

### G7 讲解 note（已交付 2026-11-25）
- pfb/modules/F-theory/idea53-goal/idea53-study-note-20261125.md（D 要求：学习+计算以找现有成果未覆盖处）
- §2 文献地图待调研 sub (deleg_5cd014f9) 回来回填；§3 发表清单已填

### G8 推广纲领（D 2026-11-25 五点，未立项，候选方向）
- 轴A 拓扑：treewidth 1（树，BP/DP 精确）→ tw=2 toy → 一般图（近似，指数代价）
- 轴B 耦合：对角（现稿）→ 非对角（传播矩阵/transfer matrix?）；乘性 product-form 仍对角（D①）
- 轴C 尺度：有限树→层级→连续（Wilson RG / 能量景观 / EBM / IB，D②④）
- 认识论：判断=SOP 化搜索经验，残余=第一先验=D 直觉（D③）
- 算法：判断=树上 BP/DP=显式最优流程，可审计（D⑤）
- 关键开放问题：IB 相变 = β→∞ 级数失效？（两个"相变"是否同一物）

### G1-G5 调研完成（2026-11-25, deleg_5cd014f9, Lead 已验收）
- 产出: pfb/research/idea53-generalization-survey-20261125.md (172行, 8节, 84组查询, 42 abs验证, 4篇全文grep)
- Lead 验收: commit链只动本文件; 0708.1718/2509.01424 abs抽核为真
- 核心结论: 宽主题层=有(预期老) / 理论层加性组合=空白(0.75) / 乘性弹性=有(0708.1718)·乘性翻转=空白 / 场论层级语义=有(2509.01424)·场节点分数=空白 / 经验交集层=空白(0.8) / 闭式分流判据=空白(0.8)
- 定位: P1/P3=加性代数首个完整闭式包, 与0708.1718互为代数对偶; related work必引2509.01424+1902.01235
- 遗留[待核验]: OpenReview "Flip Probability Scores"(nuezWeGYKN, 403需人工点开); Whittle 1980书目
- 讲解note已回填: idea53-study-note-20261125.md §2/§4

### §2.5 补查完成（2026-11-25, deleg_99b709d8, Lead 已验收）
- 产出: pfb/research/idea53-phase-transition-followup-20261125.md (101行, 16组查询, 14 abs验证, 2 Crossref)
- Lead 验收: commit链只动本文件; 2001.01878/2111.15527/1506.02615 abs抽核为真
- 核心结论: 两相变=同一数学家族非同一物(0.75, IB有dI(Y;Z)/dβ跳跃, 新稿无精确量跳跃); EBM framing可用但树载体无先例(0.7); NN landscape层级=涌现vs设计互补(0.7)
- 论文定位: related work引2001.01878/1907.07331划界一句; EBM仅解读层; landscape作outlook
- 勘误: dispatch context的1506.02615凭记忆给错(实为宇宙学论文), sub abs验证抓出→Saxe ICLR 2018 (DOI 10.1088/1742-5468/ab3985)
- 遗留[待核验]: Tishby 1999/2000×2 + LeCun 2006 书目 (Crossref未命中, 存在性有旁证)

### G9 related work 写入完成（2026-11-25, deleg_be176989, Lead 已验收）
- 产出: paper-zh-additive-tree.md/.tex §7 扩写为「相关工作与定位」(7.0-7.5) + abstract 定位叙事
- Lead 验收: 3 commit 只动目标文件; 16/16 引用 ID 双文件命中; xelatex 双pass 9页PDF无error
- 结构: 7.1 组合结构扰动理论(0708.1718对偶/2509.01424最近邻/2107.13333+1202.6457背书) / 7.2 IB划界3句 / 7.3 鲁棒性证书+judge分流(1902.01235+2611.08035+撞车核查) / 7.4 EBM解读层+landscape outlook / 7.5 适用域划界(对角+树)
- 定位叙事: "组合结构扰动理论在加性代数上的第一个完整闭式包", 教科书成分明示不claim新意
- 遗留: 英文版 paper-en.md 未同步 (venue 轮若走英文需补); judge加速定量接口实验仍未做 (note §3.2-2)

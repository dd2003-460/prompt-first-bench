# pfb 研究线路总览（散点结论收拢）

> origin: ai · 2026-12-14 · 应 D 指令："根据研究线路归类并且在模块的根目录展示，有连接在相关节点标出，前人论文已有的标复现"
> 性质：纯索引+结论提炼，不搬原文；每条结论带证据指针（单元 report.md）+ conf；原文以 report.md 为准。
> 数据源：modules/*/ 全部 56 个单元 report.md 逐一读取（2026-12-14 会话）。

## 图例

- **[原创]** 本仓实验/推导产出，文献无同构
- **[复现]** 前人论文已有（标出处）；本仓价值=独立复现/边界刻画
- **[负结果]** 被证伪/无增益，价值=排除错误路径+导出设计规则
- **[进行中]** 有数据未收口
- **[缺口]** 关键数据未落盘（诚实标注，不编）
- 连接用 `⇄` 标跨模块同构/互证

---

## 线路 1 · 评估基建（A-eval-infra）

| 结论 | 标签 | 指针 |
|---|---|---|
| judge-v2 分辨率 7→245（35×），臂间效应量 Δ0.02-0.06→Δ0.30 | [原创] conf 高 | A/judge-v2/report.md |
| 软维度 κ≤0.04 根因=判据歧义非 judge 态度；**维度"硬"当且仅当判据可写成计数/匹配规则** | [原创] conf 高 | A/s10-rubric-hardening + A/judge-v2 |
| rubric v6 全量重判 440 节点：judge_error 类翻转率 69.4%（修复目标命中），rule_narrow 类 0%（无误伤） | [原创] conf 高 | A/mechanical-judgment/report.md |
| **同族 27B judge 对 26 份终稿全打 10/10（自偏好实证，零区分度）** ⇄ 线路 2 结论 1 | [原创] conf 0.8 | A/mechanical-judgment（T38 节） |
| S8B 两杠杆（persona/掩码重建）n=3 均无净正效应；persona=零效应+幻觉微升 ⇄ [复现] 2311.10054 | [负结果] conf 中 | A/s8-pilots/report.md |
| gap-to-gold 三洞：nat 域 3 个 gold 要点全灭（方向走错）vs soc 6/7 | [原创] conf 中 | A/s8-pilots |
| 端点可达性：mojeek/ddg 本机封死，bing 可用（gptr 臂 0 结果根因=网络层） | [原创] conf 高 | A/XREF-external-reference |
| 异族通道双阻塞（arena reCAPTCHA + 本地 GLM 死循环）→ 半异族 Qwen2.5-7B 仅方向参考 | [缺口] | A/t23-hetero-judge |

**线路 1 主线**：judge 从"软维度"硬化到"计数/匹配规则"，分辨率 35×；但**同族 judge 自偏好是所有下游结论的系统性降权源**（全仓 conf-0.1 降档规则的来源）。

---

## 线路 2 · 管线消融（B-pipeline-ablation）

| 结论 | 标签 | 指针 |
|---|---|---|
| **judge 依赖性=总线核心证据**：同一份 90-run 数据，同族 27B 判 H1 CONFIRMED(+0.129)，异族 GPT 判 REFUTED(-0.187)——符号翻转 ⇄ 线路 1 自偏好 | [原创] conf 0.85 | B/stage-ablation/report.md |
| H3 交叉验证增益两 judge 一致近零（+0.038/-0.006）= 最稳健阴性结果 | [负结果] conf 0.8 | B/stage-ablation |
| M1 事实准确率 0.60 = 27B 知识天花板（HBM/PCIe 细节系统性记错，prompt 工程不可解） | [原创] conf 0.7 | B/stage-ablation |
| **预算买体量不买质量**（cov 轴 ~300 节点饱和）⇄ 线路 5 C1 ⇄ 线路 8 粒度探针 | [原创] conf 0.7 | B/stage-ablation 结论 8 |
| MAGNET 伪影确诊修复（LIMIT=3 二元清零开关导致 cov 方向反转） | [原创] conf 高 | B/judge-v1 |
| 两类修复（fixA/fixB/组合）Q6 域均无净收益，baseline rework-as-is 已是局部最优；组合最差 | [负结果] conf 中 | B/t-repair1 |
| **矛盾驱动反馈在"人工埋雷"载体被证伪**：模型表内部自洽(0矛盾)但有结构性错误（漏乘因子/错算子），检测器静默 → 真实失败=结构缺席不是矛盾；**天然矛盾载体（标称 gap 题）是唯一活口** ⇄ 线路 7 触发层 | [负结果] conf 高（Lead 独立核验 md5） | B/contradiction-feedback/report.md |
| critic/reviewer 有效性边界=可定位+可执行+可检验错误的反馈；无外部反馈自我修正不改善（Huang et al. + Reflexion 无测试 0.52<0.60 两独立源） | **[复现]** conf 0.9 | B/t8-cluster 结论 6 |
| 评审偏差可伪造收益（位置/冗长/自偏好，Zheng 2023 + Wataoka 2024）→ 换序/盲评/独立核验必要 | **[复现]** conf 0.9 | B/t8-cluster 结论 7 |
| 阶段效应不均且非加性（PIVOT 消融 + Reflexion 表 3）→ 不能给每 prompt 独立分配固定份额 | **[复现]** conf 0.9（数值不可移植） | B/t8-cluster 结论 5 |
| freeze 效应任务类型依赖（开放域删 freeze 略高 Δ=-0.35 vs 规格密集域 Δ=+0.779）；长度混淆排除（B-none 0.0 vs sham 0.875）；cover 与 truth 独立维度 | [原创] conf 0.5（同源 judge 降档） | B/t8-cluster 结论 9-11 |
| 双判官分歧=J2 宽松版系统性偏松（fresh-context 重判 6/6 复现 0 分仲裁闭合） | [原创] conf 0.6 | B/t8-cluster 结论 12-13 |
| **分解循环结构上只能产一阶分解**；二阶量（端到端合成/弹性/排名）都得分解后显式补（T22+T24 同构）⇄ 线路 6 | [原创] conf 0.8 | B/tasks/report.md 结论 4 |
| T32 承重前提：judge=化简+代入主链成立（sympy 一手，c_pass 差 0.25%）；Piecewise 场景分支朴素代入返回 nan=坑 | [原创] conf 0.9 | B/tasks 结论 1 |
| idea2-resume：内容核心零漂移（122/122 逐字一致），时间节省 17.4% 不显著（混杂未除） | [原创] conf 高(漂移)/中(时间) | B/idea2-resume |

**线路 2 主线**：消融总线最大发现不是哪个 lever 有效，而是**测量仪器（judge）本身是第一个自变量**——同数据跨 judge 符号翻转。

---

## 线路 3 · 目标函数/Goodhart（C-objective-goodhart）

| 结论 | 标签 | 指针 |
|---|---|---|
| S_α 区分度主要来自 structural 项，redundancy 罚项几乎不起作用（5.5%）；真正防 v17 式爆炸的是 fanout cap=8 不是 β 罚项 | [原创] conf 高 | C/salpha-objective |
| v17 爆炸根因在设计不在数据：1930 节点/有效正交维度仅 6-8 个，99% 近义重复被弱去重放大 | [原创] conf 高 | C/salpha-objective |
| S(T)=Σn·ln(kₙ) 构造撞车扫描完成（结论先行式 prior-art）；组合+场景未见同构 | [原创] conf 中（arena 单通道） | C/salpha-objective 结论 3 |
| 三探针目标函数提取完成（#48 激活子图投影/OOD transfer/第三探针，各带四件套） | [原创] conf 高 | C/taste-boundary |
| MI 探针 n=5 结构性零功效（分箱=档的确定性函数，permutation p=1.0 恒等）——**探针设计功效自检先于跑实验** | [负结果→设计规则] conf 中 | C/taste-boundary 结论 2 |
| T-PR-15 text-objective goodhart 调研：53 篇引用文献全部核验（API 36+abs 17） | [原创] conf 高 | C/text-objective-goodhart |

---

## 线路 4 · 分解状态机（D-decomp-state-machine）

| 结论 | 标签 | 指针 |
|---|---|---|
| T53b 消融：formula 臂 nat depth p=0.008 / soc cov p=0.006 显著优，gpu 无差异（n 不足）；敏感性去极端轮次 Δ 不变 | [原创] conf 中高 | D/T53-bus/report.md |
| 判据必须用任务书原文口径（r7 自构造加严判据误判 FAIL 的教训） | [设计规则] conf 高 | D/T53-bus r7 节 |
| **27b 01 阶段覆盖 40-50% gold 叶子，题间稳定**（方差小=系统性上限非随机）；框定错位三题一致：gold 分解标量目标（成本因子），LLM 分解项目域（系统工程清单） | [原创] conf 0.75-0.8 | D/q-battery-gold-match |
| **"塞证据自己并"无效，"显式点名补"有效**（267→6330 字符但新概念不入因子树）→ 检索节点必须三段管线：检索→提取→点名补 | [原创] conf 0.8 | D/q-battery-gold-match 结论 4 |
| S5 > S1 > S0，memory hook +0.19（j=v3, n=15/臂）；跨 judge 谱系偏移 +0.06~+0.18=仪器差非模型差 | [原创] conf 0.7-0.85 | D/sm-bench |
| LG 状态机：环表达力成立（gate FAIL 回环真实转一圈）；跨进程 resume bug 确诊修复（MemorySaver→SqliteSaver）；回退边+MAX_ROLLBACKS=2 落地 | [原创] conf 0.85 | D/lg-pilot* 四单元 |
| 分解树 v2 完整性 PASS（7 正交子项、正交性量化表无 >50% 配对）；arena 撞车：五件套全有近邻但组合未见同构，可发表性 1（最高）；最难一击=正交性检查净增益的头对头实验 | [原创] conf 0.7-0.85 | D/10-decomposition |
| #53 负结果收编进 #10 当瓶颈定位/节点归因离线分析模块 | [负结果复用] conf 0.8 | D/10-decomposition 结论 3 |
| ⚠️ 分解树 v2 本体失踪（commit b8f7a3691 文件不在当前 tasks/），去向未查明 | [缺口] | D/10-decomposition 素材缺口 |

**线路 4 主线**：状态机引擎（LG 图+回退边+断点续）工程闭环；**方法层最大发现=框定错位**——模型答"系统工程清单"，gold 要"成本因子分解"。

---

## 线路 5 · AGI 预算论文（F-theory/agi-budget-paper + oood 判决）

| 结论 | 标签 | 指针 |
|---|---|---|
| **C1 预算买体量不买质量**：coverage 随预算升、质量轴不升；G6 截断对照 300 截 6.6k→cov 0.667→0.476 ⇄ 线路 2 结论 8 | [原创] conf 0.7 | F/agi-budget-paper C1 |
| **C2 长度伪影是判官特异**：同族 qwen 长度偏倚大，异族 gemini 截断对照 Δ=0 ⇄ 线路 1 自偏好 | [原创] conf 0.7 | F/agi-budget-paper C2 |
| **C3 质量轴不可测**（跨判官+跨 run 双重成立）：run 方差 ≥ 判官间噪声 ≥ 预算档差 → 只能 claim"噪声淹没信号"负结果 | [负结果] conf 0.8 | F/agi-budget-paper C3 |
| C4 预算=成本旋钮非质量旋钮；推荐工作点 budget=300 | [原创] conf 0.7 | F/agi-budget-paper C4 |
| **C5 域味该删**：S0_hw 0/37（域味在域内对 gold 覆盖零贡献），S1 +5.4pp 出带；核 general、config 层净值负 ⇄ 线路 8 | [原创] conf 0.7（n=1 rep 贴边出带，核心 claim=S0_hw=0/37 经人工抽查 8 条非误判） | F/agi-budget-paper C5 + G/oood-general-probe K4b |
| C6 仪器发现：Gemini 输入框 32000 字符硬上限，52k/47k prompt 静默截断 | [原创] conf 0.8 | F/agi-budget-paper C6 |
| 论文成品：~8-10 页正文已编译（paper.pdf 九节）；Related work 显式区分 Stackelberg 2606.23026（镜像命题"减 token 不掉质量"，无 gold 被动信号） | [进行中] | F/agi-budget-paper 论文成品节 |
| 诚实边界（写进 limitations）：单模型单 harness 单题为主；判官一致性 fair 级（QWK 0.365）→ 跨判官绝对分 claim 不成立；gold 树本身 AI 写 [待核验] | [原创] | F/agi-budget-paper 诚实边界节 |

**线路 5 主线**：负结果论文——预算-质量解耦 + 判官噪声淹没质量信号。这是目前**最接近可发表**的线。

---

## 线路 6 · idea53 树结构信息（F-theory/idea53-*）

| 结论 | 标签 | 指针 |
|---|---|---|
| toy 模型主 claim 成立（toy 内）：浅层枚举在 43-56% workload 上判错瓶颈类型（4 平台 flip 0.43-0.56）；占位硬件对照 flip=shift=0 恰好为零 → 深层信息=微架构 rate-ratio | [原创] conf 0.85-0.9 | F/idea53-theory |
| 闭式包络两轴泛化存活（nondiag/corrnoise 闭式 vs MC <2%）；电阻模型 2x2 分解成立 | [原创] conf 0.85 | F/idea53-theory 结论 4-5 |
| **⚠️ 经验 claim 被判死**：严格节点级 MI I(X;Y)≈0.0042 bits、L2 主导 63%、深层点增益为负；交叉梯度三源 I(L;C)=0.0b → "#53 深层贡献更大"不被支持。**调和读法：toy 证"给定 rate-ratio 信息，深层判断数学上承重"；经验证"LLM 树深层节点实际没携带该信息"——模型对 vs 系统没用，论文叙事须分清** | [负结果（核心张力）] conf 0.85 | F/idea53-theory 结论 6 |
| **树级 score=深度计数器**（同深度内零区分度，设计使然）；机械分 70 树 ∩ LLM judge 16 run=0，一致性当前不可测；论文 claim 全是硬件级量，不受影响 | [原创（仪器发现）] conf HIGH | F/idea53-tree-score |
| 数字独立复算 ALL_MATCH（flip/shift/H 全复现，4 平台 seed=42） | [原创] conf 高 | G/autoresearch-sm C3 |
| 单调性子假设被部分否定（A100>5090 打破严格单调）→ 措辞改"修正量与 rate-ratio 结构相关" | [原创] conf 0.85 | F/idea53-theory 结论 3 |

**线路 6 主线**：理论（toy）与经验（MI）的分裂是这条线的核心张力——**模型对但系统没用**。

---

## 线路 7 · 思考机制（G-think-mechanism）

| 结论 | 标签 | 指针 |
|---|---|---|
| **思考机制瓶颈在触发层，不在认知层/工具层**：模型知道该做（元层注入后能说出"测错了层"）+ 有能力做（给检索通道能做）+ 但不知道在什么信号下去做（tooltest 零 [SEARCH:] 行）。**落地=习惯×信息×触发，三者缺一** | [原创] conf 中高（M 线判决+红队三探针） | G/think-trigger/report.md |
| 维度级脚手架（A1）把 27b 从 4/8 推到 5-7/8；纯怀疑姿态（A2）不超基线 → "姿态"不够，需要维度脚手架 | [原创] conf 0.6（同族自评） | G/d-general-judgment |
| 域锚点+因果层指令纠正域偏移（flip 0/6→3/3），H1 成立；但 ε_pred 0/3 → **27b 机制深度上限=几何层，信息论洞察 prompt 不可达** | [原创] conf 0.85（H1）/ 负结果（ε_pred） | G/learn-to-think |
| 激活层（prompt）管"做不做"，验证层（judge）管"做多深"——分工被 E2 实证（OOD 后结构骨架全存活，退化在执行深度） | [原创] conf 中 | G/sci-capacity E2 |
| **完备性是布尔的，数值一致性是量值的**：完备性环 1 轮收敛（5→0），但最坏值重算 27b 自我纠错 10 次一度推出矛盾结论 → **数值一致性必须由外部重算裁决** ⇄ 线路 4 T32/T21 | [原创] conf 中 | G/sci-capacity T9 |
| 长注入 23496 字符在来源溯源任务显著崩坏（3.33 vs 短注入 10.00）；短注入总体最优（7.93 vs 6.62/6.60） | [原创] conf 0.4-0.5（n 小+同族） | G/rule-injection-bench |
| 咒语臂（H 线）：**优势是阶段相关的——判断/核验型是资产，生产/分解型是负债**；N16 终判不可整体等效（spell 0.60 < baseline 0.67 < bare 0.78） | [原创] conf 0.8 | H-spell-key/report.md |
| **规则埋在 prompt 里会被 LLM 在判断处选择性忽略，是可复现的系统病**（v3 机械闸：底座臂 3/3 误判 verified → 抽成 ValidityGate 后 3/3 正确 degraded）⇄ 线路 2 矛盾检测器静默 | [原创（设计规则）] conf 高（机械判据零 LLM） | H-spell-key v3 节 |
| 机械闸能判读不能提升；适用边界=规则能用确定性逻辑表达的子集 | [原创] conf 高 | H-spell-key Q3 |
| 基础设施三件套就位（θ 激活/漂移报警/Goal Contract）；judge 机械层过（有条件）：已知真值 10/10 全对、重判零漂移、25/44 中间态 | [原创] conf 中（同族自测） | G/autonomous-reliability |
| 漂移指标需三独立监控量（Hamming+FP/FN vs 标注+Calibration Error）——ChatGPT 环外交叉验证 | [原创（环外）] conf 中 | G/autonomous-reliability |
| 记忆写入裁决协议落地（27b 裁决五原则+冲突消解+lineage 日志）；唤醒接线通电（指纹含台账 sha）；arena 计划 PLAN.md 未交付 | [进行中] conf 0.7 | G/closed-loop-agent |
| 注入模板变体稳定识别前提矛盾（v6/v7 冲突任务上）——但 conf 0.4（log 摘录级，无评分表） | [进行中] conf 0.4 | G/landing-probe |

**线路 7 主线**：prompt 注入到头了（对象层无效/长注入崩坏/规则被选择性忽略）→ **下一步是 agent 循环里的触发器**（矛盾/卡住/信息缺口三信号，均可机械检测）。这条线与线路 2 矛盾线、H 线机械闸共同指向同一架构。

---

## 线路 8 · T0 硬件性价比（D/E 交叉 + E-sota-benchmark）

| 结论 | 标签 | 指针 |
|---|---|---|
| S5 目标函数闭环：敏感性 winner = 3090×4 NVFP4（$0.256/task）；prior-vs-real 10/39 变量偏差 17-49% | [进行中] conf 中 | E/gpu-gold-tree-completion 结论 4 |
| **MFU 4 因子乘法分解不成立**（量纲/分母不齐，L2 命中率不直接折损 FLOPs）→ 采纳 MFU=时间占比×kernel 级 FLOPs 效率（恒等 2 因子）+ 按 kernel 类型分层 ⇄ [复现] arXiv:2609.12923（该文批评 sm__throughput 当 occupancy 误用） | [原创+复现互证] conf 高（Perplexity+arXiv 双源） | E/gpu-gold-tree-completion 结论 1 |
| "统一区间"不存在 → 改条件化参考值（不同模型/batch/精度差异过大，硬凑会污染 gold 树） | [原创] conf 高 | E/gpu-gold-tree-completion 结论 2 |
| TCO 分解基本闭合（42.8%+49.3%+8.0%=100.1%）；缺运维/网络/软件项，份额待行业标准调研 | [进行中] conf 中 | E/gpu-gold-tree-completion 结论 3 |
| 本地 S5 管线 DRB 水位=0.0，病根=检索通道对中文题全盲 | [负结果→病根定位] conf 高 | E/drb-bench |
| 公开 SOTA 基线拿不到逐题口径（5/5 bench-level、0/5 question-level）→ 对标只能粗口径 | [负结果] conf 高（回执机器产物） | E/drb-bench 结论 2 |
| 粒度探针（机械密度统计）：三臂规格层密度实际很高（numunit 13.2/11.2/5.2 per 1k字）→ **真缺口不是"有无规格"而是"哪条规格"**（题特定 vs 域通用）；唯一系统性低密度维度=source（0.74/0.38/0.43 per 1k，三臂近零）→ **来源标注是真实系统性缺口** ⇄ 线路 5 C1 | [原创] conf 高（一手 json） | G/oood-general-probe 粒度探针节 |
| 预算买不到**题特定**规格的定向生成，通用规格密度随预算单调升（与"预算买体量"同构） | [原创] conf 高 | 同上 |

**线路 8 主线**：gold 树（T0）是测量对象，当前最硬的两个发现=**MFU 分解修正**（双源互证）+ **source 标注是三臂共同系统性缺口**。

---

## 线路 9 · 投稿/出版（F-theory/idea53-goal + E/paper-arxiv）

| 结论 | 标签 | 指针 |
|---|---|---|
| 顶会是 AI/CS 主出版渠道（CRA 2025 原文）；NeurIPS 强制到场，ICML 可 proceedings-only 省差旅 | [调研] conf 高（官方页） | F/idea53-goal §1 |
| 投稿/出版 0 元成立，但 waiver 只覆盖注册+住宿不覆盖差旅（NeurIPS/ICML 官方原文） | [调研] conf 高 | F/idea53-goal §1.3 |
| **主投 TMLR**（"technical correctness over subjective significance" 与"前置工作+不 overclaim"定位逐字对齐；0 版面费 rolling）；workshop 只投 non-archival（否则堵死 TMLR）；archival workshop 稿禁止原样扩投 | [决策] conf 高（政策原文） | F/idea53-goal §3 |
| 前置工作三态：arXiv 必须当 prior work 引用 / non-archival 可复用 / archival 禁止复用文字图结果 | [调研] conf 高 | F/idea53-goal §2 |
| workshop 草稿 v0.1 完成（数字已从本地工件核验）；arXiv 主稿走到材料打包阶段，提交回执未存档 | [进行中] conf 中 | A/workshop-publication + E/paper-arxiv |
| think-mechanism 论文：LaTeX 476 行编译过、6 条引用实查（抓到 1 条记忆伪造风险已换）、arena 判决=需修改后投；T4b pilot B 5/5 vs A 3/5（n=1 效力为零） | [进行中] conf 中 | G/think-mechanism-paper |

---

## 跨模块连接图（同构/互证簇）

**簇 ① judge 自偏好/同族偏差**（全仓最大系统性威胁）
A/mechanical-judgment（26/26 全 10/10）⇄ B/stage-ablation（同数据跨 judge 符号翻转）⇄ F/agi-budget C2（长度伪影判官特异）⇄ G/rule-injection（效度威胁节）⇄ G/autonomous-reliability（三监控量）
→ 设计规则：同族 judge 结论一律 conf-0.1 降档 + 异族复评是 publication 必要步骤

**簇 ② 预算买体量不买质量**
B/stage-ablation 结论 8（cov 300 饱和）⇄ F/agi-budget C1（截断对照）⇄ G/oood 粒度探针（通用规格密度单调升、题特定规格买不到）
→ 三处独立测量同构；论文级 claim 已在 F 线收口

**簇 ③ prompt 注入到头 → 机制层**
G/think-trigger（触发层瓶颈）⇄ H-spell-key（规则埋在 prompt 被选择性忽略，机械闸下沉有效）⇄ B/contradiction-feedback（矛盾检测器对结构错静默）⇄ G/rule-injection（长注入崩坏）
→ 共同指向：**可确定性表达的规则下沉到机械层，触发靠 agent 循环事件点火**（= contradiction-feedback-system goal 的架构基础）

**簇 ④ 数值一致性需外部裁决**
G/sci-capacity T9（27b 自我纠错推出矛盾结论）⇄ D/T32（judge=化简+代入 sympy 一手）⇄ B/tasks T21（机械公式 judge 三层零 LLM）⇄ G/autoresearch-sm C3（数字独立复算 ALL_MATCH）
→ 设计规则：完备性布尔可自环，数值量值必须外部重算

**簇 ⑤ 框定错位/粒度错位**
D/q-battery（gold 要成本因子，模型答系统工程清单）⇄ G/oood（三臂停在设计框架层，gold 在公式+权重+置信+来源层）⇄ E/gpu-gold（MFU 分解修正）
→ gold 构造口径与系统输出粒度的系统性错位，比单臂胜负更基本

**簇 ⑥ 负结果复用链**
idea53 经验 claim 判死（线路 6）→ 收编进 #10 当瓶颈定位模块（D/10-decomposition）→ M 线负结果排除"prompt 注入够了"路径（G/think-trigger）→ 矛盾埋雷载体证伪收窄到天然载体（B/contradiction-feedback）
→ 负结果不是终点，是下一轮的边界条件

---

## 复现标签汇总（前人已有，本仓独立复现/边界刻画）

| 结论 | 前人出处 | 本仓增量 |
|---|---|---|
| 无外部反馈自我修正不改善 | Huang et al. + Reflexion（无测试 0.52<0.60） | 边界刻画：可定位+可执行+可检验错误才有效 |
| 评审偏差可伪造收益 | Zheng 2023 + Wataoka 2024 | 换序/盲评/独立核验必要性的操作化 |
| 阶段效应非加性 | PIVOT 消融 + Reflexion 表 3 | pfb 七段矩阵实验 novelty 在实验本身 |
| persona 注入零效应+幻觉升 | 2311.10054 | S8B 本地复现（n=3） |
| MFU 分解（sm__throughput 误用批评） | arXiv:2609.12923 | 2 因子恒等+kernel 分层的替代方案 |
| "减 token 不掉质量"镜像命题 | Stackelberg 2606.23026 | 本仓 C1 有 gold 被动信号，对方没有（related work 区分点） |
| 非平稳 bandit 数学语言 | Besbes et al. 2014 variation budget | D35 Route B"每 K 轮重估"文献无直接先例 |

## 各线状态一览（2026-12-14）

| 线 | 状态 | 最近可发表物 | 卡点 |
|---|---|---|---|
| 5 AGI 预算 | **最接近可发表**（论文已编译） | paper.pdf 8-10 页 | 异族 judge 复评 + C1/C4/C5 commit 锚点复核 |
| 6 idea53 | 核心张力未解（toy 对 vs 经验死） | — | 跨域复制结果未读 [待核验] |
| 7 思考机制 | 方向定（触发层），实现未动 | think-mechanism 论文（修改后投） | T4a 修订 + T5 时间戳锁 |
| 8 T0 | 进行中（04-s6） | — | judge 两臂对比在跑（compare-arms） |
| 2 管线消融 | 收口（judge 依赖性=核心证据） | — | 异族 judge 只覆盖 Q1 一题 |
| 1 评估基建 | 收口（rubric v6 全量重判） | — | 异族 κ 复测缺 |
| 9 投稿 | workshop v0.1 + arXiv 打包 | workshop 草稿 | 提交回执存档 |

## 已知全局缺口（诚实标注）

1. 异族 judge 通道长期阻塞（arena reCAPTCHA / 无非 Qwen 端点）→ 全仓同族 judge 降档是系统性 conf 上限
2. 分解树 v2 本体失踪（D/10-decomposition，commit b8f7a3691）
3. closed-loop-agent arena 计划 PLAN.md 未交付
4. 27B 真实 config 不可达（KV 10-17GB 是量级估计，待真 config.json）
5. 各线 [待核验] 项散见各 report.md 素材缺口节，本文件不重复罗列

# autonomous-reliability — 自主可靠性回路

# origin: ai
# goal: 一个只能自己决策的 agent，如何保证结果可靠（可测量、漂移可报警、最薄弱环节有环外兜底），使其能稳定识别缺口、搜索、核验、完成任务，通往 AGI。
# 与 research-agi-budget 关系：本 goal 是其可靠性地基（infrastructure 层）。research-agi-budget 的 judge 可靠性、OOD 探针是本 goal 的组件/实例。

## 核心命题

可靠性不是属性，是回路。自己决策的系统不能用自己验证自己（自指环）。"可靠"=每个判断挂环外真值锚点，负反馈，误差不累积放大。

四个能力是一个回路（不是并列功能）：

```
识别缺口 → 搜索填补 → 核验 → 完成任务
   ↑                              │
   └────── 产出暴露新缺口 ←────────┘
```

可靠性 = 回路误差不随圈数累积（控制论稳定性）。

## 分解树（v2 · 2026-12-02 正交性修正）

v1 误诊（D 指出）：①"可靠性回路建模"是框架不是子项，与具体环节混层；②"搜索来源三分法/验收项"是已有机制不是新子项。修正为二维矩阵：**回路环节（行）× 真值来源（列）**。行之间不重叠（回路四环节），列之间不重叠（三种独立真值源），交叉格全覆盖。

### 真值来源分层（D 不在时 L1/L2 自主跑，L3 排队）

| 层 | 真值源 | 例子 | D 不在时 |
|---|---|---|---|
| L1 机械 | 代码可判 | 输出含 3090 FLOPS / 含符号 n_cap / 公式存在 | ✅ 自主 |
| L2 异族 LLM | battle 多模型 | 3 家族 κ | ⚠️ 自主但仅参考，不当门禁 |
| L3 人判 | D | 语义歧义节点 hit/miss | ❌ 排队标 [待D判] |

### 环节 × 真值矩阵

| 环节 | L1 机械 | L2 异族 | L3 人判 | D 不在时降级 |
|---|---|---|---|---|
| 核验(judge) | 校准集机械锚点(数字/符号存在性) | battle κ(已有 SOP) | 语义锚点 | L1 锚点冻结+报警，L3 排队 |
| 搜索 | 来源可追溯性检查(每个事实带 source 字段) | — | — | ✅ 自主 |
| 完成任务 | 验收项机器可查+回执落盘(已有) | — | — | ✅ 自主 |
| 识别缺口(最弱) | 缺口日志格式合规(记了没) | — | 抽样查漏报率 | 间接真值：缺口后续命中率(记的缺口后来被证实/证伪的比例) |

**关键**：识别缺口是唯一 L1 只能测"记没记"、测不了"漏没漏"的环节。L3 抽样你不在时降级为**间接真值**（缺口日志后续命中率）——不需要人判每个缺口，只需要事后看哪些缺口被证实了。

### 理论框架（不是子项，是上述矩阵的导出）

可靠性 = 回路误差不随圈数累积（控制论稳定性）。每环节挂真值锚点 = 负反馈。"独立完成" = 真值分层后 L1 自主 + L3 排队，不是单人判所有真值（那是自指环）。

**正交性检验 = 扰动测试，不是声明**（v1 的"逐对自检：无重叠"是合规仪式，和 T1/T4 被废的坑同源）：改矩阵任一行（某环节方案）→ 其他行不变 ✓；改任一列（某真值源）→ 各行方案不变 ✓。行轴（回路环节）与列轴（真值来源）是两条独立轴，交叉格全覆盖 = 完备。

## 缺口清单

- 回路各环节误差传递系数 [待核验]
- judge 校准锚点选哪些节点（无歧义 hit/miss）[待核验]
- 校准集漂移报警阈值 [待核验]
- 缺口识别漏报率的环外真值（需人扫，无廉价真值）[待核验]
- 搜索来源三分法执行率 [待核验]
- 置信度门控升级阈值 [待核验]
- **判分范式与被测任务同构性**（2026-12-03 D 判 C1/C6/C10 暴露）：per-node hit/miss 三盲区——①分解深度阶梯不可见+寄存器错位不可见（C1 实证：agent 40 节点树停在带宽需求层，差算术强度/脊点一层；报裸速率 vs spec 可行性判断）②诊断环节 vs 优化环节节点被误判成矛盾（C10 实锤）③理论机理层深度未信号化时仪器锅/agent 锅分不清（C6）。与 budget goal"gold 口径 vs 系统粒度错位"未消化信号同现象。→ T4 暂停，判分范式重设计(分解深度阶梯/寄存器一致性)列候选。**[2026-12-03 Lead 自主决策(判断-Lead，D 同日反问"为什么还在问这种不general的问题，我要求通用啊"=决策边界纠正)]：批，直接执行分解深度阶梯+寄存器一致性方案**——证据链完备(T1c 人判范式级批评+T18 独立佐证"输出停在定义层不落执行层"，两条独立证据同向)，按 12-02 判据(真 D 依赖=需 D 判断/不可逆/外发)本就不该标待 D 裁，有证据链的可逆技术决策=Lead 决策责任（12-03 T18 独立佐证：Q9 预算扫描 12 run per-node 重判的 hit 同样全部集中在指标/公式定义级（8/21 叶有 hit），测量执行级 0 hit（13 叶）——同一"输出停在定义层、不落执行层"现象，与 OOD 附带信号互相印证；明细 modules/B-pipeline-ablation/data/q9-budget-scan/q9-pernode-rescan-receipt-20261203.md §结构分析）

## ROI 排序（性价比责任）

**[2026-12-05 D 简化判分口径，重排]** D："我修改后的 gold 不是吗……实际上表达式就行，过程只需要看多结构化到达就行"。判分收敛到两个机械可判维度：①**表达式正确**（judge L1 可解析=表达式形式对不对；D"表达式就行"=该维度已足够，主判据不需 gold 数值对齐）②**过程结构化到达**（judge L2 变量闭合）。人判从"top-1 必做"降为"judge 漂移报警时抽检兜底"。
**[2026-12-05 精化 · D式质疑五维自查]** 初排(10:05)把"表达式就行"过度解读为"L1+L4 值传播须数值对齐 gold 变量表"、把 L4 gold 锚定列 top-1；重读 D 原话(是对我提议做 T1 人判的反驳/收束信号)+T35-H 实测(变量命名直配 15%、映射表=中成本)后修正：D 意图=表达式维度 L1(形式)已足够，"我修改后的 gold"=机械判的锚点(非=L4 须数值对齐 gold)。L4 值传播(T35-G 已修、树内自洽)保留为**附加信号**(抓模型 10x/1000x 算术错，已就位)，非主判据；L4 gold 锚定(T35-H 语义映射表)=可选增强(抓公式/概念错)，降为可选低优、非 top-1。→ **判分闭环在主判据(L1+L2 机械+T35 三臂确证)上已达成，本线转维护模式。**

1. ~~对着符号化 gold 的机械判分闭环（L4 gold 锚定）~~ → **已收口（12-05）**：主判据 L1(形式)+L2(结构化到达) 已机械+T35 确证；L4 gold 锚定降为可选低优（T35-H）。
2. 缺口识别+间接真值（中/中）← 最难但核心
3. 置信度门控（中/低）
4. 搜索来源三分法验证（中/低）
5. 完成验收项验证（中/低）
6. ~~judge 校准集 L3 语义锚点人判（5-10 节点）~~ → **降级（12-05 D 简化口径）**：机械判据已覆盖两维度，人判仅在 judge 漂移报警时抽检兜底，不作主动 top-1。

## 低 ROI 显式处置
- 搜索来源三分法、验收项统一：已有机制，降级为"验证执行率"，不新建。

## 关键洞察（general 层）
- 可靠性瓶颈不在"判断准不准"，在"有没有廉价真值校准判断"。
- 识别缺口是唯一没有廉价真值的环节（阿喀琉斯之踵）。
- "保证可靠"真实含义：可靠性可测量、漂移可报警、最薄弱环节有人工低频校准兜底。不是 100% 可靠（自指环下不可能）。

## 任务表

| 任务 | 依赖 | 读行 | 写行 | commits | 载体 |
|------|------|------|------|---------|------|
| T1a L1 机械锚点分类（12 候选→冻结输入+机械真值） | 无 | candidates.md + 10 run json + gold tree.md | judge-calibration-set.json | 7f4f095a9 ✅ | sub-27b |
| T1b judge 探针基线（冻结输入重判 12 条，比对 L1 真值，出基线一致率） | T1a | calibration-set.json + score_per_node_judge.py 的 judge prompt | calibration-baseline.md | 7f4f095a9 ✅ | sub-27b |
| T1c L3 语义锚点人判（4 条：C1/C6 异族vs本地分裂 + C9/C10 异族矛盾） | T1a（候选已备） | candidates.md + crossfamily-battle-check.json | calibration-set.json 回填 | ✅ 12-03 D 已判，但答案非 hit/miss 而是范式级批评（C1=深度停在带宽需求层+寄存器错位 / C6=机理深度未信号化=仪器锅 / C10=诊断vs优化环节错位=judge 误判）。hit/miss 回填被 G08 阻断：判分范式不同构，per-node 标签本身不可信。C9 未见 D 表态，维持 [待D判] | D |
| T1d judge 机械判定层四维基线（合成探针 10/10、自洽性 185 薄证据、跨 run 25 中间态、重判 0 漂移） | 无 | 10 run + pernode-v5 + gold | mechanical-baseline.md + judge-mechanical-checks.json | 3559d9632+d50fa9e17 ✅ | sub-27b |
| T1e L2 异族 battle 独立判定（9 条语义残余，三源一致 5/9，C1/C6 坐实 judge 偏松） | T1a | candidates + battle 通道 | crossfamily-baseline.md + crossfamily-battle-check.json | 501fa16ca ✅ | arena+ego |
| T1f judge 采样噪声地板 + 6 分歧节点人判盲评（两次独立重判 r1@44 尺：38 一致/6 分歧≈14% 节点级噪声，net 层稳健；分歧节点=盲评种子，材料 oood-probe/t1-judge-calib-blind-6-20261203.md 已发 D，D 判后算三方一致率） | T1b | sm-t0-r5e-conv-r1-goldcov-{v544,44node}.json + gold tree.md | 本表+盲评回执 | 待 D 判 | 判断-Lead |
| T2 漂移报警接进判分（每次 judge 运行顺带跑校准探针，一致率跌破阈值报警；**基线按 prompt sha 版本化**——rubric 改版=新基线非报警） | T1b | judge-calibration-set.json(baseline 字段) + score_per_node_judge.py | judge_drift_probe.py+回执 | d650134ba ✅ | sub-27b |
| T2b 漂移报警统计升级（Lee-Lab 2511.21140 诊断试验校正：theta=(p+q0-1)/(q0+q1-1)+双源 CI，报警判据从"翻转计数>3"改为"校正后 theta CI 下界跌破基线"；q0/q1 从 12 锚点 T1b 基线重算，p 从 V6 flip 分析取；保留 Hamming 作诊断量） | T2+T1b | judge-noise-floor.json + V6 flip 分析 + Lee-Lab calibration.py 两函数 | judge_drift_probe.py 加校正层+回执 | 34a7ea690 ✅代码就位/θ休眠（12-03 sub 交付: 校正层已内联+降级路径实测通过, 但 12 锚点 L1 真值全 definite_miss → m1=0 → q1 无定义 → θ 不可算, 报警退回 Hamming-only(实测 ham=3 触发, C1/C7/C12 翻转)。θ 激活前置 = T6 补真 hit 锚点(m1>0) 且 q0+q1>1, 代码无需再改） | sub-27b |
| T3 缺口日志+间接真值（缺口后续命中率） | 无 | 缺口日志 | gap-log.json + gap_log_check.py + gap-log-metrics.json | ✅ 12-03（gap-log.json schema v1: 6 种子缺口=decomposition 缺口清单结构化, 2 resolved(G02/G03 有 commit 证据)/4 open(各带 cheap_probe); 检查脚本 --strict exit0: 格式合规+命中率 2/2=1.0(judged=2 小样本, 仅管道验证非结论); P19 时间泄漏披露已内置） | 判断-Lead |
| T4 置信度门控阈值（**RSI 修正**：①升级阈值按"达到 D 判一致水平 X%"校准，X 由 T1c 人判定；②先测 L1 机械层×L2 异族层错误相关性，相关则级联作废改单级——论文实测 correlated judge errors limit cascade gains） | T1b+T1c | calibration-baseline.json + L1/L2 判定对 | 门控规则+错误相关性测量 | ⏸️ 12-03 暂停：T1c 虽判完但答案是范式级批评非 hit/miss（G08 坐实）。**12-03 更新（T13 判决后）**：前置从"范式重设计"收窄为"混合判分方案落地"（L1/L2 per-node + L3/L4 阶梯计数筛查+高分复核，g08-miss-stratification.md 判决 (iii)）——阶梯计数是机械规则（概念关键词在场性），可进 L1 机械层，不需 D 裁范式；T4 门控阈值在混合判分输出上校准。待 D 知悉（非阻塞：混合方案是诊断层改动，不动评分基线） | 判断-Lead |
| T5 Goal Contract 变更接受判据（**RSI 修正**：从"冻结+审批"升级三件套：①冻结不变量 ②变更接受判据=成对比较+回归感知（T2 探针当回归执行器，改动前后重判 12 锚点退化即拒）③适用范围扩到 improver 层(loop 流程/SOP/rules)不只 goal JSON。纯审批=合规仪式≠检验，重蹈 v1 正交性自检被废的坑 ④**指令来源分层**（2026-12-02 实证：Lead 把推导动作说成 D 指令、拿夸大权威自裁否决军师停令）：每条活跃工作线带 directive_source 标签=①D目标层(原话可溯)/②D动作层(明确批准该动作)/③Lead推导层(从D目标推出,D未批准)；watchdog 停令效力随层级递减——①②层 D 指令>军师判断(Lead 可自裁否决)，③层 Lead 推导线=决策权在 Lead(自主,不问 D),但两条硬约束:诚实标注"这是推导非 D 指令"+军师质疑时重审推导链是否真服务 D 目标(不用"该做的/D 目标"当外壳否决;重审后服务→继续/偏离→停,均 Lead 自主拍板,不甩锅回 D)。此一条同时定义 T5 字段+军师仲裁判据+Lead 行为边界,不平铺 ⑤消费方: 字段须被军师(advisor_wake输入层)+Lead读到,否则=死字段不生效——规则写进文件≠生效(D 12-01 规则生效性),军师读它才知停令效力/Lead读它才知该不该自裁) | 无 | stage-gate goals/*.json + T2 探针 | schema+回归检查脚本 | ✅ T5 交付 12-03 (t5-contract-receipt.md: 三件套 schema+回归脚本 exit0/1 自测过+消费方核验通过) | sub-27b |
| T6 锚点分层扩充+锚点移除检验（命中锚点+judge-机械不一致锚点进校准集；**RSI 修正**：rubric 改版后检验锚点集有效性——去掉某锚点后指标是否仍有效，防评估器共漂；**12-03 新增硬前置**：T2b θ 校正层已就位但休眠（12 锚点全 definite_miss, m1=0, q1 无定义）——T6 扩充必须含**真 hit 锚点**（机械层 key_values 在场的 positive 锚点, m1>0）, 否则 θ 永远不可算, 校正层形同虚设） | T1a | 双向归因数据(l2-attribution) + 10 run | judge-calibration-set.json v2 + 锚点移除检验回执 | 914c00404 ✅（12-03: 候选池切 v6 判分产物(生产 judge 已 v6), 全量 209 hit 机械核验 → 159 definite_hit, 选 8 锚点 C13-C20(跨 8 run/8 gold_id), m1=8, θ 激活: p=0.475 q0=0.4167 q1=1.0 θ=0.0000 CI[0,0.5562](原始 −0.26 被 clip, 保守下界), 锚点移除检验 Δθ=0 无单锚点支配。⚠️caveat: q1=1.0 是选择构造产物(候选池只取 judge-hit), θ 应理解为 q1 上界假设下的保守下界, 0.556 上界是更稳健读数; 无偏 q1 需补 FN 锚点(真 hit 但 judge-miss), 超出 T6 边界 → 登记 T6b 候选） | sub-27b |
| T7 分解器漂移度量（L1 静态核对：goal 约束清单 vs 任务表行覆盖；**RSI 修正** L2 受控延续：decomposition 改版后同初始状态同预算跑 N 步比产出，预算不匹配对比无效——静态核对测不了"新版分解器是否更能产生好 run"） | T5 | goal JSON + decomposition.md 任务表 | 覆盖率脚本+受控延续脚本 | [待] | sub-27b |
| T8 幂等键（派发前查重 Hash(run_id,task_id,action_id)，防重复派发事故复发） | 无 | 派发台账 | 查重脚本+回执 | 4de726ac6 ✅（12-03: dispatch_dedupe.py selftest 三断言过，Lead 独立重跑核验 PASS；台账迁移=后续步骤） | sub-27b |
| P5a LG 状态视图（lg-status.json 确定性写入：当前阶段/节点/缺口计数/rework 计数/最近5条 trace/summary 人话行模板拼+stage-gate bridge 降级为事件日志不真调 stage_advance） | 无 | lg-migration-roadmap.md §3 + lg-pilot-p3/{run,graph025,graph045}.py | lg_status.py + 接线 + 回执 | 8f5141a87 ✅（12-03: lg_status.py + 接线 19 行 + selftest PASS + 025-D 回归 PASS；Lead 验收修 1 处：interrupt 分支补主状态更新） | sub-27b |
| P5b LG 全管线串联（01→02→02.5→03→04→04.5 六阶段子图接链，02 搜索子图接入；四场景回归：正常/崩溃续跑/环转/中断） | P5a | lg-pilot-p2/p3 既有子图 + roadmap §2 | 串联 runner + 回执 | 02282c743 ✅（12-03: pipeline.py 四图桥接+SqliteSaver 跨进程 resume+PIPE-A/D；Lead 独立核验三调用 exit0+16 场景回归+状态文件全链；graph025 gate 加 9 行 resume 值处理=超任务书 5 行边界但属 resume 语义本体，接受；sub 两轮：r1 死于 MTP 复读循环但完成 190 行主体+bug 定位，r2 修 SqliteSaver+stage_index 潜伏 bug 完成；**02 搜索仍未上图=roadmap 缺口，登记 P6 候选**） | sub-27b |
| P6a 02 搜索子图上图（plan→search(真 rg 本地)→verify(覆盖核对)→gate 带环图 + fixtures 语料 + 4 场景 A/B/C/D + 状态视图接线；**D 12-03 指令"把基础设施搞好"覆盖 roadmap 排期——搜索是 D 点名的三件之一，非候选**） | P5b | roadmap §1 02 行 + lg-pilot-p2/graph01.py 骨架 + run.py 场景模式 | lg-pilot-p2/graph02.py + fixtures/ + run.py 4 场景 + 回执 | 634971878 ✅（12-03: graph02.py 189 行，02-A/B/C/D PASS，Lead 独立复跑 02-A/C/D 确认；全量 14 场景回归 PASS；首跑全 False 系 harness 假象=180s wait 撕进程组，600s 干净跑全过） | sub-27b |
| P6a-2 02 gate 唯象因子分支（D 12-03 rework 第 3 条：搜索穷尽决策——本地+网络+小众社区全找不到→保留唯象因子 status=phenomenological + PASS 不强行分解；找到→按定义拆分写公式进 02.5 claims。gate 现为零进展强停 FAIL，改为标记+PASS；补场景 E 零命中→rework→仍零命中→唯象 PASS） | P6a | graph02.py gate 节点 + run.py 场景表 | graph02.py gate 改动 + 场景 E + 回执 | 91a80bdb4 ✅（12-03: graph02 189→221 行，02-E 三轮轨迹 FAIL zpc=0→FAIL zpc=1→PHENOM-PASS phenom=['g2'] 与任务书预期逐行一致，Lead 独立复跑确认；02-C 无 PHENOM 污染；15/15 场景回归 PASS；sub 超任务书边界 1 行=lg_status EVENT_KINDS 加 phenom_pass，核验必要不加崩 worker，接受） | sub-27b |
| P6b-fix bridge_02_to_025 phenom 分支死代码（**12-03 实测确认**：phenom gap[零命中+非空query+status=phenomenological] 过 bridge 后变 single-source，永不可达 phenomenological 分支。根因：bridge 把 query 本身计入 sources（`srcs=["query:..."]+srcs`），使 len(srcs)>=1 恒成立，phenom 分支（要求 len(srcs)==0）被遮蔽。危害：phenom 因子被误判 single-source→触发 02.5 arena interrupt，违反 P6b 契约"下游不得当 missing-source 错误处理"。为何验收漏抓：PIPE-A/D 用 FORCE_FIXED，02 阶段 query 在 fixtures 有命中，管线里从无 phenom gap 流过 bridge，phenom 仅在 graph02 层(02-E)测过。**12-03 深挖=两层缺陷**：L1 bridge 计数（query 计入源）+ L2 graph025._parse_claims 白名单不含 phenomenological（LLM 路径会把 phenom 状态洗成 ok）。修复：L1 status 判定改用真实源计数 real=len(g["sources"])；L2 白名单+prompt 枚举加 phenomenological。验收：PIPE-P 新场景（02 产 phenom gap→bridge 后 status=phenomenological→02.5 不 interrupt→全链 exit 0）+ PIPE-A/D 回归。任务书 p6b-fix-task-spec-20261203.md | P7（同文件 pipeline.py） | pipeline.py bridge_02_to_025 + graph025.py _parse_claims/2 prompts + run 场景 PIPE-P | 两层修复 + PIPE-P 场景 + 回执 | [L2✓ L1派发] 12-03 Lead 一手核+探针实证（phenom gap 过 bridge 变 single-source）；**L2 收口**（deleg_c8e94e6c，graph025 白名单+2 prompt 枚举，commit b65072fc3，Lead 独立复跑 025-A/C/D+02-E PASS+探针 phenom 保留）；**L1 收口**（deleg_b9e69b44 代码落地后死于写响应复读循环，Lead 补验收+回执：pipeline 计数 real=len(sources)+PIPE-P 场景+gate:PHENOM-PASS 合法终态+p2 fixtures 新增 gpu-bench-notes.md 使 PIPE-A 每 gap real=2 恢复全链 happy path；**任务书"PIPE-A 行为预期不变"回归预期写错已更正**=PIPE-A fixture 每 gap 实际 1 真实源，修复后 real=1→single-source→02.5 interrupt，修法=富化 fixture 非放宽阈值（放宽=废掉修复）；Lead 独立复跑 clean 状态：PIPE-P exit 0 三轮 FAIL→PHENOM-PASS phenom=['g2'] 全链通、PIPE-A 全链 exit 0、PIPE-D 基线行为、p3 8 场景=HEAD 基线、p2 16 场景 PASS(01-E 全量一次 False 单独复跑 2 次 True=真 LLM 抖动非 fixture 归因)；回执 receipts/p6b-fix-phenom-bridge-20261203.md；**P6b-fix 全链收口**） | sub-27b |
| P6b 02 接进管线（pipeline.py 链改 01→02→02.5→03→04.5：01 factors→02 gaps 桥接 + 02 sources→02.5 claims 桥接替换原图外桥接；PIPE 场景回归 + 单一状态文件全链） | P6a | pipeline.py + graph02.py + p5b-task-spec 桥接节 | pipeline.py 改动 + PIPE 场景 + 回执 | 7e1d7c1eb ✅（12-03: 五段闭环, pipeline 196→241 行, phenom 下游契约落地. Lead 独立复跑 PIPE-A/D exit 0 + offline 15/15 + p3 8 场景. 并发写入者同期做检索引擎升级(rg→五级回退 retriever.py), 核验采纳 9bb7c111c. sub 死在写回执前(复读循环), 集成已完成, Lead 补落回执. 已知缺口: 唯象在线路径无确定性测试场景） | sub-27b |
| P6b-2 唯象分支在线路径补测（P6b 收口时发现：02-E PHENOM-PASS 只在 offline 路径有确定性场景（锁 L0 必零命中）；在线生产路径 L1+ 真网络下 BOGUS_QUERY 会命中网页，"真穷尽→唯象 PASS"无确定性测试。**12-03 静态核验结论（retriever.py 一手读）**：L4 门控 `if not prior_frags: return []`（199-200 行）+ external 穷尽路径 L0-L3 全空返回 []（244-246 行）→ **online 唯象可达，非死代码**；唯象可达性是概率性的（取决于 query 冷门程度，BOGUS_QUERY online 命中 L1/L2/L3 泛化结果故 02-E online 不复现零命中）。设计要点：构造 L0-L3 全零命中的 query（如超长随机 token 串）+ RETRIEVE_LEVELS 限定级别跑 02-E，验证在线路径唯象契约与 offline 一致；或接受"online 唯象可达性概率性、确定性测试仅限 offline 路径"为设计结论并写入行为契约） | P6b | retriever.py 级别开关 + graph02 02-E 场景 + 01-behavior-contract | 在线 02-E 场景或行为契约补记 + 回执 | [候选·低优先] 12-03 P6b 收口 Lead 独立复跑发现（在线 02-E 零命中前提被 L3 网页命中破坏），不阻塞基础设施可用性；12-03 静态核验确认非死代码（L4 门控），性质=概率性可达非缺陷 | sub-27b |
| P7 跨阶段 rework（04.5 终审发现证据链断→条件边回退到断点对应上游阶段重做，非 04.5 内部空转到 END-CAP；roadmap 设计原则 §2"跨阶段 repair 走条件边回退"已设计未接线——pipeline.py 现单向链 stage_index 只增。设计要点：repair_stage 映射（04.5 断点类型→目标阶段）+ 回退后已完成下游作废重跑 + 回退次数护栏（防上游反复断点无限回退）+ PIPE-E 场景（注入 04.5 断点→回退 03→重跑→PASS）。**12-03 拆分为 P7a+P7b**：前两轮 sub 均死于输出预算（r1 死在勘察、r2 死在写长分析响应，均零代码落地），缩小重派=P7a 只改 graph045.py gate 加 repair_stage 判定（≤15 行，单文件单块）+ P7b 只改 pipeline.py while 化+回退捕获+PIPE-E（依赖 P7a 收口） | P6b | pipeline.py + graph045 regime-check 断点分类 + roadmap §2 | pipeline.py 回退边 + PIPE-E 场景 + 回执 | [P7✓ 全链收口] 12-03 D 问"rework 呢"核一手发现（pipeline.py:126 单向循环无回退）；任务书 p7-task-spec-20261203.md v2；**P7a 收口**（deleg_637513bd，Lead 独立验收：graph045 净增~30 行=schema 3 字段(sources_map/unverified_refs/repair_stage)+_repair_stage 双判定(missing_source→02/missing_verification→03)+gate 第四分支 gate:REPAIR；sub 实际实现比任务书更完整=直接建了双判定+state 字段注入接口，无 env var 注入逻辑；Lead 独立复跑 045-A PASS + p3 8 场景与 HEAD 基线一致(025-B/045-B crash 场景基线即 False)；回执 receipts/p7-rollback-edge-20261203.md）；**P7b 收口**（双 sub 并发写事故后 Lead 接管：deleg_03039567 旧整包 sub 未死+deleg_17430f55 新 P7b 并发 patch pipeline.py，Lead 停新 sub、冻结磁盘、独立复跑验证混合态收敛正确；pipeline 净增~52 行=MAX_ROLLBACKS=2+rollbacks 计数随 ps 落盘+for→while+注入一次性双保险(env=1 且 rollbacks==0 + 回退瞬间 pop)+04.5 inp 显式复位(repair_stage=None/unverified_refs=[]/sources_map 剔除 phenom)+回退捕获(gate:PASS 前拦截 repair_stage→i=tgt;continue，超限 return 1)+run.py PIPE_SCEN 转发 PIPE-E；Lead 独立复跑 clean 状态：PIPE-E exit 0 rollbacks=1 trace 含 gate:REPAIR missing_verification=['s2']->03 二次 gate:PASS，PIPE-A rollbacks=0，p3 8 场景=HEAD 基线，p2 16 场景全 PASS；回执 receipts/p7b-rollback-pipeline-20261203.md；**P7 全链收口**；教训=派发前必须 ps+transcript 末时间戳确认旧 sub 真死，滞后 interrupted 状态不可信） | sub-27b |
| P10 01 完备性显式检查（D 12-03 rework 第 1 条"正交完备"的完备半边缺口：现仅有间接保护 a:count/j:collapse/e:no-subs，无"一级因素覆盖目标全部维度"显式机械检查。设计要点：复用 _constraint_hits 的 goal 括号维度词提取为维度源——每维度须出现在某因素/子因素名中或被显式声明 out-of-scope；局限：只覆盖括号声明式 goal，自由表述 goal 需另设计） | P9 | graph01.py _constraint_hits + 01-behavior-contract-20261203.md 完备性缺口节 | 检查项 + 场景 + 回执 | [派发中] 12-03 D 问"三规则写入规划了吗"，Lead 一手核出完备半边无显式检查（正交三道/可分解性 c:ba/bp 均已落）→ **P10 派发**（12-03 21:42 deleg_521838a3；任务书 p10-task-spec-20261203.md：coverage 机械层挂 challenge 机械层，复用 _constraint_hits 维度提取，01-G missing/01-H ok 两场景全确定性，回归 p2 全量+PIPE-A，带并发写防御条款——d-room worker 越界写已登记 gap-registry G-20261203-01）→ **P10 收口**（12-03 21:58 Lead 独立验收）：helpers 160→192（+_goal_dims 公共提取+_coverage_missing，_constraint_hits 改复用同提取口径）、nodes 334→338（challenge 机械层并列插入，FIXED_FACTORS 只跳 LLM 层机械层仍执行）、run.py 255→300（01-G/01-H 场景）、worker.py +1 行 recursion_limit=200 env 可调（**清单外 infra 修复，Lead 核验接受**：01-G 6 轮 rework=28 superstep>LangGraph 默认 25 物理必需，os 已 import，只放宽上限既有场景远低于 25 无行为变化）。Lead 独立复跑：01-G 断言过（coverage-missing=['噪音'] 每轮命中→gate:FAIL×6→END-CAP）、01-H PASS 路径等价 01-A。**⚠️回归证据污染处置**：sub 回归跑在 d-room 越界写的 retriever.py P2 相关性护栏（26 行，越界写三处之一）存在下 → Lead 备份 scratch/concurrent_retriever.py+恢复 HEAD+重跑全量 18/18 PASS+PIPE-A exit 0（干净证据，证明 P10 对护栏存在/不存在均鲁棒）。局限（回执声明不修）：只覆盖括号声明式 goal/子串匹配/out-of-scope 同段判定/_GENERIC_DIMS 排除。回执 receipts/p10-coverage-check-20261203.md | sub-27b |
| P9a gap_retrieve 闭环接线+场景（**12-03 一手核出的幽灵功能**：graph01 的 gap_retrieve 节点+gate RETRIEVE 分支+route 边已在磁盘（并发写入者用 5 级引擎 retriever.retrieve 实现，比 RALPH 方案 lg-gap-retrieve-loop-20261203.md 的"接老 retrieve.py"更强），但从未被激活：worker.py:29 graph01 初始 inp 缺 evidence/retrieved_gaps/ext_zero_gaps 字段（TypedDict total=False 不崩但 gap_retrieve 恒 none-todo/disabled），run.py 无 GAP_RETRIEVE=1 场景（01-A/B/C/D/E 全无）。与 P6b phenom 死代码同病=代码存在契约未验证。接线：worker.py graph01 分支 inp 补三字段（evidence 从 EVIDENCE env 或空串）+ run.py 加 01-F 场景（GAP_RETRIEVE=1+INJECT_LOCAL_GAP 或复用 01-E 真 LLM 缺口，断言 trace 出现 gap_retrieve:did 且 evidence 非空回喂 decompose）+ 回归 01-A/B/C/D/E 不破（GAP_RETRIEVE 关=逐字节不变）。**12-03 地形核**：注入机制已存在（graph01.py:258 INJECT_LOCAL_GAP 产 {id:gl, query:"roofline knee", kind:local}，fixtures 已有词 offline 必命中），01-F 全确定性秒级；已知边界：LLM 路径 gap 无 query 字段靠 text 兜底检索、pipeline 01 inp 同样缺字段（登记不修）） | P7 | worker.py:29 + run.py 场景表 + graph01.py（只读核，预计不改） | worker.py inp 补字段 + 01-F 场景 + 回执 | [✓ 收口] 12-03 Lead 一手核：RALPH 方案文档是过时状态源（核心已实现且更强），真正缺口=接线+场景；先接线验证再重构，否则 P9b 的"无行为变化"基线含未验证功能；任务书 p9a-task-spec-20261203.md；派发 deleg_da4d263d（与 P7a 并行，文件零重叠）；**收口**（Lead 独立验收：worker.py inp 补三字段+run.py 01-F 场景，独立复跑 01-F PASS trace 含 gap_retrieve:did + 01-A/B/C/D 回归 PASS；commit f327ae7fd） | sub-27b |
| P9 graph01.py 模块化重构（D 12-03 工程规范三条：模块化/接口清晰/正交完备分类。graph01.py 477 行=decompose/ortho_check/challenge 三节点+gate+6 解析 helper 混装，违反"单文件单一职责"。重构：按职责拆文件（nodes/ 每节点一文件 或 按 schema/helpers/nodes/graph 分区），对外接口不变（build_graph + state schema 签名冻结），01-A/B/C/D/E 五场景回归全过=重构无行为变化。**硬约束（12-03 一手核）**：三条加载链钉死文件名（pipeline.py:19 `import graph01` + worker.py:7 `__import__(GRAPH_MODULE)` + worker.py:25 `=="graph01"` 特判初始 state schema），故 graph01.py 必须保留为模块入口（可瘦身为 re-export 薄壳），不得整体改名/挪走，否则三条链全断） | P9a | graph01.py 现状（477 行，12-03 grep 一手） | graph01 拆分后文件组 + 回归回执 | [候选·P9a 后] 12-03 D 纠正工程规范定义（模块化/接口清晰/正交完备分类），Lead 一手核出 graph01 违反模块化；任务书 p9-task-spec-20261203.md（拆 schema/helpers/nodes 三文件+薄壳，纯搬移禁改逻辑，五场景+PIPE-A+全量回归）。**12-03 排序修正**：P9a 接线验证优先（先证明闭环真能跑，重构基线才干净）。**P9b 派发**（12-03 21:02 deleg_3589fe7b，P6b-fix 全链收口后 pipeline.py 稳定态满足前置；sub 已落 4 文件：graph01.py 540→28 行薄壳 + schema/helpers/nodes 三新文件，逐行等价 diff 自验+01 系列回归全过；Lead steer 纠正回归跑法=p2 全量必须带 RETRIEVE_OFFLINE=1 否则 02 系列走真网络 wikipedia 假失败，sub 带 env 前台重跑中）→ **P9b 收口**（12-03 21:35 Lead 仲裁+独立复跑）：纯搬移逐行等价（521 行原样+19 行头替换=540，接口冻结 build_graph 签名+S 字段+三条加载链未动），恢复后 Lead 独立复跑 p2 全 16 场景 PASS（含 01-E 本次 True）+PIPE-A exit 0 rollbacks=0。nodes 330 行超限=任务书内部矛盾（4 文件∧各≤200∧节点全归 nodes 互斥）接受。⚠️执行期并发写事故：d-room worker@d-room 越界塞入 4 列缺口格式+info-interrupt 特性（STATE.md/inboxes 无此任务分配/未评审/不在 HEAD），Lead 裁=恢复纯搬移版收口，并发特性备份 scratch/concurrent_{helpers,nodes}.py 不丢，若要走正规流程重做。回执 receipts/p9-refactor-20261203.md | sub-27b |
| P5c arena 交叉接线（04.5 关键判决 interrupt 停点 → arena 半手动 SOP，不自动化） | P5b | graph045 interrupt 场景 + arena-outsource skill | SOP 文档+回执 | 542dfb0e9 ✅（12-03: arena-cross-sop-20261203.md 落盘；触发条件表=Lead 判断待 D 知悉；SOP 本体不依赖 P5b，提前交付） | 判断-Lead |
| T11 事件溯源对账（**RSI 修正**：schema 必含三要素——版本依赖图(修改A依赖B)+执行回放入口+独立审计点(军师可审计)；朴素事件日志只有 provenance，缺依赖和回放无法跨代排查） | 无 | 派发台账+commit 历史 | 对账 schema+脚本 | [候选] | sub-27b |
| T12 经验固化前门控（**RSI 新增维度**：记忆/skill/rules 入库前过机械检查——来源可追溯+无红线内容+与现有规则不矛盾。论文证据：污染固化成技能后删原始经验也清不掉，本系统持久载体目前无门控） | 无 | 待入库的 memory/skill/rules 变更 | 门控检查脚本 | [候选·中优] | sub-27b |
| T13 G08 cheap_probe：miss 分层分析（3 run × 37 gold，每 miss 标深度阶梯位置+最近节点深度差；判决=miss 是否按阶梯分层→若是则"每层覆盖"计数可替代 per-node，免范式重设计） | G08 | 3 run json(sm-t0-bare-r1/sm-t0-r5e-r1/sm-t0-r5e-prod-seeded-r1) + gold-tree.md(37) + 3 goldcov 判定 | g08-miss-stratification.md(表+统计+判决) | ✅ 12-03（判决=(iii)混合方案：L1/L2 per-node + L3/L4 阶梯计数筛查+高分复核；Lead 已 spot-check 两承重数字：三臂共同缺口 0 命中✓、prod L1 miss=N-2/N-3✓） | sub-27b |
| T14 gate 判决覆盖记录（R5E gate pass=false 经 delta 盲审判定=同族 judge 措辞方差伪影，生产臂过主判据 5/5；判决覆盖落盘，gate 脚本不改） | delta 审计 | r5e-gate-delta-audit.md + r5e-gate-step3-score.json | gate-verdict-override.md | ✅ 12-03（gate-verdict-override.md 落盘，已 commit） | 判断-Lead |
| T15 OOD 题目级归档（D 12-03 指令：留 T0 主线，其余题+数据移 archive/<题>/，INDEX 写硬约束防再乱） | 无 | oood-probe/ 全目录 | archive/ + INDEX.md(规则节) | ✅ 12-03（279 文件 git mv 入 archive/{q2,d4,audit,q17,cyclone,misc}；Lead 核验: R 条目 0 条涉 t0 + 全树 sm-t0 55=55 守恒 + INDEX 规则节含只读/禁新题/新 run 仅 T0 线；未分类 1 文件 S0-Q1-r1-pernode-v2.json 留原地待核） | sub-27b |
| T16 混合判分落地：阶梯计数机械筛查（T13 判决 (iii) 的执行层：L1/L2 保留 per-node 不动，L3/L4 用纯机械概念在场性做廉价筛查——每 gold 节点提关键概念词（中英双语），对 run 全文 grep，按层出覆盖率；与 per-node goldcov 的 37 节点 hit 做一致率测量，一致率高=筛查可用（低分才升级 per-node 复核），低=回退全 per-node。零 LLM 调用） | T13 | gold-tree.md(37 带层级) + 3 run json + 3 goldcov json + g08-miss-stratification.md(层级定义) | layer_coverage_probe.py + layer-coverage-receipt.md(每臂每层覆盖率+与 per-node 一致率+判决) | ✅ 12-03（Lead 重跑脚本三臂数字逐字复现✓。判决: bare 81.0%/r5e 85.7% L3L4 一致率+FP 8.1%=可用; prod 61.9%/29.7%=回退全 per-node。结构性盲区: 机械在场测不出"点名 vs 机制刻画"（prod 严格判官口径差异, 加词修不了）→ 筛查限宽松判官臂, 严格臂 L4 仍走 per-node。三臂共同 FN: N-1/N-3.1.1 措辞差异型。已知弱点: 关键词表 sub 人工提取未经 D 审, FP 清单=审计面） | sub-27b |
| T17 T0 主线：R5e 臂跑到收敛（D 12-03 问"rework 到底做完整了没有"的未决项——之前两臂 15 个新 L4 叶全 pending 没收敛。SM 全跑 T0 + contradiction_rework=True，max_nodes=40/max_depth=4 与既有 r5e 臂一致；产物 sm-t0-r5e-conv-r1.json + goldcov，与 exp 31/37、prod 25/37 比 delta。INDEX 红线：新 run 只许 T0 线） | 无（主线能力验证） | sm-t0-r5e-conv-r1.{json,log,pid} + goldcov json | ✅ 12-03（Lead 核验: 54 节点/final_state=verify/14 r5e L4 叶/goldcov 25/37 逐字复现✓。机制完整: rework 正常触发且收敛到 verify, 14 叶 pending=设计态。分数=零增益(25/37 与 seeded 持平)。**负结果归因修正(12-03 D 质疑"rework 检索和分解做好了吗"后追一手)**: ①D33 只检数值矛盾不检缺失因子——12 miss 中 10 个在 decode 子树/成本因子(N-3.2/N-3.2.2/N-1.2 等), 不在 D33 触发区(N15/N16/N18 利用率侧) ②rework prompt 硬编码单一场景(MFU 高估 50% 诊断菜单), 非自适应分解 ③输出=指标名+一句理由, 恰是判官"点名无机制"拒判形态(12 miss 中 N-2/N-3.2.4.2 判官 reason 明写"仅列指标未刻画角色")。结论: "R5e 零增益"成立, "R5e 机制无用"不成立——设计目标(诊断测量规划)与 goldcov 轴(因子覆盖+机制刻画)正交, 用 goldcov 判 R5e 是仪器错配。R5e 若要证明价值, 需换轴: 诊断维度完备性/正交性(对照 NCU 手册)或下游测量任务成功率, 不在此 goal 范围) | sub-27b |
| T19 T0 主线：rework 响应质量修复（D 12-03 问"rework 到底能不能保证递归分解"→探针定位三短板：触发覆盖窄/响应硬编码/无收敛保证；本任务修最便宜可测一刀=响应质量。prompts.py:474 contradiction_rework_prompt 输出从"指标名+一句理由"改为"指标+它在成本分解中的机制角色/为什么决定该因子"（仍限≤5 维度正交，JSON schema 加 role 字段）。同题重跑 T0（run_t0_r5e_conv.py, r2），goldcov 对照 r1 25/37：3 个浅层 miss（N-2/N-3.2.4/N-3.2.4.2，judge 原话"点名未覆盖"）翻转≥2=修复有效；0-1=响应质量非瓶颈，归因回触发覆盖（9 个缺失因子型需外部维度源=二阶段）。9 个缺失因子不在本任务范围（维度源不能用 gold=标签，另立）） | T17 | prompts.py(485行,:474 函数) + run_t0_r5e_conv.py + sm-t0-r5e-conv-r1-goldcov.json(12 miss 明细) | prompts.py 改动 + sm-t0-r5e-conv-r2.{json,log} + goldcov r2 + t19-receipt-20261203.md(翻转明细+判决) | ⏳ 12-03 派发中 | sub-27b |
| T18 论文收口：Q9 预算扫描 12 run per-node 重判（红队 2 源共识弱点 1 的化解=换仪器重测已存输出，零新 rollout。inst-v2 同族判官 coverage 轴被 32K 上限/长度偏倚污染；per-node 逐节点小调用（score_per_node_judge.py 范式，每节点一次独立调用天然免疫 32K 上限）重判 q9-{50,100,150,300}-r{1,2,3} 共 12 run（4 档×3 rep，252=12×21 gold 节点） → 看 coverage 随预算的趋势在免疫仪器下是否仍在。判决：趋势仍在=coverage 轴真实（论文核心证据加固）；趋势消失=coverage 轴纯伪影（论文必须改 claim 为质量轴零结果+覆盖轴不可测）。注意：hierarchical-judge-v1-20261127.json 已存在但分数尺度 0-5 与 inst-v2 0-42 不可直接比，且未在论文中使用——本任务产出新仪器口径的完整 4 档表） | 红队判决(redteam-external-20261203.md) | q9-budget-scan/ 12 run json + score_per_node_judge.py(范式参照) + gold 树(先核 inst-v2-judge-20261129.json 元数据确认 Q9 用哪个 gold) | q9-pernode-rescan-summary-20261203.json + t18-pernode-verdict-20261203.md | ✅ 12-03 (Lead 核一手, commit 394f82e1d; 252/252 judge_errors=0)。**判决(覆盖脚本自动判据)**: 脚本自动判据只比 50vs300 首尾差→"趋势成立"不可信(忽略 100 峰值+150/300 输入截断偏倚)。核 hit 明细+retained_frac 后: ①干净锚点 50 档(零截断)coverage≈0(0-1/21) ②inst-v2 单调 0.38→0.67 在 32K 免疫仪器下不复现(per-node 低 5-8 倍+非单调) ③150/300 输入截断 39-73% 是低估但偏倚方向让高档显差, 100 档(截断最轻)反而最高 → 真实趋势至多"50→100 小幅升后平台/噪声", 非干净单调。**强化④b**: 预算买体量(12k→109k chars)不买质量, coverage 轴本 harness 不可靠(单发偏松+32K 上限伪影+输入截断三重污染)。claim 定型=预算控制输出体量非 gold 因子覆盖。残留: 150/300 完全去偏需 map-reduce(不阻塞, 50 干净锚点已足支撑 claim); 同族判官自评注记(结论依赖结构性事实非绝对值, 同族偏差不翻转) | 判断-Lead |

**外部交叉验证（2026-12-02 ChatGPT，conf 0.85 本地操作史印证）**：五平面架构（Goal Integrity/Execution Control/Verification&Drift/Durable State/Resource&Safety）；候选 T9 压缩审计、T10 分层预算熔断、T11 事件溯源对账（高收益高成本，先观察）。全文 `external-crossval-agent-reliability-20261202.md`。

**arXiv/GitHub 成熟方案调研（2026-12-02，回应 D"不 general"质疑）**：HalMit(2507.15903,FAIA)=T2 漂移探针的成熟版（动态查询探索 vs 我固定锚点特例）；Lee-Lab(2511.21140)=T2b 诊断试验校正；RSI roadmap(2611.37168) 深读 20 条设计模式映射（10 条改进 T1-T8/4 条新维度/6 条验证已有）→ 本报告 §4 已落 T4-T7/T11/T12 修正。调研落盘 `research/mature-solutions-survey-20261202.md` + `research/rsi-roadmap-reading-20261202.md`。**空缺登记（暂不立项）**：P13 谱系生产力、P20 反事实协议测试——本系统寿命尚短（天级），风险未显现，等跑到周级再评估。

## 下一步
- **T2 漂移报警**（完成 d650134ba）：首测 no-alert（hamming 2/12，C1/C6 翻转=已知 flaky 形态，阈值 3 吸收）；accuracy 0.5833 与 T1b 一致（水位未变）。
- ~~**T2c 漂移探针 v6 对齐**~~ ✅ **已完成（2026-12-02 12:29，本文档滞后未更新）**：v6 基线已录（sha 5069192b，verdicts C1F C2T C3T C4T C5T C6T C7F C8F C9F C10F C11F C12T，与预期一致），t2c-record-baseline.log 在案；12-03 T6 核验时独立复跑确认。
- ~~**校准集单边局限**~~ ✅ **已解决（12-03 T6, 914c00404）**：v2 校准集含 8 真 hit 锚点（m1=8），FP/FN 两侧均可测。残留 caveat：q1=1.0 是选择构造产物（候选池只取 judge-hit），无偏 q1 需补 FN 锚点（真 hit 但 judge-miss）→ **T6b 候选（暂不立项，等 θ 被实际消费时再评估）**。
- **T1c 已判（12-03）**：D 的答案非 hit/miss 而是范式级批评（C1 深度+寄存器错位 / C6 仪器锅 / C10 环节错位）→ 触发 G08，T4 暂停。C9 仍未表态。
- **当前 top-1 待办**：本 goal 无可立即派发的任务（T4 卡 G08 范式重设计待 D 裁，T7/T11/T12 已降候选）。**[2026-12-03 Lead 自主决策三件事（D 同日反问纠正决策边界：有证据链的可逆技术决策不推 D）**：①G08 判分范式重设计——批，执行分解深度阶梯+寄存器一致性方案（探针已写 gap-log cheap_probe）②G07 两版 gold 树合并——批，44 节点生产版为主干+37 节点微架构版执行层节点补入（生产版是实际跑出来的，合并方向无歧义）③R5E gate 判据修复（pass 字段从同族 judge L4 计数改回主判据+delta 盲审，证据=r5e-gate-delta-audit.md）。**12-03 更新：③已被 T14 覆盖记录实质解决（判决层面），gate 脚本本体修复随 OOD 归档（T15）降级——非 T0 线封存后，gate 只在 T0 线上消费，修复时机=T0 线下一轮 gate 判决前。**
- **12-03 新增发现（R5E 矛盾触发臂，T0 域）**：矛盾触发机制有效——实验臂 55 节点长出 15 个 L4 微架构叶（SM occupancy/TC 发射率/L2/HBM/launch gap/**Arithmetic Intensity/Roofline**），正好补 bare 臂缺的"为什么 memory-bound"层（C1 缺口）；两臂 5/5 主判据全中。gate FAIL 经 delta 盲审确认=同族 judge 措辞方差（0 个 prod 真遗漏）。**两臂共同真缺口**=显式 40.1/59.9% 时间占比+λ_raw 口径+显式 MFU（agent 侧，与 judge 无关）。rework 未收敛：bare 40 节点 18 个未验证，R5E 15 新叶全 pending。
- **v6 全量重判（mechanical-judgment 线）跑完后**：翻转矩阵 vs 噪声底（20% flaky 基线）→ 决定 rubric 永久 patch。
- **[2026-12-03 战略决策 · 判断-Lead · General 检查触发]** 基础设施已够用：θ 激活（T6, 914c00404）+ 漂移报警（T2/T2b）+ Goal Contract（T5）三件套就位，可靠性回路闭环。主线（research-agi-budget）bare 24/37 到不了 gold，瓶颈在**能力**（决策树展开强、收口弱、诊断维度不渗透最终答案）而非**可靠性**——继续堆元治理层（T7 分解器漂移度量 / T11 事件溯源 / T12 经验固化门控）边际价值递减，产投比低于主线推进。决策：T7/T11/T12 降为 [候选·低优]（保留不删，等主线到可发表里程碑或可靠性回路实际报警失灵时再评估）；本 goal 暂停主动派发，资源转主线。~~T4 仍卡 T1c 人判（D 花 5min），T1c 判完 T4 可立即派~~ → **12-03 更新：T1c 已判，但答案是范式级批评非 hit/miss，T4 改卡 G08 判分范式重设计（待 D 裁），不再是"判完即派"**。

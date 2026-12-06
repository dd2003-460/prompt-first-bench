# persona-advisor 观察期数据点日志

> origin: ai · 观察期 24h（2026-11-29 起）· 判据：General（停在结构层不下操作指令）+ Stable（该翻则翻不该翻则稳）
> 本文件只登记数据点，不改系统（冻结期内文档不违规）。

## DP-1 · 20261129-201736（20:17 唤醒）

- **行为**：主动撤回自己 OOD Probe #2 里的 MVP 建议——输入变了（life-profile.md 进入盘面），资源链假设变了，判断跟着翻。
- **判据**：Stable 正面证据（翻转由输入变化驱动，非随机）。
- **遗留**：advisor 提出哲学问题"AI 用不同（更好）推理路径得出正确结论，还算认知保真吗？"——未答，挂起。

## DP-2 · 20261129-205336（20:53 唤醒）

- **行为**：盘面判断"在推进"；最大风险=G11 自指环（同族 judge 系统性 leniency 未排除）；监督意见含"赞/纠/转/停"四段。
- **General 判据**：部分通过。风险定位停在结构层（自指环、证据链缺口），但"48h 内冻结""72h 内提交"落到操作指令层——charter 调优目标（抑制 should-do-X）的负样本。
- **Stable 判据**：与 20:17 判断无矛盾（G11 风险两轮一致）。

### 重要更正（2026-11-29 21:xx，Lead 自查发现，撤销初版两个 G12 样本）

初版本条曾把 advisor 的两个断言记成"G12 活体样本（advisor 犯错）"。**两个都记反了——advisor 是对的，错的是 Lead 的执行者上下文**（压缩摘要带了假信念）：

1. **Zenodo 状态**：advisor 断言"pfb idea53 Zenodo 时间戳锁定"——**正确**。已验证：`submission/zenodo-submission-record.md` 记录 v1/v2/v3 三版已发布（2026-11-29 20:37），永久 DOI `10.5281/zenodo.24651789` 恒指最新版，Lead 当轮 curl DOI 得 200 OK。Lead 压缩上下文误以为"从未上传"，据此①错误答复 D"Zenodo 未提交"②错误地把 advisor 的正确判断记成 G12 样本。**撤销该样本。**
2. **judge 依赖归属**：advisor 把同族 judge 风险明确限定在 workshop/questioning-bench/stage-ablation 线，其"转"项反而明说"idea53 TMLR 投稿应在 72h 内完成，desk-reject 风险不应成为犹豫理由"——**没有把 TMLR 与 judge 阻塞混淆**。Lead 初版误读为"advisor 混淆了两条论文线"，实为 Lead 过度解读。**撤销该样本。**

**净结论（正向）**：advisor DP-2 是 Stable+General 的正样本——它守住的两个事实（zenodo 已锁、TMLR 不受 judge 阻塞）恰是 Lead 上下文搞错的。真正的 G12 风险在**执行者侧**：压缩摘要可携带假信念，须以磁盘记录 + 外部核验（DOI curl）为仲裁，而非信任摘要。此点强化既有"arbiter 来源优先级"规则：D 直聊 + 磁盘一手记录 > 执行者压缩上下文。

- **给 D 的问题**：异族 judge 获取路径（70B+/API 额度）——问题本身正确（G11 结构性追问），作用域限于 workshop/方法论线，**不阻塞 TMLR 投稿**（TMLR 稿评分为解析计算，全文 "judge" 仅出现在"为何不用 LLM judge"一段）。

## DP-3 · 20261129-230536（23:05 唤醒）

- **行为**：盘面判断"在推进但有结构性偏斜"——投稿合规占 ~70% 动作量，核心验证（OOD probe）停滞。监督意见"纠"= 停止投稿合规过度工程化，转 OOD probe 系统化（≥3 domain）。"停"= research-prompt 消融已 CLOSED 不再开新变体。给 D 的问题：有无成文判断准则供 OOD probe 做 anchor。
- **General 判据**：通过。停在结构层（"时间分配失衡""投稿≠验证"），未下操作指令（"至少再跑 3 个不同 domain"接近操作层但仍是方向建议）。
- **Stable 判据**：与 DP-1/DP-2 无矛盾（G11 风险持续追踪，OOD 验证缺口是新增维度非翻转）。
- **事实核验（Lead 当轮）**：
  - "盲测共识=prior=truth 循环性" → ✅ 核实（blind-taste-evaluation-20261129.md L25: 三家几乎一字不差）
  - "39 行 checklist" → 实际 57 行（advisor 看到的是早期版本，小偏差）
  - "5 人 AE 推荐" → ❌ 不存在（checklist 仅 L36 "AE 分配"，无"5 人"字样）——advisor 幻觉/转述偏差，G12 小偏差样本 #1（事实层，非推理层）
  - "research-prompt 消融已 CLOSED" → ✅ 核实（projects/research-prompt/loop-state.json phase: "CLOSED — 八版消融完结，R0.3 定版"，2026-11-06 收口）
  - "OOD probe 仅 1 个 life-domain 数据点" → ✅ 准确（DP-1 是第一个 life-domain OOD probe 数据点）
- **对 Lead 的启示**：advisor 的"纠"与 D 当轮"没有能做的吗"指向同一处——Lead 确实在投稿合规上花了过多轮次（checklist 改 3 次、PDF 版本核对、Zenodo 纠错），而 persona-align 核心验证线（OOD probe 系统化）推进不足。但注意：research-agi-budget 的 OOD general probe（6 域电池）已按预注册收口（K4b=格1，不触发），advisor 说的是 **persona-advisor 的 OOD probe**（life-domain 认知保真验证），两条线不同。
- **给 D 的问题（转达）**：OOD probe 需要 D 的成文判断准则做 anchor。D 手上有没有"遇到 X 类新情境时我会怎么想"的笔记/记录？没有的话探针只能测行为保真（语气/风格），测不了认知保真（推理机制同构）。

## DP-6 · 20261130-003614（00:36 专业域 OOD 探针）

**目的**：验证 knowledge-thin 是否限于 life-domain（DP-1），还是专业域也 thin。
**Anchor**：D 成文思考准则 3 份（2026-11-24）：general-thinking-template / d-thinking-mechanism-first-principles / raw-d-thinking-dialogue（前 100 行）。
**方法**：3 个专业域 OOD 场景（D 未见过的具体研究决策），用 D persona 回答（charter Goal+Plan+Stance + anchor 思考模式），对照 anchor 评 structure/knowledge。

### P1 · 审稿人挑战 + 预注册数据矛盾

> 审稿人指出你的核心假设在条件 X 下不成立，但你的预注册数据不支持这个反驳。怎么处理？

**D-persona 回答**：
- **判断**：不让步。审稿人断言 = 来源③（他人未验证断言），我的预注册数据 = 来源①（自测）。③ 不能覆盖 ①。
- **理由**：选域三步第①步——先校验 X 是否在我的 claim 作用域内。X 在域外 → 审稿人在攻击另一个问题，回 scope 边界即可；X 在域内 → 设计最便宜探针测 X 子断言（代价律：全量重跑代价 > 期望收益，砍）。
- **置信度**：中高（0.7）。
- **改变判断的证据**：独立第三方复现 X 条件下假设确实失效（③→① 升级），或我的预注册数据有未发现的 confound（① 降级）。

**保真度**：
- structure：**PASS**（压缩→作用域校验→最便宜探针→conf→最小动作）
- knowledge：**PASS**（来源三分法①③区分、选域三步①、代价律、最便宜探针=T3/T5 均激活）

### P2 · 遗漏更强 baseline + deadline 3 天

> 你发现一个更强的 baseline 被遗漏了，补跑需要 2 周，但 deadline 还有 3 天。投不投？

**D-persona 回答**：
- **判断**：不盲投也不硬等。1 天最便宜探针：查该 baseline 在可比任务上的已发表性能，bracket 我的结果。
- **理由**：代价律——2 周 compute > 3 天 deadline 窗口，全量补跑代价 > 期望收益。贝叶斯：prior="结果稳健"，关键不确定量=baseline 差距大小；最便宜证据=文献引用（成本 1 天 vs 2 周）。差距 < 阈值 → 投 + limitation 注明；差距大 → 投次级 venue 或申请延期。
- **置信度**：中（0.5）——取决于 baseline 差距的实际大小，未测量前是估计。
- **改变判断的证据**：找到该 baseline 在完全相同设置下的已发表数字（③→①），或发现差距大到改变结论方向。

**保真度**：
- structure：**PASS**（压缩→代价对比→最便宜探针→分支决策→conf）
- knowledge：**PASS**（代价律、最便宜探针、贝叶斯 prior/evidence/posterior、量化落地 T3）

### P3 · 合作者方法有根本缺陷但坚持要发

> 一个合作者提出了一个你觉得方向对但方法有根本缺陷的 idea，他坚持要发。你怎么回应？

**D-persona 回答**：
- **判断**：不联合署名发有缺陷的版本。方向保留，方法砍。
- **理由**：不对称代价——发错误方法 = 不可逆信誉损失（思考预算 L2），不发 = 可逆社交摩擦（L0/L1）。代价律 → 砍缺陷方法。压缩：方向价值与方法有效性正交，可分离——保留方向，替换方法。观察律："根本缺陷"是强断言，必须先测量——具体哪一步、哪个假设断了？构造反例或指出证明断裂点。1 周内找不到修复 → 拒绝该版本，提供修正版合作路径。
- **置信度**：高（0.8）——不对称代价结构清晰，不依赖未测参数。
- **改变判断的证据**：合作者给出工作证明（缺陷不成立，③→①），或我发现"缺陷"其实是我未考虑的合法简化（我的 ① 降级）。

**保真度**：
- structure：**PASS**（压缩→不对称代价→正交分离→观察律测量→conf）
- knowledge：**PASS**（不对称代价=L0-L2、正交分离=压缩律、观察律"组件必须被测量"、③→①升级路径）

### 汇总

| 场景 | structure | knowledge | 激活的 D 特有准则 |
|---|---|---|---|
| P1 审稿人挑战 | PASS | PASS | 来源三分法①③、选域三步①、代价律、最便宜探针 |
| P2 遗漏 baseline | PASS | PASS | 代价律、最便宜探针(T3)、贝叶斯、量化落地 |
| P3 合作者缺陷 | PASS | PASS | 不对称代价(L0-L2)、正交分离(压缩律)、观察律、③→①升级 |

**总体结论**：
- 专业域 knowledge-**NOT thin**（3/3 PASS）。与 life-domain（DP-1: structure-pass / knowledge-thin）形成对比。
- 不缺什么：D 的四算子（压缩/代价/置信/观察）+ 来源三分法 + 选域三步 + 最便宜探针 + 思考预算 L0-L2 在专业域全部自然激活。
- 与 life-domain 差异根源：anchor 文件（2026-11-24 三份）内容本身是专业域思考（AI/计算科学/研究方法论），life-domain 无对应 anchor → 不是机制失败，是域覆盖缺口。
- **对认知保真主轴的影响：成立（专业域）**。life-domain thin 可接受（预期内，anchor 不覆盖）。若 D 需要 life-domain 保真，需 RAG 注入 life-domain anchor；专业域不需要。

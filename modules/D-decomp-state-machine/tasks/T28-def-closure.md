# T28 节点定义闭合与真叶子判定（12-26 立项）

# origin: human（D 四问）+ ai（分解/验收）

## 起源（D 2026-12-26 四问，一手事实已核）

1. "结构和公式是一样的，这个不作为gate吗" → 公式=操作性定义，但 verify/layer gate 都不查定义存在性；defgate(missing_def, 校准 p/r=1.0) 未接执行环（s1/ 零 import）；lifecycle.py 的 DEFINED 态是事后分类器非拦截器。
2. "总节点多少，末端节点不能分解是没有问题的" → gaindepth n=3 = 160/160/170 节点。末端本身合法。
3. "但是是否末端的判定就很有问题" → 叶子判定是**结构时机**非语义原子性：frontier=本轮采样时最深层节点(s5_state_machine.py:654)、预算撞顶砍停、未选中即止。gate(h) 叶子审计(未赋值符号/纯定性→强制再拆)是唯一语义停止检查，但 use_leaf_audit 默认关 + 节点数≥max_nodes-30 时禁用（恰是假叶子最多的场景）。
4. "检索本身也没有做到完整工作查定义" → recon=开局一次性候选枚举；verify 检索=事实核验非查定义；无"缺定义→定向检索定义"路径；P6 knowing-doing gap（检索到不消费）。

## 问题分解树（正交四项 + ROI）

| # | 问题 | 性质 | 缺口 | ROI |
|---|---|---|---|---|
| P1 | 定义/公式存在性不是 gate（verified 叶子 5-11% 缺定义） | 机制未接线 | defgate 已校准，差接线+rework 路径 | 高/低（复用已校准判据，~单变量） |
| P2 | 叶子判定=结构时机，假叶子（预算/时机）与真叶子（原子）不可区分 | 判定缺失 | 无 stop_reason 标签；gate(h) 默认关且预算顶禁用 | 高/中（需新字段+判定逻辑） |
| P3 | 检索不做查定义工作（核验检索≠定义检索） | 路径缺失 | 无"缺定义→定向检索定义→回填"闭环 | 中/中（P1 的 rework 路径内实现） |
| P4 | 验收口径⊂设计要求（S88） | 流程缺陷 | 本 goal 验收=设计约束全集 | 已修（本卡即修正） |

正交性核对：P1=节点是否**有**定义（存在性）；P2=节点是否**该停**（停止判定）；P3=定义从**哪来**（检索路径）。三者分别作用于节点生命周期的不同环节（closure/stop/retrieval），不共享底层判据。P4 是元层（本卡验收标准写法），不与前三项并列执行。

## 目标

把"定义闭合"和"真叶子判定"接进 s5 执行环，使：**verified 叶子 100% 有操作性定义（公式或 description），且每个叶子带停止原因标签（atomic/budget/inst/workpoint），假叶子显式计数不再伪装成原子**。单变量：`use_def_closure` flag（默认关，现有臂字节级不变）。

## 验收标准（设计约束全集 · 全部机器可查 · n≥3 · q0 · 同族 judge temp0）

| 项 | 判据 | 基线（gaindepth n=3 已测） |
|---|---|---|
| A1 定义闭合 | 收口硬门禁：verified 叶子 missing_def=0（defgate 机械计数，precision/recall=1.0 已校准）；缺定义叶子不得标 verified，触发 rework | 89-95%（missing_def 5-11%） |
| A2 真叶子判定 | 每个叶子带 stop_reason 标签 ∈ {atomic, budget, wpoint, undefined, unresolved}：atomic=有定义∧过 gate(h) 语义谓词（claim 无未赋值符号 ∧ 非纯定性）；undefined=缺定义（A1 目标）；wpoint=T20c 工作点；budget=语义检查未过 ∧ 收口时预算耗尽 ∧ 最深层（结构时机假叶子）；unresolved=语义检查未过但非预算顶时机。**budget/unresolved 假叶子单独计数并报告**（不再混入"叶子"总数） | 0% 有标签（现状不可区分） |
| A3 定义检索消费 | rework 路径含定向定义检索（缺定义节点 → 检索定义/测量方式 → 回填 formula/description 且带 source 锚点）；判据：经 rework 补齐定义的节点中 ≥50% 带 search/knowledgebase 锚点（defgate anchor 口径，咨询级不作硬拦） | 0%（无此路径） |
| A4 覆盖不退化 | gold 复现率三口径（稳定/均值/最佳）≥ gaindepth 基线（26.9%/50.6%/63.5%）——定义闭合不得以牺牲覆盖为代价 | 26.9%/50.6%/63.5% |
| A5 硬门禁 | 所有轮 LEAK-SCAN CLEAN；gold/judge 哈希锁定值一致；定义检索不引入 gold 内容 | T27 协议复用 |
| A6 成本核算 | 每 rep wall time + LLM 调用数 Δ 落盘（定义门禁的成本必须可见，不许只报收益） | gaindepth: 3204-4527s/rep |

【失败降级】
- A1 硬门禁导致 rework 不收敛（每节点 2 次上限后仍缺定义）→ 该节点标 `undefined-accepted` 显式落盘（不静默放行），A1 降级为"undefined-accepted 比例 ≤10% 且全部显式标记"
- A4 覆盖退化 >5pp → 定义门禁与展开竞争预算的证据成立，结论"定义闭合需独立预算通道（不计入 max_nodes）"，goal 仍完成（有效结论）
- 服务挂 → 续跑不重跑

## 执行计划

1. **接线（单变量）**：`use_def_closure` flag（s5_core.py ObjectiveConfig，默认关，`s1/def_closure.py` 机械层）。开启时 run 末尾（final-verify-drain + tier-gate 之后）：① verified 缺定义叶子（非根/非 T26 豁免/非 wpoint）→ 定向检索定义（复用 search_node 真网络）+ LLM 合成回填 formula/description（每节点 ≤1 次，失败降级 undefined-accepted 显式落盘）；② 全叶子打 stop_reason 五分类标签（atomic/undefined/wpoint/budget/unresolved，gate(h) 口径语义谓词，零 LLM）。
2. **n=3 跑**：q0，其余口径与 gaindepth 臂逐字一致（题面/模板/深度/预算/检索/verify/综合）。
   - 豁免口径（S88 声明）：T20c 工作点叶子（wpoint）设计内不强制补定义（工作点=具体锚定值非未定义量），stop_reason=wpoint 单独计数；T26 维度动词开头的纯维度声明豁免（复用 _t26_exempt）。
3. **判分**：defgate 机械计数（A1/A2）+ 同族 gold-coverage（A4）+ 泄漏扫描（A5）+ 成本账（A6）。
4. **交付**：t28-a1..a6 回执 JSON + 假叶子比例报告 + 定义闭合前后对比。

## 风险

- **rework 风暴**：定义门禁触发过多 rework 烧预算 → 缓解：每节点 rework 上限 2 次（复用 _LAYER_GATE_MAX_REWORK 机制）+ undefined-accepted 逃生门（A1 降级条款）。
- **gate(h) 口径的 FP**："未赋值符号"判定可能误伤合法符号表达（如公式本就含自由变量）→ 缓解：gate(h) 只作 atomic 标签的必要条件之一，配合 LLM 二次确认；FP 率落盘（A2 附判据）。
- **单变量污染**：定义检索新增 LLM/检索调用改变总时长 → A6 成本账显式分离"定义门禁开销"与"展开开销"。
- **S88 纪律**：本卡验收=A1-A6 全集；汇报 PASS 必须带口径声明"对 A1-A6 各项分别成立/不成立"，禁止子集冒充全集。

## v1 结果（r1/r2 已完成, r3 在跑时修出 v2）

r1: 160 节点, stop_reason={unresolved 84, atomic 12, undefined 24, budget 1}, rework 2/4 ok, 5425s
r2: 167 节点, stop_reason={unresolved 74, atomic 19, undefined 19, budget 2}, rework 1/1 ok, 5424s

**v1 两个 bug（一手核出，v2 已修）**：
1. **A1 静默泄漏**：主循环已用过 rework 预算（rework_count≥1）的 verified 缺定义叶子被 DEF_REWORK_MAX 跳过，跳过路径既不 rework 也不标 undefined-accepted → r1 有 2 个（n_verified_leaves_missing_def=2）静默留在 verified+缺定义。A1 降级条款要求显式标记 = r1 按 v1 口径 FAIL（2/121=1.7%）。
2. **A3 结构性不可测**：run 末尾树必然撞预算（160/160、167/160），budget_exhausted 恒 True → 定向检索恒跳过（n_search=0）。当初"不烧额外预算"的理由搞错对象：max_nodes 是节点预算，检索是网络调用不耗节点。恰恰最需要查定义的 run 不做检索，A3 测成了纯 LLM 合成。
v2 修复（单文件 def_closure.py，主循环零改动，现有臂仍字节级不变）：跳过路径显式降级 undefined-accepted；budget_exhausted 不再跳过检索；n_search_calls/n_search_hits 分开计数。离线测试全过（monkeypatch 检索+LLM，含 budget 顶场景）。
**v1 数据口径声明**：r1/r2 是 v1 口径（检索未发生，A3 不可测；A1 按 v1 实现报，r1 含 2 个未标记泄漏）。r3 是 v1 代码跑的，不算 v2。v2 数据需新跑 n=3。

## v3 修复（12-26, r1-r3 混合产物一手核出第三层根因）

**现有 n=3 是混合版本**：r1/r2=v1（12:24 前落盘），r3=v2（def_closure 是 lazy import，
s5_state_machine.py:1313 run 末尾才首次 import；r3 主循环 10:54 启动但 def_closure
~12:31:50 才 import，晚于 v2 commit 12:30:20 → 吃到 v2）。铁证：r3 receipt 带
`skipped` 字段 + N749 标 undefined-accepted，v1 skip 分支是裸 continue 产生不了。
混合版本不算单变量对照 → 全部归档 `archive-v1-mixed-20261226/`，v3 重跑干净 n=3。

**第三层根因（比 v1/v2 更深）**：`rework_count` 是共享计数器——主循环 8 处递增
（claim-rework/gs-g-quant/gs-g-sym/gs-g-enum/t26-formula-gate/closure-gate/
tree-closure, s5_mixins.py），def-rework 却要求 `rework_count < 1` 才触发检索回填。
真实树上几乎所有叶子 rc>=1 → **定义回填在真实树上结构性不可达**（r1 仅 2 个 rc=0
幸运节点触发，r2/r3 为 0）。正交两个用途共享一个计数器 = 静默耦合，
S90/S91 同族第三例（checker/资源存在 ≠ 该用途可用）。
v3：def-rework 用独立计数器 `def_rework_count`（主循环 rework_count 语义不变，
claim-rework 上限 max_rework 不受影响）；A1 指标改 collect_targets 同口径
（排除 root/wpoint/T26 豁免叶子，另设 n_exempt_leaves_missing_def 单独计数）——
旧指标把豁免节点算进去导致 r3 误报 2（实为 N11/N12 根节点 T26 纯维度声明）。
离线测试全过（rc=1 触发回填 / 计数器正交 / A1 排除豁免 / wpoint 豁免 / budget 顶检索发生）。

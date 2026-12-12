# 分解契约 + 门禁清单（单一事实来源）

# origin: ai · 2026-12-12 · D 问"分解要求写清楚了吗、gate 要求放哪、结构清楚吗"
# 此前契约散在 p1h_index.md(字段+prompt门禁) + general_stages.py(片段) + 4个.py(机械gate) + T37设计文档。
# 本文档收拢为一处：字段契约 / 三层语义 / 全 gate 判据·反馈·开关·位置。
# 纯文档，零行为影响；代码/ prompt 改动后须同步更新本文档。
# 2026-12-12 更新：§1b 运行时字段（含 parent_ids 树连接）；§4 拆机械/LLM 两表 +
# gate-split 层（g-quant/g-reason/g-mech）；§5 开关矩阵加 gate-split 臂。
# 2026-12-12 二次更新：§1c 存储格式（文件夹树 checkpoint / 扁平 JSON / 轻量 .ckpt
# 三套落盘；此前格式只存在于 _save_checkpoint docstring，文档缺口补齐）。

## 1. 节点字段契约（生成端 JSON，LLM 输出）

| 字段 | 语义 | 谁消费 | 备注 |
|---|---|---|---|
| `claim` | 一句话结论，具体到可检索 | 检索/核验/展示 | 含数字但无公式形式 → T26 抓 |
| `description` | 文字**定义**（语义锚） | 语义层核验 | **先写**；定义是规定，本身不会错 |
| `formula` | 定量公式 `量 = 表达式` | 机械层(T26/T36) | **后写**，必须从 description 机械投影；纯定性留空 |
| `reasoning` | 推理链（依据什么/怎么算） | 语义层核验 | 一句话 |
| `op_relation` | 父=f(子们) 的运算式（S1*S2 占位符） | 机械层(T37) | T37 开关开时必填；非纯运算组合留空 |
| `search_query` | 英文检索词 | 检索层 | given/knowledge 可空 |
| `source` | given/knowledge/search | 来源强度判档 | 必填 |
| `edge_type` | cartesian/quotient/stochastic | 分解行为约束 | 三边规则 |

**顺序原则（2026-12-12 写入 prompt）**：先定义(description) → 后等价公式(formula)。
公式是定义的可计算投影，不是独立书写。定义错 = 语义层问题；公式与定义不一致 = 机械层问题。

### 1b. 运行时字段（状态机赋值，非 LLM 输出）

| 字段 | 语义 | 谁赋值 | 备注 |
|---|---|---|---|
| `id` | 节点号 N1..Nn | 状态机 | 递增 |
| `level` | L0..L5 | 状态机 | 树深度 |
| `status` | pending/verified/degraded/reworked | 核验层 | |
| `evidence` | 核验/检索证据 | 核验层 | |
| `rework_count` | 该节点被 rework 次数 | 各 gate | |
| `parent_ids` | **父节点 id 列表（树连接信息）** | 状态机建树时 | 单节点 gate 不需要；g-mech/T37-B/T31 靠它反查子节点 |
| `objective` | L0 终点目标函数 | 模型自估（仅根） | |
| `wpoint` | 出生轮工作点打标（叶子） | T20c 规则 B | |
| `audited` | gate(h) 已审计一次（防震荡） | gate(h) | |
| `retrieval_sources` | 该节点实际拿到的来源 | 检索层 | 信息获取度量原料 |

**gate 的上下文需求**：单节点 gate（T26/T36/g-quant/g-reason/P3_VERIFY）只看节点自身字段，
无父/子上下文；父子 gate（T37-B/T31/T37-C/g-mech）靠 `parent_ids` 取父+子集合，
仍不喂全树。这是 gate 层解耦的结构基础。

### 1c. 存储格式（三套落盘并存，别混）

**① 文件夹树 checkpoint**（`_save_checkpoint`，每轮结束必写，resume + 人肉检查用）：

```
checkpoints/sm-{qid}-r{rnd}/          # 注意在 stage-ablation/ 一级，不在 oood-probe/
  meta.json                          # 全局状态（qid/round/state/n_nodes/rework_events...）
  1/                                 # 根节点（层级编号目录名，非语义名）
    node.md                          # 可读：claim/evidence/reasoning（~1KB）
    node.json                        # 机器解析：vars(NodeRecord) 全 18 字段
    1.1/                             # 子节点（编号=父编号.序号，数字排序）
      node.md
      node.json
      1.1.1/                         # 孙节点，每层只嵌一层
  2/
  ...
```

- 目录名用层级编号（`1.1.3`）不用 claim 语义名：rework 改 claim 时路径不变。
- 父子连接双份：目录位置隐含 + node.json 显式 `parent_ids`（gate 用后者，不依赖目录）。
- 原子写：tmp + os.replace；环检测防 parent_ids 成环死递归。

**② 扁平大 JSON**（run 结束最终输出，judge/打分器读这个）：
`sm-{arm}-r{rep}.json` → `{"nodes": [扁平 list，每节点带 parent_ids], ...}`。

**③ 轻量 .ckpt**（30s 一刷的崩溃恢复快照，仅 6 字段：id/claim/level/status/edge_type/parent_ids）：
`sm-{arm}-r{rep}.json.ckpt`。

**gate 检查读的是内存 NodeRecord 对象**，不读这三套文件——单节点独立性靠对象字段齐全，
不靠"打开小文件"。文件夹树是给 resume 和人看的，不是 gate 的输入。

## 2. 三层语义（错误归位，防混淆）

| 层 | 判什么 | 谁判 | 出错含义 |
|---|---|---|---|
| 定义层 | description 是否规定了正确的物理量 | 语义(LLM/D) | 定义错 → 整条链错，机械层抓不到 |
| 机械层 | formula 算值 vs claim 写值一致性 | 机械(eval) | 不一致 → 算术错/单位错/漏因子 |
| 语义层 | 公式是不是该物理量的正确形式 | 语义(LLM/D) | 公式形式错（系数错）→ 机械层只会 flag，rework 修不好 |

**r7 实证（2026-12-12）**：6 处闭合错全是"公式形式错"（FLOPs 系数/电力漏因子），
机械层能 flag 但 LLM 重算修不好（不知道正确形式）→ T37 树级闭合从源头消灭
（LLM 只标 op_relation，机械层组装，公式不再由 LLM 自由书写）。

## 3. Prompt 级门禁（p1h_index.md 硬停门禁 a-g）

命中任一条的父节点本轮必须产出 ≥1 子节点，违反即整轮作废：

| 条 | 触发条件 | 要求 |
|---|---|---|
| (a) | claim 含定义式 X=f(A,B) 但 A/B 无子节点 | 展开到可计算项 |
| (b) | claim 含待填参数且有可检索一手来源 | 实例化 |
| (c) | 层级≤L2 且仍是类别级描述 | 落到具体数值/公式/阈值 |
| (d) | 标称值当有效值（速率/带宽/吞吐/利用率类） | 四轴退化分解（访问模式/dispatch/缓存驻留/竞争），每轴 1 节点+量化系数 |
| (e) | 总开销/总流量但数据流未独立成节点 | 每流 1 节点，写明访问模式类别+方向性影响 |
| (f) | 持有成本只覆盖单一价值路径 | 连续路径(残值)+离散路径(故障)各 1 节点 |
| (g) | 结论上游有未量化业务输入 | 业务量 1 测量口径节点（名称/区间/导出方式/作用方向） |

## 4. Gate 清单（代码级，环内）

按判据类型分两表：机械 gate（eval/正则/计数，零 LLM）与 LLM gate（单节点或父子上下文）。

### 4a. 机械 gate（判据可计算，零 LLM 调用）

| Gate | 判据 | 上下文 | rework 行为 | 开关 | 位置 |
|---|---|---|---|---|---|
| T26 公式存在性 | claim 含数字但无公式形式 | 单节点 | 2 轮定向补公式 | `use_formula_gate` | `s5_mixins._maybe_formula_gate` |
| T36 节点闭合 | formula 算值 ≠ claim 写值（双口径） | 单节点 | 2 轮定向重算 | `use_closure_gate` | `s5_mixins._maybe_closure_gate` |
| T37-B 树级闭合 | 子节点值按 op_relation 组装 ≠ 父写值 | 父+子 | 2 轮定向修（改父 claim 或子值） | `use_structure_gate` | `s5_mixins._maybe_tree_closure` |
| T31 变量闭环 | L2 闭包内无定义的变量 | 父子 | 0 LLM 只增定义节点 | `use_variable_closure_gate` | `s5_mixins._maybe_variable_closure_gate` |

### 4b. LLM gate（语义判读；单节点=无树上下文，父子=只喂父+子）

| Gate | 判据 | 上下文 | 反馈/修复 | 开关 | 位置 |
|---|---|---|---|---|---|
| T37-C 结构核验 | 独立 LLM 判正交/完备/冗余 | 父+子 | issues+suggestions 喂回下轮分解 prompt | `use_structure_gate` | `s5_mixins._verify_parent_nodes` |
| P3_VERIFY | LLM 核验节点（语义层） | 单节点 | verified/failed+evidence；angle rework（换检索词） | 常开 | `s5_pipeline.verify_node` |
| g-quant | 机械谓词触发（复用 T26 判据）→ LLM 单节点改写公式形式 | 单节点 | 改写 claim 为 `量 = 表达式` | `use_gate_split` | `s5_mixins.GateSplitMixin._maybe_gate_split` |
| g-reason | 机械前置（reasoning 缺失）→ LLM 判该不该有推理链（claim 是否断言了需要依据的名词/量）+ 补 | 单节点 | needs=true→补一句推理链；needs=false→不动 | `use_gate_split` | 同上 |
| g-mech | LLM 判父节点标称值的机制轴覆盖（轴清单从域包文件注入，通用层零域词汇） | 父+子 | 缺轴→直接建子节点（不重拆父） | `use_gate_split` + `PFB_GATESPLIT_AXES_FILE` | 同上 |

**gate-split 层说明（2026-12-12 落码）**：分解 prompt 瘦身（`p1h_index_gatesplit.md`，
~1600 chars vs 全量 ~3050），拆掉的负载（定量形式/推理链/域机制链）由上面 4b 的
g-quant/g-reason/g-mech 三个独立 gate 兜住。每个 gate 单节点或父子级判定、单 LLM
无全树上下文、幂等（rework_events 计数，每节点每 gate ≤1 次）。
`use_gate_split` 默认 False = 既有臂字节级不变。
**g-reason 触发判据（D 12-12 纠正）**：该不该有推理链由 LLM 判，不用机械数字正则
——"claim 有数字"≠"需要推理链"。

**定义闸门硬停（2026-12-12 r15 后补，D 指令"目前只需分解定义+写表达式"）**：
瘦 prompt 原只要求 formula 字段必填，无硬停——r15 实测 172 节点里 25% 定量节点
无 formula 也没人拦。补 prompt 规则 6（`p1h_index_gatesplit.md`，~1790 chars）：
claim 含数值/公式的节点，formula 必填且每个变量必须已确定（题面给定/父节点推出/
标注待检索项）；存在未定变量 → 该节点不是叶子，继续拆或在 claim 显式标注假设值
（如"≈ BS × 15GB（假设 120K 上下文）"）。定量节点无 formula = 分解未完成，禁止输出为叶子。
这是 defgate missing_def（域内 recall 1.0）在分解 prompt 侧的前置化——
事后打分（P3）之外的环内硬停。r16 生效。

**定义闸门机械化（2026-12-13 r15 全量后补，D 三问：gate 查 formula 吗 / 停止难道不是分解完全吗 / 热损耗拆到哪）**：
r15 全量（320 节点，9893s，state=rework）暴露两个洞：
1. **停止 ≠ 分解完全**：`max_nodes=320 hit` 无条件 break。日志尾部 g-mech 检测
   缺轴 10 次但"建 0 子节点"——`s5_mixins.py:827` 预算顶死，gate 发现缺口、想修、
   没额度、然后宣布完成。
2. **gate 查 formula 只查形式**：T26/g-quant 查"有没有公式标志"，不查变量是否
   全确定（15GB 欠定公式照样放行）；"分解是否完全"无任何机械判据。
r15 树实测（回答 D 第三问）：prefill 47 节点拆到 L5（FLOPs 算式/各卡耗时区间/
重试策略/Wh 级电力），decode 35，TCO 8（$/hour 折旧+电力+电价敏感性），
**热损耗 ≈ 0**（仅 N388 一句"HBM3 散热良好则降频风险低"）——功耗拆到 Wh 就停，
"Wh 变热之后"这一维 27b 自己没意识到（不知道自己不知道的实例）。
修复（commit 54a750125）：
- `_incomplete_leaves()` 机械判据（0 LLM）：定量 claim 叶子 + 无公式形式 +
  无 evidence = 分解未完成。r15 校准：命中 7 个 g-mech 模板 stub（N206-N212，
  "轴X：…沿该轴的量化修正"占位 claim），零误伤 8 个有 evidence 的查表叶子。
- 主循环：max_nodes 命中 → 有不完备叶子则**定向修复模式**（frontier 只放这些
  叶子，修复额度 1.25×max_nodes，budget-clamp 与 g-mech 建子均接 `_budget_override`）；
  连续 3 轮不完备数不降才真停，final_state 标 `incomplete`（不伪装成 rework/verified）。
- `gatesplit_axes_t0.md` 加**轴5 热学-散热闭环**（功耗节点父必须有本轴子节点或
  显式无退化论证）——域包合法（换域换文件，通用层零域词汇原则不破）。
已知边界：判据抓"定量叶子无公式"（形式完备性），不抓"变量欠定"（15GB 类）——
那是语义问题，需 gold 树维度参照或公式自洽检查（guardrail 已登记未建）。

**例外条款（2026-12-13，D 指令"例外情况考虑以及加入可以吗"，commit a3ae5265c）**：
r15/r16 实测暴露第三个洞：**自标例外不收账**。r16 N180 自己写了"此估算仅涵盖
线性层，未计入 Attention 的 O(N²)"然后停在那——公式不完整但形式齐全，上面两代
判据都放行。D 的修法（比"门替模型规定公式枚举所有项"更 general）：模型自声明
的排除就是免费的缺口标注，门只管收账。
- prompt 规则 8（`p1h_index_gatesplit.md`）：claim/formula/reasoning 声明任何
  排除/忽略（"未计入X""忽略Y"）必须二选一收账：① 建子节点量化被排除项；
  ② claim 给数值界（"X < 总量的 5%"）。
- 机械谓词（`s5_core.py`）：`EXCLUSION_DECL_RE`（未计入/未考虑/未包含/
  省略/暂不…，**不含"忽略"**）+ `EXCEPTION_BOUND_RE`（百分比/小于N/
  不超过N/**<N**）。
- `_incomplete_leaves()` 扩展：有公式叶子若自标排除且声明 ±40 字邻域无数值界
  → 判分解未完成，进定向修复 frontier。
- **标定勘误（2026-12-13 二次标定，r16 400 节点全树，推翻首轮数字）**：
  首轮报"r15 命中 1（N266）0 误伤"——经复核 N266 无任何排除声明，该标定
  作废（教训：标定结果必须可复现，落文档前先重跑一遍）。二次标定发现初版
  声明表含"忽略"在 r16 上 12 命中 11 误伤："不可忽略"（=很重要）被当排除、
  "可忽略不计"是定性重述、"N152 的估算未考虑效率因子"是引用他节点。修正：
  "忽略"出局、界表补 `<N`（"<0.5ms" 已是收账）、声明范围收窄 claim+formula
  （reasoning 里的定性分析/引用他节点不算本节点漏项）。修正后 r15 命中 0、
  r16 命中 0。
- **净效果（r16 实测）**：旧逻辑自己就把 N180 裂开了（8 子节点，N314 量化
  attention 0.44 TFLOPs 占 12.7%）——例外条款在 T0 上的边际增益≈0，它防
  的是"自标排除后既不裂也不给界"的逃逸路径，该路径在 r15/r16 未自然出现。
  保留机制（零成本），预期价值在其他题型（调研类"未含二手渠道"式声明更
  常见），T0 上不指望它加分。
- general 性：零域词汇（换题测试：调研口红市场"未含二手渠道"同样适用）；
  门不规定公式结构（无"量是多项之和"的域假设），只消费模型自己的标注。
- 轴5 关系：本条款生效后，轴5 这类手写维度清单从"补深度天花板"降级为
  "补模型连声明都不会声明的盲区"。
- **同层正交完备检查（2026-12-13, D 指令：没标例外的分解也要查同层正交
  剩余项）—— g-mech 升级**：原 g-mech 对照手写域轴清单（不 general，人
  预先枚举了答案），升级为 LLM 主动枚举"该分解应存在但未被子节点实质覆盖
  的同层正交分量"（零域词汇；域轴文件降级为可选 hint，可枚举清单外的项）。
  触发从"标称值父节点"扩到所有有子节点的父节点（L≥2），成本控制：每轮
  上限 10 个父节点、子节点少者优先（缺口概率高）+ 深层优先，每父节点
  幂等 ≤1 次。与例外条款互补：主动枚举（抓未声明盲区）+ 被动收账（抓声明
  未收账）= 分解的正交完备闭合。换题测试：调研口红市场 → 同层正交 =
  价位/品牌梯队/渠道；拆推理延迟 → prefill/decode/KV，均成立（L2）。

**调用时序**（`s5_state_machine.run`）：
- 主循环每轮：decompose → verify(P3) → `_verify_parent_nodes`(T37-C) → `_maybe_formula_gate`(T26) → `_maybe_closure_gate`(T36) → `_maybe_gate_split`(g-quant/g-reason/g-mech)
- 循环结束后合成前：T26 → T36 → **T37-B**（此时子节点值已被 T26/T36 治理过）→ T22/T24 合成 → T31
- 幂等保护：rework_events 按 type 计数，≥T27_MAX_GATE_ATTEMPTS 不重复 rework

## 5. 开关矩阵（runner `--hooks` / `--structure`）

| 臂 | general_stages | T26+T36 (hooks) | T37 (structure) | gate-split | 代表 run |
|---|---|---|---|---|---|
| 基线 | F | F | F | F | r1-r5 |
| +general | T | F | F | F | r6 |
| +hooks | T | T | F | F | r7 |
| +structure | T | T | T | F | r8+ |
| +gate-split | T | 继承 hooks | 继承 structure | T（瘦 prompt + g-quant/g-reason/g-mech） | r14+ (`--gate-split`) |

gate-split 与 hooks/structure 正交可叠加（g-quant 复用 T26 谓词但独立开关，
两套 rework 各记各的 rework_events type，互不干扰）。

默认全关 = 行为字节级一致（smoke 测试 `s1/test_t37_smoke.py` 守卫）。

## 6. 已知缺口（诚实标注）

1. **T37-B 的 rework 修的是父 claim**，不修子节点值——子值错时 rework 让 LLM 重判"哪边错"，
   但 LLM 可能判错方向（r7 已显示 LLM 对公式形式无把握）。需要子节点级联 rework（未实现）。
2. **op_relation 标注质量未测量**：27b 探针（简单 2 子节点）完美标注，但 T0 实际树
   （多子节点/嵌套/混合运算）的标注正确率未知。r8 出数后核日志里 op_relation 覆盖率。
3. **T37-C 的独立 LLM = 同族 27b**：自指环问题（同族判正交完备），置信度封顶"中"。
4. ~~**P3_VERIFY 的 angle rework 对算术错无效**~~ **r15 修 (2026-12-12, 6feb0d93b)**：
   angle rework 此前只重搜不改 claim——质询诊断（如"KV Cache 15GB 失实"）石沉大海，
   重搜失败→degraded，假数值原封不动（N25 实证）。修：prompt 加诊断修正指令
   （corrected_claim 最小改动，只动被诊断点名的部分），`_rework_angle` 消费之。
   连带修：g-reason 不再给 degraded 节点补推理链（不给已知错误背书）；
   runner export 补 reasoning/evidence/corrected_claim/rework_count/description 五字段
   （此前 gate 产物只活在 checkpoint 树，最终 JSON 全树为空）。
5. **prompt 通用性缺口（2026-12-12 D 指出，当日 D 定层次）**：`p1h_index.md` 约 40% 是
   T0/GPU 域词汇硬编码在通用 prompt 里——(d) 四轴（访问模式/dispatch/缓存驻留/竞争）、
   (e) 数据流、(f) 持有成本、(g) 业务输入、"最终用途锚定"的时间尺度框架（即时/短期/长期持有）。
   **层次定义（D 2026-12-12 定）**：general 分 L1（所有任务类型）/ L2（所有调研任务）/
   L3+（更窄），**D 允许的最低 = L2**——换到另一个领域的调研任务（调研口红市场/竞品/文献）
   prompt 仍成立即可；L1 是加分项不是要求。上述域词汇对 L2 也是污染（L3 泄漏）。
   **修法**：元门禁 + 域包分层——通用层留"标称≠有效→沿该域适用退化轴分解"元原则，
   具体轴挪进 T0 域包；无域包时 LLM 自举枚举适用轴。拦截三层：hook（落笔前换题测试，
   ~/.hermes/rules/generality-gate.md）+ pollution_scan.py（词表，落盘后文本层）+
   generality_probe.py（换题行为探针，落盘后行为层）。时机=r9 前（r8 在跑，中途改
   prompt 文件有崩溃重启污染臂的风险）。
6. **状态机模块化缺口（2026-12-12 D 要求）**：`s5_mixins.GatesSynthMixin` 490 行混装 6 职责
   （T26/T36/T37/T22/T31/T24），`run()` 550 行编排内联（frontier/三边/Q2/Q4 焊在循环体）。
   违反 12-03 架构规范（>300 行多职责必拆、接口即契约）。
   **修法**：shared/（call_llm/prompt/日志/checkpoint 共用不拆）+ stages/（每阶段一文件
   <300 行）+ gates/（每 gate 一文件）+ orchestrator.py（run() 瘦到 ~150 行声明式编排）。
   接口=阶段吃 (state,cfg) 返 events。验收=接口冻结+全臂回归字节级一致。
   时机=r9 前，与缺口 5（prompt 分层）同批，一次回归覆盖两件事。

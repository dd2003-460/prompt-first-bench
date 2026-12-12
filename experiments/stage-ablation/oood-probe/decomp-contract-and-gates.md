# 分解契约 + 门禁清单（单一事实来源）

# origin: ai · 2026-12-12 · D 问"分解要求写清楚了吗、gate 要求放哪、结构清楚吗"
# 此前契约散在 p1h_index.md(字段+prompt门禁) + general_stages.py(片段) + 4个.py(机械gate) + T37设计文档。
# 本文档收拢为一处：字段契约 / 三层语义 / 全 gate 判据·反馈·开关·位置。
# 纯文档，零行为影响；代码/ prompt 改动后须同步更新本文档。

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

## 4. 机械 gate 清单（代码级，环内）

| Gate | 判据 | 反馈给 LLM | rework 行为 | 开关 | 位置 |
|---|---|---|---|---|---|
| T26 公式存在性 | claim 含数字但无公式形式 | "你的 claim 有数字但没给公式形式" | 2 轮定向补公式 | `use_formula_gate` | `s5_mixins._maybe_formula_gate` |
| T36 节点闭合 | formula 算值 ≠ claim 写值（双口径: 原值+单位换算） | "公式算出 X 你写了 Y，比 Z 倍"（具体数值） | 2 轮定向重算 | `use_closure_gate` | `s5_mixins._maybe_closure_gate` |
| T37-B 树级闭合 | 子节点值按 op_relation 组装 ≠ 父写值 | "子 A=x, 子 B=y, 运算 *, 组装 z, 父写 w, 比 r 倍。三种可能: 子值错/父值错/关系标错" | 2 轮定向修（改父 claim 或子值） | `use_structure_gate` | `s5_mixins._maybe_tree_closure` |
| T37-C 结构核验 | 独立 LLM 判正交/完备 | issues+suggestions 喂回下轮分解 prompt（定向重拆） | 经 `_pending_returns` 回流 | `use_structure_gate` | `s5_mixins._verify_parent_nodes` |
| T31 变量闭环 | L2 闭包内无定义的变量 | （不 rework，注入显式定义节点） | 0 LLM 只增节点 | `use_variable_closure_gate` | `s5_mixins._maybe_variable_closure_gate` |
| P3_VERIFY | LLM 核验节点（语义层） | verified/failed+evidence | angle rework（换检索词） | 常开 | `s5_pipeline.verify_node` |

**调用时序**（`s5_state_machine.run`）：
- 主循环每轮：decompose → verify → `_verify_parent_nodes`(T37-C) → `_maybe_formula_gate`(T26) → `_maybe_closure_gate`(T36)
- 循环结束后合成前：T26 → T36 → **T37-B**（此时子节点值已被 T26/T36 治理过）→ T22/T24 合成 → T31
- 幂等保护：rework_events 按 type 计数，≥T27_MAX_GATE_ATTEMPTS 不重复 rework

## 5. 开关矩阵（runner `--hooks` / `--structure`）

| 臂 | general_stages | T26+T36 (hooks) | T37 (structure) | 代表 run |
|---|---|---|---|---|
| 基线 | F | F | F | r1-r5 |
| +general | T | F | F | r6 |
| +hooks | T | T | F | r7 |
| +structure | T | T | T | r8+ |

默认全关 = 行为字节级一致（smoke 测试 `s1/test_t37_smoke.py` 守卫）。

## 6. 已知缺口（诚实标注）

1. **T37-B 的 rework 修的是父 claim**，不修子节点值——子值错时 rework 让 LLM 重判"哪边错"，
   但 LLM 可能判错方向（r7 已显示 LLM 对公式形式无把握）。需要子节点级联 rework（未实现）。
2. **op_relation 标注质量未测量**：27b 探针（简单 2 子节点）完美标注，但 T0 实际树
   （多子节点/嵌套/混合运算）的标注正确率未知。r8 出数后核日志里 op_relation 覆盖率。
3. **T37-C 的独立 LLM = 同族 27b**：自指环问题（同族判正交完备），置信度封顶"中"。
4. **P3_VERIFY 的 angle rework 对算术错无效**（r7 实证 14% vs 6% 已证明具体反馈有用，
   但 angle 模式本身没改）——T26/T36/T37 的 directed rework 是补充不是替代。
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
